"""Point-in-time reads: every way later data could reach a replay is closed, and fails
closed when a rule misses something."""

from __future__ import annotations

import asyncio
import copy
import json
from datetime import UTC, date, datetime
from typing import Any

import pytest

from questionme.replay import (
    AsOfRule,
    NotAsOfError,
    PointInTimeConnector,
    Provenance,
    clip_day,
    clip_until,
    keep_rows,
    scan_for_leaks,
)
from questionme.replay.pointintime import as_utc, dates_in, is_after
from replay_fakes import MOMENT, PLANT, RULES, SERVER, FakeStreet, call


def data_of(data: object) -> dict[str, Any]:
    assert isinstance(data, dict)
    return data


def fetch(conn: PointInTimeConnector, locator: str):
    return asyncio.run(conn.fetch(locator))


def text_of(item) -> str:
    return item.text or json.dumps(item.data)


def pit(**kwargs) -> tuple[PointInTimeConnector, FakeStreet]:
    inner = FakeStreet(**kwargs)
    return PointInTimeConnector(inner, MOMENT, RULES), inner


# -- dates ------------------------------------------------------------------------------


def test_dates_are_found_inside_text_and_in_us_short_form() -> None:
    found = dates_in("opened 2026-01-15T20:33:00Z, closes 2026-02-20; id P-01/29/26")
    assert [m.date() for m, _ in found] == [
        date(2026, 1, 15),
        date(2026, 2, 20),
        date(2026, 1, 29),
    ]
    assert dates_in("version 2026.1, 12/40 rows, 1234-56") == []
    named = dates_in("filled Jan. 29th, 2026; reviewed 3 February 2026; may 2026 maybe")
    assert [m.date() for m, _ in named] == [date(2026, 1, 29), date(2026, 2, 3)]


def test_bare_date_counts_from_start_of_day_and_times_compare_exactly() -> None:
    assert not is_after(as_utc(date(2026, 1, 15)), False, MOMENT)
    assert is_after(as_utc(date(2026, 1, 16)), False, MOMENT)
    late_same_day = datetime(2026, 1, 15, 21, 30, tzinfo=UTC)
    assert is_after(late_same_day, True, MOMENT)


def test_scan_skips_forward_looking_keys_only() -> None:
    data = {"expiry": "2026-02-20", "legs": [{"expiry": "2026-03-20"}], "seen": "2026-01-29"}
    leaks = scan_for_leaks(data, MOMENT, future_keys=frozenset({"expiry"}))
    assert [leak.path for leak in leaks] == ["seen"]
    keyed = scan_for_leaks({"by_day": {"2026-01-30": 1}}, MOMENT)
    assert [leak.path for leak in keyed] == ["by_day.2026-01-30"]


# -- reads ------------------------------------------------------------------------------


def test_read_without_a_rule_is_refused_and_never_fetched() -> None:
    conn, inner = pit()
    with pytest.raises(NotAsOfError, match="no point-in-time rule"):
        fetch(conn, call("get_live_quotes", symbols=["FAKEA"]))
    assert inner.calls == []
    assert conn.refusals
    assert conn.refusals[0].locator.endswith("get_live_quotes?symbols=%5B%22FAKEA%22%5D")


def test_journal_is_cut_at_the_moment_even_if_the_server_ignores_until() -> None:
    for honour in (True, False):
        conn, inner = pit(honour_until=honour)
        item = fetch(conn, call("get_journal"))
        assert "until=2026-01-15" in inner.calls[-1]
        rows = data_of(item.data)["results"]["entries"]
        assert [r["id"] for r in rows] == ["j1"]
        assert "result" not in rows[0], "the later outcome is stripped by the allowlist"
        assert PLANT not in text_of(item)
        assert item.source.as_of == MOMENT


def test_asking_for_a_later_window_is_clipped_or_refused() -> None:
    conn, inner = pit()
    fetch(conn, call("get_journal", until="2026-01-31"))
    assert "until=2026-01-15" in inner.calls[-1]
    with pytest.raises(NotAsOfError, match="after the replay moment"):
        fetch(conn, call("get_journal", since="2026-01-20"))


def test_trades_closed_later_are_shown_open_with_entry_fields_only() -> None:
    conn, _ = pit()
    item = fetch(conn, call("get_feature", feature_id="picks", dataset="engines-record"))
    results = data_of(item.data)["results"]
    assert [r["tradeId"] for r in results["open"]] == ["DWN:FAKEA-P-01/15/26"]
    reopened = results["open"][0]
    for later in ("exitDate", "outcome", "optionPnlPct", "lastMid"):
        assert later not in reopened
    assert reopened["pop"]["eg"]["ev"] == -0.9, "what was known at entry stays"
    assert [r["tradeId"] for r in results["closed"]] == ["DWN:FAKEC-P-01/05/26"]
    assert results["closed"][0]["outcome"] == "win", "a trade closed before the moment keeps it"
    assert results["builtAtIso"] == "2026-01-15T21:00:00Z", "the file's own date is the moment"
    assert PLANT not in text_of(item)


