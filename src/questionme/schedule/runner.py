"""The scheduler tick: run what is due, catch up after sleep, deliver, start reviews.

launchd (or a systemd user timer) runs ``questionme schedule tick`` every 5 minutes and when
the computer wakes or logs in. Each tick:

1. takes a lock, so two ticks never overlap;
2. for each enabled job, works out the slots between its last look and now. A slot missed
   by less than the job's catch-up window runs late (marked ``catch_up``); older ones are
   recorded as ``missed`` with a notice; when several are due, only the newest runs and the
   others are recorded as covered by it. A slot is claimed by inserting its run record,
   whose ID is stable, so no slot ever runs twice;
3. retries runs that were ``waiting`` for a source, until the job's deadline;
4. fails runs left ``running`` by a tick that died;
5. sends deliveries whose reviews finished, and pushes new critical questions at once;
6. starts a background worker for queued scheduled reviews, up to the concurrency limit.

Nothing here talks to a model directly; reviews run in ``questionme.jobs.worker`` processes.
"""

from __future__ import annotations

import asyncio
import contextlib
import fcntl
import logging
import os
import subprocess
import sys
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from questionme.config.paths import data_dir
from questionme.i18n import N_, fmt_market_time, item_sep, labelled, list_sep, tr
from questionme.schedule.calendar import MarketCalendar
from questionme.schedule.delivery import (
    Notifier,
    default_notifier,
    flush_pending,
    push_critical,
    push_data_problems,
    queue_notice,
)
from questionme.schedule.health import SCHEDULER_STATE
from questionme.schedule.jobs import (
    Fetch,
    Job,
    JobContext,
    JobError,
    JobResult,
    all_jobs,
    for_this_install,
    state_get,
    state_set,
)
from questionme.schedule.pause import current_pause, restart_jobs, resume
from questionme.schedule.settings import ScheduleSettings, load_schedule_settings
from questionme.schemas import (
    FINAL_RUN_STATUSES,
    ActorKind,
    JobRun,
    JobRunStatus,
    ReviewStatus,
    utcnow,
)
from questionme.store import DuplicateRecordError, Store, VersionConflictError

log = logging.getLogger(__name__)

LOCK_FILENAME = "scheduler.lock"
#: The furthest back a tick looks for missed slots (a long trip away).
MAX_LOOKBACK = timedelta(days=14)
#: A run still ``running`` after this long belonged to a tick that died.
STALE_RUN = timedelta(minutes=30)
#: A run that starts this long after its slot is marked as a catch-up.
LATE = timedelta(minutes=10)
#: On a job's very first look (a fresh install), only slots this recent run. Older ones are
#: not "missed": the scheduler was not installed yet, so there is nothing to catch up on.
FIRST_LOOK = timedelta(minutes=30)
#: A failure with the same cause as one already told is not told again for this long (the
#: health line and ``schedule status`` still show every failed run).
REPEAT_NOTICE_AFTER = timedelta(hours=24)

Launcher = Callable[[str], None]
"""Starts a queued review in the background, given its id."""


#: What a tick did, in the order its summary lists it.
_SUMMARY_LABELS = (
    ("ran", N_("ran")),
    ("missed", N_("missed")),
    ("skipped", N_("skipped")),
    ("failed", N_("failed")),
    ("waiting", N_("waiting")),
    ("sent", N_("sent")),
    ("started_reviews", N_("started reviews")),
)


@dataclass
class TickReport:
    ran: list[str] = field(default_factory=list)
    missed: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    waiting: list[str] = field(default_factory=list)
    sent: list[str] = field(default_factory=list)
    started_reviews: list[str] = field(default_factory=list)
    locked: bool = False
    """Another tick was running, so this one did nothing."""
    paused: bool = False
    """QuestionMe is paused (``questionme pause``), so this tick ran nothing."""

    def summary(self) -> str:
        if self.locked:
            return tr("another scheduler tick is running")
        if self.paused:
            return tr("paused: nothing runs until `questionme resume`, or the pause ends")
        parts = []
        for name, label in _SUMMARY_LABELS:
            items = getattr(self, name)
            if items:
                parts.append(labelled(tr(label), list_sep().join(items)))
        return item_sep().join(parts) or tr("nothing due")


