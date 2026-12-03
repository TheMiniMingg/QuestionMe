"""Resuming reviews a stopped process left behind.

When the MCP server, a CLI worker or the computer stops in the middle of a review, the
review is marked failed (``jobs.runner.recover_interrupted``). Its work is not thrown away:
a new review of the same target is queued with ``resumed_from`` pointing at it, and when
that review runs, memory picks up the interrupted review's hypotheses, evidence and findings
(:meth:`questionme.memory.hooks.MemoryHooks.after_frame`). A review is resumed once; if the
resumed one is interrupted too, it is left failed for the user to start again.
"""

from __future__ import annotations

from questionme.schemas import Review, ReviewStatus
from questionme.store import Store


def queue_resume(store: Store, interrupted: Review) -> Review | None:
    """Queue a review that picks up ``interrupted``. ``None`` if it should not resume."""
    if interrupted.status is not ReviewStatus.FAILED or interrupted.resumed_from is not None:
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
        budget=interrupted.budget,
        resumed_from=interrupted.id,
    )
    return store.reviews.add(review)