def test_daily_archive_defaults_to_the_moment_day_and_drops_later_runs() -> None:
    conn, inner = pit()
    item = fetch(conn, call("get_feature", feature_id="picks", dataset="runs"))
    assert "date=2026-01-15" in inner.calls[-1]
    runs = data_of(item.data)["results"]["runs"]
    assert [r["builtAtIso"] for r in runs] == ["2026-01-15T16:05:00Z"]
    assert PLANT not in text_of(item)
    assert conn.served[-1].provenance is Provenance.REBUILT, "filtered, so not dated as-is"

    older = fetch(conn, call("get_feature", feature_id="picks", dataset="runs", date="2026-01-14"))
    assert data_of(older.data)["results"]["date"] == "2026-01-14"
    assert conn.served[-1].provenance is Provenance.DATED

    with pytest.raises(NotAsOfError, match="after the replay moment"):
        fetch(conn, call("get_feature", feature_id="picks", dataset="runs", date="2026-01-16"))
    assert "date=2026-01-16" not in " ".join(inner.calls)


def test_dated_archive_from_after_the_moment_is_refused_without_a_filter() -> None:
    rules = [
        AsOfRule(source=f"mcp:{SERVER}/get_feature", provenance=Provenance.DATED, args=clip_day())
    ]
    conn = PointInTimeConnector(FakeStreet(), MOMENT, rules)
    with pytest.raises(NotAsOfError, match="from after the moment") as raised:
        fetch(conn, call("get_feature", feature_id="picks", dataset="runs"))
    assert "21:30" not in str(raised.value), "the review is not told when 'now' is"
    assert "answered as of 2026-01-15T21:30" in conn.refusals[-1].detail


def test_a_rule_that_misses_a_later_field_fails_closed() -> None:
    sloppy = [
        AsOfRule(
            source=f"mcp:{SERVER}/get_feature",
            provenance=Provenance.REBUILT,
            transform=keep_rows("results.closed", "entryDate"),  # forgets exits and open rows
        )
    ]
    conn = PointInTimeConnector(FakeStreet(), MOMENT, sloppy)
    with pytest.raises(NotAsOfError, match="dated after the moment remain") as raised:
        fetch(conn, call("get_feature", feature_id="picks", dataset="engines-record"))
    detail = conn.refusals[-1].detail
    assert "exitDate" in detail or "entryDate" in detail
    shown = str(raised.value)
    for later in (PLANT, "2026-01-2", "exitDate"):
        assert later not in shown, "the refusal the review sees never repeats the later value"


def test_rows_without_a_date_are_dropped() -> None:
    data = {"rows": [{"d": "2026-01-02"}, {"x": 1}, "…3 more items", {"d": "2026-01-31"}]}
    out = keep_rows("rows", "d")(data, MOMENT)
    assert out["rows"] == [{"d": "2026-01-02"}]


def test_static_reference_content_passes_with_no_date_claim() -> None:
    conn, _ = pit()
    item = fetch(conn, call("get_glossary"))
    assert data_of(item.data)["results"]["terms"]["put"] == "a right to sell"
    assert item.source.as_of is None
    assert data_of(item.data)["as_of"] == "2026-01-15T21:00:00Z"


def test_generated_at_never_survives() -> None:
    conn, _ = pit()
    item = fetch(conn, call("get_price_history", ticker="FAKEA"))
    assert "generated_at" not in data_of(item.data)
    assert data_of(item.data)["results"]["bars"][-1]["date"] == "2026-01-15"


def test_clip_until_and_clip_day_reject_malformed_days() -> None:
    with pytest.raises(NotAsOfError):
        clip_day()({"date": "15/01/2026"}, MOMENT)
    with pytest.raises(NotAsOfError):
        clip_until()({"until": "soon"}, MOMENT)


def test_a_naive_cutoff_is_rejected() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        PointInTimeConnector(FakeStreet(), datetime(2026, 1, 15), RULES)


def test_connector_has_no_write_methods() -> None:
    from questionme.connectors.base import write_like_methods

    conn, _ = pit()
    assert write_like_methods(conn) == []


