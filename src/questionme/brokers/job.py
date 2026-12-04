"""The scheduled trade check: read new trades, compare them with their plans, ask.

Runs at 12:45 and 16:45 ET on trading days (after the decision sweep, so the midday run
catches the morning's entries and the late run the whole session). While trade reading is
off, or no source is on, a run is recorded as skipped and touches nothing: it does not open
the trades database, read a file or call a broker. Turn the job itself off with
``"enabled": {"trade_check": false}`` in the schedule settings.

The check uses no model, so it runs without a provider and does not count toward the daily
cap on scheduled reviews. New questions go out as one notification once the run is done.
"""

from __future__ import annotations

from datetime import timedelta

from questionme.i18n import N_, labelled, list_sep, tr
from questionme.schedule.cadence import daily
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.jobs import Job, JobContext, JobResult
from questionme.schemas import Actor, JobRunStatus

JOB_NAME = "trade_check"
TIMES = ("12:45", "16:45")
CHECK_ACTOR = Actor.system("questionme-trade-check")


async def run_trade_check(ctx: JobContext) -> JobResult:
    from questionme.brokers import service
    from questionme.config.settings import load_settings

    settings = load_settings(ctx.base)
    trade = settings.trade_settings()
    if not trade.active_sources():
        why = tr("trade reading is off") if not trade.enabled else tr("no trade source is on")
        return JobResult(status=JobRunStatus.SKIPPED, summary=why)
    runs = await service.sync(base=ctx.base, now=ctx.now, trade=trade)
    added = sum(r.added for r in runs)
    failed = {r.source for r in runs if r.error}
    for r in runs:
        if r.error:
            ctx.notice(
                tr("Could not read trades from {source}: {error}", source=r.source, error=r.error)
            )
        for w in r.warnings[:3]:
            ctx.note(labelled(r.source, w))
    if not trade.active_plans():
        return JobResult(
            status=JobRunStatus.SKIPPED,
            summary=tr(
                "{count} new fill(s) read; no plan source is on, so nothing was compared",
                count=added,
            ),
        )
    result = await service.check(
        ctx.store,
        base=ctx.base,
        now=ctx.now,
        fetch=ctx.fetcher,
        requested_by=CHECK_ACTOR,
        settings=settings,
        skip_sources=failed,
    )
    for w in result.warnings[:5]:
        ctx.note(w)
    report = result.report
    if report.asked:
        ctx.deliver_when_done(
            report.review_ids,
            title=tr("Trades that differ from their plans"),
            max_questions=3,
            due_in=timedelta(minutes=5),
            details={"trade_check": True},
        )
    summary = tr(
        "{added} new fill(s); {positions} position(s) checked against {plans}: {asked} "
        "question(s) asked, {already} already asked, {held} held for a later run",
        added=added,
        positions=report.positions,
        plans=list_sep().join(result.plan_sources) or tr("no plans"),
        asked=len(report.asked),
        already=report.already_asked,
        held=report.held,
    )
    return JobResult(
        summary=summary,
        details={"added": added, "asked": len(report.asked), "review_ids": report.review_ids},
    )


TRADE_CHECK = Job(
    name=JOB_NAME,
    description=N_(
        "Read new trades from the broker sources you turned on and ask about trades that differ "
        "from their plans. Skipped until you turn trade reading on."
    ),
    cadence=daily(*TIMES, tz=MARKET_TZ),
    run=run_trade_check,
    catch_up=timedelta(hours=6),
    timeout=timedelta(minutes=5),
)
