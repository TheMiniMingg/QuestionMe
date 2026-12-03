"""Run one queued review in this process: ``python -m questionme.jobs.worker <review id>``.

The CLI's ``review --background`` starts this detached, so a review keeps running after the
command returns. It uses the same engine factory as the MCP server.
"""

from __future__ import annotations

import asyncio
import sys

from questionme.review.loop import ReviewLoop
from questionme.review.service import get_engine_factory
from questionme.schemas import ReviewStatus, utcnow
from questionme.store import Store, VersionConflictError


def run_one(review_id: str) -> int:
    with Store.open() as store:
        review = store.reviews.get(review_id)
        if review is None or review.status is not ReviewStatus.QUEUED:
            return 1
        try:
            review = store.reviews.update(
                review.model_copy(update={"status": ReviewStatus.RUNNING, "started_at": utcnow()})
            )
        except VersionConflictError:
            return 1  # someone else claimed it
        try:
            engine = get_engine_factory()(store, review, None)
        except Exception as exc:
            store.reviews.update(
                review.model_copy(
                    update={
                        "status": ReviewStatus.FAILED,
                        "finished_at": utcnow(),
                        "error": f"{type(exc).__name__}: {exc}"[:4000],
                    }
                )
            )
            return 2
        result = asyncio.run(ReviewLoop(store, engine).run(review.id))
        return 0 if result.status is ReviewStatus.DONE else 3


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m questionme.jobs.worker <review id>", file=sys.stderr)
        return 64
    return run_one(args[0])


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
