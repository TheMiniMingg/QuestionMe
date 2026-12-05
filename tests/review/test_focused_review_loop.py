"""Regressions from the focused audit of the review loop and question pipeline (2026-12-04)."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any

from questionme.config.priorities import Priority
from questionme.memory.hooks import MemoryHooks
from questionme.review import prompts
from questionme.review.base import AnsweredBefore, ReviewContext
from questionme.review.budget import BudgetExhaustedError, BudgetMeter
from questionme.review.loop import LoopSettings
from questionme.review.packs import PackCheckGenerator, PackEvaluator, PackIndex
from questionme.review.quality import GateAction, QualityGate, output_numbers
from questionme.review.steps import (
    ModelHypothesisGenerator,
    parse_categories,
    question_categories,
    question_severity,
)
from questionme.schemas import (
    Domain,
    Evidence,
    Hypothesis,
    HypothesisStatus,
    Question,
    QuestionCategory,
    QuestionProvenance,
    ResponseKind,
    ReviewBudget,
    Severity,
    StopReason,
    Target,
    Verification,
    VerificationMethod,
)
from questionme.store import Store
from review.test_loop import (
    StubAsker,
    StubEvaluator,
    StubGenerator,
    StubInvestigator,
    engine_with,
    hyp,
    run,
)
from review.test_quality import _Sharpener, make_ctx, q, screen
from review_fakes import LOOKAHEAD, STALE_FEED, packs

import factories

# -- asking after a second look --------------------------------------------------------------


class PlanForA:
    """Self-answer check: only hypothesis "a" looks answerable by the tools."""

    def __init__(self) -> None:
        self.calls = 0

    async def plan(self, ctx: ReviewContext, hypothesis: Hypothesis, question: Question):
        self.calls += 1
        return "fetch it" if hypothesis.statement == "a" else None


class RecordingAsker(StubAsker):
    def __init__(self, fail_after: int | None = None) -> None:
        super().__init__()
        self.batches: list[list[str]] = []
        self.fail_after = fail_after

    async def ask(self, ctx: ReviewContext, hypotheses: Sequence[Hypothesis]) -> list[Question]:
        self.batches.append([h.statement for h in hypotheses])
        if self.fail_after is not None and self.calls >= self.fail_after:
            self.calls += 1
            raise BudgetExhaustedError(ctx.review.budget_used, ctx.review.budget)
        return await super().ask(ctx, hypotheses)


def _three(t: Target) -> list[Hypothesis]:
    return [hyp(t, "a"), hyp(t, "b"), hyp(t, "c")]


def test_a_refused_second_ask_keeps_the_first_pass_questions() -> None:
    """One question went back to investigation; the ask after the second look was refused
    by the budget. Before, every question the first pass wrote was thrown away with it."""
    asker = RecordingAsker(fail_after=1)
    with Store.open() as store:
        review = run(
            store,
            engine_with(
                generators=[StubGenerator([_three])],
                investigator=StubInvestigator({}),
                asker=asker,
                self_answer=PlanForA(),
            ),
        )
        texts = sorted(store.questions.require(i).text for i in review.question_ids)
        assert texts == ["What do you know about: b?", "What do you know about: c?"]


def test_the_second_pass_asks_only_about_what_went_back() -> None:
    asker = RecordingAsker()
    checker = PlanForA()
    with Store.open() as store:
        review = run(
            store,
            engine_with(
                generators=[StubGenerator([_three])],
                investigator=StubInvestigator({}),
                asker=asker,
                self_answer=checker,
            ),
        )
        assert asker.batches == [["a", "b", "c"], ["a"]]
        assert checker.calls == 4  # three on the first pass, "a" once more
        assert len(review.question_ids) == 3


# -- hypotheses: one iteration's generators, and room for open reasoning ---------------------


def _from_check(t: Target, n: int) -> Hypothesis:
    h = hyp(t, f"check {n}", Severity.CRITICAL)
    prov = QuestionProvenance(provider="questionme", model="pack-check", check_id=f"FIN-X-{n:03d}")
    return h.model_copy(update={"provenance": prov})


class SeeingGenerator:
    def __init__(self) -> None:
        self.saw: list[list[str]] = []

    async def propose(self, ctx: ReviewContext) -> list[Hypothesis]:
        self.saw.append([h.statement for h in ctx.hypotheses])
        if len(self.saw) == 1:
            return [hyp(ctx.target, f"own {i}", Severity.MEDIUM) for i in range(3)]
        return []


def test_open_reasoning_sees_this_iterations_pack_checks_and_keeps_a_share() -> None:
    packs_gen = StubGenerator([lambda t: [_from_check(t, n) for n in range(8)]])
    own = SeeingGenerator()
    with Store.open() as store:
        review = run(
            store,
            engine_with(generators=[packs_gen, own], investigator=StubInvestigator({})),
        )
        # The second generator was shown the pack checks proposed before it.
        assert own.saw[0] == [f"check {n}" for n in range(8)]
        first = [h for h in store.hypotheses.find(review_id=review.id) if h.iteration == 1]
        statements = {h.statement for h in first}
        # Before, all eight slots went to the (more severe, earlier) pack checks.
        assert {"own 0", "own 1", "own 2"} <= statements
        assert len(first) == LoopSettings().max_new_hypotheses_per_iteration


# -- coverage when the review stops before finishing -----------------------------------------


def test_a_domain_left_half_investigated_is_not_checked_clear() -> None:
    budget = ReviewBudget(max_tool_calls=2)
    meter = BudgetMeter(budget)
    gen = StubGenerator(
        [
            lambda t: [
                hyp(t, "first", Severity.HIGH, (Domain.QUANT_BACKTESTING,)),
                hyp(t, "second", Severity.MEDIUM, (Domain.QUANT_BACKTESTING,)),
                hyp(t, "third", Severity.LOW, (Domain.QUANT_BACKTESTING,)),
            ]
        ]
    )
    evaluator = StubEvaluator(lambda h, ev: (HypothesisStatus.REFUTED, [e.id for e in ev]))

    def checked(t: Target) -> list[Evidence]:
        return [
            Evidence(
                id=Evidence.make_id(),
                target_id=t.id,
                summary="tool says fine",
                verification=Verification(
                    method=VerificationMethod.TOOL, check_ref="tool:x", scope="x"
                ),
            )
        ]

    from review.test_loop import StubFramer

    with Store.open() as store:
        factories_domain = Domain.QUANT_BACKTESTING
        from review_fakes import pass_exams

        pass_exams(store, factories_domain)
        review = run(
            store,
            engine_with(
                framer=StubFramer(domains=[factories_domain]),
                generators=[gen],
                investigator=StubInvestigator({"first": checked, "second": checked}, meter=meter),
                evaluator=evaluator,
                meter=meter,
            ),
            budget=budget,
        )
        assert review.stop_reason is StopReason.BUDGET
        assert review.coverage is not None
        assert factories_domain not in review.coverage.checked_clear
        assert factories_domain in review.coverage.not_inspected


def _ctx_for(store: Store, domains: list[Domain]) -> ReviewContext:
    t = factories.target()
    store.targets.add(t)
    r = factories.review(t)
    return ReviewContext(review=r, target=t, domains=domains)


class _Selecting:
    """A select_checks model that picks only the look-ahead check."""

    def __init__(self, pick: list[str]) -> None:
        self.pick = pick
        self.offered: list[list[str]] = []

    async def structured(self, purpose: str, *, system: str, prompt: str, output: Any) -> Any:
        import re

        self.offered.append(re.findall(r'"id": "([A-Z]+-[A-Z]+-\d+)"', prompt))
        return output(check_ids=self.pick)


def test_checks_the_model_turned_down_are_not_offered_again_and_waiting_ones_count() -> None:
    index = PackIndex(packs())
    client = _Selecting([LOOKAHEAD.id])
    gen = PackCheckGenerator(index, client=client, max_checks=8)  # type: ignore[arg-type]
    with Store.open() as store:
        ctx = _ctx_for(store, [Domain.QUANT_BACKTESTING, Domain.DATA_SYSTEMS_INTEGRITY])
        first = asyncio.run(gen.propose(ctx))
        assert [h.provenance.check_id for h in first if h.provenance] == [LOOKAHEAD.id]
        assert STALE_FEED.id in gen.declined
        # Not accepted by the loop yet: still waiting, so its domain is not finished.
        assert gen.pending_domains(ctx) == {Domain.QUANT_BACKTESTING}
        ctx.hypotheses = list(first)
        assert gen.pending_domains(ctx) == set()
        assert asyncio.run(gen.propose(ctx)) == []
        assert len(client.offered) == 1  # the declined check was not put to the model again


def test_an_empty_pick_is_asked_again_rather_than_declining_everything() -> None:
    index = PackIndex(packs())
    client = _Selecting([])
    gen = PackCheckGenerator(index, client=client)  # type: ignore[arg-type]
    with Store.open() as store:
        ctx = _ctx_for(store, [Domain.QUANT_BACKTESTING, Domain.DATA_SYSTEMS_INTEGRITY])
        asyncio.run(gen.propose(ctx))
        asyncio.run(gen.propose(ctx))
        assert gen.declined == set()
        assert len(client.offered) == 2


# -- labels and severity --------------------------------------------------------------------


def test_categories_a_model_writes_become_labels() -> None:
    assert parse_categories(["Data integrity", "edge-case", "Logic flaws", "bogus"]) == [
        QuestionCategory.DATA_INTEGRITY,
        QuestionCategory.EDGE_CASE,
        QuestionCategory.LOGIC_FLAW,
    ]
    assert parse_categories(["data quality", "intent"]) == [
        QuestionCategory.DATA_INTEGRITY,
        QuestionCategory.MISSING_CONTEXT,
    ]


def test_every_question_gets_a_label_and_a_checks_label_comes_first() -> None:
    t = factories.target()
    h = factories.hypothesis(t)  # a hidden assumption
    assert question_categories(h, [], [], "substantive") == [QuestionCategory.ASSUMPTION]
    assert question_categories(h, [], [], "constructive") == [QuestionCategory.ALTERNATIVE]
    labels = question_categories(h, ["timing"], [QuestionCategory.LOGIC_FLAW], "substantive")
    assert labels == [QuestionCategory.LOGIC_FLAW, QuestionCategory.TIMING]
    assert "data_integrity" in prompts.ASK
    assert "edge_case" in prompts.ASK


def test_a_pack_checks_kind_labels_its_questions() -> None:
    index = PackIndex(packs())
    evaluator = PackEvaluator(index)
    t = factories.target()
    h = factories.hypothesis(t).model_copy(
        update={
            "provenance": QuestionProvenance(
                provider="questionme", model="pack-check", check_id=STALE_FEED.id
            )
        }
    )
    assert evaluator.check_categories(h) == [QuestionCategory.DATA_INTEGRITY]
    assert evaluator.check_categories(factories.hypothesis(t)) == []


def test_question_severity_follows_the_hypothesis_and_a_check_is_never_shown_lower() -> None:
    t = factories.target()
    own = factories.hypothesis(t)  # high
    assert question_severity(own, None) is Severity.HIGH
    assert question_severity(own, "low") is Severity.LOW
    check = own.model_copy(
        update={
            "stake_severity": Severity.CRITICAL,
            "provenance": QuestionProvenance(
                provider="questionme", model="pack-check", check_id="FIN-BT-001"
            ),
        }
    )
    assert question_severity(check, None) is Severity.CRITICAL
    assert question_severity(check, "medium") is Severity.CRITICAL


# -- what the user already answered ---------------------------------------------------------


def test_answered_questions_reach_the_hypothesis_step() -> None:
    from questionme.review.service import respond
    from questionme.schemas import Actor

    with Store.open() as store:
        t = factories.target()
        store.targets.add(t)
        earlier = factories.review(t)
        store.reviews.add(earlier)
        h = factories.hypothesis(t).model_copy(update={"review_id": earlier.id})
        store.hypotheses.add(h)
        base = factories.question(t, hypothesis_id=h.id).model_copy(
            update={"review_id": earlier.id}
        )
        up = base
        bad = base.model_copy(update={"id": Question.make_id(), "text": "Is it fine?"})
        still_open = base.model_copy(update={"id": Question.make_id(), "text": "Open one?"})
        for x in (up, bad, still_open):
            store.questions.add(x)
        respond(store, up.id, ResponseKind.THUMBS_UP, responder=Actor.user())
        respond(store, bad.id, ResponseKind.DISMISS, responder=Actor.user(), reason="too generic")
        now = factories.review(t)
        ctx = ReviewContext(review=now, target=t)
        MemoryHooks(store).after_frame(ctx)
        by_text = {a.text: a for a in ctx.answered_before}
        assert set(by_text) == {up.text, "Is it fine?"}  # the open one is carried instead
        assert by_text["Is it fine?"].reason == "too generic"
        assert by_text[up.text].status == "addressed_no_action"

        class Capture:
            prompt = ""

            async def structured(self, purpose: str, *, system: str, prompt: str, output: Any):
                Capture.prompt = prompt
                return output()

            def provenance(self, *a: Any, **k: Any) -> QuestionProvenance:
                return QuestionProvenance(provider="x", model="y")

        asyncio.run(ModelHypothesisGenerator(Capture()).propose(ctx))  # type: ignore[arg-type]
        assert "already answered in earlier reviews" in Capture.prompt
        assert "too generic" in Capture.prompt
        assert "Open one?" not in Capture.prompt
        assert "do not propose them again" in prompts.HYPOTHESIZE


def test_answered_before_is_a_plain_record() -> None:
    a = AnsweredBefore(text="x", status="dismissed", reason=None)
    assert a.changed is False


# -- specificity rewrites ---------------------------------------------------------------------


VAGUE = "Do several grade models in the pooled record hide weak ones?"


def _with_calc(ctx: ReviewContext, outputs: dict[str, Any]) -> tuple[Evidence, set[str]]:
    ev = Evidence(
        id=Evidence.make_id(),
        target_id=ctx.target.id,
        summary=f"Calculation grades.split outputs {outputs}",
        verification=Verification(
            method=VerificationMethod.SANDBOX, check_ref="calc:abc123", scope="grades"
        ),
    )
    ctx.evidence.append(ev)
    return ev, output_numbers(outputs)


def test_a_rewrite_a_later_gate_would_drop_is_refused_and_the_question_kept() -> None:
    ctx, h = make_ctx()
    sharpener = _Sharpener("Do the 9 grade models in the pooled record hide weak ones?")
    result = screen(ctx, [q(ctx, h, text=VAGUE)], sharpener=sharpener)
    [kept] = result.accepted
    assert kept.text == VAGUE
    refused = [s for s in result.log if s.gate is QualityGate.SPECIFICITY]
    assert refused[0].action is GateAction.FLAGGED
    assert "rewrite refused" in refused[0].reason


def test_a_count_from_a_cited_tested_calculation_may_be_named() -> None:
    ctx, h = make_ctx()
    ev, numbers = _with_calc(ctx, {"models": 9, "trades": 47, "share": 0.4213})
    text = "Do the 9 grade models behind 47 trades hide weak ones?"
    sharpener = _Sharpener(text)
    cand = q(ctx, h, text=VAGUE, evidence_ids=[ev.id])
    result = screen(ctx, [cand], sharpener=sharpener, calc_numbers=lambda refs: numbers)
    [kept] = result.accepted
    assert kept.text == text
    # Not cited, or from model-written code (left out by the loop): still dropped.
    plain = q(ctx, h, text=text)
    assert not screen(ctx, [plain], calc_numbers=lambda refs: numbers).accepted


def test_a_rewrite_that_names_a_priority_is_raised_one_step() -> None:
    ctx, h = make_ctx()
    ctx.hypotheses = [h.model_copy(update={"stake_severity": Severity.MEDIUM})]
    sharpener = _Sharpener("Do the sector-growth and iv-rule grade models change trade sizing?")
    data = Priority(name="Trades", keywords=["trade"], min_severity=Severity.CRITICAL)
    cand = q(ctx, h, text=VAGUE, severity=Severity.MEDIUM)
    result = screen(ctx, [cand], sharpener=sharpener, priorities=[data])
    [kept] = result.accepted
    assert kept.severity is Severity.HIGH
    assert kept.priorities == ["Trades"]


def test_screening_twice_never_raises_a_question_two_steps() -> None:
    """The first look names one priority and raises the question; the rewrite names
    another. Still one step in all (the user's rule, 2026-12-05)."""
    ctx, h = make_ctx()
    ctx.hypotheses = [h.model_copy(update={"stake_severity": Severity.LOW})]
    sharpener = _Sharpener("Do the sector-growth and iv-rule grade models change trade sizing?")
    fills = Priority(name="Fills", keywords=["fills", "grade"], min_severity=Severity.HIGH)
    trades = Priority(name="Trades", keywords=["trade"], min_severity=Severity.HIGH)
    cand = q(ctx, h, text=VAGUE + " Which fills?", severity=Severity.LOW)
    result = screen(ctx, [cand], sharpener=sharpener, priorities=[fills, trades])
    [kept] = result.accepted
    assert kept.severity is Severity.MEDIUM
    assert set(kept.priorities) >= {"Fills", "Trades"}


def test_a_question_whose_hypothesis_took_the_step_is_not_raised_again() -> None:
    """The loop raised the hypothesis one step; its question starts from that severity."""
    ctx, h = make_ctx()
    touched_h = h.model_copy(
        update={"stake_severity": Severity.MEDIUM, "statement": h.statement + " for each trade"}
    )
    ctx.hypotheses = [touched_h]
    trades = Priority(name="Trades", keywords=["trade"], min_severity=Severity.HIGH)
    cand = q(ctx, touched_h, text=VAGUE + " Which trade?", severity=Severity.MEDIUM)
    result = screen(ctx, [cand], priorities=[trades])
    [kept] = result.accepted
    assert kept.severity is Severity.MEDIUM
    assert kept.priorities == ["Trades"]


def test_output_numbers_cover_counts_and_shown_floats() -> None:
    assert {"47", "12345", "0.4213"} <= output_numbers({"a": 47, "b": 12345, "c": 0.42131})
    assert output_numbers({"flag": True, "name": "x", "nan": float("nan")}) == set()


def test_a_data_quality_check_outside_the_data_domain_counts_as_a_data_problem() -> None:
    """#47 pushes data problems by domain or by the data-integrity label; the label is what
    reaches a data-quality pack check in, say, backtesting."""
    from questionme.schedule.delivery import is_data_problem

    t = factories.target()
    h = factories.hypothesis(t)
    labels = question_categories(h, [], [QuestionCategory.DATA_INTEGRITY], "substantive")
    q_ = factories.question(t).model_copy(
        update={"categories": labels, "domains": [Domain.QUANT_BACKTESTING]}
    )
    assert is_data_problem(q_)
