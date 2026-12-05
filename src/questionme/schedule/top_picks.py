"""After each Mingstreet Top Picks run (11:00 and 15:30 ET on trading days).

The job starts at the run's time and checks until the run's results are published (their
``built_at`` is at or after the run). Then each new pick (a trade the run opened, or a pick
in the actionable group not seen before) gets a short review, and one desktop notification
with 1 to 3 questions follows once those reviews finish, before the pick is placed. A run
with no new picks sends nothing. A run whose results never appear within the wait is
recorded as failed and the user is told at once.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from questionme.connectors.base import ConnectorError
from questionme.connectors.mingstreet import TARGET_SCHEME
from questionme.i18n import list_sep, tr
from questionme.review.service import resolve_target
from questionme.review.untrusted import clean
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.jobs import JobContext, JobError, JobResult
from questionme.schedule.sweeps import parse_time, record_source_health, symbol_of
from questionme.schemas import DeliveryKind, JobRunStatus, ReviewDepth

#: A trade counts as opened by this run if it opened within this long before the run time
#: (Mingstreet stamps trades with the run's start).
OPENED_SLACK = timedelta(minutes=10)
MAX_SEEN = 1000


def _pick_key(pick: dict[str, Any]) -> str:
    return f"{pick.get('symbol')}|{pick.get('side')}|{pick.get('first_seen')}"


async def run_top_picks(ctx: JobContext) -> JobResult:
    picks, item = await ctx.mingstreet("get_top_picks", max_items=20)
    if not isinstance(picks, dict):
        raise ConnectorError("get_top_picks returned an unexpected shape")
    built = parse_time(picks.get("built_at")) or item.source.as_of
    slot = ctx.slot
    if ctx.run.details.get("manual"):
        # Run by hand: follow up on the latest scheduled run rather than wait for one.
        latest = ctx.job.cadence_for(ctx.settings).latest(
            ctx.now, ctx.calendar, lookback=timedelta(days=7)
        )
        slot = latest or slot
    run_label = slot.astimezone(MARKET_TZ).strftime("%H:%M ET")
    if built is None or built < slot - timedelta(minutes=1):
        if ctx.run.details.get("manual"):
            raise JobError(tr("the {run} Top Picks run has not been published yet", run=run_label))
        if ctx.now - slot > timedelta(minutes=ctx.settings.top_picks.wait_minutes):
            raise JobError(
                tr(
                    "the {run} Top Picks run was not published within {minutes} minutes "
                    "(latest results built {built})",
                    run=run_label,
                    minutes=ctx.settings.top_picks.wait_minutes,
                    built=built.isoformat() if built else tr("at an unknown time"),
                )
            )
        return JobResult(
            status=JobRunStatus.WAITING,
            summary=tr("the {run} Top Picks run has not been published yet", run=run_label),
        )
    record_source_health(ctx, mingstreet_as_of=built.isoformat())
    track, _ = await ctx.mingstreet("get_track_record", recent_closed=0)
    seen: list[str] = ctx.state_get("seen", [])
    new: dict[str, dict[str, Any]] = {}
    open_trades = track.get("open_trades") if isinstance(track, dict) else None
    for trade in open_trades or []:
        if not isinstance(trade, dict):
            continue
        opened = parse_time(trade.get("entry_date"))
        sym = symbol_of(trade.get("symbol"))
        key = f"trade:{trade.get('id')}"
        if sym and opened and opened >= slot - OPENED_SLACK and key not in seen:
            new[sym] = {
                "key": key,
                "symbol": sym,
                "side": trade.get("side"),
                "what": tr("trade {id} opened by this run", id=clean(str(trade.get("id")), 40)),
            }
    include_watch = ctx.settings.top_picks.include_watch
    for pick in picks.get("picks") or []:
        if not isinstance(pick, dict):
            continue
        sym = symbol_of(pick.get("symbol"))
        group = str(pick.get("group") or "")
        key = f"pick:{_pick_key(pick)}"
        if sym is None or key in seen:
            continue
        if sym in new:  # also opened as a trade by this run: one review covers both
            new[sym].setdefault("also", []).append(key)
            continue
        if group == "actionable" or (include_watch and group == "watch"):
            new[sym] = {
                "key": key,
                "symbol": sym,
                "side": pick.get("side"),
                "what": tr("{group} pick", group=clean(group, 20)),
            }
    if not new:
        return JobResult(
            status=JobRunStatus.SKIPPED, summary=tr("no new picks in the {run} run", run=run_label)
        )
    review_ids: list[str] = []
    for sym, info in new.items():
        side = clean(str(info.get("side") or ""), 20)
        target = resolve_target(
            ctx.store,
            f"{TARGET_SCHEME}top_pick/{sym}",
            name=f"Top Pick {sym} {side}".strip(),
            attributes={"schedule_group": "trade", "symbol": sym},
        )
        review = ctx.queue_review(
            target,
            depth=ReviewDepth.QUICK,
            max_questions=ctx.settings.top_picks.max_questions,
            angle=tr(
                "New Top Pick from the {run} run ({what}), before it is placed. Question its "
                "setup, events before expiry, overlap with the book, and the gap between model "
                "prices and real fills.",
                run=run_label,
                what=info["what"],
            ),
            instance=info["key"],
        )
        if review is not None:
            review_ids.append(review.id)
            # At the daily cap nothing is marked, so it is tried again next run.
            seen.extend([str(info["key"]), *(str(k) for k in info.get("also", []))])
    ctx.state_set("seen", seen[-MAX_SEEN:])
    if review_ids:
        names = list_sep().join(new)
        ctx.deliver_when_done(
            review_ids,
            kind=DeliveryKind.NOTIFICATION,
            title=f"Top Picks {run_label}: {names}"[:300],
            max_questions=ctx.settings.top_picks.max_questions,
            due_in=timedelta(minutes=25),
            details={"symbols": list(new)},
        )
    return JobResult(
        summary=tr(
            "{count} new pick(s) in the {run} run: {symbols}; {queued} review(s) queued",
            count=len(new),
            run=run_label,
            symbols=list_sep().join(new),
            queued=len(review_ids),
        ),
        details={"symbols": list(new)},
    )
