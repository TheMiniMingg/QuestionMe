"""Trades whose shape is easy to misread: scale-ins, rolls, covered calls, spreads, expiries
with no record, date-only exports, one fill read by two sources, and what ``forget`` clears.

Each test pins a misreading that would otherwise raise a wrong or repeated question.
"""

from __future__ import annotations

import asyncio
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from broker_fakes import Fills, call, et, put
from questionme.brokers import service
from questionme.brokers.check import (
    SCRUBBED_CALC,
    SCRUBBED_FILLS,
    find_issues,
    latest_signal,
    nearest_note,
    record,
)
from questionme.brokers.importers.base import FillBuilder, ImportOptions
from questionme.brokers.importers.webull import WebullCsv
from questionme.brokers.plans import JournalNote, Plan, PlanBundle, Signal, plan_from_dict
from questionme.brokers.positions import build_positions
from questionme.brokers.schema import Effect, Fill, FillEvent, Side
from questionme.brokers.settings import CheckSettings, PlanSourceConfig, TradeSourceConfig
from questionme.brokers.store import TradeStore
from questionme.config.settings import load_settings
from questionme.schemas import Actor, Severity, utcnow
from questionme.store import Store

NOW = et(4, 10, 0)
EVERYTHING = {"plans", "signals", "journal"}


def _plan(**fields: object) -> Plan:
    base: dict[str, object] = {
        "id": "p1",
        "symbol": "FAKE",
        "right": "put",
        "strike": 35,
        "expiry": "2027-01-15",
        "side": "buy",
        "created_at": "2026-12-01T09:00:00-05:00",
        "valid_until": "2026-12-01T16:00:00-05:00",
    }
    return plan_from_dict(base | fields, source="myplans", tz=None, locator=None)


def _signal(direction: str, when, symbol: str = "FAKE") -> Signal:  # type: ignore[no-untyped-def]
    return Signal(source="myplans", symbol=symbol, direction=direction, at=when)  # type: ignore[arg-type]


def _checks(fills: list[Fill], bundle: PlanBundle, now=NOW) -> list[tuple[str, str]]:  # type: ignore[no-untyped-def]
    issues, _, _ = find_issues(fills, bundle, CheckSettings(), now=now)
    return [(i.check, i.position.instrument.describe()) for i in issues]


def _order(b: Fills, order_id: str, *legs: tuple, when=None) -> None:  # type: ignore[no-untyped-def,type-arg]
    for instrument, side, qty, effect in legs:
        b._out.add(
            row=None,
            instrument=instrument,
            side=side,
            quantity=Decimal(qty),
            price=None,
            executed_at=when or et(2, 10, 0),
            effect=effect,
            order_id=order_id,
        )


# -- scale-ins --------------------------------------------------------------------------


def test_an_addition_is_checked_on_its_own_not_folded_into_the_first_entry() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.60, et(1, 10, 0))  # as planned
    b.add(put(), Side.BUY, 1, 2.40, et(3, 14, 0))  # two days later, above the range
    plan = _plan(quantity=1, price_low=1.55, price_high=1.65)
    issues, calcs, _ = find_issues(
        b.fills, PlanBundle(plans=[plan], provides={"plans"}), CheckSettings(), now=NOW
    )
    by_check = {i.check: i for i in issues}
    assert set(by_check) == {"price_outside", "entered_late", "off_size"}
    assert all(i.part.startswith("add:") for i in issues)
    assert (
        "You added 1 contract of the FAKE 2027-01-15 $35.00 put on 2026-12-03 14:00 ET at $2.40"
        in by_check["price_outside"].question
    )
    assert "to hold 2 contracts" in by_check["off_size"].question
    # The opening entry matched its plan: its own calculation has 1 contract at $1.60.
    (entry,) = [c for (pid, key), c in calcs.items() if key == "entry"]
    assert entry.outputs["fill_quantity"] == 1
    assert entry.outputs["average_price"] == 1.6
    with Store.open() as store:
        report = record(store, issues, calcs, requested_by=Actor.user("t"), now=NOW)
        assert len(report.asked) == 3
        assert len({q.fingerprint for q in report.asked}) == 3


def test_fills_of_one_day_are_one_entry() -> None:
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.60, et(1, 10, 0))
    b.add(put(), Side.BUY, 1, 1.62, et(1, 14, 0))
    plan = _plan(quantity=2, price_low=1.55, price_high=1.65)
    assert _checks(b.fills, PlanBundle(plans=[plan], provides={"plans"})) == []


# -- short calls, rolls, spreads ----------------------------------------------------------