# --------------------------------------------------------------------------------------
# Lock
# --------------------------------------------------------------------------------------


@contextlib.contextmanager
def tick_lock(base: Path | None = None) -> Iterator[bool]:
    path = (base or data_dir()) / LOCK_FILENAME
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


# --------------------------------------------------------------------------------------
# Reviews in the background
# --------------------------------------------------------------------------------------


def spawn_worker(review_id: str) -> None:
    """Run one queued review in a detached process (survives this tick ending)."""
    subprocess.Popen(  # noqa: S603 - fixed argv, no shell
        [sys.executable, "-m", "questionme.jobs.worker", review_id],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        close_fds=True,
    )


def pump_reviews(store: Store, launcher: Launcher, *, max_running: int) -> list[str]:
    """Start queued scheduled reviews while fewer than ``max_running`` are running."""
    from questionme.jobs.runner import recover_interrupted

    recover_interrupted(store)
    running = store.reviews.count(status=ReviewStatus.RUNNING.value)
    started: list[str] = []
    queued = store.reviews.find(status=ReviewStatus.QUEUED.value, order_by="created_at")
    launched: dict[str, str] = state_get(store, SCHEDULER_STATE, "launched", {}) or {}
    now = utcnow()

    def claiming(review_id: str) -> bool:
        """A worker was started for it recently and may still be claiming it."""
        last = launched.get(review_id)
        return bool(last) and now - datetime.fromisoformat(last) < timedelta(minutes=10)

    # A review whose worker has not claimed it yet is still queued, but it is about to run:
    # it counts against `max_running_reviews` like one already running.
    running += sum(1 for r in queued if claiming(r.id))
    for review in queued:
        if running + len(started) >= max_running:
            break
        if review.requested_by.kind is not ActorKind.SCHEDULER:
            continue
        if claiming(review.id):
            continue
        try:
            launcher(review.id)
        except OSError as exc:
            log.warning("could not start a worker for %s: %s", review.id, exc)
            continue
        launched[review.id] = now.isoformat()
        started.append(review.id)
    live = {r.id for r in queued}
    launched = {k: v for k, v in launched.items() if k in live}
    state_set(store, SCHEDULER_STATE, "launched", launched)
    return started


# --------------------------------------------------------------------------------------
# Running one job
# --------------------------------------------------------------------------------------


def _finish(store: Store, run: JobRun, **update: Any) -> JobRun:
    now = utcnow()
    for _ in range(3):
        try:
            return store.job_runs.update(run.model_copy(update={**update, "updated_at": now}))
        except VersionConflictError:
            latest = store.job_runs.get(run.id)
            if latest is None or latest.status in FINAL_RUN_STATUSES:
                return latest or run
            run = latest
    raise VersionConflictError(f"run {run.id} kept changing")


def _record(
    store: Store, job: Job, slot: datetime, status: JobRunStatus, summary: str, now: datetime
) -> JobRun | None:
    try:
        return store.job_runs.add(
            JobRun.for_slot(job.name, slot, status=status, finished_at=now, summary=summary)
        )
    except DuplicateRecordError:
        return None


@dataclass
class Runtime:
    store: Store
    settings: ScheduleSettings
    calendar: MarketCalendar
    notifier: Notifier
    fetcher: Fetch | None
    base: Path | None
    now: datetime
    sources: frozenset[str] | None = None
    """Connector names the fetcher can read (``mcp:mingstreet``...); ``None`` when unknown
    (a fetcher passed in by a caller), which counts as able to read everything."""

    def connected(self, source: str | None) -> bool:
        if source is None or self.sources is None:
            return True
        return self.fetcher is not None and source in self.sources


