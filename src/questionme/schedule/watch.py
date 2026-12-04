"""Watched targets: a review when one changes, and a weekly deep review (Roadmap v3 step 6).

``questionme watch <target>`` marks a target. Two scheduled jobs then act on it:

* ``change_triggers``, every 15 minutes: re-reads each item of the target's latest snapshot
  and compares content hashes. A change has to hold still for one check (so a file being
  edited is not reviewed half-written), then a quick review is queued with the changed
  items as its angle, at most once every ``min_hours`` per target. Items that cannot be read
  count as unknown, never as changed. New files in a watched folder are found by the next
  full review, not by this check.
* ``weekly_deep_review``, Saturdays at 09:00 New York time: a deep review of every target
  watched weekly, sent as one report when they finish.

The watch settings live on the target itself (``attributes["watch"]``), so they travel with
exports and need no separate file.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Any

from pydantic import Field

from questionme.i18n import N_, list_sep, tr
from questionme.schedule.cadence import every, weekly
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.jobs import Job, JobContext, JobResult
from questionme.schemas import (
    DeliveryKind,
    JobRunStatus,
    QMModel,
    ReviewDepth,
    ReviewStatus,
    Target,
    utcnow,
)
from questionme.store import Store, VersionConflictError

WATCH_KEY = "watch"
MAX_ITEMS = 200
"""Items re-read per target per check; a bigger snapshot is checked by its first ones."""
ACTIVE = (ReviewStatus.QUEUED, ReviewStatus.RUNNING)


class WatchSettings(QMModel):
    changes: bool = True
    """Queue a quick review when the target's content changes."""
    weekly: bool = True
    """Include the target in the weekly deep review."""
    min_hours: float = Field(default=4, ge=0.25, le=168)
    """Least time between two change-triggered reviews of this target."""
    since: datetime | None = None


# --------------------------------------------------------------------------------------
# The watch list
# --------------------------------------------------------------------------------------


def watch_settings(target: Target) -> WatchSettings | None:
    raw = target.attributes.get(WATCH_KEY)
    if not isinstance(raw, dict):
        return None
    try:
        return WatchSettings.model_validate(raw)
    except ValueError:
        return None


def _save_attrs(store: Store, target: Target, attrs: dict[str, Any]) -> Target:
    for _ in range(5):
        current = store.targets.require(target.id)
        merged = {**current.attributes, **attrs}
        merged = {k: v for k, v in merged.items() if v is not None}
        try:
            return store.targets.update(
                current.model_copy(update={"attributes": merged, "updated_at": utcnow()})
            )
        except VersionConflictError:
            continue
    raise VersionConflictError(f"target {target.id} kept changing")


def watch(store: Store, target: Target, settings: WatchSettings | None = None) -> Target:
    s = settings or WatchSettings()
    if s.since is None:
        s = s.model_copy(update={"since": utcnow()})
    return _save_attrs(store, target, {WATCH_KEY: s.model_dump(mode="json")})


def unwatch(store: Store, target: Target) -> Target:
    return _save_attrs(store, target, {WATCH_KEY: None})


def watched(store: Store) -> list[tuple[Target, WatchSettings]]:
    out: list[tuple[Target, WatchSettings]] = []
    for t in store.targets.find(order_by="updated_at"):
        s = watch_settings(t)
        if s is not None:
            out.append((t, s))
    return out


def _active_review(store: Store, target_id: str) -> bool:
    return bool(store.reviews.find(target_id=target_id, status=list(ACTIVE), limit=1))


# --------------------------------------------------------------------------------------
# Change triggers
# --------------------------------------------------------------------------------------


def _fingerprint(hashes: dict[str, str]) -> str:
    text = json.dumps(sorted(hashes.items()))
    return hashlib.sha256(text.encode()).hexdigest()[:32]


async def current_hashes(
    ctx: JobContext, locators: Sequence[str]
) -> tuple[dict[str, str], list[str]]:
    """Content hash of each locator now, and the locators that could not be read."""
    hashes: dict[str, str] = {}
    failed: list[str] = []
    for loc in locators:
        try:
            item = await ctx.fetch(loc)
        except Exception:
            failed.append(loc)
            continue
        if item.source.content_hash is None:
            failed.append(loc)
        else:
            hashes[loc] = item.source.content_hash
    return hashes, failed


def _angle(name: str, changed: Sequence[str]) -> str:
    shown = list_sep().join(c.rsplit("/", 1)[-1] for c in sorted(changed)[:5])
    if len(changed) > 5:
        shown = tr("{items} and {count} more", items=shown, count=len(changed) - 5)
    return tr(
        "{name} changed since the last review ({items}). What does the change affect?",
        name=name,
        items=shown,
    )


