"""The loop driver's rules, tested with stub components (no model at all)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence
from decimal import Decimal

from questionme.review.base import ReviewContext, Verdict
from questionme.review.budget import BudgetMeter
from questionme.review.gate import GateAssessment
from questionme.review.loop import ExamPolicy, LoopSettings, ReviewEngine, ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.tools import ToolBox
from questionme.schemas import (
    Actor,
    CheckedItem,
    Claim,
    ClaimKind,
    ClaimProvenance,
    Domain,
    Evidence,
    EvidenceStatus,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    Question,
    QuestionKind,
    QuestionProvenance,
    Review,
    ReviewBudget,
    ReviewStatus,
    Severity,
    SourceKind,
    SourceRef,
    StopReason,
    Target,
    TargetKind,
    Verification,
    VerificationMethod,
)
from questionme.store import Store
from review_fakes import pass_exams

PROV = QuestionProvenance(provider="stub", model="stub-1")


def sourced_claims(target: Target, *, intent: bool = True) -> list[Claim]:
    src = SourceRef(kind=SourceKind.FILE, locator="fake/README.md", excerpt="FAKE engine")
    claims = [
        Claim(
            id=Claim.make_id(),
            target_id=target.id,
            statement="Reads fake closes",
            kind=ClaimKind.OBSERVED_BEHAVIOUR,
            provenance=ClaimProvenance.SOURCED,
            sources=[src],
        )
    ]
    if intent:
        claims.append(
            Claim(
                id=Claim.make_id(),
                target_id=target.id,
                statement="Finds fake entries",
                kind=ClaimKind.DOCUMENTED_INTENT,
                provenance=ClaimProvenance.SOURCED,
                sources=[src],
            )
        )
    return claims


class StubFramer:
    def __init__(
        self,
        *,
        intent: bool = True,
        mapped: bool = True,
        domains: Sequence[Domain] = (Domain.CORE_REASONING,),
    ) -> None:
        self.intent, self.mapped, self.domains = intent, mapped, list(domains)

    async def frame(self, review: Review, target: Target) -> ReviewContext:
        claims = sourced_claims(target, intent=self.intent) if self.mapped else []
        return ReviewContext(review=review, target=target, claims=claims, domains=self.domains)


def hyp(
    target: Target,
    statement: str,
    severity: Severity = Severity.HIGH,
    domains: Sequence[Domain] = (Domain.CORE_REASONING,),
) -> Hypothesis:
    return Hypothesis(
        id=Hypothesis.make_id(),
        target_id=target.id,
        kind=HypothesisKind.HIDDEN_ASSUMPTION,
        statement=statement,
        stake="Something fake could go wrong",
        stake_severity=severity,
        domains=list(domains),
    )


class StubGenerator:
    def __init__(self, batches: list[Callable[[Target], list[Hypothesis]]]) -> None:
        self.batches = batches
        self.calls = 0

    async def propose(self, ctx: ReviewContext) -> list[Hypothesis]:
        self.calls += 1
        if self.batches:
            return self.batches.pop(0)(ctx.target)
        return []


def verified_evidence(target: Target, summary: str) -> Evidence:
    return Evidence(
        id=Evidence.make_id(),
        target_id=target.id,
        summary=summary,
        verification=Verification(
            method=VerificationMethod.TOOL, check_ref="tool:fake", scope="fake"
        ),
    )


def unverified_evidence(target: Target, summary: str) -> Evidence:
    return Evidence(
        id=Evidence.make_id(),
        target_id=target.id,
        summary=summary,
        status=EvidenceStatus.INSUFFICIENT,
    )


class StubInvestigator:
    """Returns evidence per hypothesis statement; charges one tool call to the meter."""

    def __init__(
        self, plan: dict[str, Callable[[Target], list[Evidence]]], meter: BudgetMeter | None = None
    ) -> None:
        self.plan = plan
        self.meter = meter
        self.order: list[str] = []

    async def investigate(self, ctx: ReviewContext, hypothesis: Hypothesis) -> list[Evidence]:
        if self.meter is not None:
            self.meter.charge_tool_call()
        self.order.append(hypothesis.statement)
        make = self.plan.get(hypothesis.statement)
        return make(ctx.target) if make else []


class StubEvaluator:
    def __init__(
        self, decide: Callable[[Hypothesis, Sequence[Evidence]], tuple[HypothesisStatus, list[str]]]
    ) -> None:
        self.decide = decide

    async def evaluate(
        self, ctx: ReviewContext, hypothesis: Hypothesis, evidence: Sequence[Evidence]
    ) -> Verdict:
        status, cited = self.decide(hypothesis, evidence)
        return Verdict(
            hypothesis_id=hypothesis.id,
            status=status,
            note=f"stub says {status}",
            evidence_ids=cited,
        )


def question_for(
    ctx: ReviewContext, h: Hypothesis, text: str | None = None, **kw: object
) -> Question:
    fields: dict[str, object] = {
        "id": Question.make_id(),
        "target_id": ctx.target.id,
        "hypothesis_id": h.id,
        "text": text or f"What do you know about: {h.statement}?",
        "why_it_matters": "It matters.",
        "what_would_resolve": "Your answer.",
        "severity": h.stake_severity,
        "domains": h.domains,
        "evidence_ids": h.evidence_ids,
        "hypothetical_premise": None if h.evidence_ids else "If it holds",
        "checked": [CheckedItem(what="looked")],
        "why_tools_cannot_answer": h.resolution_note or "stub",
        "provenance": PROV,
    }
    fields.update(kw)
    return Question.model_validate(fields)


class StubAsker:
    def __init__(
        self,
        extra: Callable[[ReviewContext], list[Question]] | None = None,
        text: Callable[[Hypothesis], str] | None = None,
    ) -> None:
        self.extra = extra
        self.text = text
        self.calls = 0

    async def ask(self, ctx: ReviewContext, hypotheses: Sequence[Hypothesis]) -> list[Question]:
        self.calls += 1
        qs = [question_for(ctx, h, self.text(h) if self.text else None) for h in hypotheses]
        return qs + (self.extra(ctx) if self.extra else [])


def run(
    store: Store,
    engine: ReviewEngine,
    *,
    budget: ReviewBudget | None = None,
    max_questions: int | None = None,
) -> Review:
    target = resolve_target(store, "fake/engine", kind=TargetKind.ENGINE)
    review = create_review(
        store, target, requested_by=Actor.user(), budget=budget, max_questions=max_questions
    )
    return asyncio.run(ReviewLoop(store, engine).run(review.id))


def engine_with(**kw: object) -> ReviewEngine:
    budget = kw.pop("budget", ReviewBudget())
    meter = kw.pop("meter", None) or BudgetMeter(budget)  # type: ignore[arg-type]
    fields: dict[str, object] = {
        "framer": StubFramer(),
        "generators": [StubGenerator([])],
        "investigator": StubInvestigator({}),
        "evaluator": StubEvaluator(lambda h, ev: (HypothesisStatus.UNRESOLVED, [])),
        "asker": StubAsker(),
        "meter": meter,
    }
    fields.update(kw)
    return ReviewEngine(**fields)  # type: ignore[arg-type]


# --------------------------------------------------------------------------------------


def test_settled_hypotheses_become_findings_never_questions() -> None:
    # A is low stake: once supported it is a finding only (a medium-or-more problem would
    # also get its judgement question, see the next test).
    gen = StubGenerator([lambda t: [hyp(t, "A is wrong", Severity.LOW), hyp(t, "B is wrong")]])
    inv = StubInvestigator(
        {
            "A is wrong": lambda t: [verified_evidence(t, "tool shows A")],
            "B is wrong": lambda t: [unverified_evidence(t, "model thinks B")],
        }
    )
    # The evaluator claims both are settled; only A cites tool-produced evidence.
    ev = StubEvaluator(lambda h, evs: (HypothesisStatus.SUPPORTED, [e.id for e in evs]))
    settled: list[str] = []

    def also_ask_settled(ctx: ReviewContext) -> list[Question]:
        done = [h for h in ctx.hypotheses if h.is_settled]
        settled.extend(h.id for h in done)
        return [question_for(ctx, h, "Asking about a settled one?") for h in done]

    with Store.open() as store:
        review = run(
            store,
            engine_with(
                generators=[gen], investigator=inv, evaluator=ev, asker=StubAsker(also_ask_settled)
            ),
        )
        assert review.status is ReviewStatus.DONE
        hyps = {h.statement: h for h in store.hypotheses.find(review_id=review.id)}
        assert hyps["A is wrong"].status is HypothesisStatus.SUPPORTED
        # B's "settled" verdict cited no tool evidence: investigated again, then unresolved.
        assert hyps["B is wrong"].status is HypothesisStatus.UNRESOLVED
        assert "did not cite evidence a tool produced" in (
            hyps["B is wrong"].resolution_note or ""
        ) or "could not settle" in (hyps["B is wrong"].resolution_note or "")
        findings = [store.findings.require(i) for i in review.finding_ids]
        assert [f.hypothesis_id for f in findings] == [hyps["A is wrong"].id]
        assert (
            store.evidence.require(findings[0].evidence_ids[0]).status is EvidenceStatus.SUPPORTED
        )
        questions = [store.questions.require(i) for i in review.question_ids]
        assert [q.hypothesis_id for q in questions] == [hyps["B is wrong"].id]
        assert settled
        assert all(q.hypothesis_id not in settled for q in questions)


def test_a_supported_problem_gets_its_judgement_question_not_whether_it_is_true() -> None:
    """A problem the tools established is a finding; at medium stake or more, the judgement
    it leaves (intended or not, what changes) is still asked. An unknown is not a problem,
    and a low-stake problem stays a finding only."""

    def unknown(t: Target) -> Hypothesis:
        h = hyp(t, "C is unknown")
        return h.model_copy(update={"kind": HypothesisKind.UNKNOWN})

    gen = StubGenerator(
        [lambda t: [hyp(t, "A is wrong"), hyp(t, "B is minor", Severity.LOW), unknown(t)]]
    )
    inv = StubInvestigator(
        {
            "A is wrong": lambda t: [verified_evidence(t, "tool shows A")],
            "B is minor": lambda t: [verified_evidence(t, "tool shows B")],
            "C is unknown": lambda t: [verified_evidence(t, "tool shows C")],
        }
    )
    ev = StubEvaluator(lambda h, evs: (HypothesisStatus.SUPPORTED, [e.id for e in evs]))

    def ask_the_others_too(ctx: ReviewContext) -> list[Question]:
        # The asker is handed A only; these try to ask the minor one and the unknown anyway.
        others = [h for h in ctx.hypotheses if h.statement != "A is wrong"]
        return [question_for(ctx, h, f"Is {h.statement} intended?") for h in others]

    with Store.open() as store:
        review = run(
            store,
            engine_with(
                generators=[gen],
                investigator=inv,
                evaluator=ev,
                asker=StubAsker(ask_the_others_too),
            ),
        )
        assert review.status is ReviewStatus.DONE
        hyps = {h.statement: h for h in store.hypotheses.find(review_id=review.id)}
        assert {h.status for h in hyps.values()} == {HypothesisStatus.SUPPORTED}
        findings = [store.findings.require(i) for i in review.finding_ids]
        assert {f.hypothesis_id for f in findings} == {h.id for h in hyps.values()}
        questions = [store.questions.require(i) for i in review.question_ids]
        assert [q.hypothesis_id for q in questions] == [hyps["A is wrong"].id]


def test_most_consequential_first_and_budget_stop_leaves_rest_open() -> None:
    budget = ReviewBudget(max_tool_calls=1)
    meter = BudgetMeter(budget)
    gen = StubGenerator(
        [lambda t: [hyp(t, "minor", Severity.LOW), hyp(t, "critical", Severity.CRITICAL)]]
    )
    inv = StubInvestigator({}, meter=meter)
    with Store.open() as store:
        review = run(
            store, engine_with(generators=[gen], investigator=inv, meter=meter), budget=budget
        )
        assert review.stop_reason is StopReason.BUDGET
        assert inv.order == ["critical"]
        hyps = {h.statement: h for h in store.hypotheses.find(review_id=review.id)}
        assert hyps["minor"].status is HypothesisStatus.OPEN
        # Only the investigated, unresolved one can be asked; the open one is never asked.
        qs = [store.questions.require(i) for i in review.question_ids]
        assert [q.hypothesis_id for q in qs] == [hyps["critical"].id]
        assert review.budget_used.tool_calls == 1


def test_stops_when_an_iteration_changes_nothing_material() -> None:
    gen = StubGenerator([lambda t: [hyp(t, "only one")]])
    with Store.open() as store:
        review = run(store, engine_with(generators=[gen]))
        assert review.stop_reason is StopReason.NO_MATERIAL_CHANGE
        iterations = store.review_iterations.find(review_id=review.id, order_by="number")
        assert [i.material_change for i in iterations] == [True, False]
        assert gen.calls == 2


def test_iteration_cap_is_a_budget_stop() -> None:
    counter = iter(range(100))
    gen = StubGenerator([(lambda t: [hyp(t, f"h{next(counter)}")]) for _ in range(10)])
    with Store.open() as store:
        review = run(store, engine_with(generators=[gen], settings=LoopSettings(max_iterations=3)))
        assert review.stop_reason is StopReason.BUDGET
        assert review.iterations == 3


def test_missing_intent_asks_one_clarifying_question_and_does_not_guess() -> None:
    gen = StubGenerator([lambda t: [hyp(t, "never proposed")]])
    with Store.open() as store:
        review = run(store, engine_with(framer=StubFramer(intent=False), generators=[gen]))
        assert review.status is ReviewStatus.DONE
        assert review.stop_reason is StopReason.NEEDS_CONTEXT
        assert gen.calls == 0
        assert review.iterations == 0
        (q,) = [store.questions.require(i) for i in review.question_ids]
        assert q.kind is QuestionKind.CLARIFYING
        assert store.targets.require(review.target_id).gate_state.value == "unknown"


def test_nothing_readable_is_unknown_too() -> None:
    with Store.open() as store:
        review = run(store, engine_with(framer=StubFramer(mapped=False)))
        assert review.stop_reason is StopReason.NEEDS_CONTEXT


class PlanOnce:
    def __init__(self) -> None:
        self.calls = 0

    async def plan(
        self, ctx: ReviewContext, hypothesis: Hypothesis, question: Question
    ) -> str | None:
        self.calls += 1
        return "fetch the fake config and read the setting"


def test_self_answerable_question_goes_back_to_investigation() -> None:
    gen = StubGenerator([lambda t: [hyp(t, "config unknown")]])
    inv = StubInvestigator({})
    checker = PlanOnce()
    with Store.open() as store:
        review = run(store, engine_with(generators=[gen], investigator=inv, self_answer=checker))
        # Investigated, sent back once by the self-answer check, investigated again.
        assert inv.order == ["config unknown", "config unknown"]
        assert checker.calls == 2
        (q,) = [store.questions.require(i) for i in review.question_ids]
        assert any("Tried after a self-answer check" in c.what for c in q.checked)


def test_self_answerable_question_kept_on_a_spent_budget_says_it_was_not_tried() -> None:
    budget = ReviewBudget(max_tool_calls=1)
    meter = BudgetMeter(budget)
    gen = StubGenerator([lambda t: [hyp(t, "config unknown")]])
    inv = StubInvestigator({}, meter=meter)
    with Store.open() as store:
        review = run(
            store,
            engine_with(generators=[gen], investigator=inv, meter=meter, self_answer=PlanOnce()),
            budget=budget,
        )
        assert review.stop_reason is StopReason.BUDGET
        assert inv.order == ["config unknown"]  # no second look: the budget was spent
        (q,) = [store.questions.require(i) for i in review.question_ids]
        notes = [c.what for c in q.checked]
        assert not any(n.startswith("Tried after") for n in notes)
        assert any(n.startswith("Not tried, the review's budget was spent") for n in notes)


def test_the_loop_leaves_budget_for_asking() -> None:
    """Spending the whole budget on investigation left no money for the ask call: the
    review ended with unresolved hypotheses and no question at all."""
    budget = ReviewBudget(max_cost_usd=Decimal("1.00"))
    meter = BudgetMeter(budget)

    class CostlyInvestigator(StubInvestigator):
        async def investigate(self, ctx: ReviewContext, hypothesis: Hypothesis) -> list[Evidence]:
            meter.ensure_model_available()
            meter.charge_cost(Decimal("0.45"))  # one investigation's model calls
            return await super().investigate(ctx, hypothesis)

    class MeteredAsker(StubAsker):
        async def ask(self, ctx: ReviewContext, hypotheses: Sequence[Hypothesis]) -> list[Question]:
            meter.ensure_model_available()  # the ask step is a model call too
            return await super().ask(ctx, hypotheses)

    gen = StubGenerator([lambda t: [hyp(t, f"issue {c}") for c in "abc"]])
    inv = CostlyInvestigator({})
    with Store.open() as store:
        review = run(
            store,
            engine_with(generators=[gen], investigator=inv, asker=MeteredAsker(), meter=meter),
            budget=budget,
        )
        assert review.stop_reason is StopReason.BUDGET
        assert len(inv.order) == 2  # the third would eat the share kept for asking
        assert len(review.question_ids) == 2
        assert review.budget_used.cost_usd <= budget.max_cost_usd


def test_a_spent_tool_call_allowance_does_not_block_writing_questions() -> None:
    meter = BudgetMeter(ReviewBudget(max_tool_calls=1))
    meter.charge_tool_call()
    assert meter.exhausted
    assert meter.loop_exhausted
    meter.ensure_model_available()  # a model call is not a tool call


def test_a_domain_never_reached_before_the_budget_ran_out_is_not_checked_clear() -> None:
    budget = ReviewBudget(max_tool_calls=1)
    meter = BudgetMeter(budget)
    gen = StubGenerator([lambda t: [hyp(t, "core issue")]])
    inv = StubInvestigator({}, meter=meter)
    with Store.open() as store:
        review = run(
            store,
            engine_with(
                framer=StubFramer(domains=[Domain.CORE_REASONING, Domain.DERIVATIVES]),
                generators=[gen],
                investigator=inv,
                meter=meter,
            ),
            budget=budget,
        )
        assert review.stop_reason is StopReason.BUDGET
        assert review.coverage is not None
        assert Domain.DERIVATIVES in review.coverage.not_inspected
        assert Domain.DERIVATIVES not in review.coverage.checked_clear


def test_domains_without_a_passed_exam_stay_off() -> None:
    gen = StubGenerator(
        [lambda t: [hyp(t, "deriv issue", domains=[Domain.DERIVATIVES]), hyp(t, "core issue")]]
    )
    with Store.open() as store:
        pass_exams(store, Domain.CORE_REASONING, model="stub-1")
        engine = engine_with(
            framer=StubFramer(domains=[Domain.CORE_REASONING, Domain.DERIVATIVES]),
            generators=[gen],
            exam_policy=ExamPolicy(store, "mock", "stub-1"),
        )
        review = run(store, engine)
        qs = [store.questions.require(i) for i in review.question_ids]
        assert all(Domain.DERIVATIVES not in q.domains for q in qs)
        assert review.coverage is not None
        assert Domain.DERIVATIVES in review.coverage.not_inspected
        assert Domain.CORE_REASONING in review.coverage.questioned


def test_question_numbers_must_come_from_calculations() -> None:
    gen = StubGenerator([lambda t: [hyp(t, "edge is noise")]])
    asker = StubAsker(text=lambda h: "Is a Sharpe of 2.7 over 14 trades real?")
    with Store.open() as store:
        review = run(store, engine_with(generators=[gen], asker=asker))
        assert review.question_ids == []
        hyp_row = store.hypotheses.find(review_id=review.id)[0]
        assert hyp_row.status is HypothesisStatus.UNRESOLVED  # still recorded, just not asked


def test_attention_budget_limits_questions() -> None:
    gen = StubGenerator([lambda t: [hyp(t, f"issue {c}") for c in "abcdefghij"]])
    with Store.open() as store:
        review = run(store, engine_with(generators=[gen]), max_questions=3)
        assert len(review.question_ids) == 3


def test_cancel_stops_the_loop() -> None:
    import threading

    event = threading.Event()
    event.set()
    with Store.open() as store:
        review = run(store, engine_with(cancel_event=event))
        assert review.status is ReviewStatus.CANCELLED
        assert review.stop_reason is StopReason.USER_CANCELLED


def test_a_failing_component_fails_the_review_with_a_reason() -> None:
    class Broken:
        async def frame(self, review: Review, target: Target) -> ReviewContext:
            raise RuntimeError("fake connector down")

    with Store.open() as store:
        review = run(store, engine_with(framer=Broken()))
        assert review.status is ReviewStatus.FAILED
        assert "fake connector down" in (review.error or "")


def test_cost_budget_is_enforced_before_model_calls() -> None:
    meter = BudgetMeter(ReviewBudget(max_cost_usd=Decimal("0.01")))
    meter.charge_cost(Decimal("0.02"))
    assert meter.exhausted


def test_toolbox_refuses_write_capable_connectors() -> None:
    import pytest

    from questionme.review.tools import UnsafeConnectorError
    from review_fakes import WritingConnector

    with pytest.raises(UnsafeConnectorError):
        ToolBox([WritingConnector(prefix="x", items={})])


def test_gate_assessment_holds_for_disputed_claims() -> None:
    from questionme.review.gate import assess
    from questionme.schemas import ClaimStatus

    t = Target.create(TargetKind.ENGINE, "fake/x")
    review = Review(id=Review.make_id(), target_id=t.id, requested_by=Actor.user())
    claims = sourced_claims(t)
    claims[0] = claims[0].model_copy(update={"status": ClaimStatus.DISPUTED})
    gate: GateAssessment = assess(ReviewContext(review=review, target=t, claims=claims))
    assert gate.state.value == "disputed"
    assert gate.holds_loop
    assert not gate.allows(QuestionKind.SUBSTANTIVE)
    assert gate.allows(QuestionKind.CLARIFYING)


# -- regressions found by the PR audit ---------------------------------------------------


def test_reinvestigated_hypothesis_left_open_is_still_asked() -> None:
    calls = {"n": 0}

    def second_look(t: Target) -> list[Evidence]:
        calls["n"] += 1
        return [verified_evidence(t, "partial config")] if calls["n"] > 1 else []

    def decide(h: Hypothesis, ev: Sequence[Evidence]) -> tuple[HypothesisStatus, list[str]]:
        # The second look finds something, but not enough to settle it.
        return (HypothesisStatus.OPEN if ev else HypothesisStatus.UNRESOLVED), []

    gen = StubGenerator([lambda t: [hyp(t, "config unknown")]])
    inv = StubInvestigator({"config unknown": second_look})
    with Store.open() as store:
        review = run(
            store,
            engine_with(
                generators=[gen],
                investigator=inv,
                evaluator=StubEvaluator(decide),
                self_answer=PlanOnce(),
            ),
        )
        assert inv.order == ["config unknown", "config unknown"]
        (row,) = store.hypotheses.find(review_id=review.id)
        assert row.status is HypothesisStatus.UNRESOLVED
        assert len(review.question_ids) == 1


def test_an_iteration_cap_stop_survives_the_second_look() -> None:
    counter = iter(range(100))
    gen = StubGenerator([(lambda t: [hyp(t, f"h{next(counter)}")]) for _ in range(10)])

    def decide(h: Hypothesis, ev: Sequence[Evidence]) -> tuple[HypothesisStatus, list[str]]:
        return (HypothesisStatus.OPEN if ev else HypothesisStatus.UNRESOLVED), []

    looked: set[str] = set()

    def second_look(statement: str) -> Callable[[Target], list[Evidence]]:
        def make(t: Target) -> list[Evidence]:
            if statement in looked:  # the self-answer pass finds something, not enough
                return [verified_evidence(t, "partial")]
            looked.add(statement)
            return []

        return make

    inv = StubInvestigator({f"h{i}": second_look(f"h{i}") for i in range(10)})
    with Store.open() as store:
        review = run(
            store,
            engine_with(
                generators=[gen],
                investigator=inv,
                evaluator=StubEvaluator(decide),
                self_answer=PlanOnce(),
                settings=LoopSettings(max_iterations=2),
            ),
        )
        assert review.iterations == 3  # the cap, then one second look
        assert review.stop_reason is StopReason.BUDGET


def test_failed_tool_calls_are_not_new_evidence() -> None:
    gen = StubGenerator([lambda t: [hyp(t, "unreadable")]])
    inv = StubInvestigator({"unreadable": lambda t: [unverified_evidence(t, "call failed")]})
    evaluator = StubEvaluator(lambda h, ev: (HypothesisStatus.OPEN, []))
    with Store.open() as store:
        review = run(store, engine_with(generators=[gen], investigator=inv, evaluator=evaluator))
        (row,) = store.hypotheses.find(review_id=review.id)
        assert inv.order == ["unreadable"]  # not a second costly pass
        assert row.status is HypothesisStatus.UNRESOLVED
        assert "no tool could gather more evidence" in (row.resolution_note or "")


def test_confirmed_problem_is_never_listed_as_checked_clear() -> None:
    gen = StubGenerator([lambda t: [hyp(t, "deriv bug", domains=[Domain.DERIVATIVES])]])
    inv = StubInvestigator({"deriv bug": lambda t: [verified_evidence(t, "bug seen")]})
    evaluator = StubEvaluator(lambda h, ev: (HypothesisStatus.SUPPORTED, [e.id for e in ev]))
    with Store.open() as store:
        review = run(
            store,
            engine_with(
                framer=StubFramer(domains=[Domain.CORE_REASONING, Domain.DERIVATIVES]),
                generators=[gen],
                investigator=inv,
                evaluator=evaluator,
            ),
        )
        # A finding, and (high stake) the judgement it leaves for the user as a question.
        assert len(review.finding_ids) == 1
        assert len(review.question_ids) == 1
        assert review.coverage is not None
        assert Domain.DERIVATIVES in review.coverage.questioned
        assert Domain.DERIVATIVES not in review.coverage.checked_clear


def test_exam_counts_dated_snapshots_but_not_other_models() -> None:
    from questionme.review.loop import is_version_of

    assert is_version_of("stub-1", "stub-1")
    assert is_version_of("stub-1-20261203", "stub-1")
    assert is_version_of("stub-1@20261203", "stub-1")
    assert not is_version_of("stub-1-1-20261203", "stub-1")
    assert not is_version_of("stub-1-mini", "stub-1")
    # OpenAI names its snapshots with a dashed date: asking for `gpt-4o` is answered by
    # `gpt-4o-2024-08-06`, and that exam must count for the configured `gpt-4o`.
    assert is_version_of("gpt-6.2-sol-2026-11-20", "gpt-6.2-sol")
    assert not is_version_of("gpt-6.2-sol-mini-2026-11-20", "gpt-6.2-sol")
    assert not is_version_of("gpt-6.2-sol-2026-11", "gpt-6.2-sol")
    with Store.open() as store:
        pass_exams(store, Domain.DERIVATIVES, model="stub-1-1-20261203")
        assert not ExamPolicy(store, "mock", "stub-1").passed(Domain.DERIVATIVES)
        pass_exams(store, Domain.DERIVATIVES, model="stub-1-20261203")
        assert ExamPolicy(store, "mock", "stub-1").passed(Domain.DERIVATIVES)


def test_undocumented_intent_guess_does_not_make_the_gate_ready() -> None:
    from questionme.review.gate import assess
    from questionme.schemas import GateState

    target = Target.create(TargetKind.ENGINE, "fake/engine", "Fake")
    review = Review(id=Review.make_id(), target_id=target.id, requested_by=Actor.user())
    claims = sourced_claims(target, intent=False)
    claims.append(
        Claim(
            id=Claim.make_id(),
            target_id=target.id,
            statement="Probably finds entries",
            kind=ClaimKind.DOCUMENTED_INTENT,
            provenance=ClaimProvenance.INFERRED,
        )
    )
    ctx = ReviewContext(review=review, target=target, claims=claims)
    gate = assess(ctx)
    assert gate.state is GateState.PARTIAL
    assert any("intent is inferred" in r for r in gate.reasons)