def test_a_call_sold_alone_is_not_called_bearish() -> None:
    # The shares behind it may have been bought before the imported history began.
    b = Fills()
    b.add(call(60), Side.SELL, 1, 2.10, et(2, 10, 0))
    bundle = PlanBundle(signals=[_signal("bullish", et(1, 15, 0))], provides={"signals"})
    assert _checks(b.fills, bundle) == []


def test_the_closing_leg_of_a_roll_is_not_part_of_its_bet() -> None:
    b = Fills()
    b.add(put(35), Side.SELL, 1, 1.20, et(1, 10, 0))  # short put, bullish
    _order(
        b, "ROLL1", (put(35), Side.BUY, 1, Effect.UNKNOWN), (put(30), Side.SELL, 1, Effect.UNKNOWN)
    )
    bundle = PlanBundle(signals=[_signal("bullish", et(1, 15, 0))], provides={"signals"})
    assert "against_signal" not in [c for c, _ in _checks(b.fills, bundle)]


def test_an_unplanned_iron_condor_is_asked_about_once_not_per_leg() -> None:
    b = Fills()
    _order(
        b,
        "IC1",
        (put(30), Side.BUY, 1, Effect.UNKNOWN),
        (put(35), Side.SELL, 1, Effect.UNKNOWN),
        (call(50), Side.SELL, 1, Effect.UNKNOWN),
        (call(55), Side.BUY, 1, Effect.UNKNOWN),
    )
    counts = Counter(c for c, _ in _checks(b.fills, PlanBundle(provides=EVERYTHING)))
    assert counts == {"no_plan": 1, "no_journal_note": 1}
    issues, _, _ = find_issues(b.fills, PlanBundle(provides=EVERYTHING), CheckSettings(), now=NOW)
    assert "in a multi-leg order" in issues[0].question


def test_a_missed_spread_exit_is_asked_once() -> None:
    b = Fills()
    b.add(call(40), Side.BUY, 1, 3.00, et(1, 10, 0))
    b.add(call(45), Side.SELL, 1, 1.20, et(1, 10, 0))
    exit_plan = plan_from_dict(
        {
            "id": "x1",
            "action": "close",
            "legs": [
                {
                    "symbol": "FAKE",
                    "right": "call",
                    "strike": 40,
                    "expiry": "2027-01-15",
                    "side": "sell",
                },
                {
                    "symbol": "FAKE",
                    "right": "call",
                    "strike": 45,
                    "expiry": "2027-01-15",
                    "side": "buy",
                },
            ],
            "created_at": "2026-12-02T09:00:00-05:00",
            "valid_until": "2026-12-03T16:00:00-05:00",
        },
        source="myplans",
        tz=None,
        locator=None,
    )
    issues, _, _ = find_issues(
        b.fills, PlanBundle(plans=[exit_plan], provides={"plans"}), CheckSettings(), now=NOW
    )
    (missed,) = [i for i in issues if i.check == "exit_not_done"]
    assert "with the plan's other legs" in missed.question


def test_a_ratio_leg_traded_as_planned_is_not_off_size() -> None:
    b = Fills()
    b.add(call(50), Side.BUY, 1, 2.00, et(2, 10, 0))
    b.add(call(55), Side.SELL, 2, 0.90, et(2, 10, 0))
    ratio = plan_from_dict(
        {
            "id": "r1",
            "quantity": 1,
            "legs": [
                {
                    "symbol": "FAKE",
                    "right": "call",
                    "strike": 50,
                    "expiry": "2027-01-15",
                    "side": "buy",
                },
                {
                    "symbol": "FAKE",
                    "right": "call",
                    "strike": 55,
                    "expiry": "2027-01-15",
                    "side": "sell",
                    "ratio": 2,
                },
            ],
            "created_at": "2026-12-02T09:00:00-05:00",
        },
        source="myplans",
        tz=None,
        locator=None,
    )
    assert "off_size" not in [
        c for c, _ in _checks(b.fills, PlanBundle(plans=[ratio], provides={"plans"}))
    ]


# -- expiries ---------------------------------------------------------------------------


