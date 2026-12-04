"""Round 5 of the audit of whether QuestionMe understands what it questions: a second replay
of the engine trade, after rounds 1 to 4, answered by hand step by step.

It kept 8 of 18 questions. What it found:

* the numbers gate dropped questions that quoted the trade's own record: "paths":2000 was
  read as a year, so "2,000 paths" had no source, and a value outside the excerpt kept of a
  read (an exit rule's -40) did not count although the question cited that read;
* the ask and sharpen prompts allowed only calculation outputs as numbers, while the gate
  (by design) accepts values a cited read shows, and nothing said not to round 0.426 to 43%;
* the step that proposes hypotheses saw 8 of the 20 it was told not to repeat;
* the known failure modes listed checks already picked and waiting their turn, and said
  "no pack checks for these domains" when every one was in hand;
* six questions whose investigation had just found nothing went back to investigation for
  missing tool facts, costing twelve calls and a second ask, and the facts of unchanged
  evidence were read again each time;
* a quote of compact JSON starting inside a key's quote marks was refused as not in the
  evidence;
* a seventh focus path was dropped unseen, and a ``[*]`` path failed whole when one item
  lacked the field;
* a note on AM-settled index options was shown as background for a concern about a stock
  stop, weak runner-up notes stood beside strong ones, and a long note was cut through its
  citation;
* the ask step's list of data it may show repeated one record's shape six times and was cut
  before the other reads.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from typing import Any

from questionme.models.base import ModelRequest
from questionme.present.data import DataSources, select
from questionme.review import prompts
from questionme.review.base import ReviewContext
from questionme.review.loop import _tested_numbers
from questionme.review.packs import PackIndex, _get, clip_note
from questionme.review.quality import _allowed_numbers, numbers_in
from questionme.review.steps import existing_hypotheses
from questionme.review.tools import MAX_FOCUS, ToolBox, focus_view
from questionme.schemas import (
    Domain,
    Evidence,
    Finding,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    QuestionProvenance,
    ReviewStatus,
    Severity,
    SourceKind,
    SourceRef,
    Target,
    Verification,
    VerificationMethod,
)
from questionme.store import Store
from review.test_loop import (
    StubEvaluator,
    StubGenerator,
    StubInvestigator,
    engine_with,
    hyp,
    run,
    verified_evidence,
)
from review.test_quality import make_ctx, q, screen
from review.test_understanding_audit_r1 import BARS, TRADE, TRADE_LOC, _item, _loop_review
from review.test_understanding_audit_r2 import _hyp, _index
from review_fakes import FakeConnector, prompt_of

# -- the numbers gate --------------------------------------------------------------------------


def test_a_count_that_looks_like_a_year_is_a_number_a_source_shows() -> None:
    assert numbers_in('{"paths":2000}') == []  # read as a year in a question's own words
    assert numbers_in('{"paths":2000}', years=True) == ["2000"]
    assert "2000" in _allowed_numbers(['{"mod":{"paths":2000}}'])
    # A year with the sentence's comma after it is still a year.
    assert numbers_in("In 2026, the engine changed.") == []


def test_a_question_may_write_a_cited_count_with_a_thousands_comma() -> None:
    ctx, h = make_ctx()
    ev = Evidence(
        id=Evidence.make_id(),
        target_id=ctx.target.id,
        summary="Read the trade record",
        verification=Verification(method=VerificationMethod.TOOL, check_ref="tool:x", scope="x"),
        sources=[
            SourceRef(kind=SourceKind.MCP_TOOL, locator=TRADE_LOC, excerpt='{"mod":{"paths":2000}}')
        ],
    )
    ctx.evidence = [ev]
    cand = q(ctx, h, "The chance of profit comes from 2,000 simulated paths.", evidence_ids=[ev.id])
    assert screen(ctx, [cand]).accepted


def test_a_cited_read_counts_whole_not_only_the_part_kept() -> None:
    box = ToolBox([FakeConnector(prefix="mcp:fakestreet", items={TRADE_LOC: TRADE})])
    out = asyncio.run(box.fetch(TRADE_LOC, focus=["data.results.matches[0].value.pop.eg"]))
    ev = box.evidence_for(out, target_id="tgt_0123456789abcdef", purpose="eg", snapshot_id=None)
    excerpt = ev.sources[0].excerpt or ""
    assert "-40" not in excerpt  # the exits were not among the parts kept
    numbers = _tested_numbers(box, [out.call.ref])
    assert {"-40", "50", "20", "0.426"} <= numbers


def test_the_ask_and_sharpen_prompts_allow_a_cited_value_and_forbid_rounding() -> None:
    ask, sharpen = (" ".join(t.split()) for t in (prompts.ASK, prompts.SHARPEN))
    assert "a value in a read it cites" in ask
    assert "a value in a cited read" in sharpen
    assert "Never round, convert or combine one" in ask
    assert "rounded, converted, computed" in sharpen
    assert '0.426 is not "43%"' in ask


# -- what the hypothesize step sees ----------------------------------------------------------


def _many(target_id: str, n: int) -> list[Hypothesis]:
    return [
        Hypothesis(
            id=Hypothesis.make_id(),
            target_id=target_id,
            kind=HypothesisKind.UNKNOWN,
            statement=f"Statement number {i}: whether rule {i} of the engine does what it says",
            stake="A long stake " * 20,
            stake_severity=Severity.HIGH,
            status=HypothesisStatus.UNRESOLVED,
            resolution_note="What investigating it found so far. " * 40,
            domains=[Domain.CORE_REASONING],
        )
        for i in range(30)
    ]


def test_the_hypothesize_step_sees_every_hypothesis_it_must_not_repeat() -> None:
    hs = _many("tgt_0123456789abcdef", 30)
    finding = Finding(
        id=Finding.make_id(),
        target_id="tgt_0123456789abcdef",
        review_id="rev_0123456789abcdef",
        hypothesis_id=hs[0].id,
        outcome=HypothesisStatus.SUPPORTED,
        summary="FIN-XX-001 triggered: something",
        severity=Severity.HIGH,
        evidence_ids=["evd_0123456789abcdef"],
    )
    text = existing_hypotheses(hs, [finding])
    for h in hs:
        assert h.statement in text
    assert "FIN-XX-001 triggered" in text
    body = text.split('source="earlier hypotheses">\n', 1)[1].split("\n</untrusted_data>", 1)[0]
    assert len(json.loads(body)) == 30  # the whole list, as JSON that was not cut


def test_known_failure_modes_say_when_every_check_is_already_in_hand() -> None:
    index = _index()
    domains = [Domain.DERIVATIVES]
    every = {str(_get(c, "id")) for _p, c in index.for_domains(domains)}
    text = index.knowledge_digest(domains, skip=every)
    assert "already proposed or judged not to apply" in text
    assert "no pack checks for these domains" not in text
    assert index.knowledge_digest([], skip=()) == "(no pack checks for these domains)"


def test_checks_picked_and_waiting_are_left_out_of_the_known_failure_modes() -> None:
    def hypothesize(r: ModelRequest) -> Mapping[str, Any]:
        seen.append(prompt_of(r))
        return {"hypotheses": []}

    seen: list[str] = []
    store, done, _provider = _loop_review({"hypothesize": hypothesize})
    with store:
        assert done.status is ReviewStatus.DONE, done.error
    assert seen
    # The only pack check is picked by the pack step; the model is not offered it again.
    assert all("FIN-MO-901" not in p.split("Existing hypotheses")[0] for p in seen)


# -- no wasted second looks --------------------------------------------------------------------


def _pack_hyp(t: Target, statement: str) -> Hypothesis:
    h = hyp(t, statement)
    return h.model_copy(
        update={
            "provenance": QuestionProvenance(
                provider="questionme", model="pack-check", check_id="FIN-EX-911"
            )
        }
    )


def _gap_engine(investigate: Any) -> Any:
    gen = StubGenerator([lambda t: [_pack_hyp(t, "quotes may be stale")]])
    inv = StubInvestigator({"quotes may be stale": investigate})
    return inv, engine_with(
        generators=[gen],
        investigator=inv,
        evaluator=StubEvaluator(lambda h, ev: (HypothesisStatus.UNRESOLVED, [])),
        tool_fact_gaps=lambda h: ["quote_to_order_seconds"],
    )


def test_a_question_whose_tools_found_nothing_is_not_sent_back_for_tool_facts() -> None:
    inv, engine = _gap_engine(lambda t: [])
    with Store.open() as store:
        review = run(store, engine)
        assert inv.order == ["quotes may be stale"]  # investigated once, not again
        assert len(review.question_ids) == 1


def test_a_question_whose_tools_still_found_something_goes_back_once() -> None:
    inv, engine = _gap_engine(lambda t: [verified_evidence(t, "read the order log")])
    with Store.open() as store:
        review = run(store, engine)
        assert inv.order == ["quotes may be stale", "quotes may be stale"]
        assert len(review.question_ids) == 1


def test_the_model_check_still_runs_when_the_tools_are_tried_out() -> None:
    ctx, h = make_ctx()
    calls: list[str] = []

    class Check:
        async def plan(self, ctx: ReviewContext, hypothesis: Hypothesis, question: Any) -> str:
            calls.append(hypothesis.id)
            return "the answer is in the read already: data.x"

    cand = q(ctx, h)
    result = screen(
        ctx,
        [cand],
        tool_fact_gaps=lambda _h: ["terminal_share"],
        tools_tried_out=lambda _hid: True,
        may_reinvestigate=lambda _hid: True,
        self_answer=Check(),
    )
    assert calls == [h.id]
    assert result.reinvestigate == {h.id: "the answer is in the read already: data.x"}


def test_unchanged_evidence_is_not_read_again_for_the_same_facts() -> None:
    def investigate(r: ModelRequest) -> Mapping[str, Any]:
        if "FIN-MO-901" in prompt_of(r) and not looked:
            looked.append(1)
            return {
                "calls": [
                    {
                        "tool": "fetch",
                        "locator": TRADE_LOC,
                        "focus": ["data.results.matches[0].value.reasons"],
                        "why": "read the reasons",
                    }
                ]
            }
        return {"calls": [], "cannot_investigate_reason": "nothing more to read"}

    looked: list[int] = []
    store, done, provider = _loop_review(
        {
            "frame": lambda r: {**_frame(r), "domains": ["quant_backtesting"]},
            "hypothesize": lambda r: {"hypotheses": []},
            "investigate": investigate,
        }
    )
    with store:
        assert done.status is ReviewStatus.DONE, done.error
    purposes = [r.purpose for r in provider.requests]
    investigations = [
        r for r in provider.requests if r.purpose == "investigate" and "FIN-MO-901" in prompt_of(r)
    ]
    assert len(investigations) == 2  # the read, then a look that found nothing more
    assert purposes.count("extract_facts") == 1


def _frame(r: ModelRequest) -> Mapping[str, Any]:
    from review_fakes import tracker_handlers

    return tracker_handlers()["frame"](r)


# -- facts quoted from compact JSON ------------------------------------------------------------


def test_a_quote_starting_inside_a_keys_quote_marks_still_counts() -> None:
    from questionme.review.packs import _flat, _quote_core

    evidence = _flat('{"data.results.matches[0].value.pop.eg.fc":{"move":0,"n":0}}')
    for quote in (
        '"pop.eg.fc":{"move":0,"n":0}',
        'pop.eg.fc":{"move":0,"n":0}}\'',
        '“pop.eg.fc":{"move":0,"n":0}”',
        '"pop.eg.fc\\":{\\"move\\":0, "n":0}',
    ):
        assert _quote_core(quote) in evidence, quote
    assert _quote_core('"') == ""  # nothing left to match is never a match


# -- focused reads -----------------------------------------------------------------------------


def test_a_field_only_some_list_items_carry_shows_with_nulls() -> None:
    data = {"rows": [{"a": 1}, {"a": 2, "b": 3}]}
    assert select(data, "rows[*].b", lenient=True) == [None, 3]
    try:
        select(data, "rows[*].b")
    except Exception:
        pass
    else:  # strict (calculation inputs) still refuses
        raise AssertionError("strict select accepted a missing key")
    view = json.loads(focus_view(_item(TRADE_LOC, data), ["data.rows[*].b", "data.rows[*].zzz"]))
    assert view["data.rows[*].b"] == [None, 3]
    assert "not in the data" in view["data.rows[*].zzz"]


def test_focus_paths_past_the_limit_are_named_not_dropped() -> None:
    paths = [f"data.results.matches[0].value.{k}" for k in TRADE["results"]["matches"][0]["value"]]
    paths = (paths * 2)[: MAX_FOCUS + 2]
    box = ToolBox([FakeConnector(prefix="mcp:fakestreet", items={TRADE_LOC: TRADE})])
    out = asyncio.run(box.fetch(TRADE_LOC, focus=paths))
    ev = box.evidence_for(out, target_id="tgt_0123456789abcdef", purpose="x.", snapshot_id=None)
    assert f"Not kept (at most {MAX_FOCUS} parts a read" in ev.summary
    assert paths[-1] in ev.summary.split("Not kept")[1]
    assert ".." not in ev.summary.replace("...", "")  # one full stop after the purpose


# -- background ----------------------------------------------------------------------------------


def test_a_long_note_sharing_only_everyday_words_is_not_background() -> None:
    stop = _hyp(
        "The put's stock stop sits at 329.24, about 4% above the 316.33 entry spot, while the "
        "stock's daily bars over the prior weeks show high to low ranges that reach it.",
        "The stop may fire on ordinary daily noise, so the trade is cut out before its thesis "
        "can play out.",
        [Domain.DERIVATIVES, Domain.MICROSTRUCTURE_EXECUTION, Domain.PORTFOLIO_RISK],
    )
    bullets = _index().background(stop)
    assert not any("AM-settled" in b for b in bullets), bullets


def test_a_weak_runner_up_note_is_left_out() -> None:
    index = _index()
    for check_id in ("FIN-CR-001", "FIN-PS-006", "FIN-MO-010"):
        h = _hyp("x", "y", [Domain.CORE_REASONING], check_id=check_id)
        bullets = index.background(h)
        assert bullets
        assert len(bullets) <= 2, (check_id, bullets)


def test_a_long_note_is_cut_at_a_sentence_and_keeps_its_citation() -> None:
    note = "First sentence about a thing. " * 30 + "[@some-source-2026]"
    cut = clip_note(note, 600)
    assert len(cut) <= 600
    assert cut.endswith(". [@some-source-2026]")
    assert clip_note("Short note. [@x]", 600) == "Short note. [@x]"
    long_words = "word " * 200 + "[@y]"
    assert clip_note(long_words, 100).endswith("… [@y]")


def test_no_background_note_reaches_a_prompt_cut_through_its_citation() -> None:
    index = PackIndex(list(_index().packs))
    for _pack, check in index.for_domains(list(Domain)):
        h = _hyp("x", "y", [Domain.CORE_REASONING], check_id=str(_get(check, "id")))
        for b in index.background(h):
            assert len(b) <= 600
            assert b.count("[@") == b.count("]") or b.rstrip().endswith("]"), b


# -- the data a question may show ----------------------------------------------------------------


def test_a_record_read_again_is_listed_once_in_the_data_a_question_may_show() -> None:
    box = ToolBox([FakeConnector(prefix="mcp:fakestreet", items={TRADE_LOC: TRADE})])
    refs = [asyncio.run(box.fetch(TRADE_LOC)).call.ref for _ in range(6)]
    data = DataSources(fetched=dict(box.fetched), calcs={})
    listed = data.catalog(refs)
    assert len(listed) == 6
    assert "shape" in listed[0]
    assert all(e.get("same_data_as") == refs[0] and "shape" not in e for e in listed[1:])
    # A different record read after the repeats still gets its own shape.
    box2 = ToolBox([FakeConnector(prefix="mcp:fakestreet", items={"mcp:fakestreet/other": BARS})])
    other = asyncio.run(box2.fetch("mcp:fakestreet/other")).call.ref
    data = DataSources(fetched={**box.fetched, **box2.fetched})
    assert "shape" in data.catalog([*refs, other])[-1]
