"""Regressions for what the W9 PR audit found in memory and responses."""

from __future__ import annotations

import pytest

from questionme.memory.hooks import MemoryHooks, MemoryPlan, Placed
from questionme.memory.problems import ProblemError, link_problem, log_problem
from questionme.memory.reopen import Action, Decision
from questionme.memory.similarity import question_similarity
from questionme.review.base import ReviewContext
from questionme.schemas import (
    Actor,
    EvidenceStatus,
    HypothesisStatus,
    QuestionProvenance,
    Snapshot,
    SnapshotItem,
    SourceKind,
    SourceRef,
    content_hash,
)
from questionme.store import Store

from factories import evidence, finding, hypothesis, question, review, target

ME = Actor.user("me")


def _no_check(q):
    return q.model_copy(
        update={"provenance": QuestionProvenance(provider="mock", model="m", check_id=None)}
    )


def test_the_same_words_are_the_same_question_whatever_the_hypotheses() -> None:
    from questionme.schemas import HypothesisKind

    t = target()
    a, b = _no_check(question(t)), _no_check(question(t))
    ha = hypothesis(t)
    hb = hypothesis(t).model_copy(
        update={"statement": "Something else entirely", "kind": HypothesisKind.FAILURE_MODE}
    )
    assert question_similarity(a, b, ha, hb) == 1.0


def test_a_second_lookalike_is_asked_not_dropped() -> None:
    """Two candidates resemble one earlier question: one carries it, the other is asked."""
    with Store.open() as store:
        t = store.targets.add(target())
        h = store.hypotheses.add(hypothesis(t))
        earlier = store.questions.add(
            question(t, hypothesis_id=h.id).model_copy(update={"fingerprint": "chk:FIN-BT-001"})
        )
        ctx = ReviewContext(review=store.reviews.add(review(t)), target=t)
        one = question(t).model_copy(update={"text": earlier.text})
        two = question(t).model_copy(update={"text": earlier.text + " Which inputs?"})
        plan = MemoryHooks(store).dedupe(ctx, [one, two])
        assert [p.decision.action for p in plan.placed] == [Action.CARRY]
        assert [q.id for q in plan.kept] == [two.id]


def test_a_reopen_the_budget_held_is_not_applied() -> None:
    t = target()
    shown, held = question(t), question(t)
    plan = MemoryPlan(
        placed=[
            Placed(shown, Decision(Action.REOPEN, "worse", question(t))),
            Placed(held, Decision(Action.REOPEN, "worse", question(t))),
            Placed(question(t), Decision(Action.CARRY, "open", question(t))),
        ]
    )
    assert {q.id for q in plan.reopening()} == {shown.id, held.id}
    plan.hold_reopens({shown.id})
    assert [p.candidate.id for p in plan.with_action(Action.REOPEN)] == [shown.id]
    assert len(plan.with_action(Action.CARRY)) == 1


def test_a_problem_cannot_link_a_question_about_another_target() -> None:
    with Store.open() as store:
        mine = store.targets.add(target())
        other = store.targets.add(target("/tmp/other-engine"))
        h = store.hypotheses.add(hypothesis(other))
        q = store.questions.add(question(other, hypothesis_id=h.id))
        with pytest.raises(ProblemError, match="different target"):
            log_problem(
                store, "Fills were off", reported_by=ME, target_id=mine.id, earlier_question_id=q.id
            )
        p = log_problem(store, "Fills were off", reported_by=ME, target_id=mine.id)
        with pytest.raises(ProblemError, match="different target"):
            link_problem(store, p.id, by=ME, question_id=q.id)


def test_resuming_after_a_change_reinvestigates_what_went_stale() -> None:
    """Stale propagation runs before resume, so a stale verdict is not carried over."""
    with Store.open() as store:
        t = store.targets.add(target())

        def snap(body: str) -> Snapshot:
            return store.snapshots.add(
                Snapshot(
                    id=Snapshot.make_id(),
                    target_id=t.id,
                    items=[SnapshotItem(locator="feed.json", content_hash=content_hash(body))],
                )
            )

        old_snap = snap("a")
        cited = evidence(t).model_copy(
            update={
                "snapshot_id": old_snap.id,
                "sources": [SourceRef(kind=SourceKind.FILE, locator="feed.json")],
            }
        )
        e = store.evidence.add(cited)
        interrupted = store.reviews.add(review(t))
        settled = store.hypotheses.add(
            hypothesis(t, HypothesisStatus.REFUTED, [e.id]).model_copy(
                update={"review_id": interrupted.id}
            )
        )
        store.findings.add(
            finding(t, settled, e.id).model_copy(update={"review_id": interrupted.id})
        )
        resumed = store.reviews.add(review(t).model_copy(update={"resumed_from": interrupted.id}))
        ctx = ReviewContext(review=resumed, target=t, snapshot=snap("b"))
        MemoryHooks(store).after_frame(ctx)

        assert store.evidence.require(e.id).status is EvidenceStatus.STALE
        assert ctx.evidence == []
        (copied,) = ctx.hypotheses
        assert copied.status is HypothesisStatus.OPEN
        assert copied.evidence_ids == []
        assert ctx.findings == []