class TextSource:
    """A connector that answers with plain text (a document, a log)."""

    def __init__(self, text: str) -> None:
        self.text = text

    @property
    def name(self) -> str:
        return "files"

    def info(self):
        from questionme.connectors.base import ConnectorInfo

        return ConnectorInfo(name="files", description="text")

    def can_read(self, locator: str) -> bool:
        return locator.startswith("file:/notes/")

    async def list_items(self, locator: str, *, limit: int = 100):
        return []

    async def fetch(self, locator: str):
        from questionme.connectors._common import make_item
        from questionme.schemas import SourceKind

        return make_item(kind=SourceKind.FILE, locator=locator, raw=self.text)


def test_text_with_a_later_date_is_refused_and_earlier_text_passes() -> None:
    rules = [AsOfRule(source="file:/notes/", provenance=Provenance.STATIC)]
    late = PointInTimeConnector(TextSource("Stopped out on 2026-01-29."), MOMENT, rules)
    with pytest.raises(NotAsOfError, match="names 1 date"):
        fetch(late, "file:/notes/a.md")
    early = PointInTimeConnector(TextSource("Rule set on 2026-01-12."), MOMENT, rules)
    assert fetch(early, "file:/notes/a.md").text == "Rule set on 2026-01-12."
    named = PointInTimeConnector(TextSource("Stopped out Jan 29, 2026."), MOMENT, rules)
    with pytest.raises(NotAsOfError):
        fetch(named, "file:/notes/a.md")


def test_a_title_with_a_later_date_is_refused() -> None:
    from questionme.connectors._common import make_item
    from questionme.schemas import SourceKind

    class Titled(TextSource):
        async def fetch(self, locator: str):
            return make_item(
                kind=SourceKind.FILE,
                locator=locator,
                raw="calm notes",
                title="Post-mortem 2026-01-29",
            )

    rules = [AsOfRule(source="file:/notes/", provenance=Provenance.STATIC)]
    conn = PointInTimeConnector(Titled(""), MOMENT, rules)
    with pytest.raises(NotAsOfError):
        fetch(conn, "file:/notes/a.md")


def test_list_items_only_offers_reads_a_rule_covers() -> None:
    from questionme.connectors.base import ItemRef

    class Lister(FakeStreet):
        async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
            return [
                ItemRef(locator=call("get_journal")),
                ItemRef(locator=call("get_live_quotes")),
                ItemRef(locator=call("get_journal", until="2026-01-10"), title="Fixed 2026-01-29"),
            ]

    conn = PointInTimeConnector(Lister(), MOMENT, RULES)
    refs = asyncio.run(conn.list_items(f"mcp:{SERVER}"))
    assert [r.locator for r in refs] == [call("get_journal")]


def test_daily_rows_can_count_as_known_only_once_their_day_is_over() -> None:
    data = {"bars": [{"t": "2026-01-14"}, {"t": "2026-01-15"}, {"t": "2026-01-16"}]}
    kept = keep_rows("bars", "t", day_ends=True)(copy.deepcopy(data), MOMENT)
    assert [b["t"] for b in kept["bars"]] == ["2026-01-14"], "the unfinished day is dropped"
    plain = keep_rows("bars", "t")(copy.deepcopy(data), MOMENT)
    assert [b["t"] for b in plain["bars"]] == ["2026-01-14", "2026-01-15"]
    after_midnight = datetime(2026, 1, 16, 0, 0, 1, tzinfo=UTC)
    late = keep_rows("bars", "t", day_ends=True)(copy.deepcopy(data), after_midnight)
    assert [b["t"] for b in late["bars"]] == ["2026-01-14", "2026-01-15"]


def test_a_rule_can_refuse_an_answer_it_cannot_place_in_time() -> None:
    def cannot_place(data: object, cutoff: datetime) -> object:
        raise NotAsOfError("rows carry no time")

    rules = [
        AsOfRule(
            source=f"mcp:{SERVER}/get_feature",
            provenance=Provenance.DATED,
            args=clip_day(),
            transform=cannot_place,
        )
    ]
    conn = PointInTimeConnector(FakeStreet(), MOMENT, rules)
    with pytest.raises(NotAsOfError, match="rows carry no time"):
        fetch(conn, call("get_feature", feature_id="picks", dataset="runs"))
    assert conn.refusals[-1].reason == "rows carry no time"


# -- the replay's day zone (sweep 3) ------------------------------------------------------

NEW_YORK = "America/New_York"
#: 20:00 in New York on 2026-11-24, already 2026-11-25 in UTC.
EVENING = datetime(2026, 11, 25, 1, 0, tzinfo=UTC)