async def run_change_triggers(ctx: JobContext) -> JobResult:
    from questionme.connectors.snapshots import latest_snapshot

    targets = [(t, s) for t, s in watched(ctx.store) if s.changes]
    if not targets:
        return JobResult(status=JobRunStatus.SKIPPED, summary=tr("no watched targets"))
    state: dict[str, Any] = dict(ctx.state_get("targets", {}) or {})
    queued: list[str] = []
    checked = 0
    for target, s in targets:
        mine = dict(state.get(target.id) or {})
        snapshot = latest_snapshot(ctx.store, target.id)
        if snapshot is None:
            ctx.note(
                tr(
                    "{name}: not reviewed yet, so there is nothing to compare with.",
                    name=target.name,
                )
            )
            continue
        if _active_review(ctx.store, target.id):
            continue  # the review in progress will take a fresh snapshot
        baseline = {i.locator: i.content_hash for i in snapshot.items[:MAX_ITEMS]}
        now_hashes, failed = await current_hashes(ctx, list(baseline))
        checked += 1
        if failed and not now_hashes:
            ctx.note(
                tr(
                    "{name}: none of its {count} item(s) could be read.",
                    name=target.name,
                    count=len(failed),
                )
            )
            continue
        changed = sorted(loc for loc, h in now_hashes.items() if baseline.get(loc) != h)
        if not changed:
            mine.pop("pending", None)
            state[target.id] = mine
            continue
        fp = _fingerprint({loc: now_hashes[loc] for loc in changed})
        if mine.get("pending") != fp:
            mine["pending"] = fp  # wait one check for the change to settle
            state[target.id] = mine
            continue
        if mine.get("triggered") == fp:
            continue  # already reviewed this exact change
        last = mine.get("last_at")
        if last and ctx.now - datetime.fromisoformat(last) < timedelta(hours=s.min_hours):
            continue
        review = ctx.queue_review(
            target,
            depth=ReviewDepth.QUICK,
            angle=_angle(target.name, changed),
            max_questions=3,
        )
        if review is None:
            break  # the daily cap is reached; the note says so
        ctx.deliver_when_done(
            [review.id], title=tr("{name} changed", name=target.name), max_questions=3
        )
        mine.update(triggered=fp, last_at=ctx.now.isoformat())
        mine.pop("pending", None)
        state[target.id] = mine
        queued.append(review.id)
    ctx.state_set("targets", state)
    if not queued:
        return JobResult(
            status=JobRunStatus.SKIPPED,
            summary=tr("{count} target(s), no changes", count=checked),
        )
    return JobResult(summary=tr("{count} changed target(s) queued for review", count=len(queued)))


# --------------------------------------------------------------------------------------
# Weekly deep review
# --------------------------------------------------------------------------------------


def _recent_deep(store: Store, target_id: str, now: datetime) -> bool:
    for r in store.reviews.find(target_id=target_id, order_by="created_at", descending=True):
        if now - r.created_at > timedelta(days=6):
            return False
        if r.depth is ReviewDepth.DEEP and r.status is not ReviewStatus.FAILED:
            return True
    return False


async def run_weekly_deep(ctx: JobContext) -> JobResult:
    targets = [t for t, s in watched(ctx.store) if s.weekly]
    if not targets:
        return JobResult(status=JobRunStatus.SKIPPED, summary=tr("no targets watched weekly"))
    queued: list[str] = []
    for target in targets:
        if _active_review(ctx.store, target.id) or _recent_deep(ctx.store, target.id, ctx.now):
            continue
        review = ctx.queue_review(
            target,
            depth=ReviewDepth.DEEP,
            angle=tr("Weekly deep review: what has the week changed, and what is still assumed?"),
        )
        if review is None:
            break
        queued.append(review.id)
    if not queued:
        return JobResult(status=JobRunStatus.SKIPPED, summary=tr("nothing needed a deep review"))
    ctx.deliver_when_done(
        queued,
        kind=DeliveryKind.REPORT,
        title=tr("Weekly deep review of {count} target(s)", count=len(queued)),
        max_questions=None,
        due_in=timedelta(hours=8),
    )
    return JobResult(summary=tr("{count} deep review(s) queued", count=len(queued)))


CHANGE_TRIGGERS = Job(
    name="change_triggers",
    description=N_(
        "Every 15 minutes: queue a quick review of a watched target whose content "
        "changed (`questionme watch`)."
    ),
    cadence=every(15),
    run=run_change_triggers,
    catch_up=timedelta(minutes=20),
    record_missed=False,
    needs_reviews=True,
    engine_check_first=False,
    timeout=timedelta(minutes=5),
)

WEEKLY_DEEP_REVIEW = Job(
    name="weekly_deep_review",
    description=N_(
        "Saturdays 09:00 ET: a deep review of every watched target, sent as one report."
    ),
    cadence=weekly("sat", "09:00", tz=MARKET_TZ),
    run=run_weekly_deep,
    catch_up=timedelta(days=2),
    needs_reviews=True,
    engine_check_first=False,
)

WATCH_JOBS: tuple[Job, ...] = (CHANGE_TRIGGERS, WEEKLY_DEEP_REVIEW)
