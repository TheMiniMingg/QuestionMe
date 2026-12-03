"""The health line: is QuestionMe itself working? (Roadmap v3: never fail silently.)

Shown at the top of every digest and by ``questionme schedule status``. Every part is
computed from stored records: scheduled runs and their outcomes, missed slots, reviews that
failed, spend against the monthly cap, desktop delivery errors, how fresh the decision
sources were at the last sweep, and when the scheduler last woke up.
"""

from __future__ import annotations

import contextlib
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.jobs import state_get
from questionme.schemas import (
    ActorKind,
    DeliveryStatus,
    JobRun,
    JobRunStatus,
    ReviewStatus,
)
from questionme.store import Store

SCHEDULER_STATE = "_scheduler"
#: The scheduler ticks every 5 minutes; past this it is reported as not running.
TICK_LATE = timedelta(minutes=20)


def _ago(delta: timedelta) -> str:
    minutes = int(delta.total_seconds() // 60)
    if minutes < 1:
        return "just now"
    if minutes < 90:
        return f"{minutes} min ago"
    hours = minutes // 60
    if hours < 48:
        return f"{hours} h ago"
    return f"{hours // 24} days ago"


def local(dt: datetime) -> str:
    return dt.astimezone(MARKET_TZ).strftime("%a %d %b %H:%M ET")


@dataclass
class Health:
    since: datetime
    now: datetime
    runs_ok: int = 0
    runs_skipped: int = 0
    missed: list[JobRun] = field(default_factory=list)
    failed: list[JobRun] = field(default_factory=list)
    waiting: list[JobRun] = field(default_factory=list)
    reviews_running: int = 0
    reviews_queued: int = 0
    reviews_failed: int = 0
    spend_month: Decimal = Decimal(0)
    spend_cap: Decimal | None = None
    delivery_errors: int = 0
    last_tick: datetime | None = None
    sources: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not (self.missed or self.failed or self.reviews_failed or self.scheduler_late)

    @property
    def scheduler_late(self) -> bool:
        return self.last_tick is None or self.now - self.last_tick > TICK_LATE

    def line(self) -> str:
        parts: list[str] = []
        total = self.runs_ok + self.runs_skipped + len(self.missed) + len(self.failed)
        parts.append(f"{self.runs_ok + self.runs_skipped} of {total} scheduled runs ok")
        if self.missed:
            parts.append(f"{len(self.missed)} missed")
        if self.failed:
            parts.append(f"{len(self.failed)} failed")
        if self.reviews_failed:
            parts.append(f"{self.reviews_failed} review(s) failed")
        if self.reviews_running or self.reviews_queued:
            parts.append(f"{self.reviews_running} running, {self.reviews_queued} queued")
        cap = f" of ${self.spend_cap:.2f}" if self.spend_cap is not None else ""
        parts.append(f"spend this month ${self.spend_month:.2f}{cap}")
        as_of = self.sources.get("mingstreet_as_of")
        if as_of:
            with contextlib.suppress(ValueError):
                parts.append(f"Mingstreet data as of {local(datetime.fromisoformat(as_of))}")
        problems = self.sources.get("mingstreet_problems")
        if problems:
            parts.append(f"Mingstreet reports {problems} data problem(s)")
        if self.delivery_errors:
            parts.append(f"{self.delivery_errors} desktop notification(s) failed")
        if self.last_tick is None:
            parts.append("the scheduler has never run (`questionme schedule install`)")
        elif self.scheduler_late:
            parts.append(f"the scheduler last ran {_ago(self.now - self.last_tick)}")
        mark = "OK" if self.ok else "Attention"
        return f"{mark}: " + " · ".join(parts) + "."

    def notices(self) -> list[str]:
        out = []
        for run in self.missed:
            out.append(f"Missed: {run.job} for {local(run.slot)}. {run.summary or ''}".strip())
        for run in self.failed:
            out.append(f"Failed: {run.job} for {local(run.slot)}: {run.error or 'no detail'}")
        return out


def compute(store: Store, *, since: datetime, now: datetime) -> Health:
    health = Health(since=since, now=now)
    for run in store.job_runs.find(order_by="slot"):
        if run.slot < since or run.slot > now:
            continue
        if run.status is JobRunStatus.DONE:
            health.runs_ok += 1
        elif run.status is JobRunStatus.SKIPPED:
            health.runs_skipped += 1
        elif run.status is JobRunStatus.MISSED:
            health.missed.append(run)
        elif run.status is JobRunStatus.FAILED:
            health.failed.append(run)
        elif run.status is JobRunStatus.WAITING:
            health.waiting.append(run)
    for review in store.reviews.find(
        status=[s.value for s in (ReviewStatus.QUEUED, ReviewStatus.RUNNING, ReviewStatus.FAILED)]
    ):
        if review.status is ReviewStatus.RUNNING:
            health.reviews_running += 1
        elif review.status is ReviewStatus.QUEUED:
            health.reviews_queued += 1
        elif (
            review.requested_by.kind is ActorKind.SCHEDULER
            and (review.finished_at or review.created_at) >= since
        ):
            health.reviews_failed += 1
    month_start = now.astimezone(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    row = store.fetchone(
        "SELECT COALESCE(SUM(cost_micros), 0) FROM cost_records WHERE created_at >= ?",
        (month_start.isoformat(timespec="microseconds"),),
    )
    health.spend_month = Decimal(int(row[0]) if row else 0) / Decimal(1_000_000)
    try:
        from questionme.config.settings import load_settings

        health.spend_cap = load_settings().spend.monthly_usd
    except Exception:
        health.spend_cap = None
    for d in store.deliveries.find(status=DeliveryStatus.SENT.value):
        if d.error and d.sent_at is not None and d.sent_at >= since:
            health.delivery_errors += 1
    last = state_get(store, SCHEDULER_STATE, "last_tick")
    health.last_tick = datetime.fromisoformat(last) if last else None
    health.sources = state_get(store, SCHEDULER_STATE, "sources", {}) or {}
    return health
