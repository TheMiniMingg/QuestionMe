"""Jobs: what the scheduler runs, the context each run gets, and the job registry.

A job is a name, a cadence and an async ``run(ctx)``. Built-in jobs are the morning digest,
the Top Picks follow-up, the decision-source sweep (with postmortems) and the monthly
learning report. Other packages add jobs with :func:`register_job`, or through the
``questionme.jobs`` entry-point group (each entry point is a :class:`Job`, a list of them,
or a function returning either), so W14's weekly deep reviews and change triggers and the
private repo's jobs run on the same scheduler.

A run never talks to the user directly: it queues reviews, and asks for a delivery once
they finish (:meth:`JobContext.deliver_when_done`), or records a notice. Delivery is the
scheduler's job (``schedule.delivery``).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from importlib import metadata
from pathlib import Path
from typing import Any

from questionme.connectors.base import FetchedItem
from questionme.i18n import list_sep, tr
from questionme.schedule.cadence import Cadence
from questionme.schedule.calendar import MARKET_TZ, MarketCalendar
from questionme.schedule.settings import ScheduleSettings
from questionme.schemas import (
    Actor,
    ActorKind,
    Delivery,
    DeliveryKind,
    JobRun,
    JobRunStatus,
    Review,
    ReviewBudget,
    ReviewDepth,
    Target,
    utcnow,
)
from questionme.store import Store

log = logging.getLogger(__name__)

ENTRY_POINT_GROUP = "questionme.jobs"

Fetch = Callable[[str], Awaitable[FetchedItem]]
"""Reads one connector locator (``mcp:mingstreet/get_journal?limit=25``). Read-only."""

SCHEDULER = Actor(kind=ActorKind.SCHEDULER, name="questionme-scheduler")


class JobError(RuntimeError):
    """A job could not do its work; the run is recorded as failed with this message."""


class SourceUnavailableError(JobError):
    """A source the job needs is not configured (for example no Mingstreet connector)."""


@dataclass
class JobResult:
    status: JobRunStatus = JobRunStatus.DONE
    """``done``, ``skipped`` (nothing to do) or ``waiting`` (try again on a later tick)."""
    summary: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.status not in (JobRunStatus.DONE, JobRunStatus.SKIPPED, JobRunStatus.WAITING):
            raise ValueError("a job returns done, skipped or waiting; errors are raised")


CadenceSpec = Cadence | Callable[[ScheduleSettings], Cadence]


@dataclass(frozen=True)
class Job:
    name: str
    description: str
    cadence: CadenceSpec
    run: Callable[[JobContext], Awaitable[JobResult]]
    catch_up: timedelta = timedelta(hours=6)
    """A slot missed by less than this (the computer was asleep) still runs, late."""
    coalesce: bool = True
    """When several slots are due at once, run only the newest; the older ones are recorded
    as skipped, covered by it."""
    record_missed: bool = True
    """Record slots missed past ``catch_up`` (and tell the user). Off for frequent jobs."""
    retry_until: timedelta = timedelta(0)
    """A run that returns ``waiting`` is tried again until ``slot + retry_until``."""
    timeout: timedelta = timedelta(minutes=5)
    default_enabled: bool = True
    notify_on_failure: bool = False
    """Tell the user at once (desktop) when a run fails or is missed, not only in the digest."""
    needs_reviews: bool = False
    """The job queues reviews, so it fails clearly when no model is set up."""
    engine_check_first: bool = True
    """With ``needs_reviews``: check for a model before the job runs. Off for jobs that often
    have nothing to review (watch jobs with no watched target): they check when they queue one,
    so a user who watches nothing and has no model set up does not get a failure every tick."""
    needs_source: str | None = None
    """A connector the job reads, such as ``mcp:mingstreet``. While it is not connected the
    job's slots are recorded as skipped, quietly: not set up is not a failure."""

    def cadence_for(self, settings: ScheduleSettings) -> Cadence:
        return self.cadence if isinstance(self.cadence, Cadence) else self.cadence(settings)

    def enabled(self, settings: ScheduleSettings) -> bool:
        return settings.enabled.get(self.name, self.default_enabled)


# --------------------------------------------------------------------------------------
# Per-job state
# --------------------------------------------------------------------------------------