def test_an_option_held_past_expiry_with_no_record_is_taken_as_gone() -> None:
    near = put(20, expiry=date(2026, 12, 4))
    b = Fills()
    b.add(near, Side.BUY, 1, 0.80, et(1, 10, 0))
    (pos,) = build_positions(b.fills, now=et(4, 16, 45))
    assert pos.closed_at == et(4, 16, 0)
    assert pos.closed_by is FillEvent.EXPIRATION
    (still,) = build_positions(b.fills, now=et(4, 15, 0))
    assert still.closed_at is None
    exit_plan = _plan(
        id="x",
        action="close",
        side="sell",
        strike=20,
        expiry="2026-12-04",
        created_at="2026-12-02T09:00:00-05:00",
        valid_until="2026-12-03T16:00:00-05:00",
    )
    issues, _, _ = find_issues(
        b.fills,
        PlanBundle(plans=[exit_plan], provides={"plans"}),
        CheckSettings(),
        now=et(7, 10, 0),
    )
    (missed,) = [i for i in issues if i.check == "exit_not_done"]
    assert missed.severity is Severity.MEDIUM
    assert "held until it reached its expiry on 2026-12-04" in missed.question
    assert "still open" not in missed.question


def test_a_dated_expiration_closes_a_same_day_trade() -> None:
    near = call(10, symbol="FAKE")
    near = near.model_copy(update={"expiry": date(2026, 12, 4)})
    b = Fills()
    b.add(near, Side.BUY, 2, 0.35, et(4, 10, 10))
    b.add(near, Side.SELL, 2, None, et(4, 0, 0), event=FillEvent.EXPIRATION, time_known=False)
    (pos,) = build_positions(b.fills)
    assert (pos.opened_before_data, pos.open_quantity, pos.closed_by) == (
        False,
        0,
        FillEvent.EXPIRATION,
    )


# -- date-only exports ------------------------------------------------------------------


def _date_only_call() -> list[Fill]:
    b = Fills()
    b.add(call(50), Side.BUY, 1, 2.00, et(2, 0, 0), time_known=False)
    return b.fills


def test_a_date_only_trade_takes_that_day_s_signal_when_it_agrees() -> None:
    signals = [_signal("bearish", et(1, 15, 0)), _signal("bullish", et(2, 9, 0))]
    (pos,) = build_positions(_date_only_call())
    assert latest_signal(pos, signals, CheckSettings()) is None  # the two disagree
    assert _checks(_date_only_call(), PlanBundle(signals=signals, provides={"signals"})) == []


def test_a_date_only_trade_against_every_signal_says_no_hours() -> None:
    signals = [_signal("bearish", et(1, 15, 0)), _signal("bearish", et(2, 9, 0))]
    issues, _, _ = find_issues(
        _date_only_call(),
        PlanBundle(signals=signals, provides={"signals"}),
        CheckSettings(),
        now=NOW,
    )
    (against,) = issues
    assert "hours after" not in against.question
    assert (
        "on a day when the latest signal (2026-12-02 09:00 ET) was a bearish signal"
        in against.question
    )


def test_a_note_naming_the_cashtag_counts() -> None:
    b = Fills()
    b.add(call(20), Side.BUY, 1, 1.00, et(2, 10, 0))
    (pos,) = build_positions(b.fills)
    note = JournalNote(source="j", at=et(2, 9, 30), text="Starter in $FAKE calls into the print.")
    assert nearest_note(pos, [note], CheckSettings()) == note


# -- sources ----------------------------------------------------------------------------


def _webull(account: str = "webull-main") -> FillBuilder:
    return FillBuilder(WebullCsv(), name="w.csv", data=b"x", options=ImportOptions(account=account))


def test_one_fill_read_by_two_sources_counts_once() -> None:
    def one(seconds: int, source: str) -> Fill:
        out = _webull()
        f = out.add(
            row=None,
            instrument=put(),
            side=Side.BUY,
            quantity=Decimal(2),
            price=Decimal("1.62"),
            executed_at=et(1, 9, 45).replace(second=seconds),
        )
        return f.model_copy(update={"source": f.source.model_copy(update={"name": source})})

    export, api = one(3, "export"), one(40, "api")
    kept, dropped = service.one_copy([export, api], ["export", "api"])
    assert (kept, dropped) == ([export], 1)
    # Two identical rows from one source are two fills.
    twin = export.model_copy(update={"id": "fil_" + "1" * 24})
    kept, dropped = service.one_copy([export, twin, api], ["export", "api"])
    assert (len(kept), dropped) == (2, 1)


def _enable(tmp_path: Path, plans: list[PlanSourceConfig]) -> None:
    folder = tmp_path / "exports"
    folder.mkdir(exist_ok=True)
    service.enable_source(
        TradeSourceConfig(name="wb", kind="file", path=folder, consented_at=utcnow()), agreed=True
    )
    trade = service.load_trade_settings()
    service.save_trade_settings(trade.model_copy(update={"plans": plans}))


