"""How the user answered before shapes how the next questions are written.

Dedup and the reopen rules decide *whether* a concern is asked again. This module feeds the
steps that *write* questions (ask, the sharpen rewrite and the clarifier) with what the
user's own responses say about how they want them written:

* **What you told QuestionMe about this target**: your answers and notes (claims you
  confirmed), newest first, so a question builds on them instead of asking again.
* **Questions you valued**: ones you marked "!", tagged "changed my decision", or marked
  thumbs down (addressed, needs work: the question found something to fix). On this target
  their wording is shown; across all targets only their shape is, as counts (which kinds,
  which formats, how many showed numbers, which labels), so nothing read for another target
  reaches this review's prompts.
* **Why you dismissed questions**: your own reasons, from any target, with the question
  when it was about this target. A dismissal you later reversed (reopened) does not count.

Only the user's own responses count; an assistant's proposal teaches nothing. Follow-up
questions QuestionMe opened itself are left out. Code chooses and counts everything here.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence

from questionme.memory.measures import CHANGED_MY_DECISION
from questionme.review.base import DismissNote, ValuedQuestion, ValuedShape, WritingNotes
from questionme.schemas import (
    Claim,
    ClaimProvenance,
    ClaimStatus,
    QualitySignal,
    Question,
    QuestionStatus,
    ResponseKind,
)
from questionme.store import Store

#: How many of the user's most recent responses are read (newest first).
RESPONSES_READ = 400
ANSWERS_SHOWN = 12
VALUED_SHOWN = 5
DISMISSALS_SHOWN = 8


def writing_notes(
    store: Store,
    target_id: str,
    claims: Sequence[Claim],
    *,
    keep: Callable[[Question], bool] | None = None,
) -> WritingNotes:
    """What the user's own answers and taps say about writing questions for ``target_id``.

    ``keep`` leaves out the text of questions whose content may not reach this review's
    model (a source policy on what they were built from); they still count in the shape."""
    answers = sorted(
        (
            c
            for c in claims
            if c.provenance is ClaimProvenance.CONFIRMED and c.status is ClaimStatus.ACTIVE
        ),
        key=lambda c: c.created_at,
        reverse=True,
    )
    responses = store.responses.find(
        responder_kind="user", order_by="created_at", descending=True, limit=RESPONSES_READ
    )
    changed = {r.question_id for r in responses if CHANGED_MY_DECISION in r.tags}
    questions: dict[str, Question | None] = {}

    def question(qid: str) -> Question | None:
        if qid not in questions:
            q = store.questions.get(qid)
            questions[qid] = q if q is not None and q.follow_up_of is None else None
        return questions[qid]

    shown: dict[str, bool] = {}

    def show(q: Question) -> bool:
        """Whether this question's text may be shown (other targets' never are)."""
        if q.target_id != target_id:
            return False
        if q.id not in shown:
            shown[q.id] = keep is None or keep(q)
        return shown[q.id]

    valued: list[tuple[Question, list[str]]] = []
    dismissed: list[DismissNote] = []
    seen_reasons: set[str] = set()
    seen: set[str] = set()
    dismissals_read: set[str] = set()
    for r in responses:
        q = question(r.question_id)
        if q is None:
            continue
        if r.kind is ResponseKind.DISMISS and q.id not in dismissals_read:
            dismissals_read.add(q.id)  # only the newest dismissal of a question counts
            key = " ".join((r.reason or "").lower().split())
            if (
                key
                and key not in seen_reasons
                and q.status is QuestionStatus.DISMISSED
                and len(dismissed) < DISMISSALS_SHOWN
            ):
                seen_reasons.add(key)
                dismissed.append(
                    DismissNote(
                        reason=(r.reason or "")[:500],
                        question=q.text if show(q) else None,
                    )
                )
        if q.id in seen:
            continue
        seen.add(q.id)
        because = _valued_because(q, changed)
        if because:
            valued.append((q, because))

    here: list[ValuedQuestion] = []
    for q, because in valued:
        if len(here) < VALUED_SHOWN and show(q):
            here.append(
                ValuedQuestion(text=q.text, why_it_matters=q.why_it_matters[:600], because=because)
            )
    return WritingNotes(
        your_answers=[c.statement[:600] for c in answers[:ANSWERS_SHOWN]],
        valued_here=here,
        valued_shape=_shape([q for q, _ in valued]),
        dismissed_because=dismissed,
    )


def _valued_because(q: Question, changed: set[str]) -> list[str]:
    because: list[str] = []
    if q.quality is QualitySignal.GOOD:
        because.append("marked !")
    if q.id in changed:
        because.append("changed my decision")
    if q.status is QuestionStatus.ADDRESSED_NEEDS_WORK:
        because.append("found something that needed work")
    return because


def _shape(valued: Sequence[Question]) -> ValuedShape:
    kinds: Counter[str] = Counter(q.kind.value for q in valued)
    formats: Counter[str] = Counter(
        q.presentation.format if q.presentation is not None else "text" for q in valued
    )
    categories: Counter[str] = Counter(c.value for q in valued for c in q.categories)
    return ValuedShape(
        count=len(valued),
        kinds=dict(kinds.most_common()),
        formats=dict(formats.most_common()),
        with_figures=sum(1 for q in valued if q.figures),
        categories=dict(categories.most_common(5)),
    )