def test_next_new_york_day_is_later_than_an_evening_moment() -> None:
    from questionme.replay.pointintime import zone

    ny = zone(NEW_YORK)
    cutoff = EVENING.astimezone(ny)
    ((moment, has_time),) = dates_in("2026-11-25", ny)
    assert is_after(moment, has_time, cutoff), "the next New York day had not started"
    ((today, today_time),) = dates_in("2026-11-24", ny)
    assert not is_after(today, today_time, cutoff)
    leaks = scan_for_leaks({"rows": [{"date": "2026-11-25", "close": 1}]}, cutoff)
    assert [leak.path for leak in leaks] == ["rows.0.date"]
    # A time with no zone is read in the day zone: 19:30 New York is before 20:00.
    ((naive, _),) = dates_in("2026-11-24T19:30:00", ny)
    assert not is_after(naive, True, cutoff)
    ((late, _),) = dates_in("2026-11-24T20:30:00", ny)
    assert is_after(late, True, cutoff)


def test_clip_day_and_day_ends_follow_the_day_zone() -> None:
    from questionme.replay.pointintime import zone

    cutoff = EVENING.astimezone(zone(NEW_YORK))
    assert clip_day()({}, cutoff) == {"date": "2026-11-24"}
    with pytest.raises(NotAsOfError):
        clip_day()({"date": "2026-11-25"}, cutoff)
    assert clip_until()({}, cutoff)["until"] == "2026-11-24"
    bars = {"bars": [{"t": "2026-11-23"}, {"t": "2026-11-24"}, {"t": "2026-11-25"}]}
    kept = keep_rows("bars", "t", day_ends=True)(copy.deepcopy(bars), cutoff)
    assert [b["t"] for b in kept["bars"]] == ["2026-11-23"], "the 24th is not over in New York"
    late = datetime(2026, 11, 25, 5, 0, tzinfo=UTC).astimezone(zone(NEW_YORK))
    kept = keep_rows("bars", "t", day_ends=True)(copy.deepcopy(bars), late)
    assert [b["t"] for b in kept["bars"]] == ["2026-11-23", "2026-11-24"]


def test_wrapper_refuses_the_next_new_york_day_at_an_evening_moment() -> None:
    from questionme.connectors._common import make_item
    from questionme.connectors.base import ConnectorInfo
    from questionme.replay.pointintime import zone
    from questionme.schemas import SourceKind

    class OneRead:
        name = "mcp:street"

        def info(self) -> ConnectorInfo:
            return ConnectorInfo(name=self.name, description="one read")

        def can_read(self, locator: str) -> bool:
            return True

        async def list_items(self, locator: str, *, limit: int = 100) -> list:
            return []

        async def fetch(self, locator: str):
            data = {"rows": [{"date": "2026-11-24", "v": 1}, {"date": "2026-11-25", "v": 2}]}
            return make_item(
                kind=SourceKind.MCP_TOOL,
                locator=locator,
                raw=json.dumps(data),
                title="rows",
                data=data,
            )

    rule = AsOfRule(source="mcp:street/rows", provenance=Provenance.STATIC)
    as_utc_day = PointInTimeConnector(OneRead(), EVENING, [rule])
    assert fetch(as_utc_day, "mcp:street/rows") is not None, "UTC: the 25th looks like today"
    ny = PointInTimeConnector(OneRead(), EVENING, [rule], day_tz=zone(NEW_YORK))
    with pytest.raises(NotAsOfError):
        fetch(ny, "mcp:street/rows")
    assert ny.refusals
    assert "2026-11-25" not in ny.refusals[0].reason


def test_case_context_uses_the_case_day_zone() -> None:
    from questionme.replay import ContextFact, ReplayInput

    case = ReplayInput(
        case_id="c",
        title="t",
        as_of=EVENING,
        target_name="x",
        decision="d",
        day_tz=NEW_YORK,
        context=[
            ContextFact.at("known that day", "s", "2026-11-24"),
            ContextFact.at("known the next New York day", "s", "2026-11-25"),
        ],
    )
    assert [f.fact for f in case.visible_context()] == ["known that day"]
    with pytest.raises(ValueError, match="time zone"):
        ReplayInput(
            case_id="c", title="t", as_of=EVENING, target_name="x", decision="d", day_tz="Mars"
        )


def test_root_list_payloads_are_filtered_too() -> None:
    from questionme.replay import only_keys

    rows = [{"date": "2026-01-10", "v": 1}, {"v": "undated later mark"}, {"date": "2026-02-01"}]
    assert keep_rows("", "date")(copy.deepcopy(rows), MOMENT) == [{"date": "2026-01-10", "v": 1}]
    assert only_keys("", "date")([{"date": "x", "mark": 3}], MOMENT) == [{"date": "x"}]
