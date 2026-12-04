"""Run reviews in the background, one asyncio loop on a daemon thread.

* :meth:`JobRunner.submit` claims a queued review (queued -> running, with an optimistic
  version check so two processes never run the same review) and schedules it.
* :func:`recover_interrupted` marks reviews left ``running`` by a process that stopped as
  failed, so they never sit "running" forever, queues a review that resumes each one
  (``memory.resume``), and returns queued ones to pick up.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
import logging
import threading
from datetime import timedelta

from questionme.review.loop import ReviewLoop, ReviewStateError
from questionme.review.service import EngineFactory
from questionme.schemas import Review, ReviewStatus, utcnow
from questionme.store import Store, VersionConflictError

log = logging.getLogger(__name__)

#: Extra time beyond a review's own time budget before a "running" review counts as abandoned.
STALE_GRACE = timedelta(minutes=5)


def recover_interrupted(store: Store, *, active: set[str] | None = None) -> list[str]:
    """Fail abandoned running reviews, queue their resumption, return queued ids to run."""
    from questionme.memory.resume import can_resume, queue_resume

    active = active or set()
    now = utcnow()
    for review in store.reviews.find(status=ReviewStatus.RUNNING):
        if review.id in active:
            continue
        started = review.started_at or review.created_at
        if now - started < timedelta(seconds=review.budget.max_seconds) + STALE_GRACE:
            continue  # may still be running in another process
        resumable = can_resume(store, review)
        try:
            failed = store.reviews.update(
                review.model_copy(
                    update={
                        "status": ReviewStatus.FAILED,
                        "finished_at": now,
                        "error": "interrupted: the process running this review stopped; "
                        + (
                            "a new review picks up its work"
                            if resumable
                            else "it was already a resumed review, so start it again"
                            if review.resumed_from is not None
                            else "its budget is spent, so start it again"
                        ),
                    }
                )
            )
        except VersionConflictError:
            continue
        queue_resume(store, failed)
    return [r.id for r in store.reviews.find(status=ReviewStatus.QUEUED)]


class JobRunner:
    """Runs reviews concurrently (up to ``max_concurrent``) on a background thread."""

    def __init__(self, store: Store, factory: EngineFactory, *, max_concurrent: int = 2) -> None:
        self.store = store
        self.factory = factory
        self.max_concurrent = max_concurrent
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._lock = threading.Lock()
        self._futures: dict[str, concurrent.futures.Future[Review | None]] = {}
        self._cancel: dict[str, threading.Event] = {}
        self._semaphore: asyncio.Semaphore | None = None

    # -- lifecycle ----------------------------------------------------------------------

    def start(self) -> JobRunner:
        with self._lock:
            if self._thread is not None:
                return self
            self._thread = threading.Thread(
                target=self._run_loop, name="questionme-jobs", daemon=True
            )
            self._thread.start()
        self._ready.wait(timeout=10)
        return self

    def _run_loop(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        self._semaphore = asyncio.Semaphore(self.max_concurrent)
        self._ready.set()
        try:
            loop.run_forever()
        finally:
            loop.close()

    def shutdown(self, *, cancel: bool = True, timeout: float = 10) -> None:
        if cancel:
            for event in list(self._cancel.values()):
                event.set()
        for future in list(self._futures.values()):
            with contextlib.suppress(Exception):
                future.result(timeout=timeout)
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._loop.stop)
        if self._thread is not None:
            self._thread.join(timeout=timeout)
        self._thread = None
        self._loop = None
        self._ready.clear()

    # -- jobs ---------------------------------------------------------------------------

    def resume(self) -> list[str]:
        """Recover after a restart: fail abandoned reviews, run queued ones."""
        submitted = []
        for review_id in recover_interrupted(self.store, active=set(self._futures)):
            if self.submit(review_id):
                submitted.append(review_id)
        return submitted

    def submit(self, review_id: str) -> bool:
        """Schedule a queued review. False if it is not queued or this runner already has it.

        The review stays QUEUED while it waits for a free slot and is claimed (RUNNING, with
        ``started_at``) only once it starts. A review waiting behind others therefore never
        looks abandoned to ``recover_interrupted`` in another process, and if two processes
        schedule the same review, the optimistic version check lets exactly one claim it.
        """
        self.start()
        review = self.store.reviews.get(review_id)
        if review is None or review.status is not ReviewStatus.QUEUED:
            return False
        event = threading.Event()
        assert self._loop is not None
        with self._lock:
            if self.is_active(review_id):
                return False
            self._cancel[review_id] = event
            self._futures[review_id] = asyncio.run_coroutine_threadsafe(
                self._run(review_id, event), self._loop
            )
        return True

    def _claim(self, review_id: str) -> Review | None:
        review = self.store.reviews.get(review_id)
        if review is None or review.status is not ReviewStatus.QUEUED:
            return None  # cancelled while waiting, or another process took it
        try:
            return self.store.reviews.update(
                review.model_copy(update={"status": ReviewStatus.RUNNING, "started_at": utcnow()})
            )
        except VersionConflictError:
            return None

    async def _run(self, review_id: str, cancel: threading.Event) -> Review | None:
        assert self._semaphore is not None
        async with self._semaphore:
            claimed = self._claim(review_id)
            if claimed is None:
                with self._lock:
                    self._cancel.pop(review_id, None)
                return self.store.reviews.get(review_id)
            review = claimed
            try:
                engine = self.factory(self.store, review, cancel)
                return await ReviewLoop(self.store, engine).run(review.id)
            except ReviewStateError:
                latest = self.store.reviews.get(review.id)
                if latest is not None and latest.status is ReviewStatus.CANCELLED:
                    return latest  # cancelled (Ctrl+C) while its engine was being built
                log.exception("review %s could not start", review.id)
                return latest
            except Exception as exc:
                log.exception("review %s could not start", review.id)
                try:
                    latest = self.store.reviews.require(review.id)
                    if latest.status in (ReviewStatus.QUEUED, ReviewStatus.RUNNING):
                        return self.store.reviews.update(
                            latest.model_copy(
                                update={
                                    "status": ReviewStatus.FAILED,
                                    "finished_at": utcnow(),
                                    "error": f"{type(exc).__name__}: {exc}"[:4000],
                                }
                            )
                        )
                except Exception:
                    log.exception("could not mark review %s failed", review.id)
                return None
            finally:
                with self._lock:
                    self._cancel.pop(review.id, None)

    def cancel(self, review_id: str) -> bool:
        event = self._cancel.get(review_id)
        if event is None:
            return False
        event.set()
        return True

    def is_active(self, review_id: str) -> bool:
        future = self._futures.get(review_id)
        return future is not None and not future.done()

    def wait(self, review_id: str, timeout: float | None = None) -> Review | None:
        """Block until a submitted review finishes (for the CLI and tests)."""
        future = self._futures.get(review_id)
        if future is None:
            return self.store.reviews.get(review_id)
        return future.result(timeout=timeout)
