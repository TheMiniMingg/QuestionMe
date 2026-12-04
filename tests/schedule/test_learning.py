"""The monthly learning report: proposals only, applied after the user approves and exams pass."""

from __future__ import annotations

from datetime import datetime

import pytest

from questionme.review.attention import select as attention_select
from questionme.schedule.builtin import LEARNING_REPORT
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.delivery import NullNotifier
from questionme.schedule.learning import (
    LearningError,
    apply_approved,
    decide,
    propose,
    render_report,
    revert,
)
from questionme.schedule.overrides import load_overrides
from questionme.schedule.runner import tick
from questionme.schedule.settings import ScheduleSettings
from questionme.schemas import (
    Actor,
    ActorKind,
    DeliveryKind,
    DeliveryStatus,
    Domain,
    ProposalKind,
    ProposalStatus,
    Question,
    Response,
    ResponseKind,
    Severity,
)
from questionme.store import Store
from review_fakes import EXACT_MODEL, pass_exams

import factories

MONTH = "2026-11"
IN_MONTH = datetime(2026, 11, 12, 15, tzinfo=MARKET_TZ)
USER = Actor.user("fake-user")


def ask(
    store: Store,
    check_id: str = "FIN-BT-001",
    n: int = 6,
    dismissed: int = 5,
    good: int = 0,
    severity: Severity = Severity.HIGH,
) -> list[Question]:
    target = store.targets.add(factories.target(f"/tmp/fake-{check_id}"))
    out = []
    for i in range(n):
        h = store.hypotheses.add(factories.hypothesis(target))
        q = factories.question(target, hypothesis_id=h.id)
        q = q.model_copy(
            update={
                "created_at": IN_MONTH,
                "severity": severity,
                "provenance": q.provenance.model_copy(update={"check_id": check_id}),
            }
        )
        store.questions.add(q)
        out.append(q)
        kind = (
            ResponseKind.DISMISS
            if i < dismissed
            else ResponseKind.GOOD_QUESTION
            if i < dismissed + good
            else ResponseKind.THUMBS_UP
        )
        store.responses.add(
            Response(
                id=Response.make_id(),
                question_id=q.id,
                kind=kind,
                responder=USER,
                reason="not relevant to options" if kind is ResponseKind.DISMISS else None,
            )
        )
    return out


def test_a_check_mostly_dismissed_is_proposed_for_switching_off() -> None:
    with Store.open() as store:
        ask(store, "FIN-BT-001", n=6, dismissed=5)
        ask(store, "FIN-BT-002", n=6, dismissed=0, good=3)
        ask(store, "FIN-BT-003", n=2, dismissed=2)  # too few answers to judge
        proposals = propose(store, MONTH, min_questions=5)
        by_subject = {p.subject: p for p in proposals}
        assert by_subject["FIN-BT-001"].kind is ProposalKind.DISABLE_CHECK
        assert by_subject["FIN-BT-001"].evidence["dismissed"] == 5
        assert by_subject["FIN-BT-001"].domains == [Domain.QUANT_BACKTESTING]
        assert by_subject["FIN-BT-002"].change == {"weight": 1.5}
        assert "FIN-BT-003" not in by_subject
        assert all(p.status is ProposalStatus.PROPOSED for p in proposals)
        report = render_report(store, MONTH, proposals)
        assert "FIN-BT-001" in report
        # Nothing changes until the user decides.
        assert load_overrides().checks == {}


def test_making_the_report_again_replaces_the_open_proposals() -> None:
    with Store.open() as store:
        ask(store)
        (first,) = propose(store, MONTH)
        (second,) = propose(store, MONTH)
        assert store.proposals.require(first.id).status is ProposalStatus.SUPERSEDED
        assert store.proposals.require(second.id).status is ProposalStatus.PROPOSED


def test_only_the_user_decides() -> None:
    with Store.open() as store:
        ask(store)
        (p,) = propose(store, MONTH)
        for actor in (
            Actor(kind=ActorKind.ASSISTANT, name="claude"),
            Actor(kind=ActorKind.SCHEDULER, name="questionme-scheduler"),
        ):
            with pytest.raises(LearningError, match="only the user"):
                decide(store, p.id, user=actor, approve=True)
        rejected = decide(store, p.id, user=USER, approve=False, note="keep it")
        assert rejected.status is ProposalStatus.REJECTED
        with pytest.raises(LearningError, match="not proposed"):
            decide(store, p.id, user=USER, approve=True)
        assert apply_approved(store, provider="mock", model=EXACT_MODEL) == []