async def execute(rt: Runtime, job: Job, run: JobRun) -> JobRun:
    """Run ``job`` for a claimed ``run`` and store the outcome."""
    from questionme.review.service import EngineUnavailableError

    ctx = JobContext(
        store=rt.store,
        job=job,
        run=run,
        now=rt.now,
        settings=rt.settings,
        calendar=rt.calendar,
        fetcher=rt.fetcher,
        notifier=rt.notifier,
        base=rt.base,
    )
    error: str | None = None
    result: JobResult | None = None
    try:
        if job.needs_reviews and job.engine_check_first:
            from questionme.review.service import get_engine_factory

            get_engine_factory()  # fail before the job records anything it cannot review
        result = await asyncio.wait_for(job.run(ctx), timeout=job.timeout.total_seconds())
    except TimeoutError:
        error = tr("timed out after {duration}", duration=job.timeout)
    except EngineUnavailableError as exc:
        error = str(exc)
    except JobError as exc:
        error = str(exc)
    except Exception as exc:
        log.exception("scheduled job %s failed", job.name)
        error = f"{type(exc).__name__}: {exc}"
    links = {
        "review_ids": [*run.review_ids, *ctx.queued],
        "decision_ids": [*run.decision_ids, *ctx.decision_ids],
        "problem_ids": [*run.problem_ids, *ctx.problem_ids],
        "delivery_ids": [*run.delivery_ids, *ctx.deliveries],
        "attempts": run.attempts,
    }
    if error is not None:
        failed = _finish(
            rt.store,
            run,
            status=JobRunStatus.FAILED,
            finished_at=utcnow(),
            error=error[:4000],
            **links,
        )
        _tell(
            rt,
            job,
            tr(
                "{job} for {time} failed: {error}",
                job=job.name,
                time=fmt_market_time(run.slot),
                error=error,
            ),
            cause=error,
            run_id=run.id,
        )
        return failed
    assert result is not None
    details = {**run.details, **result.details}
    if ctx.notes:
        details["notes"] = ctx.notes[-20:]
    if result.status is JobRunStatus.WAITING:
        return _finish(
            rt.store,
            run,
            status=JobRunStatus.WAITING,
            summary=result.summary,
            details=details,
            **links,
        )
    return _finish(
        rt.store,
        run,
        status=result.status,
        finished_at=utcnow(),
        summary=result.summary,
        details=details,
        **links,
    )


def _tell(
    rt: Runtime, job: Job, text: str, *, cause: str | None = None, run_id: str | None = None
) -> None:
    """Queue a notice about ``job``. A failure whose ``cause`` was already told in the last
    day is not told again, so one broken setting does not raise a notice at every slot."""
    if cause is not None:
        key = " ".join(cause.split())[:500]
        told = state_get(rt.store, job.name, "_told", {})
        if not isinstance(told, dict):
            told = {}
        at = told.get(key)
        if isinstance(at, str):
            with contextlib.suppress(ValueError):
                if rt.now - datetime.fromisoformat(at) < REPEAT_NOTICE_AFTER:
                    return
        fresh = {
            k: v
            for k, v in told.items()
            if isinstance(v, str) and _recent(v, rt.now, REPEAT_NOTICE_AFTER)
        }
        fresh[key] = rt.now.isoformat()
        state_set(rt.store, job.name, "_told", fresh)
    queue_notice(rt.store, text, job_run_id=run_id, urgent=job.notify_on_failure)


def _recent(at: str, now: datetime, within: timedelta) -> bool:
    try:
        return now - datetime.fromisoformat(at) < within
    except ValueError:
        return False


def due_slots(job: Job, rt: Runtime) -> list[datetime]:
    last_seen = state_get(rt.store, job.name, "_last_seen")
    floor = rt.now - MAX_LOOKBACK
    # On the first look (a fresh install), a slot that just passed still runs; older ones
    # are not missed, because the scheduler was not there to run them.
    first = rt.now - min(job.catch_up, FIRST_LOOK)
    start = max(datetime.fromisoformat(last_seen), floor) if last_seen else first
    cadence = job.cadence_for(rt.settings)
    return list(cadence.slots(start, rt.now, rt.calendar))


