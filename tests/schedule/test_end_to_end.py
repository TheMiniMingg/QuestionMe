"""End to end with the mock provider: a plugin job queues a review, the scheduler starts a
worker, and the next tick sends a notification with the review's questions."""

from __future__ import annotations

import threading
from datetime import datetime, timedelta

from questionme.jobs.worker import run_one
from questionme.review import service
from questionme.schedule.cadence import daily
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.delivery import NullNotifier
from questionme.schedule.jobs import Job, JobContext, JobResult
from questionme.schedule.runner import tick
from questionme.schedule.settings import ScheduleSettings
from questionme.schemas import (
    DeliveryKind,
    DeliveryStatus,
    JobRunStatus,
    ReviewStatus,
    TargetKind,
)
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_factory, tracker_handlers

THU = datetime(2026, 12, 3, tzinfo=MARKET_TZ)


async def review_the_tracker(ctx: JobContext) -> JobResult:
    from questionme.review.service import resolve_target

    target = resolve_target(ctx.store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = ctx.queue_review(target, max_questions=3)
    assert review is not None
    ctx.deliver_when_done([review.id], title="Fake tracker check", max_questions=3)
    return JobResult(summary="queued")


def test_a_scheduled_review_runs_in_a_worker_and_its_questions_are_delivered() -> None:
    job = Job(
        name="fake_plugin_check",
        description="test plugin job",
        cadence=daily("10:00"),
        run=review_the_tracker,
        needs_reviews=True,
    )
    threads: list[threading.Thread] = []

    def launcher(review_id: str) -> None:
        t = threading.Thread(target=run_one, args=(review_id,))
        t.start()
        threads.append(t)

    notifier = NullNotifier()
    service.set_engine_factory(tracker_factory(ScriptedProvider(tracker_handlers())))
    try:
        with Store.open() as store:
            ready_store(store)

            def run_tick(now: datetime):
                return tick(
                    store,
                    now=now,
                    settings=ScheduleSettings(),
                    jobs=[job],
                    fetcher=None,
                    notifier=notifier,
                    launcher=launcher,
                )

            run_tick(THU.replace(hour=9, minute=55))
            first = run_tick(THU.replace(hour=10, minute=2))
            assert first.ran
            for t in threads:
                t.join(timeout=60)
            (review,) = store.reviews.find()
            assert store.reviews.require(review.id).status is ReviewStatus.DONE
            (dlv,) = store.deliveries.find(kind=DeliveryKind.NOTIFICATION.value)
            assert dlv.status is DeliveryStatus.PENDING  # flushed on the next tick

            run_tick(THU.replace(hour=10, minute=7))
            dlv = store.deliveries.require(dlv.id)
            assert dlv.status is DeliveryStatus.SENT
            assert 1 <= len(dlv.question_ids) <= 3
            assert dlv.path is not None
            title, body, *_ = notifier.sent[-1]
            assert title == "Fake tracker check"
            assert body
            (run,) = store.job_runs.find(job="fake_plugin_check")
            assert run.status is JobRunStatus.DONE
            assert run.review_ids == [review.id]
            # Nothing is sent twice.
            run_tick(THU.replace(hour=10, minute=12) + timedelta(minutes=30))
            assert len([s for s in notifier.sent if s[0] == "Fake tracker check"]) == 1
    finally:
        service.set_engine_factory(None)
