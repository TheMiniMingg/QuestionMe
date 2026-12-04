"""Scheduled sweeps of the decision sources: journal, trades, engine records, Owner controls,
and data health (Mingstreet first).

Each sweep reads only what changed since the last one (a cursor kept in job state), records
new decisions, queues short reviews where a question could matter before acting (a new
journal call, a new trade, a rule change, newly failing audit checks), and hands closed
trades and marked calls to :mod:`questionme.schedule.postmortem`. What it found is listed in
the next digest. Everything read is untrusted data: text from the sources is quoted, never
followed, and every number shown comes from the source or from code.
"""

from __future__ import annotations

import json
import re
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any

from questionme.connectors.base import ConnectorError
from questionme.connectors.mingstreet import TARGET_SCHEME
from questionme.i18n import N_, item_sep, labelled, list_sep, tr
from questionme.review.service import record_decision, resolve_target
from questionme.review.untrusted import clean
from questionme.schedule import postmortem
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.health import SCHEDULER_STATE
from questionme.schedule.jobs import JobContext, JobResult, state_get, state_set
from questionme.schedule.settings import JOURNAL_OUTCOMES
from questionme.schemas import (
    Actor,
    ActorKind,
    DecisionKind,
    JobRunStatus,
    Target,
)

SYMBOL = re.compile(r"^[A-Z][A-Z0-9.\-]{0,7}$")
DIGEST_SECTIONS = "digest_sections"
#: Digest section headings (stored in English, shown translated).
POSTMORTEMS = N_("Postmortems")
DATA_HEALTH = N_("Data health")
DECISION_SOURCES = N_("Decision sources")
MAX_SEEN = 3000


def parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    # Mingstreet writes dates without a zone in market time (a bare date is its midnight).
    return dt if dt.tzinfo else dt.replace(tzinfo=MARKET_TZ)


