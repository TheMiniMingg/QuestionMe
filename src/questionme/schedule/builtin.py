"""The built-in scheduled jobs (Roadmap v3 step 5).

* ``decision_sweep``, 08:15, 12:30 and 16:30 ET on trading days: journal, trades, engine
  records, Owner controls and data health; postmortems.
* ``morning_digest``, 08:45 ET on trading days: 3 to 5 questions, a health line, notices.
* ``top_picks``, 11:00 and 15:30 ET on trading days: reviews new picks, then one
  notification.
* ``learning_report``, day 1 of each month at 18:00 ET: proposals from your responses and
  outcomes.
* ``trade_check``, 12:45 and 16:45 ET on trading days: your broker trades against their
  plans (``brokers/job.py``); skipped until you turn trade reading on.
* ``change_triggers`` (every 15 minutes) and ``weekly_deep_review`` (Saturdays 09:00 ET)
  for targets you watch (``schedule/watch.py``).

Times come from the schedule settings.
"""

from __future__ import annotations

from datetime import timedelta

from questionme.i18n import N_, tr
from questionme.schedule.cadence import daily, monthly
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.jobs import Job, JobContext, JobResult
from questionme.schedule.settings import ScheduleSettings
from questionme.schedule.sweeps import clear_digest_sections, digest_sections, run_sweep
from questionme.schedule.top_picks import run_top_picks
from questionme.schemas import Delivery, DeliveryKind, JobRunStatus


async def run_digest(ctx: JobContext) -> JobResult:
    from questionme.schedule.delivery import NullNotifier
    from questionme.schedule.digest import build_and_send

    # The sweeps' sections are cleared only once the digest is out: a digest that fails
    # leaves them for the next one instead of losing them.
    sections = digest_sections(ctx.store)
    sent = build_and_send(
        ctx.store,
        ctx.settings,
        ctx.notifier or NullNotifier(),
        now=ctx.now,
        job_run_id=ctx.run.id,
        base=ctx.base,
        extra_sections=sections,
    )
    clear_digest_sections(ctx.store, sections)
    ctx.deliveries.append(sent.id)
    return JobResult(
        summary=tr(
            "digest with {count} question(s): {path}", count=len(sent.question_ids), path=sent.path
        )
    )


async def run_learning(ctx: JobContext) -> JobResult:
    from questionme.schedule.delivery import NullNotifier, send_now
    from questionme.schedule.learning import previous_month, propose, render_report

    month = previous_month(ctx.slot)
    proposals = propose(ctx.store, month, min_questions=ctx.settings.learning.min_questions)
    body = render_report(ctx.store, month, proposals)
    delivery = ctx.store.deliveries.add(
        Delivery(
            id=Delivery.make_id(),
            kind=DeliveryKind.REPORT,
            title=tr("QuestionMe learning report for {month}", month=month),
            job_run_id=ctx.run.id,
            details={"proposal_ids": [p.id for p in proposals]},
        )
    )
    sent = send_now(
        ctx.store,
        delivery,
        ctx.notifier or NullNotifier(),
        message=tr(
            "{count} proposed change(s); nothing changes until you approve.", count=len(proposals)
        ),
        body=body,
        base=ctx.base,
        desktop=bool(proposals),  # an empty report is kept as a file, not shown
    )
    ctx.deliveries.append(sent.id)
    status = JobRunStatus.DONE if proposals else JobRunStatus.SKIPPED
    return JobResult(
        status=status,
        summary=tr("{count} proposal(s) for {month}", count=len(proposals), month=month),
    )


def _digest_cadence(s: ScheduleSettings):
    return daily(s.digest.at, tz=MARKET_TZ)


def _top_picks_cadence(s: ScheduleSettings):
    return daily(*s.top_picks.times, tz=MARKET_TZ)


def _sweep_cadence(s: ScheduleSettings):
    return daily(*s.sweep.times, tz=MARKET_TZ)


def _learning_cadence(s: ScheduleSettings):
    return monthly(s.learning.day, s.learning.at, tz=MARKET_TZ)


DECISION_SWEEP = Job(
    name="decision_sweep",
    description=N_(
        "Sweep decision sources (journal, trades, engines, Owner controls, data health) "
        "and run postmortems on closed trades and marked calls."
    ),
    cadence=_sweep_cadence,
    run=run_sweep,
    catch_up=timedelta(hours=12),
    needs_reviews=True,
    needs_source="mcp:mingstreet",
    timeout=timedelta(minutes=5),
)

MORNING_DIGEST = Job(
    name="morning_digest",
    description=N_("Morning digest before the open: 3 to 5 questions, a health line and notices."),
    cadence=_digest_cadence,
    run=run_digest,
    catch_up=timedelta(hours=7),
    notify_on_failure=True,
)

TOP_PICKS = Job(
    name="top_picks",
    description=N_(
        "After each Mingstreet Top Picks run: review new picks and send 1 to 3 "
        "questions before they are placed."
    ),
    cadence=_top_picks_cadence,
    run=run_top_picks,
    catch_up=timedelta(hours=3),
    retry_until=timedelta(hours=4),
    notify_on_failure=True,
    needs_reviews=True,
    needs_source="mcp:mingstreet",
)

LEARNING_REPORT = Job(
    name="learning_report",
    description=N_(
        "Monthly learning report: proposed check and ranking changes, applied only "
        "after you approve and the exams pass."
    ),
    cadence=_learning_cadence,
    run=run_learning,
    catch_up=timedelta(days=7),
)


def _trade_jobs() -> tuple[Job, ...]:
    from questionme.brokers.job import TRADE_CHECK

    return (TRADE_CHECK,)


def _watch_jobs() -> tuple[Job, ...]:
    from questionme.schedule.watch import WATCH_JOBS

    return WATCH_JOBS


BUILTIN_JOBS: tuple[Job, ...] = (
    DECISION_SWEEP,
    MORNING_DIGEST,
    TOP_PICKS,
    LEARNING_REPORT,
    *_trade_jobs(),
    *_watch_jobs(),
)