def test_an_approved_change_waits_for_exams_then_applies_and_can_be_reverted() -> None:
    with Store.open() as store:
        qs = ask(store)
        (p,) = propose(store, MONTH)
        decide(store, p.id, user=USER, approve=True)
        (blocked,) = apply_approved(store, provider="mock", model=EXACT_MODEL)
        assert blocked.status is ProposalStatus.BLOCKED
        assert "quant_backtesting" in (blocked.note or "")
        # The command it names takes that exam even if the topic is on (a pack id).
        assert "`questionme exams run backtesting`" in (blocked.note or "")
        assert load_overrides().checks == {}

        pass_exams(store, Domain.QUANT_BACKTESTING)
        (applied,) = apply_approved(store, provider="mock", model=EXACT_MODEL)
        assert applied.status is ProposalStatus.APPLIED
        assert applied.exam_result_ids
        assert load_overrides().disabled(qs[0])

        # Reviews now hold back that check's questions, but never a critical, backed one.
        review = factories.review(store.targets.require(qs[0].target_id))
        shown, held = attention_select(review, qs[:2])
        assert shown == []
        assert len(held) == 2
        ev = store.evidence.add(factories.evidence(store.targets.require(qs[0].target_id)))
        critical = qs[0].model_copy(
            update={
                "severity": Severity.CRITICAL,
                "evidence_ids": [ev.id],
                "hypothetical_premise": None,
            }
        )
        shown, _ = attention_select(review, [critical])
        assert shown == [critical]

        with pytest.raises(LearningError, match="only the user"):
            revert(store, p.id, user=Actor(kind=ActorKind.ASSISTANT, name="claude"))
        reverted = revert(store, p.id, user=USER)
        assert reverted.status is ProposalStatus.SUPERSEDED
        assert not load_overrides().disabled(qs[0])


def test_exams_on_another_model_do_not_count() -> None:
    with Store.open() as store:
        ask(store)
        (p,) = propose(store, MONTH)
        decide(store, p.id, user=USER, approve=True)
        pass_exams(store, Domain.QUANT_BACKTESTING, model="other-model-1")
        (blocked,) = apply_approved(store, provider="mock", model=EXACT_MODEL)
        assert blocked.status is ProposalStatus.BLOCKED


def test_the_monthly_job_sends_a_report_and_changes_nothing() -> None:
    notifier = NullNotifier()
    with Store.open() as store:
        ask(store)
        now = datetime(2026, 12, 1, 18, 5, tzinfo=MARKET_TZ)
        tick(
            store,
            now=now,
            settings=ScheduleSettings(),
            jobs=[LEARNING_REPORT],
            fetcher=None,
            notifier=notifier,
            launcher=lambda rid: None,
        )
        (dlv,) = store.deliveries.find(kind=DeliveryKind.REPORT.value)
        assert dlv.status is DeliveryStatus.SENT
        assert dlv.title.endswith("2026-11")
        (p,) = store.proposals.find()
        assert p.status is ProposalStatus.PROPOSED
        assert load_overrides().checks == {}
        assert notifier.sent


# --------------------------------------------------------------------------------------
# Regressions from the PR audit
# --------------------------------------------------------------------------------------


def test_a_question_dismissed_twice_counts_once() -> None:
    with Store.open() as store:
        qs = ask(store, n=5, dismissed=2)
        for q in qs[:2]:
            store.responses.add(
                Response(
                    id=Response.make_id(),
                    question_id=q.id,
                    kind=ResponseKind.DISMISS,
                    responder=USER,
                )
            )
        proposals = propose(store, MONTH, min_questions=5)
        assert all(p.kind is not ProposalKind.DISABLE_CHECK for p in proposals)


def test_a_proposal_without_domains_still_needs_a_passing_exam() -> None:
    from questionme.schemas import ChangeProposal

    with Store.open() as store:
        p = store.proposals.add(
            ChangeProposal(
                id=ChangeProposal.make_id(),
                report_month=MONTH,
                kind=ProposalKind.DISABLE_CHECK,
                subject="FIN-XX-009",
                change={"disabled": True},
                rationale="fake",
                domains=[],
            )
        )
        decide(store, p.id, user=USER, approve=True)
        (blocked,) = apply_approved(store, provider="mock", model=EXACT_MODEL)
        assert blocked.status is ProposalStatus.BLOCKED
        pass_exams(store, Domain.CORE_REASONING)
        (applied,) = apply_approved(store, provider="mock", model=EXACT_MODEL)
        assert applied.status is ProposalStatus.APPLIED


def test_reverting_one_of_two_changes_to_a_check_keeps_the_other() -> None:
    from questionme.schemas import ChangeProposal

    with Store.open() as store:
        pass_exams(store, Domain.QUANT_BACKTESTING)
        made = []
        for kind, change in (
            (ProposalKind.DISABLE_CHECK, {"disabled": True}),
            (ProposalKind.CHECK_WEIGHT, {"weight": 0.5}),
        ):
            p = store.proposals.add(
                ChangeProposal(
                    id=ChangeProposal.make_id(),
                    report_month=MONTH,
                    kind=kind,
                    subject="FIN-BT-001",
                    change=change,
                    rationale="fake",
                    domains=[Domain.QUANT_BACKTESTING],
                )
            )
            decide(store, p.id, user=USER, approve=True)
            apply_approved(store, provider="mock", model=EXACT_MODEL)
            made.append(p)
        disable, weight = made
        revert(store, disable.id, user=USER)
        check = load_overrides().checks["FIN-BT-001"]
        assert not check.disabled
        assert check.weight == 0.5
        revert(store, weight.id, user=USER)
        assert "FIN-BT-001" not in load_overrides().checks
