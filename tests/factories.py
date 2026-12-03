"""Fake records for tests. Generated data only; nothing here is real."""

from __future__ import annotations

from decimal import Decimal

from questionme.schemas import (
    Actor,
    ActorKind,
    ChangeProposal,
    CheckedItem,
    Claim,
    ClaimKind,
    ClaimProvenance,
    CostRecord,
    Coverage,
    Decision,
    DecisionKind,
    Delivery,
    DeliveryKind,
    Domain,
    Evidence,
    EvidenceStatus,
    ExamResult,
    Figure,
    Finding,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    JobRun,
    JobRunStatus,
    Problem,
    ProposalKind,
    Question,
    QuestionCategory,
    QuestionProvenance,
    Record,
    Response,
    ResponseKind,
    Review,
    ReviewIteration,
    Severity,
    Snapshot,
    SnapshotItem,
    SourceKind,
    SourceRef,
    Target,
    TargetKind,
    Verification,
    VerificationMethod,
    content_hash,
)


def source(locator: str = "examples/fake_journal.csv") -> SourceRef:
    return SourceRef(kind=SourceKind.FILE, locator=locator, excerpt="FAKE row 1")


def target(locator: str = "/tmp/fake-engine") -> Target:
    return Target.create(TargetKind.ENGINE, locator, "Fake engine", declared_intent="test it")


def snapshot(t: Target) -> Snapshot:
    return Snapshot(
        id=Snapshot.make_id(),
        target_id=t.id,
        version_label="abc123",
        items=[SnapshotItem(locator="engine.py", content_hash=content_hash("x = 1"))],
        sources=[source()],
    )


def decision(t: Target) -> Decision:
    return Decision(
        id=Decision.make_id(),
        target_id=t.id,
        kind=DecisionKind.TRADE_OPEN,
        summary="Buy FAKE calls",
        decided_by=Actor.user(),
        instrument="FAKE 2027-01-15 100C",
    )


def review(t: Target) -> Review:
    return Review(
        id=Review.make_id(),
        target_id=t.id,
        requested_by=Actor(kind=ActorKind.ASSISTANT, name="claude-code"),
        coverage=Coverage(questioned=[Domain.DERIVATIVES], not_inspected=[Domain.VALUATION]),
    )


def review_iteration(r: Review, *, material: bool = True) -> ReviewIteration:
    return ReviewIteration(
        id=ReviewIteration.make_id(), review_id=r.id, number=1, material_change=material
    )


def hypothesis(
    t: Target,
    status: HypothesisStatus = HypothesisStatus.UNRESOLVED,
    evidence_ids: list[str] | None = None,
) -> Hypothesis:
    return Hypothesis(
        id=Hypothesis.make_id(),
        target_id=t.id,
        kind=HypothesisKind.HIDDEN_ASSUMPTION,
        statement="Inputs are assumed available at decision time",
        stake="Backtest returns would be overstated",
        stake_severity=Severity.HIGH,
        status=status,
        evidence_ids=evidence_ids or [],
        resolution_note=(
            "No availability timestamps exist in the fake data"
            if status is HypothesisStatus.UNRESOLVED
            else None
        ),
    )


def finding(t: Target, h: Hypothesis, evidence_id: str) -> Finding:
    return Finding(
        id=Finding.make_id(),
        target_id=t.id,
        hypothesis_id=h.id,
        outcome=HypothesisStatus.REFUTED,
        summary="Checked: inputs are timestamped before each decision",
        evidence_ids=[evidence_id],
    )


def claim(t: Target) -> Claim:
    return Claim(
        id=Claim.make_id(),
        target_id=t.id,
        statement="The engine reads closing prices",
        kind=ClaimKind.OBSERVED_BEHAVIOUR,
        provenance=ClaimProvenance.SOURCED,
        sources=[source("engine.py")],
    )


def evidence(t: Target) -> Evidence:
    return Evidence(
        id=Evidence.make_id(),
        target_id=t.id,
        summary="Fill prices recomputed",
        status=EvidenceStatus.SUPPORTED,
        verification=Verification(
            method=VerificationMethod.SANDBOX, check_ref="calc:0123abcd", scope="all fake fills"
        ),
    )