async def run_job(rt: Runtime, job: Job, report: TickReport) -> None:
    store = rt.store
    slots = [
        s
        for s in due_slots(job, rt)
        if store.job_runs.get(JobRun.stable_id_for(job.name, s)) is None
    ]
    if slots and not rt.connected(job.needs_source):
        if not for_this_install([job], rt.base):
            # A Mingstreet job where Mingstreet is not offered: nothing is recorded, so
            # nothing about it ever shows (see `for_this_install`).
            state_set(store, job.name, "_last_seen", rt.now.isoformat())
            return
        # Not set up is not a failure: record the slots as skipped, tell nobody, and let
        # `questionme doctor` and `schedule status` say what would switch the job on.
        why = tr("{source} is not connected (run `questionme setup`)", source=job.needs_source)
        for slot in slots:
            if _record(store, job, slot, JobRunStatus.SKIPPED, why, rt.now) is not None:
                report.skipped.append(f"{job.name}@{fmt_market_time(slot)}")
        state_set(store, job.name, "_last_seen", rt.now.isoformat())
        return
    in_window = [s for s in slots if rt.now - s <= job.catch_up]
    to_run = in_window[-1:] if job.coalesce else in_window
    missed: list[datetime] = []
    for slot in slots:
        if slot in to_run:
            continue
        if slot not in in_window:
            if job.record_missed:
                rec = _record(
                    store,
                    job,
                    slot,
                    JobRunStatus.MISSED,
                    tr(
                        "the computer was asleep or off, or the scheduler was not "
                        "running, past this job's catch-up window"
                    ),
                    rt.now,
                )
                if rec is not None:
                    report.missed.append(f"{job.name}@{fmt_market_time(slot)}")
                    missed.append(slot)
        else:
            later = to_run[-1] if to_run else None
            rec = _record(
                store,
                job,
                slot,
                JobRunStatus.SKIPPED,
                (
                    tr("covered by the run for {time}", time=fmt_market_time(later))
                    if later
                    else tr("covered")
                ),
                rt.now,
            )
            if rec is not None:
                report.skipped.append(f"{job.name}@{fmt_market_time(slot)}")
    if missed:  # one notice per job, however long the computer was off
        when = (
            tr("for {time}", time=fmt_market_time(missed[0]))
            if len(missed) == 1
            else tr(
                "{count} times, from {start} to {end}",
                count=len(missed),
                start=fmt_market_time(missed[0]),
                end=fmt_market_time(missed[-1]),
            )
        )
        _tell(
            rt,
            job,
            tr(
                "{job} was missed {when} (the computer was asleep or off, or the scheduler was "
                "not running).",
                job=job.name,
                when=when,
            ),
        )
    just_ran: set[str] = set()
    for slot in to_run:
        try:
            run = store.job_runs.add(
                JobRun.for_slot(
                    job.name,
                    slot,
                    status=JobRunStatus.RUNNING,
                    started_at=rt.now,
                    catch_up=rt.now - slot > LATE,
                    attempts=1,
                )
            )
        except DuplicateRecordError:
            continue  # another tick claimed it
        done = await execute(rt, job, run)
        just_ran.add(done.id)
        _file(report, job, done)
    state_set(store, job.name, "_last_seen", rt.now.isoformat())
    # Runs waiting for a source, and runs a dead tick left running.
    for run in store.job_runs.find(
        job=job.name, status=[JobRunStatus.WAITING.value, JobRunStatus.RUNNING.value]
    ):
        if run.status is JobRunStatus.RUNNING:
            started = run.started_at or run.created_at
            if rt.now - started > STALE_RUN:
                failed = _finish(
                    store,
                    run,
                    status=JobRunStatus.FAILED,
                    finished_at=rt.now,
                    error=tr("interrupted: the scheduler stopped while it ran"),
                )
                _file(report, job, failed)
                _tell(
                    rt,
                    job,
                    tr(
                        "{job} for {time} was interrupted.",
                        job=job.name,
                        time=fmt_market_time(run.slot),
                    ),
                )
            continue
        if rt.now > run.slot + job.retry_until:
            failed = _finish(
                store,
                run,
                status=JobRunStatus.FAILED,
                finished_at=rt.now,
                error=tr("gave up waiting: {why}", why=run.summary or tr("source not ready")),
            )
            _file(report, job, failed)
            _tell(
                rt,
                job,
                tr(
                    "{job} for {time} gave up: {why}",
                    job=job.name,
                    time=fmt_market_time(run.slot),
                    why=run.summary or tr("source not ready"),
                ),
            )
            continue
        if run.id in just_ran:
            continue
        try:
            claimed = store.job_runs.update(
                run.model_copy(
                    update={
                        "status": JobRunStatus.RUNNING,
                        "attempts": run.attempts + 1,
                        "updated_at": rt.now,
                    }
                )
            )
        except VersionConflictError:
            continue
        _file(report, job, await execute(rt, job, claimed))


