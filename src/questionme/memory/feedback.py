"""What the user's own responses do beyond changing a question's status.

``schemas.response.apply_response`` moves the status and quality signal. This module adds
the effects that need the store, and runs only for the user's own responses (an assistant's
proposal changes nothing until the user accepts it):

* **Thumbs down** (addressed, needs work) opens a follow-up question that tracks the work,
  linked by ``follow_up_of``. One open follow-up per question; tapping thumbs down again
  does not pile up more.
* **An answer, or a note on a thumbs up or down**, becomes a claim confirmed by the user, so
  the next review of the target starts from what the user said (answers become evidence for
  the next loop, as context, never as verification). A revised answer supersedes the claim
  of the response it revises.
* **Dismiss** stays the user's call, but a critical, evidence-backed question is never
  silenced by it: the result says so, and the question can still reopen if the target
  changes materially (see :mod:`questionme.memory.reopen`).
* **No tap ever touches evidence.** Nothing here reads or writes an Evidence record.
"""

from __future__ import annotations

import contextlib
from dataclasses import dataclass, field

from questionme.i18n import current as current_language
from questionme.i18n import tr_in
from questionme.schemas import (
    CheckedItem,
    Claim,
    ClaimKind,
    ClaimProvenance,
    ClaimStatus,
    Question,
    QuestionKind,
    QuestionStatus,
    Response,
    ResponseKind,
    Severity,
    SourceKind,
    SourceRef,
    utcnow,
)
from questionme.store import Store, VersionConflictError

#: Response kinds whose note becomes a user-confirmed claim.
NOTE_TO_CLAIM = frozenset({ResponseKind.ANSWER, ResponseKind.THUMBS_UP, ResponseKind.THUMBS_DOWN})


@dataclass
class FeedbackEffects:
    follow_up: Question | None = None
    claim: Claim | None = None
    notices: list[str] = field(default_factory=list)


def response_locator(response_id: str) -> str:
    return f"response:{response_id}"


def after_response(store: Store, question: Question, response: Response) -> FeedbackEffects:
    """Effects of a user's response that ``apply_response`` already applied to ``question``.

    Call inside the same transaction that stored the response, with the updated question.
    """
    effects = FeedbackEffects()
    if response.is_proposal:
        return effects
    if response.kind is ResponseKind.THUMBS_DOWN:
        effects.follow_up = open_follow_up(store, question, response)
    if response.note and response.kind in NOTE_TO_CLAIM:
        effects.claim = answer_claim(store, question, response)
    if response.kind is ResponseKind.DISMISS and is_critical_and_backed(store, question):
        effects.notices.append(
            "Recorded as dismissed. This question is critical and backed by verified "
            "evidence, so a Dismiss cannot silence it: it comes back if the target changes "
            "materially."
        )
    return effects


def is_critical_and_backed(store: Store, question: Question) -> bool:
    if question.severity is not Severity.CRITICAL or question.hypothetical_premise is not None:
        return False
    for eid in question.evidence_ids:
        ev = store.evidence.get(eid)
        if ev is not None and ev.verification is not None:
            return True
    return False


def _question_language(store: Store) -> str:
    """The language new questions are written in, from the settings beside the database."""
    from questionme.config.settings import load_settings

    try:
        return load_settings(store.path.parent).display.questions_in()
    except Exception:  # unreadable settings: the language strings are shown in now
        return current_language()


def open_follow_up(store: Store, question: Question, response: Response) -> Question | None:
    """The question's open follow-up, created if there is none yet."""
    for existing in store.questions.find(follow_up_of=question.id):
        if existing.status in (QuestionStatus.OPEN, QuestionStatus.DEFERRED):
            return existing
    when = response.created_at.date().isoformat()
    lang = _question_language(store)  # written once, in the language questions are written in
    why = tr_in(
        lang,
        "You marked this as addressed, needs work on {when}: {text}",
        when=when,
        text=question.text,
    )
    # Named in the text itself, so the follow-up reads on its own in a list of questions.
    original = " ".join(question.text.split())
    if len(original) > 600:
        original = original[:597].rstrip() + "..."
    if response.note:
        why += tr_in(lang, " Your note: {note}", note=response.note)
    follow = Question(
        id=Question.make_id(),
        target_id=question.target_id,
        review_id=None,
        snapshot_id=question.snapshot_id,
        hypothesis_id=question.hypothesis_id,
        kind=question.kind,
        text=tr_in(
            lang,
            'What is the fix for "{original}", and what will show that it worked?',
            original=original,
        ),
        why_it_matters=why[:2000],
        what_would_resolve=question.what_would_resolve,
        categories=list(question.categories),
        domains=list(question.domains),
        severity=question.severity,
        hypothetical_premise=question.hypothetical_premise,
        evidence_ids=list(question.evidence_ids),
        claim_ids=list(question.claim_ids),
        figures=list(question.figures),
        checked=[
            *question.checked,
            CheckedItem(
                what=tr_in(
                    lang, "You marked the original question as needing work on {when}", when=when
                ),
                ref=response.id,
            ),
        ][:20],
        why_tools_cannot_answer=tr_in(
            lang,
            "Only you know what fix is planned. QuestionMe rechecks the target once it changes.",
        ),
        provenance=question.provenance,
        follow_up_of=question.id,
        fingerprint=f"{question.fingerprint}:follow-up"[:200] if question.fingerprint else None,
    )
    return store.questions.add(follow)


def is_intent_question(question: Question) -> bool:
    """True for the clarifying question the understanding gate asks when nothing says what
    the target is for (its reason is listed under what was checked)."""
    from questionme.review.gate import NO_INTENT

    return question.kind is QuestionKind.CLARIFYING and any(
        NO_INTENT in c.what for c in question.checked
    )


def answer_claim(store: Store, question: Question, response: Response) -> Claim:
    """The user's answer or note as a claim they confirmed (context for the next review).

    An answer to the gate's "what is this for" question is the user declaring the target's
    intent, so it is kept as declared intent: the next review can then start, instead of
    asking the same clarifying question again.
    """
    note = response.note or ""
    intent = response.kind is ResponseKind.ANSWER and is_intent_question(question)
    statement = note if intent else f"Asked {question.text!r}, the user said: {note}"
    supersedes: str | None = None
    if response.revision_of:
        for old in store.claims.find(target_id=question.target_id, status=ClaimStatus.ACTIVE):
            if any(s.locator == response_locator(response.revision_of) for s in old.sources):
                supersedes = old.id
                with contextlib.suppress(VersionConflictError):
                    store.claims.update(old.model_copy(update={"status": ClaimStatus.SUPERSEDED}))
                break
    claim = Claim(
        id=Claim.make_id(),
        target_id=question.target_id,
        snapshot_id=question.snapshot_id,
        statement=statement[:4000],
        kind=ClaimKind.DECLARED_INTENT if intent else ClaimKind.FACT,
        provenance=ClaimProvenance.CONFIRMED,
        confirmed_by=response.responder,
        sources=[
            SourceRef(
                kind=SourceKind.USER,
                locator=response_locator(response.id),
                title=f"answer to {question.id}",
                excerpt=note[:4000],
                retrieved_at=utcnow(),
                untrusted=False,
            )
        ],
        supersedes=supersedes,
    )
    return store.claims.add(claim)