def question(
    t: Target, evidence_ids: list[str] | None = None, hypothesis_id: str | None = None
) -> Question:
    return Question(
        id=Question.make_id(),
        target_id=t.id,
        hypothesis_id=hypothesis_id or Hypothesis.make_id(),
        text="How is each input shown to have been available before the decision?",
        why_it_matters="Look-ahead bias inflates backtest results.",
        what_would_resolve="A reproducible timing test.",
        categories=[QuestionCategory.TIMING],
        domains=[Domain.QUANT_BACKTESTING],
        severity=Severity.HIGH,
        hypothetical_premise=None if evidence_ids else "If inputs lack availability timestamps",
        evidence_ids=evidence_ids or [],
        figures=[Figure(label="fill gap", value="-18%", calc_ref="calc:0123abcd")],
        checked=[CheckedItem(what="Searched the fake repo for availability timestamps")],
        why_tools_cannot_answer="Only the author knows when the vendor published each input.",
        provenance=QuestionProvenance(
            provider="mock",
            model="mock-1",
            pack_refs=["quant_backtesting@0.1.0"],
            check_id="FIN-BT-001",
        ),
    )


def response(
    q: Question, kind: ResponseKind = ResponseKind.THUMBS_UP, *, user: bool = True
) -> Response:
    return Response(
        id=Response.make_id(),
        question_id=q.id,
        kind=kind,
        responder=Actor.user() if user else Actor(kind=ActorKind.ASSISTANT, name="claude"),
    )


def problem(t: Target, q: Question | None = None) -> Problem:
    return Problem(
        id=Problem.make_id(),
        title="FAKE fills came in far below the model price",
        target_id=t.id,
        reported_by=Actor.user(),
        earlier_question_id=q.id if q else None,
        linked_by=Actor.user() if q else None,
    )


def exam_result() -> ExamResult:
    return ExamResult(
        id=ExamResult.make_id(),
        domain=Domain.DERIVATIVES,
        pack_ref="derivatives@0.1.0",
        provider="mock",
        model="mock-1",
        seed=7,
        items_total=10,
        items_correct=9,
        pass_threshold=0.8,
        passed=True,
    )


def cost_record() -> CostRecord:
    return CostRecord(
        id=CostRecord.make_id(),
        provider="mock",
        model="mock-1",
        purpose="generate",
        input_tokens=1000,
        output_tokens=200,
        cost_usd=Decimal("0.004200"),
    )


def job_run(job: str = "morning_digest") -> JobRun:
    from datetime import UTC, datetime

    return JobRun.for_slot(
        job,
        datetime(2026, 12, 3, 13, 15, tzinfo=UTC),
        status=JobRunStatus.DONE,
        started_at=datetime(2026, 12, 3, 13, 16, tzinfo=UTC),
        finished_at=datetime(2026, 12, 3, 13, 17, tzinfo=UTC),
        summary="FAKE digest with 3 questions",
    )


def delivery(run: JobRun | None = None) -> Delivery:
    return Delivery(
        id=Delivery.make_id(),
        kind=DeliveryKind.DIGEST,
        title="FAKE morning digest",
        job_run_id=run.id if run else None,
        max_questions=5,
    )


def proposal() -> ChangeProposal:
    return ChangeProposal(
        id=ChangeProposal.make_id(),
        report_month="2026-12",
        kind=ProposalKind.CHECK_WEIGHT,
        subject="FIN-BT-001",
        change={"weight": 0.5},
        rationale="FAKE: most of its questions were dismissed as bad",
        evidence={"asked": 10, "dismissed": 7},
        domains=[Domain.QUANT_BACKTESTING],
    )


def one_of_each() -> list[Record]:
    """One valid record of every persisted type, parents first."""
    t = target()
    e = evidence(t)
    h = hypothesis(t)
    settled = hypothesis(t, HypothesisStatus.REFUTED, [e.id])
    q = question(t, [e.id], h.id)
    rv = review(t)
    return [
        t,
        snapshot(t),
        decision(t),
        rv,
        review_iteration(rv),
        claim(t),
        e,
        h,
        settled,
        finding(t, settled, e.id),
        q,
        response(q),
        problem(t, q),
        exam_result(),
        cost_record(),
        run := job_run(),
        delivery(run),
        proposal(),
    ]
