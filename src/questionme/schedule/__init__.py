"""Schedules and delivery (Roadmap v3 step 5).

A scheduler that runs on the user's own computer (launchd on macOS, a systemd user timer on
Linux), catches up after sleep, and puts questions in front of the user at the right
moment: a morning digest before the open, a notification after each Top Picks run, critical
items at once, and a monthly learning report. See ``docs/schedule.md``.

Other packages add jobs with :func:`register_job` or the ``questionme.jobs`` entry-point
group.
"""

from questionme.schedule.cadence import Cadence, daily, every, monthly, weekly
from questionme.schedule.calendar import MARKET_TZ, MarketCalendar
from questionme.schedule.jobs import (
    SCHEDULER,
    Job,
    JobContext,
    JobError,
    JobResult,
    SourceUnavailableError,
    all_jobs,
    register_job,
    state_get,
    state_set,
    unregister_job,
)

__all__ = [
    "MARKET_TZ",
    "SCHEDULER",
    "Cadence",
    "Job",
    "JobContext",
    "JobError",
    "JobResult",
    "MarketCalendar",
    "SourceUnavailableError",
    "all_jobs",
    "daily",
    "every",
    "monthly",
    "register_job",
    "state_get",
    "state_set",
    "unregister_job",
    "weekly",
]
