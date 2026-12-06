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

import logging
from datetime import timedelta
from typing import Any

from questionme.i18n import N_, labelled, list_sep, tr, use_language
from questionme.schedule.cadence import daily
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.jobs import Job, JobContext, JobResult
from questionme.schemas import Actor, JobRunStatus

JOB_NAME = "trade_check"
TIMES = ("12:45", "16:45")
CHECK_ACTOR = Actor.system("questionme-trade-check")

log = logging.getLogger(__name__)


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
    source_reviews = _source_questions(ctx, settings, trade, runs)
    if not trade.active_plans():
        _deliver(ctx, source_reviews, [])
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
    _deliver(ctx, source_reviews, report.review_ids if report.asked else [])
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


def _deliver(ctx: JobContext, source_reviews: list[str], trade_reviews: list[str]) -> None:
    """One notification for the run: a source that could not be read comes first."""
    if not (source_reviews or trade_reviews):
        return
    ctx.deliver_when_done(
        [*source_reviews, *trade_reviews],
        title=(
            tr("A trade source could not be read, and trades differ from their plans")
            if source_reviews and trade_reviews
            else tr("Trades that differ from their plans")
            if trade_reviews
            else tr("A trade source could not be read")
        ),
        max_questions=3,
        due_in=timedelta(minutes=5),
        details={"trade_check": True},
    )


def _source_questions(ctx: JobContext, settings: Any, trade: Any, runs: Any) -> list[str]:
    """Each source whose read failed becomes a question (``I couldn't read ...``), asked once
    and carried while open, like a review's source problem; one that read fine settles its
    open ones. Returns the reviews that asked something new."""
    from questionme.brokers.adapters.webull_mcp import signin_failure_hint
    from questionme.review.sources import record_trade_source, trade_source_read

    configs = {c.name: c for c in trade.active_sources()}
    reviews: list[str] = []
    for r in runs:
        try:
            if not r.error:
                trade_source_read(ctx.store, r.source, now=ctx.now)
                continue
            cfg = configs.get(r.source)
            fix = None
            if cfg is not None and cfg.kind == "webull_mcp":
                with use_language(settings.display.questions_in()):
                    fix = signin_failure_hint(
                        r.error, name=r.source, region=cfg.region, paper=cfg.webull_paper
                    )
            review_id, _ = record_trade_source(
                ctx.store,
                r.source,
                r.error,
                requested_by=CHECK_ACTOR,
                fix=fix,
                last_ok=r.last_ok,
                language=settings.display.questions_in(),
                now=ctx.now,
            )
            if review_id:
                reviews.append(review_id)
        except Exception:  # never lose the trade check over its own source question
            log.exception("could not raise the trade source question for %s", r.source)
    return reviews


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
