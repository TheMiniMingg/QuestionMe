"""Background jobs: submitting returns at once; abandoned reviews do not stay running."""

from __future__ import annotations

import asyncio
import time
from datetime import timedelta

from questionme.jobs.runner import JobRunner, recover_interrupted
from questionme.review.service import create_review, resolve_target
from questionme.schemas import Actor, ReviewStatus, TargetKind, utcnow
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_factory, tracker_handlers


def slow_handlers(delay: float):
    handlers = tracker_handlers()
    frame = handlers["frame"]

    def slow_frame(r):
        time.sleep(delay)
        return frame(r)

    handlers["frame"] = slow_frame
    return handlers


def queued(store: Store):
    t = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    return create_review(store, t, requested_by=Actor.user())


def test_submit_returns_at_once_and_the_review_finishes() -> None:
    with Store.open() as store:
        ready_store(store)
        review = queued(store)
        runner = JobRunner(store, tracker_factory(ScriptedProvider(slow_handlers(0.5))))
        try:
            started = time.monotonic()
            assert runner.submit(review.id)
            assert time.monotonic() - started < 0.4
            assert runner.is_active(review.id)
            assert store.reviews.require(review.id).status in (
                ReviewStatus.QUEUED,
                ReviewStatus.RUNNING,
            )
            assert not runner.submit(review.id)  # already scheduled here
            done = runner.wait(review.id, timeout=20)
            assert done is not None
            assert done.status is ReviewStatus.DONE
            assert done.question_ids
        finally:
            runner.shutdown()


def test_a_factory_error_fails_the_review_instead_of_hanging() -> None:
    def broken(store, review, cancel):
        raise RuntimeError("no provider configured")

    with Store.open() as store:
        review = queued(store)
        runner = JobRunner(store, broken)
        try:
            runner.submit(review.id)
            runner.wait(review.id, timeout=10)
            failed = store.reviews.require(review.id)
            assert failed.status is ReviewStatus.FAILED
            assert "no provider" in (failed.error or "")
        finally:
            runner.shutdown()


def test_a_review_cancelled_while_its_engine_is_built_ends_quietly(caplog) -> None:
    # Ctrl+C right after `questionme review` starts: the review is cancelled while the
    # engine is still being built. That is a cancel, not a crash to log with a traceback.
    with Store.open() as store:
        ready_store(store)
        review = queued(store)
        build = tracker_factory(ScriptedProvider(tracker_handlers()))

        def cancelled_meanwhile(store_, review_, cancel):
            from questionme.review.service import cancel_review

            engine = build(store_, review_, cancel)
            cancel_review(store_, review_.id)
            return engine

        runner = JobRunner(store, cancelled_meanwhile)
        try:
            runner.submit(review.id)
            done = runner.wait(review.id, timeout=10)
        finally:
            runner.shutdown()
        assert done is not None
        assert done.status is ReviewStatus.CANCELLED
        assert "could not start" not in caplog.text


def test_an_unreachable_model_fails_the_review_with_a_line_not_a_traceback(caplog) -> None:
    # Network down: the model call fails. The review must end failed with the reason, and
    # the log must say it in one line (the CLI prints these), not a 30-line traceback.
    from questionme.models.base import ModelError

    def unreachable(request):  # type: ignore[no-untyped-def]
        raise ModelError("openai_compatible request failed: APIConnectionError")

    handlers = tracker_handlers()
    handlers["frame"] = unreachable
    with Store.open() as store:
        ready_store(store)
        review = queued(store)
        runner = JobRunner(store, tracker_factory(ScriptedProvider(handlers)))
        try:
            runner.submit(review.id)
            done = runner.wait(review.id, timeout=20)
        finally:
            runner.shutdown()
        assert done is not None
        assert done.status is ReviewStatus.FAILED
        assert "APIConnectionError" in (done.error or "")
    failures = [r for r in caplog.records if "failed" in r.getMessage()]
    assert failures
    assert all(r.exc_info is None for r in failures)


def test_recover_marks_abandoned_running_reviews_failed() -> None:
    with Store.open() as store:
        review = queued(store)
        long_ago = utcnow() - timedelta(hours=3)
        store.reviews.update(
            review.model_copy(update={"status": ReviewStatus.RUNNING, "started_at": long_ago})
        )
        fresh = queued(store)
        store.reviews.update(
            fresh.model_copy(update={"status": ReviewStatus.RUNNING, "started_at": utcnow()})
        )
        waiting = queued(store)
        to_run = recover_interrupted(store)
        assert store.reviews.require(review.id).status is ReviewStatus.FAILED
        assert "interrupted" in (store.reviews.require(review.id).error or "")
        assert store.reviews.require(fresh.id).status is ReviewStatus.RUNNING
        # The interrupted review's work is picked up by a new review (W9 resume), once.
        (resumed,) = [r for r in store.reviews.find() if r.resumed_from == review.id]
        assert resumed.status is ReviewStatus.QUEUED
        assert set(to_run) == {waiting.id, resumed.id}
        assert set(recover_interrupted(store)) == {waiting.id, resumed.id}


def test_worker_runs_one_queued_review(monkeypatch) -> None:
    from questionme.jobs import worker
    from questionme.review import service

    provider = ScriptedProvider(tracker_handlers())
    service.set_engine_factory(tracker_factory(provider))
    try:
        with Store.open() as store:
            ready_store(store)
            review = queued(store)
        assert worker.main([review.id]) == 0
        assert worker.main([review.id]) == 1  # no longer queued
        with Store.open() as store:
            assert store.reviews.require(review.id).status is ReviewStatus.DONE
    finally:
        service.set_engine_factory(None)
    _ = asyncio


def test_a_review_waiting_for_a_slot_stays_queued_and_is_not_recovered_as_abandoned() -> None:
    from questionme.jobs.runner import recover_interrupted

    with Store.open() as store:
        ready_store(store)
        first, second = queued(store), queued(store)
        runner = JobRunner(
            store, tracker_factory(ScriptedProvider(slow_handlers(0.3))), max_concurrent=1
        )
        try:
            assert runner.submit(first.id)
            assert runner.submit(second.id)
            deadline = time.monotonic() + 5
            while store.reviews.require(first.id).status is not ReviewStatus.RUNNING:
                assert time.monotonic() < deadline
                time.sleep(0.01)
            waiting = store.reviews.require(second.id)
            assert waiting.status is ReviewStatus.QUEUED
            assert waiting.started_at is None
            # Another process looking for abandoned reviews leaves it alone.
            recover_interrupted(store)
            assert store.reviews.require(second.id).status is ReviewStatus.QUEUED
            for rid in (first.id, second.id):
                done = runner.wait(rid, timeout=20)
                assert done is not None
                assert done.status is ReviewStatus.DONE
        finally:
            runner.shutdown()
