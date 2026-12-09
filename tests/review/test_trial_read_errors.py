"""Read errors from the first live Mingstreet trial (2026-12-08), all on QuestionMe's side:

* a postmortem pointed at its own decision record, which nothing reads, and asked for it about
  50 times, paying for a plan around each try. A read that failed now fails again at once,
  uncharged; plans are shown the reads that failed; the loop stops when its reads get
  nowhere; and a postmortem reads the stock and the track record instead;
* the data-health review read the ``update-checker`` page with ``get_feature``; Mingstreet
  reads that page with ``get_data_health``;
* plans guessed argument names (``symbol`` where ``get_stock`` takes ``ticker``). Arguments
  are now checked against the tool's own schema, the one alias that fits is used, and the
  tool list shows each tool's arguments;
* Top Picks traded since they were picked (QQQ, CRWV) were raised as sources that could not
  be read. A pick off the current list is a fact about the pick, not a source problem.

All data here is generated (FAKE tickers); nothing comes from a real source.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest

from questionme.connectors import mingstreet
from questionme.connectors.base import ConnectorError, FetchedItem
from questionme.connectors.health import AlreadyFailedError, classify_error
from questionme.connectors.mcp_client import (
    McpConnector,
    McpToolError,
    compact_arguments,
    fit_arguments,
)
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.sources import SourceCheck
from questionme.review.steps import ModelFramer, failed_reads_block
from questionme.review.tools import ToolBox, ToolCall, ToolKind, target_reads
from questionme.review.transparency import _call_row, log_lines
from questionme.schemas import Actor, SourceKind, SourceRef, TargetKind
from questionme.store import Store
from review_fakes import FakeConnector

from fake_mingstreet import FakeMingstreet

GONE = "FAKEGONE"
PICK = f"mcp:mingstreet/get_top_picks?symbol={GONE}"
NOT_ON_LIST = json.dumps(
    {"error": {"code": "NOT_FOUND", "message": f"{GONE} is not on the current Top Picks list."}}
)
BUILD = datetime(2026, 12, 4, 20, tzinfo=UTC)  # Friday 15:00 New York
READ_AT = BUILD + timedelta(hours=2)


# --------------------------------------------------------------------------------------
# A failed read is not tried again
# --------------------------------------------------------------------------------------


def test_a_repeat_of_a_failed_read_fails_at_once_and_is_not_a_second_source_problem() -> None:
    fake = FakeConnector(prefix="mcp:mingstreet/", items={}, connector_name="mcp:mingstreet")
    box = ToolBox([fake])
    loc = "mcp:mingstreet/get_stock?ticker=FAKEA"
    first = asyncio.run(box.fetch(loc))
    for _ in range(5):
        again = asyncio.run(box.fetch(loc))
        assert again.call.failed_before == first.call.ref
        assert "not tried again" in (again.call.error or "")
    assert fake.fetched.count(loc) <= 1
    exc = box.failures[again.call.ref]
    assert isinstance(exc, AlreadyFailedError)
    assert classify_error(exc, own_read=True) is None  # counted once, where it failed
    assert box.failed_reads() == [(loc, first.call.error)]


def test_a_repeat_of_a_failed_listing_fails_at_once() -> None:
    box = ToolBox([])
    one = asyncio.run(box.list_items("decision:0123456789abcdef"))
    two = asyncio.run(box.list_items("decision:0123456789abcdef"))
    assert not one.ok
    assert not two.ok
    assert two.call.failed_before == one.call.ref


def test_the_same_failed_mcp_read_in_another_argument_order_is_still_a_repeat() -> None:
    box = ToolBox([FakeConnector(prefix="mcp:m/", items={}, connector_name="mcp:m")])
    asyncio.run(box.fetch("mcp:m/t?a=1&b=2"))
    again = asyncio.run(box.fetch("mcp:m/t?b=2&a=1"))
    assert again.call.failed_before


def test_a_decision_record_is_explained_as_questionmes_own_record() -> None:
    out = asyncio.run(ToolBox([]).fetch("decision:0123456789abcdef"))
    error = out.call.error or ""
    assert "a record QuestionMe keeps itself" in error
    assert "Read the sources it is about instead" in error


def test_plans_are_shown_the_reads_that_failed() -> None:
    box = ToolBox([])
    assert failed_reads_block(box) == ""
    asyncio.run(box.fetch("decision:0123456789abcdef"))
    block = failed_reads_block(box)
    assert "Do not plan any of them again" in block
    assert "decision:0123456789abcdef" in block


def test_the_log_marks_a_read_not_tried_again() -> None:
    row = _call_row({"kind": "fetch", "locator": "x:y", "ok": False, "failed_before": "tool:a"})
    assert row["failed_before"] is True
    log = {
        "log_found": True,
        "model_calls": [],
        "sources": [],
        "tool_calls": [
            {**row, "connector": None, "what": "x:y", "error": "boom", "ms": 0, "reused": False}
        ],
    }
    text = "\n".join(log_lines(log))
    assert "1 of them asked again for a read that had already failed" in text
    assert "(failed earlier; not tried again)" in text


def _loop_with(box: ToolBox) -> ReviewLoop:
    return ReviewLoop(None, SimpleNamespace(toolbox=box))  # type: ignore[arg-type]


def _calls(box: ToolBox, *, ok: bool, repeat: bool = False, n: int = 2) -> None:
    for _ in range(n):
        box.calls.append(
            ToolCall(
                kind=ToolKind.FETCH,
                locator="x:y",
                ok=ok,
                failed_before="tool:first" if repeat else None,
            )
        )


def test_the_loop_stops_when_every_read_it_planned_had_already_failed() -> None:
    box = ToolBox([])
    loop = _loop_with(box)
    _calls(box, ok=False, repeat=True)
    assert loop._stuck_on_failed_reads(0) == "stopped: every read it planned had already failed"


def test_the_loop_stops_after_two_iterations_whose_reads_all_failed() -> None:
    box = ToolBox([])
    loop = _loop_with(box)
    _calls(box, ok=False)
    assert loop._stuck_on_failed_reads(0) is None  # one bad round may be bad luck
    start = len(box.calls)
    _calls(box, ok=False)
    assert loop._stuck_on_failed_reads(start) == (
        "stopped: every read failed two iterations in a row"
    )


def test_a_round_with_one_good_read_or_no_reads_keeps_the_loop_going() -> None:
    box = ToolBox([])
    loop = _loop_with(box)
    _calls(box, ok=False)
    loop._stuck_on_failed_reads(0)
    start = len(box.calls)
    _calls(box, ok=False, n=1)
    _calls(box, ok=True, n=1)
    assert loop._stuck_on_failed_reads(start) is None
    assert loop._stuck_on_failed_reads(len(box.calls)) is None  # generation only
    assert loop._failing_iterations == 0


# --------------------------------------------------------------------------------------
# A postmortem reads what its decision is about
# --------------------------------------------------------------------------------------


class _FrameClient:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    async def structured(self, step: str, *, system: str, prompt: str, output: Any) -> Any:
        self.prompts.append(prompt)
        return output(summary="fake summary")


def test_a_decision_target_is_framed_from_the_reads_it_names() -> None:
    stock = "mcp:mingstreet/get_stock?ticker=FAKC"
    record = "mcp:mingstreet/get_track_record?recent_closed=25"
    items: dict[str, Any] = {
        loc: {"results": {"read": loc}}
        for loc in [*mingstreet.read_plan("mingstreet:stock/FAKC"), record]
    }
    fake = FakeConnector(prefix="mcp:mingstreet/", items=items, connector_name="mcp:mingstreet")
    box = ToolBox([fake])
    client = _FrameClient()
    with Store.open() as store:
        target = resolve_target(
            store,
            "decision:0123456789abcdef",
            kind=TargetKind.DECISION,
            attributes={"reads": ["mingstreet:stock/FAKC", record, "mingstreet:stock/FAKC"]},
        )
        assert target_reads(target) == ["mingstreet:stock/FAKC", record]
        review = create_review(store, target, requested_by=Actor.user())
        ctx = asyncio.run(ModelFramer(client, box, store=store).frame(review, target))  # type: ignore[arg-type]
    read = [i.locator for i in ctx.snapshot.items] if ctx.snapshot else []
    assert stock in read
    assert record in read
    assert len(read) == len(set(read))
    assert "No item of the target could be read" not in client.prompts[0]


def test_a_decision_whose_named_reads_all_failed_is_incomplete() -> None:
    target = SimpleNamespace(locator="decision:0123456789abcdef", attributes={"reads": ["x:y"]})
    loop = _loop_with(ToolBox([]))
    assert loop._target_unread(SimpleNamespace(snapshot=None, target=target))  # type: ignore[arg-type]
    plain = SimpleNamespace(locator="decision:0123456789abcdef", attributes={})
    assert not loop._target_unread(SimpleNamespace(snapshot=None, target=plain))  # type: ignore[arg-type]


def test_a_server_with_many_tools_has_its_argument_list_cut() -> None:
    from questionme.review.tools import TOOL_ARGUMENTS_CHARS

    many = FakeConnector(prefix="mcp:big/", items={}, connector_name="mcp:big")
    many.tool_schemas = {  # type: ignore[attr-defined]
        f"tool_{i:03d}": {"properties": {"argument_name": {}}} for i in range(400)
    }
    (spec,) = ToolBox([many]).catalog(schemas_for=())
    assert len(spec.description) < TOOL_ARGUMENTS_CHARS + 600
    assert spec.description.endswith("; ....")


# --------------------------------------------------------------------------------------
# The data-health page is read with its own tool
# --------------------------------------------------------------------------------------


def test_the_data_health_page_is_read_with_get_data_health() -> None:
    plan = mingstreet.read_plan("mingstreet:feature/update-checker")
    assert plan == ["mcp:mingstreet/get_data_health"]
    name = mingstreet.parse_target("mingstreet:feature/update-checker")
    assert mingstreet.target_read(name) == "mcp:mingstreet/get_data_health"


@pytest.mark.parametrize(
    ("feature", "tool"),
    sorted(mingstreet.FEATURE_READ_TOOLS.items()),
)
def test_pages_with_a_tool_of_their_own_are_read_with_it(feature: str, tool: str) -> None:
    assert tool in mingstreet.READ_TOOLS
    assert mingstreet.read_plan(f"mingstreet:feature/{feature}")[0] == f"mcp:mingstreet/{tool}"


def test_other_pages_are_still_read_with_get_feature() -> None:
    assert mingstreet.read_plan("mingstreet:feature/bottom-tracker") == [
        "mcp:mingstreet/get_feature?feature_id=bottom-tracker",
        "mcp:mingstreet/get_data_health?problems_only=true",
    ]


# --------------------------------------------------------------------------------------
# Arguments follow the tool's own schema
# --------------------------------------------------------------------------------------

STOCK_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {"ticker": {"type": "string"}, "sections": {"type": "array"}},
    "required": ["ticker"],
}
EVENTS_SCHEMA = {
    "type": "object",
    "properties": {"symbols": {"type": "array"}, "days": {"type": "integer"}},
}


def test_a_guessed_argument_name_is_put_right_when_one_alias_fits() -> None:
    assert fit_arguments("get_stock", STOCK_SCHEMA, {"symbol": "FAKEA"}) == {"ticker": "FAKEA"}
    assert fit_arguments("get_event_risk", EVENTS_SCHEMA, {"symbol": "FAKEA", "days": 5}) == {
        "symbols": ["FAKEA"],
        "days": 5,
    }
    # The right name stays as it is.
    assert fit_arguments("get_stock", STOCK_SCHEMA, {"ticker": "FAKEA"}) == {"ticker": "FAKEA"}


def test_an_unknown_or_missing_argument_is_refused_with_the_real_ones() -> None:
    with pytest.raises(ConnectorError) as info:
        fit_arguments("get_stock", STOCK_SCHEMA, {"name": "FAKEA"})
    text = str(info.value)
    assert "bad argument for get_stock" in text
    assert "no argument named name" in text
    assert "missing required ticker" in text
    assert "ticker* (string), sections (array)" in text
    # Wrong read, not a source problem, even for QuestionMe's own read of a target.
    failure = classify_error(info.value)
    assert failure is None


def test_a_tool_that_takes_any_argument_or_lists_none_is_sent_what_it_was_given() -> None:
    loose = {"type": "object", "properties": {"a": {}}, "additionalProperties": True}
    assert fit_arguments("t", loose, {"b": 1}) == {"b": 1}
    assert fit_arguments("t", {"type": "object"}, {"b": 1}) == {"b": 1}
    assert fit_arguments("t", None, {"b": 1}) == {"b": 1}


def test_compact_arguments_mark_required_and_lists() -> None:
    assert compact_arguments(STOCK_SCHEMA) == "ticker*, sections[]"


def _connector(fake: FakeMingstreet) -> McpConnector:
    cfg = mingstreet.server_config(url="https://fake.invalid/mcp")
    return McpConnector(cfg, session_factory=fake.session)


def test_a_read_with_a_guessed_name_reaches_the_server_with_the_real_one() -> None:
    fake = FakeMingstreet()
    box = ToolBox([_connector(fake)])
    out = asyncio.run(box.fetch("mcp:mingstreet/get_stock?symbol=FAKEA"))
    assert out.ok, out.call.error
    assert fake.calls == [("get_stock", {"ticker": "FAKEA"})]
    assert out.item is not None
    assert out.item.source.locator == "mcp:mingstreet/get_stock?ticker=FAKEA"


def test_a_read_with_a_wrong_argument_never_reaches_the_server() -> None:
    fake = FakeMingstreet()
    box = ToolBox([_connector(fake)])
    out = asyncio.run(box.fetch("mcp:mingstreet/get_track_record?limit=5"))
    assert not out.ok
    assert "no argument named limit" in (out.call.error or "")
    assert "recent_closed" in (out.call.error or "")
    assert fake.calls == []


def test_the_tool_list_shows_each_tools_arguments_once_the_server_listed_them() -> None:
    fake = FakeMingstreet()
    connector = _connector(fake)
    box = ToolBox([connector])

    def described() -> str:
        return next(
            s.description for s in box.catalog(schemas_for=()) if s.name == "mcp:mingstreet"
        )

    assert "Its tools and their arguments" not in described()
    asyncio.run(box.fetch("mcp:mingstreet/get_data_health?problems_only=true"))
    text = described()
    assert "get_stock(ticker*, sections[])" in text
    assert "get_event_risk(symbols[], days)" in text
    assert "place_order" not in text  # only allowed tools are shown


# --------------------------------------------------------------------------------------
# A Top Pick off the current list is not a source problem
# --------------------------------------------------------------------------------------


@dataclass
class Picks(FakeConnector):
    """A Mingstreet-shaped server whose Top Picks list no longer has ``FAKEGONE``."""

    pick_error: str = NOT_ON_LIST

    def can_read(self, locator: str) -> bool:
        return locator.startswith("mcp:mingstreet/")

    async def fetch(self, locator: str) -> FetchedItem:
        self.fetched.append(locator)
        if locator == PICK:
            raise McpToolError(locator, self.pick_error)
        source = SourceRef(kind=SourceKind.MCP_TOOL, locator=locator, as_of=BUILD)
        data = {"as_of": BUILD.isoformat(), "warnings": [], "results": {}}
        return FetchedItem(source=source, media_type="application/json", data=data)


def _picks(**kw: Any) -> Picks:
    return Picks(prefix="mcp:mingstreet", items={}, connector_name="mcp:mingstreet", **kw)


def test_mingstreets_not_found_code_is_read_from_its_json_error() -> None:
    assert McpToolError("x", NOT_ON_LIST).code == "NOT_FOUND"
    assert McpToolError("x", "plain text").code is None
    assert McpToolError("x", json.dumps({"error": {"code": "drop table"}})).code is None
    assert mingstreet.left_the_list(McpToolError("x", NOT_ON_LIST))
    assert mingstreet.left_the_list(
        AlreadyFailedError("tool:a", "e", McpToolError("x", NOT_ON_LIST))
    )
    assert not mingstreet.left_the_list(McpToolError("x", '{"error":{"code":"INTERNAL"}}'))


def test_a_pick_off_the_list_is_read_from_the_track_record_and_raises_no_source_question() -> None:
    connector = _picks()
    with Store.open() as store:
        target = resolve_target(store, f"mingstreet:top_pick/{GONE}")
    sc = SourceCheck(ToolBox([connector]), [connector], now=READ_AT)
    asyncio.run(sc.before(target))
    assert sc.found == []
    assert not sc.whole_target
    assert connector.fetched.count(PICK) == 1
    assert "mcp:mingstreet/get_track_record?recent_closed=15" in connector.fetched
    # The review after it is not asked about it either.
    assert sc.after() == []


def test_the_review_is_told_the_pick_moved_on() -> None:
    connector = _picks()
    box = ToolBox([connector])
    client = _FrameClient()
    with Store.open() as store:
        target = resolve_target(store, f"mingstreet:top_pick/{GONE}")
        review = create_review(store, target, requested_by=Actor.user())
        ctx = asyncio.run(ModelFramer(client, box, store=store).frame(review, target))  # type: ignore[arg-type]
    prompt = client.prompts[0]
    assert f"Mingstreet says {GONE} is not on the current Top Picks list" in prompt
    read = [i.locator for i in ctx.snapshot.items] if ctx.snapshot else []
    assert PICK not in read
    assert "mcp:mingstreet/get_track_record?recent_closed=15" in read


def test_any_other_failure_of_the_pick_read_is_still_a_source_problem() -> None:
    connector = _picks(pick_error='{"error":{"code":"INTERNAL","message":"boom"}}')
    with Store.open() as store:
        target = resolve_target(store, f"mingstreet:top_pick/{GONE}")
    sc = SourceCheck(ToolBox([connector]), [connector], now=READ_AT)
    asyncio.run(sc.before(target))
    (found,) = sc.found
    assert found.reason == "it answered the read with an error"
    assert connector.fetched.count(PICK) == 1  # not read a second time by the plan


def test_after_the_source_check_the_review_still_knows_the_pick_moved_on() -> None:
    """The check reads first; the framer then meets the same failure as a repeat, which must
    still be read as "off the list", and must not be read from Mingstreet a second time."""
    connector = _picks()
    box = ToolBox([connector])
    client = _FrameClient()
    with Store.open() as store:
        target = resolve_target(store, f"mingstreet:top_pick/{GONE}")
        sc = SourceCheck(box, [connector], now=READ_AT)
        asyncio.run(sc.before(target))
        review = create_review(store, target, requested_by=Actor.user())
        asyncio.run(ModelFramer(client, box, store=store).frame(review, target))  # type: ignore[arg-type]
    assert f"Mingstreet says {GONE} is not on the current Top Picks list" in client.prompts[0]
    assert connector.fetched.count(PICK) == 1
    assert sc.found == []
    assert sc.after() == []