def symbol_of(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    sym = value.strip().upper().lstrip("$")
    return sym if SYMBOL.fullmatch(sym) else None


def add_digest_items(ctx: JobContext, heading: str, items: list[str]) -> None:
    if not items:
        return
    sections: dict[str, list[str]] = state_get(ctx.store, SCHEDULER_STATE, DIGEST_SECTIONS, {})
    sections.setdefault(heading, []).extend(items)
    sections[heading] = sections[heading][-50:]
    state_set(ctx.store, SCHEDULER_STATE, DIGEST_SECTIONS, sections)


def digest_sections(ctx_store: Any) -> list[tuple[str, list[str]]]:
    """The sections waiting for the next digest (left in place until it is sent)."""
    sections: dict[str, list[str]] = state_get(ctx_store, SCHEDULER_STATE, DIGEST_SECTIONS, {})
    return list(sections.items())


def clear_digest_sections(ctx_store: Any, shown: list[tuple[str, list[str]]]) -> None:
    """Drop the items a sent digest showed; anything added since stays for the next one."""
    sections: dict[str, list[str]] = state_get(ctx_store, SCHEDULER_STATE, DIGEST_SECTIONS, {})
    done = {heading: set(items) for heading, items in shown}
    left = {
        heading: kept
        for heading, items in sections.items()
        if (kept := [i for i in items if i not in done.get(heading, set())])
    }
    state_set(ctx_store, SCHEDULER_STATE, DIGEST_SECTIONS, left)


def record_source_health(ctx: JobContext, **values: Any) -> None:
    sources: dict[str, Any] = state_get(ctx.store, SCHEDULER_STATE, "sources", {}) or {}
    sources.update(values)
    state_set(ctx.store, SCHEDULER_STATE, "sources", sources)


def _seen(ctx: JobContext, key: str) -> dict[str, Any]:
    return ctx.state_get(key, {}) or {}


def _remember(ctx: JobContext, key: str, seen: dict[str, Any]) -> None:
    if len(seen) > MAX_SEEN:
        seen = dict(list(seen.items())[-MAX_SEEN:])
    ctx.state_set(key, seen)


def _top_pick_target(ctx: JobContext, symbol: str, name: str, group: str) -> Target:
    return resolve_target(
        ctx.store,
        f"{TARGET_SCHEME}top_pick/{symbol}",
        name=name,
        attributes={"schedule_group": group, "symbol": symbol},
    )


def recently_reviewed(ctx: JobContext, target: Target, within: timedelta) -> bool:
    recent = ctx.store.reviews.find(
        target_id=target.id, order_by="created_at", descending=True, limit=1
    )
    return bool(recent) and ctx.now - recent[0].created_at < within


# --------------------------------------------------------------------------------------
# Trades (Top Picks track record)
# --------------------------------------------------------------------------------------


async def sweep_trades(ctx: JobContext, since: datetime) -> list[str]:
    results, item = await ctx.mingstreet("get_track_record", recent_closed=25)
    if not isinstance(results, dict):
        raise ConnectorError("get_track_record returned an unexpected shape")
    if item.source.as_of:
        record_source_health(ctx, mingstreet_as_of=item.source.as_of.isoformat())
    seen = _seen(ctx, "trades_seen")
    try:
        return await _sweep_trades(ctx, since, results, seen)
    finally:  # what was recorded stays recorded, even if a later item fails
        _remember(ctx, "trades_seen", seen)


async def _sweep_trades(
    ctx: JobContext, since: datetime, results: dict[str, Any], seen: dict[str, Any]
) -> list[str]:
    lines: list[str] = []
    settings = ctx.settings
    for trade in results.get("open_trades") or []:
        if not isinstance(trade, dict):
            continue
        tid, sym = str(trade.get("id") or ""), symbol_of(trade.get("symbol"))
        if not tid or sym is None or tid in seen:
            continue
        seen[tid] = "open"
        opened = parse_time(trade.get("entry_date"))
        if opened is not None and opened < since:
            continue  # opened before QuestionMe started watching
        side = clean(str(trade.get("side") or ""), 20)
        decision, _ = record_decision(
            ctx.store,
            tr("Top Pick opened: {symbol} {side} ({id})", symbol=sym, side=side, id=tid),
            decided_by=Actor(kind=ActorKind.SYSTEM, name="mingstreet:top_picks"),
            kind=DecisionKind.TRADE_OPEN,
            instrument=sym,
        )
        ctx.decision_ids.append(decision.id)
        target = _top_pick_target(ctx, sym, f"Top Pick {sym} {side}", "trade")
        line = tr("New Top Picks trade {id}", id=tid)
        if settings.sweep.review_new_trades and not recently_reviewed(
            ctx, target, timedelta(hours=6)
        ):
            review = ctx.queue_review(
                target,
                angle=tr(
                    "A new Top Picks trade was opened ({id}). Question its setup, events "
                    "before expiry, overlap with the book, and model price versus real fill.",
                    id=tid,
                ),
                max_questions=3,
            )
            if review:
                line += tr(": review {id} queued", id=review.id)
        lines.append(line)
    for trade in results.get("recent_closed") or []:
        if not isinstance(trade, dict):
            continue
        tid, sym = str(trade.get("id") or ""), symbol_of(trade.get("symbol"))
        closed_at = parse_time(trade.get("exit_date"))
        if not tid or sym is None or seen.get(tid) == "closed":
            continue
        if closed_at is not None and closed_at < since and tid not in seen:
            seen[tid] = "closed"  # closed before QuestionMe started watching
            continue
        seen[tid] = "closed"
        pnl = trade.get("option_pnl_pct")
        pnl_pct = float(pnl) if isinstance(pnl, int | float) else None
        # `postmortem.top_picks` turns off the review (the part that costs money); a loss
        # past `log_problem_loss_pct` is still recorded and logged as a problem, so the
        # caught-before rate keeps counting it.
        review = settings.postmortem.top_picks
        if not review and not _past(pnl_pct, settings.postmortem.log_problem_loss_pct):
            continue
        outcome = postmortem.Outcome(
            key=f"top_pick:{tid}",
            title=f"Top Pick {sym} {clean(str(trade.get('side') or ''), 20)} ({tid})",
            kind=DecisionKind.TRADE_CLOSE,
            instrument=sym,
            closed_at=closed_at,
            result_pct=pnl_pct,
            facts={
                N_("close reason"): trade.get("close_reason") or trade.get("status"),
                N_("structure"): trade.get("structure"),
                N_("entry price"): trade.get("entry_price"),
                N_("exit mark"): trade.get("mark_price"),
                N_("entry spot"): trade.get("entry_spot"),
                N_("exit spot"): trade.get("last_spot"),
                N_("opened"): trade.get("entry_date"),
                N_("closed"): trade.get("exit_date"),
            },
            related_locators=[f"{TARGET_SCHEME}top_pick/{sym}", f"{TARGET_SCHEME}stock/{sym}"],
        )
        done = postmortem.handle(
            ctx,
            outcome,
            review=review,
            problem_below_pct=settings.postmortem.log_problem_loss_pct,
        )
        if done:
            add_digest_items(ctx, POSTMORTEMS, [done.line])
    return lines


# --------------------------------------------------------------------------------------
# Engines and Owner controls (what changed since the last sweep)
# --------------------------------------------------------------------------------------


def _sweep_engines(ctx: JobContext, engine_block: Any, seen: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    settings = ctx.settings
    if not isinstance(engine_block, dict):
        raise ConnectorError("whats_changed_for_me returned an unexpected engines block")
    for trade in engine_block.get("closed") or []:
        if not isinstance(trade, dict):
            continue
        sym = symbol_of(trade.get("symbol"))
        engine = clean(str(trade.get("made_by") or "engine"), 40)
        key = f"{engine}|{sym}|{trade.get('side')}|{trade.get('opened')}"
        if sym is None or seen.get(key) == "closed":
            continue
        seen[key] = "closed"
        result = trade.get("result_pct")
        result_pct = float(result) if isinstance(result, int | float) else None
        title = f"{engine} engine {sym} {clean(str(trade.get('side') or ''), 20)}"
        # A review for a loss past `engine_loss_pct`; the outcome is recorded (and logged as a
        # problem) for a loss past `log_problem_loss_pct`, even when that is the smaller loss.
        review = _past(result_pct, settings.postmortem.engine_loss_pct)
        if not review and not _past(result_pct, settings.postmortem.log_problem_loss_pct):
            continue
        outcome = postmortem.Outcome(
            key=f"engine:{key}",
            title=title,
            kind=DecisionKind.TRADE_CLOSE,
            instrument=sym,
            closed_at=parse_time(trade.get("closed")),
            result_pct=result_pct,
            facts={
                N_("engine"): engine,
                N_("status"): trade.get("status"),
                N_("opened"): trade.get("opened"),
                N_("closed"): trade.get("closed"),
            },
            related_locators=[f"{TARGET_SCHEME}engine/{engine}", f"{TARGET_SCHEME}stock/{sym}"],
        )
        done = postmortem.handle(
            ctx,
            outcome,
            review=review,
            problem_below_pct=settings.postmortem.log_problem_loss_pct,
        )
        if done:
            add_digest_items(ctx, POSTMORTEMS, [done.line])
    opened = [t for t in engine_block.get("opened") or [] if isinstance(t, dict)]
    new_opens = 0
    for trade in opened:
        key = (
            f"{trade.get('made_by')}|{trade.get('symbol')}|{trade.get('side')}|"
            f"{trade.get('opened')}"
        )
        if key not in seen:
            seen[key] = "open"
            new_opens += 1
    if new_opens:
        lines.append(tr("{count} new engine trade(s) opened", count=new_opens))
    return lines


async def sweep_changes(
    ctx: JobContext, since: datetime, *, engines: bool, controls: bool
) -> list[str]:
    results, _ = await ctx.mingstreet("whats_changed_for_me", since=since.isoformat())
    if not isinstance(results, dict):
        raise ConnectorError("whats_changed_for_me returned an unexpected shape")
    lines: list[str] = []
    if engines:
        seen = _seen(ctx, "engine_trades_seen")
        try:
            lines += _sweep_engines(ctx, results.get("engines") or {}, seen)
        finally:
            _remember(ctx, "engine_trades_seen", seen)
    if controls:
        for change in results.get("control_changes") or []:
            text = clean(json.dumps(change, sort_keys=True, default=str), 600)
            seen_controls = _seen(ctx, "controls_seen")
            if text in seen_controls:
                continue
            seen_controls[text] = True
            _remember(ctx, "controls_seen", seen_controls)
            decision, target = record_decision(
                ctx.store,
                tr("Owner control changed: {change}", change=text),
                decided_by=Actor(kind=ActorKind.SYSTEM, name="mingstreet:owner_controls"),
                kind=DecisionKind.RULE_CHANGE,
            )
            target = resolve_target(
                ctx.store,
                target.locator,
                kind=target.kind,
                attributes={"schedule_group": "rule_change"},
            )
            ctx.decision_ids.append(decision.id)
            review = ctx.queue_review(
                target,
                angle=tr(
                    "An Owner control on Mingstreet changed (a stop on new trades, avoided "
                    "names or the risk dial). Question what it assumes and what it affects."
                ),
                max_questions=3,
            )
            lines.append(
                tr("Owner control changed")
                + (tr(": review {id} queued", id=review.id) if review else "")
            )
    return lines


# --------------------------------------------------------------------------------------
# Journal
# --------------------------------------------------------------------------------------


def _past(result_pct: float | None, threshold: float) -> bool:
    """The result is a loss at or below ``threshold`` (a negative percentage)."""
    return result_pct is not None and result_pct <= threshold


def _outcome_of(entry: dict[str, Any]) -> str | None:
    for key in ("result", "outcome", "marked"):
        value = entry.get(key)
        if isinstance(value, dict):
            value = value.get("outcome") or value.get("result") or value.get("verdict")
        if isinstance(value, str) and value.lower() in JOURNAL_OUTCOMES:
            return value.lower()
    return None


def _written_at(entry: dict[str, Any]) -> datetime | None:
    for key in ("written_at", "created_at", "at", "time"):
        if (dt := parse_time(entry.get(key))) is not None:
            return dt
    return None


async def sweep_journal(ctx: JobContext, since: datetime) -> list[str]:
    window = min(since, ctx.now - timedelta(days=45))
    results, _ = await ctx.mingstreet("get_journal", since=window.date().isoformat(), limit=100)
    if not isinstance(results, dict):
        raise ConnectorError("get_journal returned an unexpected shape")
    seen = _seen(ctx, "journal_seen")
    authors = [a.lower() for a in ctx.settings.sweep.journal_authors]
    lines: list[str] = []
    try:
        for entry in results.get("entries") or []:
            if not isinstance(entry, dict) or not entry.get("id"):
                continue
            eid = str(entry["id"])[:40]
            author = str(entry.get("author") or "")
            if authors and not any(a in author.lower() for a in authors):
                continue
            call = entry.get("call") if isinstance(entry.get("call"), dict) else None
            subject = symbol_of(call.get("subject")) if call else None
            verdict = _outcome_of(entry)
            if eid not in seen:
                written = _written_at(entry)
                seen[eid] = verdict
                if written is not None and written < since:
                    continue  # written before QuestionMe was watching
                summary = clean(str(entry.get("text") or ""), 1500) or tr("(no text)")
                decision, target = record_decision(
                    ctx.store,
                    tr("Journal entry {id}: {text}", id=eid, text=summary),
                    decided_by=Actor(kind=ActorKind.SYSTEM, name="mingstreet:journal"),
                    kind=DecisionKind.RESEARCH_CALL,
                    instrument=subject,
                )
                target = resolve_target(
                    ctx.store,
                    target.locator,
                    kind=target.kind,
                    attributes={"schedule_group": "journal", "journal_id": eid},
                )
                ctx.decision_ids.append(decision.id)
                line = tr("New journal entry {id}", id=eid)
                if call and ctx.settings.sweep.review_new_journal_calls:
                    review = ctx.queue_review(
                        target,
                        angle=tr(
                            "A new forward-looking call in the journal. Question its premises, "
                            "what would prove it wrong, and the events before its by-date."
                        ),
                        max_questions=3,
                    )
                    if review:
                        line += tr(": review {id} queued", id=review.id)
                lines.append(line)
                continue
            if verdict and seen.get(eid) != verdict:
                seen[eid] = verdict
                # `journal_outcomes` chooses the verdicts that get a review; a call marked
                # wrong is still recorded and logged as a problem without one.
                review = verdict in ctx.settings.postmortem.journal_outcomes
                if not review and verdict != "wrong":
                    continue
                outcome = postmortem.Outcome(
                    key=f"journal:{eid}:{verdict}",
                    title=(
                        tr("Journal call {id} on {symbol}", id=eid, symbol=subject)
                        if subject
                        else tr("Journal call {id}", id=eid)
                    ),
                    kind=DecisionKind.RESEARCH_CALL,
                    instrument=subject,
                    closed_at=None,
                    verdict=verdict,
                    facts={
                        N_("direction"): call.get("direction") if call else None,
                        N_("target price"): call.get("target") if call else None,
                        N_("by date"): call.get("by") if call else None,
                        N_("confidence"): call.get("confidence") if call else None,
                    },
                    related_locators=[
                        t.locator
                        for t in ctx.store.targets.find()
                        if t.attributes.get("journal_id") == eid
                    ]
                    + ([f"{TARGET_SCHEME}stock/{subject}"] if subject else []),
                )
                done = postmortem.handle(ctx, outcome, review=review, problem_below_pct=None)
                if done:
                    add_digest_items(ctx, POSTMORTEMS, [done.line])
    finally:  # what was recorded stays recorded, even if a later entry fails
        _remember(ctx, "journal_seen", seen)
    return lines


# --------------------------------------------------------------------------------------
# Data health
# --------------------------------------------------------------------------------------


async def sweep_data_health(ctx: JobContext) -> list[str]:
    results, item = await ctx.mingstreet("get_data_health", problems_only=True)
    if not isinstance(results, dict):
        raise ConnectorError("get_data_health returned an unexpected shape")
    failing: dict[str, str] = {}
    audit = results.get("audit") if isinstance(results.get("audit"), dict) else {}
    for row in (audit or {}).get("not_passing") or []:
        if isinstance(row, dict) and row.get("state") == "fail" and row.get("id"):
            failing[f"audit:{clean(str(row['id']), 80)}"] = clean(
                str(row.get("finding") or ""), 240
            )
    feeds = results.get("feeds") if isinstance(results.get("feeds"), dict) else {}
    for row in (feeds or {}).get("rows") or []:
        if isinstance(row, dict) and row.get("id") and row.get("state") not in (None, "ok"):
            failing[f"feed:{clean(str(row['id']), 80)}"] = (
                f"{clean(str(row.get('state')), 20)}: {clean(str(row.get('note') or ''), 200)}"
            )
    previous: dict[str, str] = ctx.state_get("failing", {}) or {}
    new = {k: v for k, v in failing.items() if k not in previous}
    ctx.state_set("failing", failing)
    record_source_health(
        ctx,
        mingstreet_problems=len(failing),
        mingstreet_as_of=item.source.as_of.isoformat() if item.source.as_of else None,
    )
    lines = [
        tr("Newly failing on Mingstreet: {check} ({detail})", check=k.split(":", 1)[1], detail=v)
        for k, v in new.items()
    ]
    new_audit = [k for k in new if k.startswith("audit:")]
    if new_audit:
        target = resolve_target(
            ctx.store,
            f"{TARGET_SCHEME}feature/update-checker",
            name="Mingstreet data health and audit",
            attributes={"schedule_group": "audit"},
        )
        names = list_sep().join(k.split(":", 1)[1] for k in new_audit[:8])
        review = ctx.queue_review(
            target,
            angle=tr(
                "Audit checks newly failing: {names}. Question which open positions, picks "
                "and engine decisions today rest on what they cover.",
                names=names,
            ),
            max_questions=3,
        )
        if review:
            lines.append(tr("Review {id} queued on the newly failing audit checks", id=review.id))
    add_digest_items(ctx, DATA_HEALTH, lines)
    return lines


# --------------------------------------------------------------------------------------
# The job
# --------------------------------------------------------------------------------------


async def run_sweep(ctx: JobContext) -> JobResult:
    sources = set(ctx.settings.sweep.sources)
    cursor = ctx.state_get("cursor")
    since = (
        datetime.fromisoformat(cursor)
        if cursor
        else ctx.now - timedelta(days=ctx.settings.sweep.first_lookback_days)
    )
    lines: list[str] = []
    errors: list[str] = []
    steps: list[tuple[str, Callable[[], Awaitable[list[str]]]]] = []
    if "trades" in sources:
        steps.append((N_("trades"), lambda: sweep_trades(ctx, since)))
    if "engines" in sources or "owner_controls" in sources:
        steps.append(
            (
                N_("engines and controls"),
                lambda: sweep_changes(
                    ctx, since, engines="engines" in sources, controls="owner_controls" in sources
                ),
            )
        )
    if "journal" in sources:
        steps.append((N_("journal"), lambda: sweep_journal(ctx, since)))
    if "data_health" in sources:
        steps.append((N_("data health"), lambda: sweep_data_health(ctx)))
    health_lines: list[str] = []
    for name, step in steps:
        try:
            out = await step()
        except ConnectorError as exc:
            errors.append(labelled(tr(name), str(exc)))
            continue
        (health_lines if name == "data health" else lines).extend(out)
    if errors and len(errors) == len(steps):
        raise ConnectorError(tr("every source failed: {errors}", errors=item_sep().join(errors)))
    for err in errors:
        ctx.notice(tr("Decision-source sweep could not read {error}", error=err))
    if not errors:  # a source that failed is read again from the same point next time
        ctx.state_set("cursor", ctx.now.isoformat())
    add_digest_items(ctx, DECISION_SOURCES, lines)  # data health has its own section
    lines += health_lines
    if ctx.problem_ids or ctx.decision_ids:
        lines.append(
            tr(
                "{decisions} decision(s) and outcome(s) recorded, {problems} problem(s) logged",
                decisions=len(ctx.decision_ids),
                problems=len(ctx.problem_ids),
            )
        )
    summary = item_sep().join(lines) if lines else tr("nothing new")
    status = JobRunStatus.DONE if lines or ctx.queued else JobRunStatus.SKIPPED
    return JobResult(
        status=status,
        summary=summary[:4000],
        details={"errors": errors, "since": since.isoformat()},
    )