def test_a_plan_source_that_is_not_installed_makes_nothing_look_missing(tmp_path: Path) -> None:
    plans_file = tmp_path / "plans.toml"
    plans_file.write_text(
        '[[plan]]\nsymbol = "ZZOTHER"\nside = "buy"\ncreated_at = "2026-12-01T09:00:00-05:00"\n'
    )
    _enable(
        tmp_path,
        [
            PlanSourceConfig(name="myplans", kind="file", path=plans_file),
            PlanSourceConfig(name="research", kind="notinstalled"),
        ],
    )
    b = Fills()
    b.add(put(symbol="ZZPK"), Side.BUY, 1, 1.60, et(2, 11, 15))
    TradeStore.open().add("wb", b.fills, importer="webull_csv")
    with Store.open() as store:
        run = asyncio.run(
            service.check(store, settings=load_settings(), now=et(3, 10, 0), plan_factories={})
        )
    assert run.report.asked == []
    assert any("no installed plan source" in w for w in run.warnings)


def test_a_source_whose_read_failed_is_not_checked_that_run(tmp_path: Path) -> None:
    exit_file = tmp_path / "plans.toml"
    exit_file.write_text(
        '[[plan]]\naction = "close"\nsymbol = "FAKE"\nright = "put"\nstrike = 35\n'
        'expiry = "2027-01-15"\nside = "sell"\ncreated_at = "2026-12-02T09:00:00-05:00"\n'
        'valid_until = "2026-12-02T16:00:00-05:00"\n'
    )
    _enable(tmp_path, [PlanSourceConfig(name="myplans", kind="file", path=exit_file)])
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.60, et(1, 10, 0))
    TradeStore.open().add("wb", b.fills, importer="webull_csv")
    with Store.open() as store:
        run = asyncio.run(
            service.check(store, settings=load_settings(), now=et(2, 16, 45), skip_sources={"wb"})
        )
    assert run.report.asked == []
    assert run.fills == 0
    assert any("wb: not checked this run" in w for w in run.warnings)


def test_forget_clears_the_fills_and_calculations_kept_for_questions(tmp_path: Path) -> None:
    _enable(tmp_path, [])
    b = Fills()
    b.add(put(), Side.BUY, 3, 1.62, et(2, 11, 15))
    TradeStore.open().add("wb", b.fills, importer="webull_csv")
    with Store.open() as store:
        asyncio.run(service.check(store, settings=load_settings(), now=et(3, 10, 0)))
    trade = service.load_trade_settings()
    plans_file = tmp_path / "plans.toml"
    plans_file.write_text("")
    service.save_trade_settings(
        trade.model_copy(
            update={"plans": [PlanSourceConfig(name="myplans", kind="file", path=plans_file)]}
        )
    )
    with Store.open() as store:
        run = asyncio.run(service.check(store, settings=load_settings(), now=et(3, 10, 0)))
        assert run.report.asked
        target_id = run.report.asked[0].target_id
        assert any("1.62" in e.summary for e in store.evidence.find(target_id=target_id))
    assert service.forget("someone-else") == 0
    with Store.open() as store:  # another source's forget leaves these
        assert any("1.62" in e.summary for e in store.evidence.find(target_id=target_id))
    assert service.forget() == 1
    with Store.open() as store:
        summaries = {e.summary for e in store.evidence.find(target_id=target_id)}
        assert {SCRUBBED_FILLS, SCRUBBED_CALC} <= summaries
        assert not any("1.62" in s for s in summaries)
        assert all(h.facts == {} for h in store.hypotheses.find(target_id=target_id))
        assert store.questions.find(target_id=target_id)  # the questions stay


def test_exports_and_backups_leave_out_the_fills_kept_for_questions(tmp_path: Path) -> None:
    """The ``trades/`` folder is never archived, but the check also keeps the fills as
    evidence in the database: an archive clears them as ``forget`` does, and leaves the
    live database as it was."""
    import json
    import zipfile

    from questionme.data.archive import write_archive

    _enable(tmp_path, [])
    b = Fills()
    b.add(put(), Side.BUY, 3, 1.62, et(2, 11, 15))
    TradeStore.open().add("wb", b.fills, importer="webull_csv")
    plans_file = tmp_path / "plans.toml"
    plans_file.write_text("")
    trade = service.load_trade_settings()
    service.save_trade_settings(
        trade.model_copy(
            update={"plans": [PlanSourceConfig(name="myplans", kind="file", path=plans_file)]}
        )
    )
    with Store.open() as store:
        run = asyncio.run(service.check(store, settings=load_settings(), now=et(3, 10, 0)))
        assert run.report.asked
        target_id = run.report.asked[0].target_id
    for kind in ("export", "backup"):
        dest = tmp_path / "out" / f"{kind}.zip"
        write_archive(dest, kind=kind)  # type: ignore[arg-type]
        with zipfile.ZipFile(dest) as zf:
            evidence = zf.read("records/evidence.jsonl").decode()
            hypotheses = zf.read("records/hypotheses.jsonl").decode()
            questions = zf.read("records/questions.jsonl").decode()
        assert "1.62" not in evidence
        assert SCRUBBED_FILLS in evidence
        mine = [json.loads(line) for line in hypotheses.splitlines()]
        assert all(h["facts"] == {} for h in mine if h["target_id"] == target_id)
        assert target_id in questions  # the questions travel, with the figures they quote
    with Store.open() as store:  # the live database is left as it was
        assert any("1.62" in e.summary for e in store.evidence.find(target_id=target_id))
    assert not service.archive_holds_trade_details(tmp_path / "out" / "backup.zip")


