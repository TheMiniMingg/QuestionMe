"""Resuming reviews a stopped process left behind.

When the MCP server, a CLI worker or the computer stops in the middle of a review, the
review is marked failed (``jobs.runner.recover_interrupted``). Its work is not thrown away:
a new review of the same target is queued with ``resumed_from`` pointing at it, and when
that review runs, memory picks up the interrupted review's hypotheses, evidence and findings
(:meth:`questionme.memory.hooks.MemoryHooks.after_frame`). A review is resumed once; if the
resumed one is interrupted too, it is left failed for the user to start again.

The resumed review gets what is left of the interrupted one's dollar budget, not a fresh
one, so a review that stops and resumes still spends no more than its cap. One with nothing
left is not resumed.
"""

from __future__ import annotations

from decimal import Decimal

from questionme.schemas import Review, ReviewBudget, ReviewStatus
from questionme.store import Store


def spent_by(store: Store, review_id: str) -> Decimal:
    """What a review's model calls cost, from its cost records."""
    row = store.fetchone(
        "SELECT COALESCE(SUM(cost_micros), 0) FROM cost_records WHERE review_id = ?",
        (review_id,),
    )
    return Decimal(int(row[0]) if row else 0) / Decimal(1_000_000)


def remaining_budget(store: Store, review: Review) -> ReviewBudget | None:
    """``review``'s budget less what it has already spent, or ``None`` when nothing is left
    (a review resumed from it could not make a single model call)."""
    left = review.budget.max_cost_usd - spent_by(store, review.id)
    if left <= 0:
        return None
    return review.budget.model_copy(update={"max_cost_usd": left})


def can_resume(store: Store, review: Review) -> bool:
    """Whether a review that stopped part-way would be resumed (see :func:`queue_resume`)."""
    return review.resumed_from is None and remaining_budget(store, review) is not None


def queue_resume(store: Store, interrupted: Review) -> Review | None:
    """Queue a review that picks up ``interrupted``. ``None`` if it should not resume."""
    if interrupted.status is not ReviewStatus.FAILED or interrupted.resumed_from is not None:
        return None
    budget = remaining_budget(store, interrupted)
    if budget is None:
        return None
    for existing in store.reviews.find(target_id=interrupted.target_id):
        if existing.resumed_from == interrupted.id:
            return None
    review = Review(
        id=Review.make_id(),
        target_id=interrupted.target_id,
        requested_by=interrupted.requested_by,
        depth=interrupted.depth,
        angle=interrupted.angle,
        max_questions=interrupted.max_questions,
        budget=budget,
        resumed_from=interrupted.id,
    )
    return store.reviews.add(review)
