"""What the first live Mingstreet review (AMD, 2026-12-05) showed, fixed in 0.4.1:

* the plan asked to read the target's own name (``mingstreet:position/AMD``) five times, and
  every one failed: no connector reads a name. A name now reads the target's main read, and
  listing it gives every read it stands for;
* the same locator was read again and again (each hypothesis sees only its own evidence),
  charging a tool call and a network read each time. A repeat now hands back the copy in hand;
* it listed plain ``edgar`` and was told only that nothing could read it. The error and the
  tool list now show how each source's locators look;
* a review that read nothing of its target finished as "done". It now says it is incomplete.
"""

from __future__ import annotations

import asyncio
from decimal import Decimal
from typing import Any

import pytest

from questionme.connectors.free_data import bea, bls, cftc, edgar, fedreg, finra, fred, treasury
from questionme.connectors.mingstreet import parse_target, target_read, target_reads
from questionme.review.budget import BudgetMeter
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.tools import LOCATOR_FORMS, ToolBox, ToolKind
from questionme.review.transparency import log_lines
from questionme.schemas import Actor, ReviewBudget, TargetKind
from questionme.store import Store
from review_fakes import (
    TRACKER,
    FakeConnector,
    ScriptedProvider,
    ready_store,
    tracker_config,
    tracker_handlers,
)

AMD = "mingstreet:position/AMD"
EXPOSURE = "mcp:mingstreet/get_book_exposure?symbol=AMD"
TGT = "tgt_" + "0" * 16


def mingstreet() -> FakeConnector:
    items: dict[str, str | dict[str, Any] | list[Any]] = {
        loc: {"results": {"symbol": "AMD", "read": loc}} for loc in target_reads(parse_target(AMD))
    }
    return FakeConnector(prefix="mcp:mingstreet/", items=items, connector_name="mcp:mingstreet")


def meter() -> BudgetMeter:
    return BudgetMeter(ReviewBudget(max_cost_usd=Decimal(5)))


def test_a_repeated_read_hands_back_the_copy_in_hand_at_no_cost() -> None:
    fake = mingstreet()
    box = ToolBox([fake], meter=meter())
    first = asyncio.run(box.fetch(EXPOSURE))
    again = asyncio.run(box.fetch(EXPOSURE, focus=["data.results.symbol"]))
    assert first.ok
    assert again.ok
    assert fake.fetched == [EXPOSURE]  # read once
    assert box.meter is not None
    assert box.meter.tool_calls == 1
    assert again.call.reused == first.call.ref
    assert first.call.reused is None
    assert again.item == first.item
    assert again.call.focus == ["data.results.symbol"]  # this ask's focus is kept
    # The evidence says it is the earlier copy, read when it was first read.
    ev = box.evidence_for(again, target_id=TGT, purpose="check", snapshot_id=None)
    assert "handed back instead of reading it again" in ev.summary
    assert ev.verification is not None
    assert first.call.started_at.isoformat() in ev.verification.scope
    assert box.ref_for(EXPOSURE) == again.call.ref


def test_the_same_mcp_read_written_in_another_order_is_still_a_repeat() -> None:
    a = "mcp:mingstreet/get_event_desk?symbol=AMD&kind=earnings&journal=5"
    b = "mcp:mingstreet/get_event_desk?journal=5&kind=earnings&symbol=AMD"
    fake = FakeConnector(prefix="mcp:mingstreet/", items={a: {"n": 1}, b: {"n": 1}})
    box = ToolBox([fake])
    asyncio.run(box.fetch(a))
    second = asyncio.run(box.fetch(b))
    assert fake.fetched == [a]
    assert second.call.reused


def test_a_failed_read_is_not_tried_again_in_the_same_review() -> None:
    """Changed after the live trial (2026-12-08): a postmortem asked for the same unreadable
    record about 50 times. Within one review the answer cannot change (a source that is down
    is already not tried again), so a repeat fails at once with the first error, uncharged."""
    fake = FakeConnector(prefix="mcp:mingstreet/", items={})
    box = ToolBox([fake], meter=meter())
    one = asyncio.run(box.fetch(EXPOSURE))
    two = asyncio.run(box.fetch(EXPOSURE))
    assert not one.ok
    assert not two.ok
    assert two.call.reused is None
    assert two.call.failed_before == one.call.ref
    assert one.call.error is not None
    assert one.call.error in (two.call.error or "")
    assert box.meter is not None
    assert box.meter.tool_calls == 1
    assert fake.fetched.count(EXPOSURE) <= 1