def _file(report: TickReport, job: Job, run: JobRun) -> None:
    label = f"{job.name}@{fmt_market_time(run.slot)}"
    {
        JobRunStatus.DONE: report.ran,
        JobRunStatus.SKIPPED: report.skipped,
        JobRunStatus.FAILED: report.failed,
        JobRunStatus.WAITING: report.waiting,
        JobRunStatus.MISSED: report.missed,
    }.get(run.status, report.ran).append(label)


# --------------------------------------------------------------------------------------
# Tick
# --------------------------------------------------------------------------------------


def default_fetcher() -> Fetch | None:
    """Reads through the connectors the user's settings allow, or ``None`` if none are set."""
    return default_source()[0]


def default_source() -> tuple[Fetch | None, frozenset[str] | None]:
    """The default fetcher and the names of the connectors behind it.

    The names are ``None`` when the connectors could not be read at all (a broken setting,
    a keychain error): that is a failure to report, not "not set up" to skip quietly.
    """
    try:
        from questionme.config.settings import load_settings
        from questionme.connectors import build_registry

        settings = load_settings()
        conn = connector_settings(settings)
        if conn is None:
            return None, frozenset()
        registry = build_registry(conn, **_registry_kwargs())
    except Exception:
        log.exception("could not build the connector registry")
        return None, None
    if not registry.connectors:
        return None, frozenset()
    return registry.fetch, frozenset(c.name for c in registry.connectors)


def connector_settings(settings: Any) -> Any:
    """The user's connector settings, whether settings keep them as a model or as plain
    data (``Settings.connectors`` is a dict, read through ``connector_settings()``)."""
    from questionme.connectors import ConnectorSettings

    reader = getattr(settings, "connector_settings", None)
    conn = reader() if callable(reader) else getattr(settings, "connectors", None)
    if isinstance(conn, dict):
        conn = ConnectorSettings.model_validate(conn)
    return conn if isinstance(conn, ConnectorSettings) else None


def _registry_kwargs() -> dict[str, Any]:
    """Secrets for connectors come from the keychain as well as the environment (launchd
    gives the scheduler no shell environment)."""
    try:
        from questionme.config.secrets import SecretStore

        store = SecretStore()
        lookup = getattr(store, "lookup", None)
    except Exception:
        return {}
    if not callable(lookup):
        return {}

    def secret(name: str) -> str | None:
        found = lookup(name)
        value = getattr(found, "value", found)
        getter = getattr(value, "get_secret_value", None)
        if callable(getter):
            value = getter()
        return value if isinstance(value, str) and value else None

    return {"secrets": secret}


