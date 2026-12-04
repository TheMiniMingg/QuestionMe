"""Logging problems the user hit, and linking each to the earlier question that named it.

This is how QuestionMe is judged: did a question come before the problem? When a problem is
logged, QuestionMe suggests earlier questions that may have named it (by word overlap, asked
before the problem surfaced). Only the user decides the link, or that no question named it.
A link proposed by an assistant through the MCP server is stored as a proposal until the
user accepts it, the same rule as for taps.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from questionme.i18n import tr
from questionme.memory.similarity import content_words, jaccard
from questionme.schemas import (
    Actor,
    Domain,
    Problem,
    Question,
    Severity,
    utcnow,
)
from questionme.store import Store, VersionConflictError

#: Smallest word overlap for an earlier question to be suggested.
SUGGEST_MIN = 0.12
MAX_SUGGESTIONS = 5


class ProblemError(ValueError):
    pass


def suggest_questions(
    store: Store,
    text: str,
    *,
    target_id: str | None = None,
    before: datetime | None = None,
    limit: int = MAX_SUGGESTIONS,
) -> list[tuple[Question, float]]:
    """Earlier questions most like ``text``, best first, asked before ``before``."""
    words = content_words(text)
    filters: dict[str, object] = {}
    if target_id:
        filters["target_id"] = target_id
    scored: list[tuple[Question, float]] = []
    for q in store.questions.find(**filters):  # pyright: ignore[reportArgumentType]
        if before is not None and q.created_at > before:
            continue
        basis = " ".join([q.text, q.why_it_matters, q.hypothetical_premise or ""])
        score = jaccard(words, content_words(basis))
        if score >= SUGGEST_MIN:
            scored.append((q, round(score, 3)))
    scored.sort(key=lambda pair: (-pair[1], -pair[0].created_at.timestamp()))
    return scored[:limit]


def _check_question(
    store: Store, question_id: str, occurred_at: datetime, target_id: str | None = None
) -> Question:
    q = store.questions.get(question_id)
    if q is None:
        raise ProblemError(tr("no question {id}", id=question_id))
    if target_id and q.target_id != target_id:
        raise ProblemError(
            tr(
                "{id} is about a different target than this problem, so it cannot have named it",
                id=question_id,
            )
        )
    if q.created_at > occurred_at:
        raise ProblemError(
            tr(
                "{id} was asked after the problem surfaced, so it did not name it first",
                id=question_id,
            )
        )
    return q


def log_problem(
    store: Store,
    title: str,
    *,
    reported_by: Actor,
    description: str | None = None,
    target_id: str | None = None,
    decision_id: str | None = None,
    occurred_at: datetime | None = None,
    severity: Severity = Severity.MEDIUM,
    domains: Sequence[Domain] = (),
    tags: Sequence[str] = (),
    earlier_question_id: str | None = None,
    no_earlier_question: bool = False,
) -> Problem:
    """Record a problem. A link from anyone but the user is kept as a proposal."""
    occurred = occurred_at or utcnow()
    if occurred > utcnow():
        raise ProblemError(tr("a problem cannot surface in the future"))
    if target_id and store.targets.get(target_id) is None:
        raise ProblemError(tr("no target {ref}", ref=target_id))
    if decision_id and store.decisions.get(decision_id) is None:
        raise ProblemError(tr("no decision {id}", id=decision_id))
    if no_earlier_question and not reported_by.is_user:
        raise ProblemError(tr("only the user can say that no earlier question named a problem"))
    if earlier_question_id:
        q = _check_question(store, earlier_question_id, occurred, target_id)
        target_id = target_id or q.target_id
    suggestions = suggest_questions(
        store, f"{title} {description or ''}", target_id=target_id, before=occurred
    )
    problem = Problem(
        id=Problem.make_id(),
        title=title,
        description=description,
        target_id=target_id,
        decision_id=decision_id,
        occurred_at=occurred,
        severity=severity,
        domains=list(domains),
        tags=list(tags),
        reported_by=reported_by,
        earlier_question_id=earlier_question_id,
        linked_by=reported_by if (earlier_question_id or no_earlier_question) else None,
        no_earlier_question=no_earlier_question,
        suggested_question_ids=[q.id for q, _ in suggestions],
    )
    return store.problems.add(problem)


def link_problem(
    store: Store,
    problem_id: str,
    *,
    by: Actor,
    question_id: str | None = None,
    none_named_it: bool = False,
) -> Problem:
    """Set which earlier question named a problem, or that none did.

    Only the user can make a link that counts; anyone else's is kept as a proposal and
    never overwrites a link the user made.
    """
    if (question_id is None) == (not none_named_it):
        raise ProblemError(tr("give the question that named it, or say none did"))
    if none_named_it and not by.is_user:
        raise ProblemError(tr("only the user can say that no earlier question named a problem"))
    for _ in range(5):
        problem = store.problems.get(problem_id)
        if problem is None:
            raise ProblemError(tr("no problem {id}", id=problem_id))
        if not by.is_user and problem.link_decided:
            raise ProblemError(tr("the user already decided this link; it can only change it"))
        if question_id is not None:
            _check_question(store, question_id, problem.occurred_at, problem.target_id)
        updated = problem.model_copy(
            update={
                "earlier_question_id": question_id,
                "no_earlier_question": none_named_it,
                "linked_by": by,
                "updated_at": utcnow(),
            }
        )
        try:
            return store.problems.update(Problem.model_validate(updated.model_dump()))
        except VersionConflictError:
            continue
    raise VersionConflictError(f"problem {problem_id} kept changing")


def accept_link(store: Store, problem_id: str, *, user: Actor) -> Problem:
    """The user accepts the link an assistant proposed."""
    if not user.is_user:
        raise ProblemError(tr("only the user can accept a proposed link"))
    problem = store.problems.get(problem_id)
    if problem is None:
        raise ProblemError(tr("no problem {id}", id=problem_id))
    if problem.earlier_question_id is None:
        raise ProblemError(tr("{id} has no proposed link to accept", id=problem_id))
    if problem.link_confirmed:
        return problem
    return link_problem(store, problem_id, by=user, question_id=problem.earlier_question_id)


def lead_time_days(store: Store, problem: Problem) -> float | None:
    """Days between the confirmed earlier question and the problem, if it was caught."""
    if not problem.link_confirmed or problem.earlier_question_id is None:
        return None
    q = store.questions.get(problem.earlier_question_id)
    if q is None:
        return None
    return round((problem.occurred_at - q.created_at).total_seconds() / 86400, 2)