def test_a_repeated_listing_is_reused_too() -> None:
    fake = FakeConnector(prefix="mcp:x/", items={"mcp:x/a/1": "one", "mcp:x/a/2": "two"})
    box = ToolBox([fake], meter=meter())
    first = asyncio.run(box.list_items("mcp:x/a"))
    again = asyncio.run(box.list_items("mcp:x/a"))
    assert first.items == again.items
    assert again.call.reused == first.call.ref
    assert box.meter is not None
    assert box.meter.tool_calls == 1


@pytest.mark.parametrize(
    ("name", "read"),
    [
        (AMD, EXPOSURE),
        ("mingstreet:top_pick/NVDA", "mcp:mingstreet/get_top_picks?symbol=NVDA"),
        ("mingstreet:stock/MSFT", "mcp:mingstreet/get_stock?ticker=MSFT"),
        ("mingstreet:feature/event-desk", "mcp:mingstreet/get_feature?feature_id=event-desk"),
        (
            "mingstreet:engine/momentum",
            "mcp:mingstreet/get_feature?feature_id=engines&path=compare",
        ),
    ],
)
def test_each_target_name_stands_for_its_main_read(name: str, read: str) -> None:
    assert target_read(parse_target(name)) == read
    assert read in target_reads(parse_target(name)) or name.startswith("mingstreet:position")


def test_fetching_the_target_name_reads_the_target() -> None:
    fake = mingstreet()
    box = ToolBox([fake], meter=meter())
    framed = asyncio.run(box.fetch(EXPOSURE))  # the frame step read it first
    by_name = asyncio.run(box.fetch(AMD))
    assert by_name.ok, by_name.call.error
    assert by_name.call.locator == EXPOSURE
    assert by_name.call.asked_as == AMD
    assert by_name.call.reused == framed.call.ref
    assert fake.fetched == [EXPOSURE]
    ev = box.evidence_for(by_name, target_id=TGT, purpose="check", snapshot_id=None)
    assert f"(the plan asked for {AMD})" in ev.summary
    # A calculation can take its input from the name too.
    assert box.ref_for(AMD) == by_name.call.ref


def test_fetching_the_target_name_first_reads_it_once() -> None:
    fake = mingstreet()
    box = ToolBox([fake])
    one = asyncio.run(box.fetch(AMD))
    two = asyncio.run(box.fetch(AMD))
    assert one.ok
    assert one.call.reused is None
    assert two.call.reused == one.call.ref
    assert fake.fetched == [EXPOSURE]


def test_listing_the_target_name_gives_its_reads_without_reading() -> None:
    fake = mingstreet()
    box = ToolBox([fake], meter=meter())
    out = asyncio.run(box.list_items(AMD))
    assert out.ok
    assert out.items is not None
    assert [i.locator for i in out.items] == target_reads(parse_target(AMD))
    assert fake.fetched == []
    assert box.meter is not None
    assert box.meter.tool_calls == 0
    assert out.call.connector == "mcp:mingstreet"


def test_a_listing_to_a_larger_limit_answers_a_smaller_one() -> None:
    items: dict[str, str | dict[str, Any] | list[Any]] = {f"mcp:x/a/{i}": str(i) for i in range(5)}
    fake = FakeConnector(prefix="mcp:x/", items=items)
    box = ToolBox([fake], meter=meter())
    wide = asyncio.run(box.list_items("mcp:x/a", limit=4))
    narrow = asyncio.run(box.list_items("mcp:x/a", limit=2))
    assert narrow.call.reused == wide.call.ref
    assert narrow.items == (wide.items or [])[:2]
    wider = asyncio.run(box.list_items("mcp:x/a", limit=10))  # the first was cut at 4
    assert wider.call.reused is None
    assert len(wider.items or []) == 5
    complete = asyncio.run(box.list_items("mcp:x/a", limit=50))  # 5 < 10: it was all
    assert complete.call.reused == wider.call.ref


def test_a_target_name_without_a_mingstreet_connector_says_so() -> None:
    box = ToolBox([])
    fetched = asyncio.run(box.fetch(AMD))
    listed = asyncio.run(box.list_items(AMD))
    assert not fetched.ok
    assert not listed.ok
    assert fetched.call.asked_as == AMD
    assert "Mingstreet is not set up" in (listed.call.error or "")
    assert f"the read {AMD} stands for: Mingstreet is not set up" in (fetched.call.error or "")