async def tick_async(
    store: Store,
    *,
    now: datetime | None = None,
    settings: ScheduleSettings | None = None,
    jobs: Sequence[Job] | None = None,
    fetcher: Fetch | None = None,
    notifier: Notifier | None = None,
    launcher: Launcher | None = None,
    base: Path | None = None,
    only: str | None = None,
) -> TickReport:
    settings = settings or load_schedule_settings(base)
    now = now or utcnow()
    sources: frozenset[str] | None = None
    if fetcher is None:
        fetcher, sources = default_source()
    rt = Runtime(
        store=store,
        settings=settings,
        calendar=MarketCalendar(settings.extra_closures),
        notifier=notifier or default_notifier(settings.notifications),
        fetcher=fetcher,
        base=base,
        now=now,
        sources=sources,
    )
    report = TickReport()
    with tick_lock(base) as got:
        if not got:
            report.locked = True
            return report
        previous_tick = state_get(store, SCHEDULER_STATE, "last_tick")
        held = current_pause(store)
        if held is not None and held.active(now):
            # Paused (`questionme pause`): no job runs and no review starts. Each job's
            # slots count as seen, so resuming neither runs them nor reports them missed.
            restart_jobs(store, now, jobs)
            report.paused = True
            state_set(store, SCHEDULER_STATE, "last_tick", now.isoformat())
            return report
        if held is not None and held.until is not None:
            # The pause ran out: every job starts again from when it ended.
            resume(store, now=held.until, jobs=jobs)
        for job in jobs if jobs is not None else all_jobs():
            if only is not None and job.name != only:
                continue
            if not job.enabled(settings):
                # Slots that pass while a job is off are not missed: when it is switched
                # back on it starts from now, as on a fresh install.
                state_set(store, job.name, "_last_seen", now.isoformat())
                continue
            try:
                await run_job(rt, job, report)
            except Exception as exc:  # one broken job never stops the others
                log.exception("scheduling %s failed", job.name)
                report.failed.append(f"{job.name}: {exc}")
        flushed = flush_pending(store, rt.notifier, settings, now=now, base=base)
        report.sent.extend(flushed.sent)
        since = datetime.fromisoformat(previous_tick) if previous_tick else now - timedelta(hours=1)
        pushed = push_critical(store, rt.notifier, settings, since=since, now=now, base=base)
        if pushed is not None:
            report.sent.append(pushed.id)
        data_pushed = push_data_problems(store, rt.notifier, settings, now=now, base=base)
        if data_pushed is not None:
            report.sent.append(data_pushed.id)
        report.started_reviews = pump_reviews(
            store, launcher or spawn_worker, max_running=settings.max_running_reviews
        )
        state_set(store, SCHEDULER_STATE, "last_tick", now.isoformat())
    return report


def tick(store: Store, **kwargs: Any) -> TickReport:
    return asyncio.run(tick_async(store, **kwargs))


def run_now(store: Store, job_name: str, **kwargs: Any) -> JobRun:
    """Run one job now, outside its schedule (``questionme schedule run``)."""
    return asyncio.run(_run_now(store, job_name, **kwargs))


async def _run_now(
    store: Store,
    job_name: str,
    *,
    now: datetime | None = None,
    settings: ScheduleSettings | None = None,
    jobs: Sequence[Job] | None = None,
    fetcher: Fetch | None = None,
    notifier: Notifier | None = None,
    base: Path | None = None,
) -> JobRun:
    shown = jobs or for_this_install(all_jobs(), base)
    job = next((j for j in shown if j.name == job_name), None)
    if job is None:
        raise JobError(tr("no job named {name}", name=repr(job_name)))
    settings = settings or load_schedule_settings(base)
    now = now or utcnow()
    held = current_pause(store)
    if held is not None and held.active(now):
        # A job run by hand would queue scheduled reviews that no tick starts until the
        # pause ends, and then they would run (and spend) after all.
        raise JobError(
            tr(
                "QuestionMe is {pause}, so no scheduled job runs, even by hand (`questionme "
                "resume` ends the pause). A review you start yourself (`questionme review`) "
                "still runs.",
                pause=held.line(),
            )
        )
    sources: frozenset[str] | None = None
    if fetcher is None:
        fetcher, sources = default_source()
    rt = Runtime(
        store,
        settings,
        MarketCalendar(settings.extra_closures),
        notifier or default_notifier(settings.notifications),
        fetcher,
        base,
        now,
        sources=sources,
    )
    if not rt.connected(job.needs_source):
        # As the tick does: not set up is not a failure, so nothing is recorded or told.
        raise JobError(
            tr(
                "{job} needs {source}, which is not connected yet; connect it with "
                "`questionme setup`",
                job=job.name,
                source=job.needs_source,
            )
        )
    run = store.job_runs.add(
        JobRun.for_slot(
            job.name,
            now.replace(microsecond=0),
            status=JobRunStatus.RUNNING,
            started_at=now,
            attempts=1,
            details={"manual": True},
        )
    )
    return await execute(rt, job, run)