def test_forget_names_older_backups_that_still_hold_fills(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A backup made before archives cleared the fills still holds them, and ``forget``
    cannot reach into it: it says which backups those are."""
    from typer.testing import CliRunner

    from questionme.config.settings import save_settings
    from questionme.data import archive
    from questionme.data.backup import run_backup
    from questionme.interfaces.cli.app import build_app

    _enable(tmp_path, [])
    b = Fills()
    b.add(put(), Side.BUY, 3, 1.62, et(2, 11, 15))
    TradeStore.open().add("wb", b.fills, importer="webull_csv")
    plans_file = tmp_path / "plans.toml"
    plans_file.write_text("")
    trade = service.load_trade_settings()
    service.save_trade_settings(
        trade.model_copy(
            update={"plans": [PlanSourceConfig(name="myplans", kind="file", path=plans_file)]}
        )
    )
    with Store.open() as store:
        assert asyncio.run(service.check(store, settings=load_settings(), now=et(3, 10, 0)))
    settings = load_settings()
    folder = tmp_path / "backups"
    backup = settings.backup.model_copy(update={"folder": folder})
    save_settings(settings.model_copy(update={"backup": backup}))
    with monkeypatch.context() as patch:
        patch.setattr(archive, "_scrub_trade_details", lambda conn: 0)  # an older version
        made = run_backup(load_settings())
    assert made.export is not None
    old = made.export
    assert service.archive_holds_trade_details(old.path)
    result = CliRunner().invoke(build_app(), ["trades", "forget", "--yes"])
    assert result.exit_code == 0, result.output
    assert "1 earlier backup(s)" in result.output
    assert old.path.name in result.output


def test_the_job_leaves_out_a_source_whose_read_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from questionme.brokers.job import TRADE_CHECK
    from questionme.schedule.runner import run_now
    from questionme.schedule.settings import ScheduleSettings

    monkeypatch.setattr(service, "default_secrets", lambda: lambda name: None)
    exit_file = tmp_path / "plans.toml"
    exit_file.write_text(
        '[[plan]]\naction = "close"\nsymbol = "FAKE"\nright = "put"\nstrike = 35\n'
        'expiry = "2027-01-15"\nside = "sell"\ncreated_at = "2026-12-02T09:00:00-05:00"\n'
        'valid_until = "2026-12-02T16:00:00-05:00"\n'
    )
    service.enable_source(
        TradeSourceConfig(
            name="webull",
            kind="webull_mcp",
            consented_at=utcnow(),
            key_secret="ZZFAKE_WEBULL_KEY",
            secret_secret="ZZFAKE_WEBULL_SECRET",
        ),
        agreed=True,
    )
    trade = service.load_trade_settings()
    service.save_trade_settings(
        trade.model_copy(
            update={"plans": [PlanSourceConfig(name="myplans", kind="file", path=exit_file)]}
        )
    )
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.60, et(1, 10, 0))  # read by an earlier sync
    TradeStore.open().add("webull", b.fills, importer="webull_mcp")
    with Store.open() as store:
        run = run_now(
            store,
            TRADE_CHECK.name,
            now=et(2, 16, 45),
            jobs=[TRADE_CHECK],
            settings=ScheduleSettings(),
        )
        assert "0 question(s) asked" in (run.summary or ""), run.summary
        # No trade question (its trades wait for a read that works); the only question is
        # the source check's: the key is not stored, so new trades went unchecked.
        (q,) = store.questions.find()
        assert q.provenance.model == "source-check"
        assert q.fingerprint == "source:key:trade-source:webull"
        assert "trade source webull" in q.text
        assert "its key is not stored" in q.text
        assert "`questionme trades keys webull`" in q.what_would_resolve
