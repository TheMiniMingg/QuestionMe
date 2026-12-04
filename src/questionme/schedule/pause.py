"""Pausing QuestionMe: ``questionme pause`` and ``questionme resume``.

While paused, the scheduler still wakes up (so ``schedule status`` can say it is alive),
but it runs no job, so nothing is swept, no digest is written, no review is queued and no
queued review is started. Pausing also cancels the scheduled reviews still waiting to
start; a review already running finishes within its own budget (or stops at its next step
with ``--stop-running``). Reviews you start yourself still run.

Slots that pass while paused are neither run nor reported as missed when it resumes: each
job starts again from the moment the pause ended, as when a job is switched back on. The
pause is kept in the store's scheduler state, not in ``schedule.json``, because it is a
switch the scheduler reads every tick, not a setting.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from questionme.i18n import fmt_market_time, tr
from questionme.schedule.health import SCHEDULER_STATE
from questionme.schedule.jobs import state_get, state_set
from questionme.schemas import ActorKind, ReviewStatus
from questionme.store import Store

PAUSE_KEY = "paused"


@dataclass(frozen=True)
class Pause:
    since: datetime
    until: datetime | None = None
    """When it ends by itself; ``None`` lasts until ``questionme resume``."""

    def active(self, now: datetime) -> bool:
        return self.until is None or now < self.until

    def line(self) -> str:
        """What the pause is, for status lines (``paused until ...``)."""
        if self.until is None:
            return tr("paused until you run `questionme resume`")
        return tr("paused until {until}", until=fmt_market_time(self.until))


def current_pause(store: Store) -> Pause | None:
    """The pause on record (it may have ended: see :meth:`Pause.active`), or ``None``."""
    raw = state_get(store, SCHEDULER_STATE, PAUSE_KEY)
    if not isinstance(raw, dict):
        return None
    try:
        since = datetime.fromisoformat(str(raw["since"]))
        until = datetime.fromisoformat(str(raw["until"])) if raw.get("until") else None
    except (KeyError, ValueError):
        return None  # unreadable: not paused, rather than paused for ever
    return Pause(since=since, until=until)


def paused_now(store: Store, now: datetime) -> Pause | None:
    """The pause in force at ``now``, or ``None``."""
    pause = current_pause(store)
    return pause if pause is not None and pause.active(now) else None


@dataclass(frozen=True)
class Paused:
    pause: Pause
    cancelled: list[str]
    """Scheduled reviews that were waiting to start, now cancelled."""
    stopped: list[str]
    """Scheduled reviews that were running and were told to stop (``stop_running``)."""
    still_running: int
    """Reviews still running: they finish within their own budget."""


def pause(
    store: Store, *, now: datetime, until: datetime | None = None, stop_running: bool = False
) -> Paused:
    """Pause the scheduler from ``now`` until ``until`` (``None``: until resumed)."""
    from questionme.review.service import cancel_review

    if until is not None and until <= now:
        raise ValueError("a pause must end after it starts")
    held = Pause(since=now, until=until)
    state_set(
        store,
        SCHEDULER_STATE,
        PAUSE_KEY,
        {"since": now.isoformat(), "until": until.isoformat() if until else None},
    )
    cancelled: list[str] = []
    stopped: list[str] = []
    still = 0
    statuses = [ReviewStatus.QUEUED.value, ReviewStatus.RUNNING.value]
    for review in store.reviews.find(status=statuses, order_by="created_at"):
        scheduled = review.requested_by.kind is ActorKind.SCHEDULER
        if review.status is ReviewStatus.QUEUED and scheduled:
            cancel_review(store, review.id)
            cancelled.append(review.id)
        elif review.status is ReviewStatus.RUNNING and scheduled and stop_running:
            # The running review sees this at its next step and stops there.
            cancel_review(store, review.id)
            stopped.append(review.id)
        elif review.status is ReviewStatus.RUNNING:
            still += 1
    return Paused(held, cancelled, stopped, still)


def resume(store: Store, *, now: datetime, jobs: Iterable[Any] | None = None) -> Pause | None:
    """End the pause. Each job starts again from ``now`` (or from when the pause ran out):
    what it would have run while paused is neither run nor reported as missed. Returns the
    pause that ended."""
    held = current_pause(store)
    if held is None:
        return None
    # A pause that already ran out ends when it ended: what came due after that still runs.
    restart_jobs(store, held.until if held.until and held.until < now else now, jobs)
    state_set(store, SCHEDULER_STATE, PAUSE_KEY, None)
    return held


def restart_jobs(store: Store, at: datetime, jobs: Iterable[Any] | None = None) -> None:
    """Each job's slots before ``at`` count as seen (only ever moved forward). Without
    ``jobs``: every registered job, and every job that has run before."""
    from questionme.schedule.jobs import all_jobs

    if jobs is not None:
        names = {job.name for job in jobs}
    else:
        rows = store.fetchall("SELECT DISTINCT job FROM job_state WHERE key = '_last_seen'")
        names = {job.name for job in all_jobs()} | {str(row[0]) for row in rows}
    for name in sorted(names):
        seen = state_get(store, name, "_last_seen")
        try:
            later = seen is None or datetime.fromisoformat(seen) < at
        except ValueError:
            later = True
        if later:
            state_set(store, name, "_last_seen", at.isoformat())


__all__ = [
    "PAUSE_KEY",
    "Pause",
    "Paused",
    "current_pause",
    "pause",
    "paused_now",
    "restart_jobs",
    "resume",
]