def state_get(store: Store, job: str, key: str, default: Any = None) -> Any:
    row = store.fetchone("SELECT value FROM job_state WHERE job = ? AND key = ?", (job, key))
    return default if row is None else json.loads(row[0])


def state_set(store: Store, job: str, key: str, value: Any) -> None:
    store.execute(
        "INSERT INTO job_state (job, key, value, updated_at) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(job, key) DO UPDATE SET value = excluded.value, "
        "updated_at = excluded.updated_at",
        (job, key, json.dumps(value, sort_keys=True, default=str), utcnow().isoformat()),
    )


# --------------------------------------------------------------------------------------
# Context
# --------------------------------------------------------------------------------------


def _reviews_today(store: Store, now: datetime) -> int:
    day_start = now.astimezone(MARKET_TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    return sum(
        1
        for r in store.reviews.find(order_by="created_at", descending=True, limit=500)
        if r.requested_by.kind is ActorKind.SCHEDULER and r.created_at >= day_start
    )


@dataclass
class JobContext:
    store: Store
    job: Job
    run: JobRun
    now: datetime
    settings: ScheduleSettings
    calendar: MarketCalendar
    fetcher: Fetch | None = None
    notifier: Any = None
    """The desktop notifier (``schedule.delivery.Notifier``) for jobs that send directly."""
    base: Any = None
    """The data folder, when not the default (tests)."""
    queued: list[str] = field(default_factory=list)
    deliveries: list[str] = field(default_factory=list)
    decision_ids: list[str] = field(default_factory=list)
    problem_ids: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def slot(self) -> datetime:
        return self.run.slot

    # -- state -----------------------------------------------------------------------

    def state_get(self, key: str, default: Any = None) -> Any:
        return state_get(self.store, self.job.name, key, default)

    def state_set(self, key: str, value: Any) -> None:
        state_set(self.store, self.job.name, key, value)

    # -- sources ---------------------------------------------------------------------

    async def fetch(self, locator: str) -> FetchedItem:
        if self.fetcher is None:
            raise SourceUnavailableError(
                tr(
                    "no connectors are configured, so scheduled sweeps cannot read anything. "
                    "Add the MCP server they read to your connector settings."
                )
            )
        return await self.fetcher(locator)

    async def mingstreet(self, tool: str, **arguments: Any) -> tuple[Any, FetchedItem]:
        """Call a Mingstreet read tool; returns the envelope's ``results`` and the item."""
        from questionme.connectors.mcp_client import mcp_locator
        from questionme.connectors.mingstreet import SERVER_NAME

        args = {k: v for k, v in arguments.items() if v is not None}
        item = await self.fetch(mcp_locator(SERVER_NAME, tool, args or None))
        data = item.data
        if isinstance(data, dict) and "results" in data:
            return data["results"], item
        return data, item

    # -- reviews and deliveries --------------------------------------------------------

    def queue_review(
        self,
        target: Target,
        *,
        depth: ReviewDepth = ReviewDepth.QUICK,
        angle: str | None = None,
        max_questions: int | None = None,
        max_cost_usd: Decimal | None = None,
        instance: str | None = None,
    ) -> Review | None:
        """Queue a review the scheduler starts in the background. ``None`` when today's
        scheduled-review cap is reached (the item still shows up in the next digest).
        ``instance`` names the trade, pick or events a reused target is reviewed for, so a
        new one gets its own questions (:attr:`Review.instance`)."""
        from questionme.review.service import create_review, get_engine_factory

        if self.job.needs_reviews:
            get_engine_factory()  # raises EngineUnavailableError with setup instructions
        if _reviews_today(self.store, self.now) >= self.settings.max_reviews_per_day:
            self.note(
                tr(
                    "Daily cap of {count} scheduled reviews reached; {name} was not reviewed.",
                    count=self.settings.max_reviews_per_day,
                    name=target.name,
                )
            )
            return None
        # The scheduled-review cap (`questionme caps set scheduled-review`) is a limit: a job
        # may ask for less, never more.
        cap = self.settings.review_cost_usd
        budget = ReviewBudget(max_cost_usd=cap if max_cost_usd is None else min(max_cost_usd, cap))
        review = create_review(
            self.store,
            target,
            requested_by=SCHEDULER,
            depth=depth,
            angle=angle,
            max_questions=max_questions,
            budget=budget,
            instance=instance,
        )
        self.queued.append(review.id)
        return review

    def deliver_when_done(
        self,
        review_ids: Sequence[str],
        *,
        kind: DeliveryKind = DeliveryKind.NOTIFICATION,
        title: str,
        max_questions: int | None = 3,
        due_in: timedelta = timedelta(minutes=30),
        details: dict[str, Any] | None = None,
    ) -> Delivery:
        """Send the questions these reviews raise once they finish (or by ``due_in``)."""
        delivery = Delivery(
            id=Delivery.make_id(),
            kind=kind,
            title=title[:300],
            job_run_id=self.run.id,
            review_ids=list(review_ids),
            max_questions=max_questions,
            due_by=self.now + due_in,
            details=details or {},
        )
        self.store.deliveries.add(delivery)
        self.deliveries.append(delivery.id)
        return delivery

    def notice(self, text: str, *, urgent: bool = False) -> Delivery:
        """A notice for the next digest; ``urgent`` also sends it to the desktop at once."""
        from questionme.schedule.delivery import queue_notice

        delivery = queue_notice(self.store, text, job_run_id=self.run.id, urgent=urgent)
        self.deliveries.append(delivery.id)
        return delivery

    def note(self, text: str) -> None:
        self.notes.append(text)


# --------------------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------------------

_registered: dict[str, Job] = {}


def register_job(job: Job) -> Job:
    """Add (or replace) a job by name. Returns it, so it can be used as a decorator result."""
    _registered[job.name] = job
    return job


def unregister_job(name: str) -> None:
    _registered.pop(name, None)


def _from_entry_point(value: Any) -> list[Job]:
    if isinstance(value, Job):
        return [value]
    if callable(value) and not isinstance(value, type):
        return _from_entry_point(value())
    if isinstance(value, Iterable):
        return [j for j in value if isinstance(j, Job)]
    return []


def plugin_jobs() -> list[Job]:
    jobs: list[Job] = []
    for ep in metadata.entry_points(group=ENTRY_POINT_GROUP):
        try:
            jobs.extend(_from_entry_point(ep.load()))
        except Exception:
            log.exception("could not load scheduled jobs from %s", ep.value)
    return jobs


def builtin_jobs() -> list[Job]:
    from questionme.schedule.builtin import BUILTIN_JOBS

    return list(BUILTIN_JOBS)


def unknown_job_names(settings: ScheduleSettings, jobs: Iterable[Job] | None = None) -> str | None:
    """A line naming the jobs that ``enabled`` in ``schedule.json`` switches but no job has
    (a misspelt name switches nothing off, so the job it meant still runs and spends), or
    ``None``. Checked here, not when the file is read, because plugins add jobs."""
    import difflib

    known = sorted(job.name for job in (jobs if jobs is not None else all_jobs()))
    unknown = sorted(name for name in settings.enabled if name not in known)
    if not unknown:
        return None
    named = []
    for name in unknown:
        close = difflib.get_close_matches(name, known, n=1)
        named.append(
            tr("{name} (did you mean {match}?)", name=name, match=close[0]) if close else name
        )
    return tr(
        "schedule.json switches a job that does not exist, so it changes nothing: {names}. "
        "`questionme schedule jobs` lists the names.",
        names=list_sep().join(named),
    )


def for_this_install(jobs: Iterable[Job], base: Path | None = None) -> list[Job]:
    """``jobs`` as this install shows them: the ones that read Mingstreet are left out
    unless Mingstreet is offered here (connected, or its private add-on installed). It is
    one person's site, so nobody else sees its jobs listed or skipped."""
    from questionme.onboarding import mingstreet

    jobs = list(jobs)
    if not any(job.needs_source == mingstreet.SOURCE for job in jobs):
        return jobs
    if mingstreet.offered_here(base):
        return jobs
    return [job for job in jobs if job.needs_source != mingstreet.SOURCE]


def all_jobs(*, plugins: bool = True) -> list[Job]:
    """Built-in jobs, then plugin jobs, then registered ones; a later name replaces an
    earlier one."""
    by_name: dict[str, Job] = {}
    for job in [*builtin_jobs(), *(plugin_jobs() if plugins else []), *_registered.values()]:
        by_name[job.name] = job
    return list(by_name.values())
