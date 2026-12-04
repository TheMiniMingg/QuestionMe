"""Responses and their memory effects: follow-ups, answers as context, no tap verifies."""

from __future__ import annotations

import pytest

from questionme.review import service
from questionme.schemas import (
    Actor,
    ActorKind,
    ClaimProvenance,
    ClaimStatus,
    Evidence,
    QuestionStatus,
    ResponseKind,
    Severity,
)
from questionme.store import Store

from factories import evidence, hypothesis, question, target

CLAUDE = Actor(kind=ActorKind.ASSISTANT, name="claude-code")
ME = Actor.user("me")


def stored(store: Store, *, severity: Severity = Severity.HIGH, backed: bool = False):
    t = store.targets.get(target().id) or store.targets.add(target())
    ev = store.evidence.add(evidence(t)) if backed else None
    h = store.hypotheses.add(hypothesis(t))
    q = question(t, [ev.id] if ev else None, h.id).model_copy(update={"severity": severity})
    return store.questions.add(q), ev


def test_thumbs_down_opens_one_follow_up_that_tracks_the_work() -> None:
    with Store.open() as store:
        q, _ = stored(store)
        result = service.respond(
            store, q.id, ResponseKind.THUMBS_DOWN, responder=ME, note="fix the fill model"
        )
        assert result.question.status is QuestionStatus.ADDRESSED_NEEDS_WORK
        follow = result.follow_up
        assert follow is not None
        assert follow.follow_up_of == q.id
        assert follow.status is QuestionStatus.OPEN
        assert follow.hypothesis_id == q.hypothesis_id
        assert "fix the fill model" in follow.why_it_matters
        assert follow.checked[-1].ref == result.response.id
        # Tapping it again does not pile up follow-ups.
        again = service.respond(store, q.id, ResponseKind.THUMBS_DOWN, responder=ME)
        assert again.follow_up is not None
        assert again.follow_up.id == follow.id
        assert store.questions.count(follow_up_of=q.id) == 1
        # The follow-up is a question like any other: thumbs up closes it.
        done = service.respond(store, follow.id, ResponseKind.THUMBS_UP, responder=ME)
        assert done.question.status is QuestionStatus.ADDRESSED_NO_ACTION
        # A new thumbs down after the follow-up closed opens a fresh one.
        third = service.respond(store, q.id, ResponseKind.THUMBS_DOWN, responder=ME)
        assert third.follow_up is not None
        assert third.follow_up.id != follow.id


def test_an_assistant_thumbs_down_is_a_proposal_with_no_follow_up() -> None:
    with Store.open() as store:
        q, _ = stored(store)
        result = service.respond(store, q.id, ResponseKind.THUMBS_DOWN, responder=CLAUDE)
        assert not result.applied
        assert result.follow_up is None
        assert store.questions.count(follow_up_of=q.id) == 0
        accepted = service.accept_proposal(store, result.response.id, user=ME)
        assert accepted.follow_up is not None


def test_answers_and_notes_become_user_confirmed_context() -> None:
    with Store.open() as store:
        q, _ = stored(store)
        first = service.respond(
            store, q.id, ResponseKind.ANSWER, responder=ME, note="Vendor publishes at 18:00 ET"
        )
        assert first.claim_id is not None
        claim = store.claims.require(first.claim_id)
        assert claim.provenance is ClaimProvenance.CONFIRMED
        assert claim.confirmed_by is not None
        assert claim.confirmed_by.is_user
        assert claim.sources[0].untrusted is False
        assert "18:00 ET" in claim.statement
        # A revised answer supersedes the claim of the answer it revises.
        second = service.respond(
            store,
            q.id,
            ResponseKind.ANSWER,
            responder=ME,
            note="Vendor publishes at 19:00 ET",
            revision_of=first.response.id,
        )
        assert second.claim_id is not None
        assert store.claims.require(claim.id).status is ClaimStatus.SUPERSEDED
        assert store.claims.require(second.claim_id).supersedes == claim.id
        # An assistant's answer is a proposal: no claim.
        proposal = service.respond(store, q.id, ResponseKind.ANSWER, responder=CLAUDE, note="x")
        assert proposal.claim_id is None


def test_dismiss_cannot_silence_a_critical_evidence_backed_question() -> None:
    with Store.open() as store:
        q, _ = stored(store, severity=Severity.CRITICAL, backed=True)
        result = service.respond(
            store, q.id, ResponseKind.DISMISS, responder=ME, reason="I don't care"
        )
        assert result.question.status is QuestionStatus.DISMISSED
        assert result.notices
        assert "cannot silence" in result.notices[0]
        plain, _ = stored(store, severity=Severity.HIGH)
        assert not service.respond(store, plain.id, ResponseKind.DISMISS, responder=ME).notices


@pytest.mark.parametrize("kind", list(ResponseKind))
@pytest.mark.parametrize("who", [ME, CLAUDE])
def test_no_tap_ever_marks_evidence(kind: ResponseKind, who: Actor) -> None:
    """Roadmap step 4 exit: no tap ever marks evidence as supported (or changes it)."""
    with Store.open() as store:
        t = store.targets.add(target())
        unchecked = store.evidence.add(
            Evidence(id=Evidence.make_id(), target_id=t.id, summary="FAKE unchecked")
        )
        h = store.hypotheses.add(hypothesis(t))
        q = store.questions.add(question(t, [unchecked.id], h.id))
        before = [e.model_dump() for e in store.evidence.find()]
        note = "FAKE note" if kind is ResponseKind.ANSWER else None
        service.respond(store, q.id, kind, responder=who, note=note)
        assert [e.model_dump() for e in store.evidence.find()] == before


def test_a_follow_up_is_written_in_the_language_questions_are_written_in() -> None:
    """The follow-up is a question QuestionMe writes itself, so it follows the question
    language setting, whatever language the response came in through (Claude's is English)."""
    from questionme.config.display import DisplaySettings, save_display
    from questionme.i18n import tr_in

    save_display(DisplaySettings(question_language="zh-CN"))
    with Store.open() as store:
        q, _ = stored(store)
        result = service.respond(store, q.id, ResponseKind.THUMBS_DOWN, responder=ME, note="n")
    follow = result.follow_up
    assert follow is not None
    original = " ".join(q.text.split())
    template = 'What is the fix for "{original}", and what will show that it worked?'
    assert follow.text == tr_in("zh-CN", template, original=original)
    when = result.response.created_at.date().isoformat()
    marked = tr_in("zh-CN", "You marked this as addressed, needs work on {when}: {text}",
                   when=when, text=q.text)  # fmt: skip
    assert follow.why_it_matters.startswith(marked)
    assert follow.why_tools_cannot_answer == tr_in(
        "zh-CN",
        "Only you know what fix is planned. QuestionMe rechecks the target once it changes.",
    )
