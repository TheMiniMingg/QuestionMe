"""Round 1 of the audit of whether QuestionMe understands what it questions.

A replay of a real engine trade, with every model step answered by hand, showed that the
tools read the numbers the question was about but no later step could see them:

* a read kept only the first 1,500 characters of a wide record, cut part-way, so the
  trade's expected gain, its exits and the reason that contradicted it never reached the
  evaluator, the fact reader or the question writer;
* a calculation's inputs had to be typed by the model, which was never shown the data, so a
  test on the target's own prices could only run on invented numbers;
* a count a check needs (assumptions, mismatches, positions) could only be read as a number
  written in the evidence, which almost never happens, so those checks never settled;
* no number in compact JSON (``"evUsd":-13``, how every excerpt of structured data is
  written) was seen as a number, so no fact could be read from structured data and no
  question could name one of its numbers.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Mapping
from typing import Any

from questionme.calc import registry
from questionme.connectors.base import FetchedItem
from questionme.models.base import ModelRequest
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.steps import CallOut, evidence_block, reads_block
from questionme.review.tools import (
    ToolBox,
    data_view,
    evidence_excerpt,
    focus_view,
    item_text,
    outline,
)
from questionme.schemas import Actor, Domain, ReviewStatus, SourceKind, SourceRef, TargetKind
from questionme.store import Store
from review_fakes import (
    TRACKER,
    FakeCheck,
    FakeConnector,
    FakeFact,
    FakePack,
    ScriptedProvider,
    calc_registry,
    prompt_of,
    ready_store,
    tracker_config,
    tracker_items,
)
from review_fakes import tracker_handlers as handlers

ME = Actor.user()

#: A wide record shaped like a strategy engine's trade (all values made up).
TRADE = {
    "schema_version": "1.0",
    "as_of": "2026-11-24T20:33:59Z",
    "results": {
        "ticker": "FAKE",
        "matches": [
            {
                "path": "open",
                "value": {
                    "engine": "downside",
                    "symbol": "FAKE",
                    "side": "put",
                    "reasons": [f"FAKE reason number {i} with some words" for i in range(6)]
                    + ["FAKE fear 16 (extreme fear): half size, since bounces come fast"],
                    "contract": {k: i for i, k in enumerate("abcdefghijklmnopqrstuvwxyz"[:18])}
                    | {"size": {"mode": "risk", "budget": 500, "parts": [{"x": 1}] * 4}},
                    "exits": {"tp": 50, "stop": -40, "maxSessions": 20},
                    "notes": "FAKE " * 120,
                    "pop": {
                        "p": 0.426,
                        "mod": {"kind": "option", "out": {"tp": 0.416, "stop": 0.555}},
                        "eg": {"ev": -0.9, "evUsd": -13, "hurdle": 0, "better": "neither"},
                    },
                },
            }
        ],
    },
}
TRADE_LOC = "mcp:fakestreet/engines-record"
BARS = {"results": {"bars": [{"t": f"2026-11-{d:02d}", "c": 100 + d} for d in range(1, 13)]}}
BARS_LOC = "mcp:fakestreet/price_history"


def _item(locator: str, data: Any) -> FetchedItem:
    return FetchedItem(
        source=SourceRef(kind=SourceKind.MCP_TOOL, locator=locator),
        media_type="application/json",
        data=data,
    )


# -- a wide record is folded, never cut part-way ----------------------------------------------


def test_a_wide_record_keeps_every_field_visible_instead_of_being_cut() -> None:
    item = _item(TRADE_LOC, TRADE)
    excerpt = evidence_excerpt(item, item_text(item)) or ""
    assert len(excerpt) <= 1500
    parsed = json.loads(excerpt)  # whole JSON, not cut mid-record
    trade = parsed["results"]["matches"][0]["value"]
    # Every field of the trade is still there; small parts are shown in full.
    assert set(trade) == set(TRADE["results"]["matches"][0]["value"])
    assert trade["exits"] == {"tp": 50, "stop": -40, "maxSessions": 20}
    # A part too large to show is a note naming what it holds, so it can be read with focus.
    assert "eg" in json.dumps(trade["pop"])


def test_a_folded_list_counts_the_items_a_shortened_list_stands_for() -> None:
    wide = {"rows": [{"k": i, "text": "x" * 50} for i in range(40)], "other": {"a": 1}}
    view = data_view({"a": wide, "b": wide, "c": wide}, 120)
    assert "[40 items]" in view, view
    assert "[3 items]" not in view


def test_a_record_with_too_many_fields_lists_the_rest_by_name() -> None:
    # Hundreds of top-level fields (a filing's tags, a wide settings record): even folded,
    # they do not fit. The view is still whole JSON: the first fields, then the others'
    # names, so a focused read can ask for any of them.
    flat = {f"field_{i}": i * 1.5 for i in range(500)}
    nested = {f"tag_{i}": {"label": f"FAKE {i}", "units": {"USD": [1, 2]}} for i in range(300)}
    for record in (flat, nested):
        view = data_view(record, 1500)
        shown = json.loads(view)
        assert len(view) <= 1500
        more = shown.pop("...")
        assert more.startswith(f"{len(record) - len(shown)} more keys: ")
        assert list(shown) == list(record)[: len(shown)]


def test_unfolding_a_large_record_stays_fast() -> None:
    import time

    def tree(depth: int) -> object:
        return {f"k{i}": tree(depth - 1) for i in range(6)} if depth else 0.123456789

    started = time.monotonic()
    view = data_view(tree(5), 8000)
    assert time.monotonic() - started < 1.0
    assert 7000 < len(view) <= 8000
    json.loads(view)


def test_an_outline_names_the_deep_paths_of_what_was_read() -> None:
    text = outline(TRADE, 1800)
    assert "pop{p,mod{kind,out{tp,stop}},eg{ev,evUsd,hurdle,better}}" in text
    assert "matches[1]" in text


def test_a_focused_read_keeps_the_parts_asked_for_in_full() -> None:
    item = _item(TRADE_LOC, TRADE)
    view = json.loads(
        focus_view(
            item,
            [
                "data.results.matches[0].value.pop.eg",
                "data.results.matches[0].value.reasons",
                "data.results.nope",
            ],
        )
    )
    assert view["data.results.matches[0].value.pop.eg"]["evUsd"] == -13
    assert view["data.results.matches[0].value.reasons"][-1].endswith("bounces come fast")
    assert "not in the data" in view["data.results.nope"]


def test_focus_can_be_given_as_one_path() -> None:
    call = CallOut.model_validate({"tool": "fetch", "locator": "x", "focus": "data.a"})
    assert call.focus == ["data.a"]
    assert CallOut.model_validate({"tool": "fetch", "locator": "x", "focus": ""}).focus is None


# -- calculations read the target's own data ---------------------------------------------------


def _toolbox() -> ToolBox:
    conn = FakeConnector(
        prefix="mcp:fakestreet",
        items={TRADE_LOC: TRADE, BARS_LOC: BARS},
        connector_name="mcp:fakestreet",
    )
    return ToolBox([conn], calc=registry())


def test_a_calculation_input_can_be_a_series_the_review_read() -> None:
    async def run() -> None:
        tb = _toolbox()
        read = await tb.fetch(BARS_LOC)
        assert read.ok
        out = await tb.calc(
            "stats.moments",
            {"values": {"from": BARS_LOC, "path": "data.results.bars[*].c", "as": "returns"}},
        )
        assert out.ok, out.call.error
        assert out.calc is not None
        assert out.calc.outputs is not None
        assert out.calc.outputs["n"] == 11
        # The model's reference is kept; the values code read are what ran.
        assert out.call.inputs == {
            "values": {"from": BARS_LOC, "path": "data.results.bars[*].c", "as": "returns"}
        }
        assert out.calc.inputs["values"][0] == (102 / 101) - 1
        ev = tb.evidence_for(out, target_id="tgt_" + "0" * 16, purpose="test", snapshot_id=None)
        assert "Inputs read by code from this review's data" in ev.summary
        assert "data.results.bars[*].c as returns (11 values)" in ev.summary

    asyncio.run(run())


def test_a_reference_to_unread_data_fails_the_call_with_what_to_do() -> None:
    async def run() -> None:
        tb = _toolbox()
        out = await tb.calc(
            "stats.moments", {"values": {"from": BARS_LOC, "path": "data.results.bars[*].c"}}
        )
        assert not out.ok
        assert "fetch it first" in (out.call.error or "")
        await tb.fetch(BARS_LOC)
        bad = await tb.calc(
            "stats.moments", {"values": {"from": BARS_LOC, "path": "data.results.nope"}}
        )
        assert not bad.ok
        assert "no key 'nope'" in (bad.call.error or "")

    asyncio.run(run())


def test_a_reference_can_name_the_evidence_that_read_it() -> None:
    async def run() -> None:
        tb = _toolbox()
        read = await tb.fetch(BARS_LOC)
        ev = tb.evidence_for(read, target_id="tgt_" + "0" * 16, purpose="bars", snapshot_id=None)
        out = await tb.calc(
            "risk.drawdown",
            {"values": {"from": ev.id, "path": "data.results.bars[*].c"}, "kind": "equity"},
            evidence=[ev],
        )
        assert out.ok, out.call.error

    asyncio.run(run())


# -- prompts show what was read, once ---------------------------------------------------------


def test_the_plan_sees_the_outline_of_every_read() -> None:
    async def run() -> str:
        tb = _toolbox()
        await tb.fetch(TRADE_LOC)
        return reads_block(tb, [TRADE_LOC])

    text = asyncio.run(run())
    assert "eg{ev,evUsd,hurdle,better}" in text
    assert '"ref": "tool:' in text


def test_an_excerpt_shared_by_several_concerns_is_shown_once_per_prompt() -> None:
    async def run() -> str:
        tb = _toolbox()
        evs = []
        for _ in range(2):
            read = await tb.fetch(BARS_LOC)
            evs.append(
                tb.evidence_for(read, target_id="tgt_" + "0" * 16, purpose="p", snapshot_id=None)
            )
        seen: set[str] = set()
        return evidence_block(evs[:1], seen=seen) + evidence_block(evs[1:], seen=seen)

    text = asyncio.run(run())
    assert text.count('"t":"2026-11-01"') == 1
    assert "same content as shown above" in text


# -- the whole loop ---------------------------------------------------------------------------

EV_CHECK = FakeCheck(
    id="FIN-MO-901",
    title="Reasons the decision gives that its own model contradicts",
    version="0.1.0",
    severity="high",
    kind="contradiction",
    trigger_text="The decision gives reasons its own model or rules contradict",
    why_it_matters="A decision against its own model is a bet nobody priced.",
    question_pattern="Which of these did you intend?",
    context_needed=(
        FakeFact("contradicting_reasons", "int", "Number of reasons that contradict the trade"),
        FakeFact("expected_gain_usd", "float", "The trade's own expected gain in dollars"),
    ),
    rule=lambda f: (
        int(str(f["contradicting_reasons"])) > 0 and float(str(f["expected_gain_usd"])) < 0
    ),
    target_tags=("engine",),
)


def _loop_review(extra_handlers: Mapping[str, Any]) -> tuple[Store, Any, ScriptedProvider]:
    base = handlers()
    provider = ScriptedProvider({**base, **extra_handlers})
    store = Store.open()
    ready_store(store)
    conn = FakeConnector(
        prefix="mcp:fakestreet",
        items={**tracker_items(), TRADE_LOC: TRADE, BARS_LOC: BARS},
        connector_name="mcp:fakestreet",
    )
    pack = FakePack("modeling", "0.1.0", Domain.QUANT_BACKTESTING, (EV_CHECK,))
    config = tracker_config(provider, connectors=[conn], packs=[pack], calc=calc_registry())
    t = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["engine"])
    review = create_review(store, t, requested_by=ME)
    done = asyncio.run(ReviewLoop(store, build_engine(store, review, config)).run(review.id))
    return store, done, provider


def test_a_check_settles_from_a_focused_read_and_a_counted_fact() -> None:
    def investigate(r: ModelRequest) -> Mapping[str, Any]:
        p = prompt_of(r)
        if "FIN-MO-901" in p:
            return {
                "calls": [
                    {
                        "tool": "fetch",
                        "locator": TRADE_LOC,
                        "focus": [
                            "data.results.matches[0].value.pop.eg",
                            "data.results.matches[0].value.reasons",
                        ],
                        "why": "read the trade's expected gain and its reasons",
                    }
                ]
            }
        return {"calls": [], "cannot_investigate_reason": "nothing to read"}

    def extract(r: ModelRequest) -> Mapping[str, Any]:
        p = prompt_of(r)
        ev = re.findall(r"evd_[0-9a-f]+", p)[0]
        assert '"evUsd":-13' in p  # the focused part reached the fact reader
        return {
            "facts": [
                {
                    "name": "contradicting_reasons",
                    "value": 1,
                    "evidence_id": ev,
                    "items": ["half size, since bounces come fast"],
                },
                {
                    "name": "expected_gain_usd",
                    "value": -13,
                    "evidence_id": ev,
                    "quote": '"evUsd":-13',
                },
            ]
        }

    store, done, _provider = _loop_review(
        {
            "frame": lambda r: {
                **handlers()["frame"](r),
                "domains": ["quant_backtesting"],
            },
            "hypothesize": lambda r: {"hypotheses": []},
            "investigate": investigate,
            "extract_facts": extract,
        }
    )
    with store:
        assert done.status is ReviewStatus.DONE, done.error
        findings = store.findings.find(review_id=done.id)
        assert any("FIN-MO-901" in f.summary for f in findings), [f.summary for f in findings]


def test_a_count_with_an_item_not_in_the_evidence_is_refused() -> None:
    def investigate(r: ModelRequest) -> Mapping[str, Any]:
        return {
            "calls": [
                {
                    "tool": "fetch",
                    "locator": TRADE_LOC,
                    "focus": ["data.results.matches[0].value.pop.eg"],
                    "why": "read it",
                }
            ]
        }

    def extract(r: ModelRequest) -> Mapping[str, Any]:
        ev = re.findall(r"evd_[0-9a-f]+", prompt_of(r))[0]
        return {
            "facts": [
                {
                    "name": "contradicting_reasons",
                    "value": 2,
                    "evidence_id": ev,
                    "items": ['"evUsd":-13', "FAKE words that are nowhere in the evidence"],
                },
                {"name": "expected_gain_usd", "value": -13, "evidence_id": ev, "quote": "-13"},
            ]
        }

    store, done, _provider = _loop_review(
        {
            "frame": lambda r: {**handlers()["frame"](r), "domains": ["quant_backtesting"]},
            "hypothesize": lambda r: {"hypotheses": []},
            "investigate": investigate,
            "extract_facts": extract,
        }
    )
    with store:
        assert done.status is ReviewStatus.DONE, done.error
        assert not any("FIN-MO-901" in f.summary for f in store.findings.find(review_id=done.id))


def test_numbers_in_compact_json_are_numbers() -> None:
    from questionme.review.quality import numbers_in

    assert numbers_in('{"p":0.426,"n":47,"evUsd":-13}') == ["0.426", "47", "-13"]
    # Clock times and dates are still not quantities.
    assert numbers_in('{"at":"12:30","t":"2026-11-01"} at 12:30') == []