def test_a_target_name_lists_its_reads_when_some_mingstreet_tools_are_left_out() -> None:
    # Only the stock read is allowed: the listing still works, through that connector.
    stock = "mcp:mingstreet/get_stock?ticker=AMD"
    fake = FakeConnector(prefix=stock, items={stock: {"results": {}}}, connector_name="m")
    out = asyncio.run(ToolBox([fake]).list_items(AMD))
    assert out.ok
    assert out.call.connector == "m"


def test_an_unreadable_locator_lists_how_readable_ones_look() -> None:
    box = ToolBox([mingstreet(), FakeConnector(prefix="edgar:", items={}, connector_name="edgar")])
    out = asyncio.run(box.list_items("edgar"))
    error = out.call.error or ""
    assert "no connector can read this locator" in error
    assert "edgar:submissions/AAPL" in error
    assert "mcp:mingstreet/<tool>?<argument>=<value>" in error
    assert "mingstreet:<kind>/<key>" in error
    bad = asyncio.run(box.fetch("mingstreet:positions/AMD"))
    assert "kind feature, engine, top_pick, stock or position" in (bad.call.error or "")


def test_the_tool_list_shows_how_locators_look() -> None:
    box = ToolBox([mingstreet(), FakeConnector(prefix="fred:", items={}, connector_name="fred")])
    described = {
        s.name: s.description for s in box.catalog(schemas_for=()) if s.kind is ToolKind.FETCH
    }
    assert "fred:DGS10" in described["fred"]
    assert "mingstreet:<kind>/<key> is a target's name" in described["mcp:mingstreet"]


_PARSERS = {
    "edgar": edgar.parse_locator,
    "fred": fred.parse_locator,
    "treasury": treasury.parse_locator,
    "bls": bls.parse_locator,
    "bea": bea.parse_locator,
    "cftc": cftc.parse_locator,
    "finra": finra.parse_locator,
    "fedreg": fedreg.parse_locator,
}


@pytest.mark.parametrize("name", sorted(_PARSERS))
def test_every_example_locator_is_one_its_source_reads(name: str) -> None:
    for example in LOCATOR_FORMS[name]:
        _PARSERS[name](example)  # raises if the example would not be read


def test_every_free_data_source_has_example_locators() -> None:
    assert set(_PARSERS) <= set(LOCATOR_FORMS)


def _run_unreadable_target(store: Store):
    # The tracker connector claims the target but can read nothing of it.
    provider = ScriptedProvider(tracker_handlers())
    empty = FakeConnector(prefix="mcp:fakestreet", items={}, connector_name="mcp:fakestreet")
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=Actor.user())
    engine = build_engine(store, review, tracker_config(provider, connectors=[empty]))
    return asyncio.run(ReviewLoop(store, engine).run(review.id))


def test_a_review_that_read_nothing_of_its_target_says_it_is_incomplete() -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run_unreadable_target(store)
        assert review.error is not None
        assert "could not read the target itself" in review.error
        # The source check finds it first and stops before any model is paid (PR 134).
        assert "no model was asked anything" in review.error
        assert review.source_problems[0].whole_target


def test_a_review_that_read_its_target_has_no_such_note() -> None:
    with Store.open() as store:
        ready_store(store)
        provider = ScriptedProvider(tracker_handlers())
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
        review = create_review(store, target, requested_by=Actor.user())
        engine = build_engine(store, review, tracker_config(provider))
        done = asyncio.run(ReviewLoop(store, engine).run(review.id))
        assert "could not read the target itself" not in (done.error or "")


def test_the_log_marks_reused_reads_and_target_names() -> None:
    def row(**kw: object) -> dict[str, object]:
        base = {"kind": "fetch", "connector": "mcp:mingstreet", "what": EXPOSURE, "ok": True}
        base.update(kw)
        return {
            "error": None,
            "ms": 120,
            "reused": False,
            "asked_as": None,
            **base,
        }

    log = {
        "log_found": True,
        "model_calls": [],
        "sources": ["mcp:mingstreet"],
        "tool_calls": [row(), row(reused=True, asked_as=AMD, ms=0)],
    }
    text = "\n".join(log_lines(log))
    assert "1 of them asked again for something already read" in text
    assert f"(asked for {AMD}) (already read; copy reused)" in text
    assert "(120 ms)" in text
    assert "(0 ms)" not in text


def test_the_review_log_carries_reuse_and_the_asked_name() -> None:
    from questionme.review.transparency import _call_row

    out = _call_row(
        {"kind": "fetch", "locator": EXPOSURE, "ok": True, "reused": "tool:abc", "asked_as": AMD}
    )
    assert out["reused"] is True
    assert out["asked_as"] == AMD
