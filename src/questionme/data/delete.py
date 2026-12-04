"""Deleting what QuestionMe stored (Roadmap v3 operator controls: "Data: location,
retention, export, delete"; default "local data folder, kept until deleted").

``questionme delete --target <locator or id>`` removes one target and everything recorded
about it: its snapshots and the copies of what they read, decisions, reviews and their
rounds and logs, claims, evidence, hypotheses, findings, questions and your answers to them,
problems, and the delivered digests that showed only its questions. ``--everything`` removes
every record and file QuestionMe made from your sources (broker trades you imported too),
and keeps what lets it go on working: your settings and keys (a broker sign-in included),
exam results (about the model, not your data) and the cost records the spend limits count
(models, tokens and dollars, no content).

Backups, exports and bundles you made are not touched; the command says where they are.
"""

from __future__ import annotations

import json
import logging
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from questionme.store import Store

log = logging.getLogger(__name__)

#: Tables in delete order, children before the rows they reference (foreign keys are on).
DELETE_ORDER = (
    "responses",
    "problems",
    "questions",
    "findings",
    "hypotheses",
    "evidence",
    "claims",
    "review_iterations",
    "reviews",
    "decisions",
    "snapshots",
    "deliveries",
    "job_runs",
    "proposals",
    "targets",
)
#: Tables ``--everything`` empties (exam results and cost records are kept).
EVERYTHING_TABLES = DELETE_ORDER
#: Folders in the data folder holding what reviews read or wrote: copies of fetched sources,
#: delivered digests, run logs, replay runs and model-code scratch. Exports and bundles you
#: made are kept (you may have just exported in order to delete), and so are backups.
CONTENT_FOLDERS = ("blobs", "deliveries", "review-logs", "replays", "sandbox")
#: Folders emptied but kept: the scheduler writes its output there and needs the folder.
EMPTIED_FOLDERS = ("logs",)
KEPT_FOLDERS = ("exports", "bundles")
#: Scheduler state ``--everything`` keeps: its switches and clock (a pause, when it last
#: ran, what it launched) and when each job last ran, so nothing reads as missed or resumes.
#: What the jobs remembered about your sources (items seen, digest lines, source health)
#: goes.
KEPT_SCHEDULER_KEYS = ("paused", "last_tick", "launched")
KEPT_JOB_KEYS = ("_last_seen",)


@dataclass
class DeletePlan:
    """What a delete would remove, shown before it runs."""

    counts: dict[str, int] = field(default_factory=dict)
    """Table -> rows."""
    ids: dict[str, list[str]] = field(default_factory=dict)
    files: list[Path] = field(default_factory=list)
    folders: list[Path] = field(default_factory=list)
    everything: bool = False
    active_reviews: list[str] = field(default_factory=list)
    """Reviews still queued or running on what would be deleted: the delete waits for them
    (a running review would write records about a target that is gone)."""
    watched: int = 0
    """Deleted targets you watch (``questionme watch``): their watch stops with them."""
    trade_fills: int = 0
    """Broker trades you imported (``--everything`` only; the broker sign-in stays)."""
    kept_deliveries: int = 0
    """Deliveries that also quote other targets' questions (kept; ``--everything`` removes
    them)."""
    unlink_problems: list[str] = field(default_factory=list)
    """Problems of other targets that named one of the deleted questions as the earlier
    question that could have caught them: kept, without that link."""

    @property
    def empty(self) -> bool:
        return (
            not any(self.counts.values())
            and not self.files
            and not self.folders
            and not self.trade_fills
        )


def find_target(store: Store, text: str) -> Any | None:
    """The target with id or locator ``text`` (the locator as stored, or a path to it)."""
    found = store.targets.get(text.strip())
    if found is not None:
        return found
    rows = store.targets.find(locator=text.strip())
    if not rows and not text.startswith(("mcp:", "mingstreet:", "github:", "git:", "http")):
        try:
            path = Path(text).expanduser().resolve()
        except OSError:
            path = None
        if path is not None:
            rows = store.targets.find(locator=str(path)) or store.targets.find(
                locator=f"file:{path}"
            )
    return rows[0] if len(rows) == 1 else None


def _inside(path: Path, base: Path) -> bool:
    """Whether ``path`` is a file in the data folder (only those are ever removed)."""
    try:
        resolved = path.resolve()
        return resolved.is_relative_to(base.resolve()) and resolved.is_file()
    except OSError:
        return False


def _ids(rows: list[Any]) -> list[str]:
    return [r.id for r in rows]


def plan_target(store: Store, target_id: str) -> DeletePlan:
    """Everything stored about one target."""
    from questionme.review.transparency import log_dir_for

    plan = DeletePlan()
    reviews = _ids(store.reviews.find(target_id=target_id))
    questions = _ids(store.questions.find(target_id=target_id))
    question_set = set(questions)
    evidence = {e.id for e in store.evidence.find(target_id=target_id)}
    if questions:
        evidence |= {e.id for e in store.evidence.find(question_id=questions)}
    plan.ids = {
        "targets": [target_id],
        "snapshots": _ids(store.snapshots.find(target_id=target_id)),
        "decisions": _ids(store.decisions.find(target_id=target_id)),
        "reviews": reviews,
        "review_iterations": _ids(store.review_iterations.find(review_id=reviews))
        if reviews
        else [],
        "claims": _ids(store.claims.find(target_id=target_id)),
        "evidence": sorted(evidence),
        "hypotheses": _ids(store.hypotheses.find(target_id=target_id)),
        "findings": _ids(store.findings.find(target_id=target_id)),
        "questions": questions,
        "responses": _ids(store.responses.find(question_id=questions)) if questions else [],
        "problems": _ids(store.problems.find(target_id=target_id)),
    }
    review_set = set(reviews)
    only_this: list[str] = []
    for d in store.deliveries.find():
        if not d.review_ids and not d.question_ids:
            continue
        mine_r = set(d.review_ids) & review_set
        mine_q = set(d.question_ids) & question_set
        if not mine_r and not mine_q:
            continue
        if set(d.review_ids) <= review_set and set(d.question_ids) <= question_set:
            only_this.append(d.id)
            if d.path and _inside(Path(d.path), store.path.parent):
                plan.files.append(Path(d.path))
        else:
            plan.kept_deliveries += 1
    plan.ids["deliveries"] = only_this
    plan.unlink_problems = (
        [
            p.id
            for p in store.problems.find(earlier_question_id=questions)
            if p.target_id != target_id
        ]
        if questions
        else []
    )
    logs = log_dir_for(store)
    plan.files += [p for p in (logs / f"{rid}.json" for rid in reviews) if p.is_file()]
    plan.files += _blob_files(store, set(plan.ids["snapshots"]), set(reviews))
    plan.counts = {table: len(ids) for table, ids in plan.ids.items() if ids}
    target = store.targets.get(target_id)
    plan.watched = int(target is not None and _is_watched(target))
    plan.active_reviews = _active(store, target_id)
    return plan


def _active(store: Store, target_id: str | None = None) -> list[str]:
    from questionme.schemas import ReviewStatus

    active = [ReviewStatus.QUEUED, ReviewStatus.RUNNING]
    if target_id is None:
        return _ids(store.reviews.find(status=active))
    return _ids(store.reviews.find(target_id=target_id, status=active))


def _is_watched(target: Any) -> bool:
    from questionme.schedule.watch import watch_settings

    return watch_settings(target) is not None


def _blob_files(store: Store, snapshot_ids: set[str], review_ids: set[str]) -> list[Path]:
    """The saved copies the snapshots ``snapshot_ids`` and the reviews ``review_ids`` read
    that no other snapshot or review uses."""
    from questionme.connectors.snapshots import BLOB_DIRNAME, BlobStore
    from questionme.replay.saved import logged_copies
    from questionme.review.transparency import log_dir_for

    if not snapshot_ids and not review_ids:
        return []
    mine: set[tuple[str, str]] = set()
    others: set[tuple[str, str]] = set()
    for snap in store.snapshots.find():
        keys = {(item.content_hash, item.locator) for item in snap.items}
        (mine if snap.id in snapshot_ids else others).update(keys)
    logs = log_dir_for(store)
    for path in sorted(logs.glob("*.json")) if logs.is_dir() else []:
        (mine if path.stem in review_ids else others).update(logged_copies(path))
    blobs = BlobStore(store.path.parent / BLOB_DIRNAME)
    out: list[Path] = []
    for digest, locator in sorted(mine - others):
        try:
            path = blobs.path_for(digest, locator)
        except ValueError:
            continue
        if path.is_file():
            out.append(path)
    return out


def plan_everything(store: Store) -> DeletePlan:
    """Every record and file made from your sources (settings, keys, exam results and
    cost records stay)."""
    plan = DeletePlan(everything=True)
    for table in EVERYTHING_TABLES:
        row = store.fetchone(f"SELECT COUNT(*) FROM {table}")  # noqa: S608 - fixed names
        plan.counts[table] = int(row[0]) if row else 0
    plan.counts = {t: n for t, n in plan.counts.items() if n}
    base = store.path.parent
    plan.folders = [base / name for name in CONTENT_FOLDERS if (base / name).exists()]
    plan.folders += [
        base / name
        for name in EMPTIED_FOLDERS
        if (base / name).is_dir() and any((base / name).iterdir())
    ]
    plan.trade_fills = _trade_fills(base)
    plan.watched = sum(1 for t in store.targets.find() if _is_watched(t))
    plan.active_reviews = _active(store)
    return plan


def _trade_fills(base: Path) -> int:
    from questionme.brokers.store import TradeStore, trades_dir

    trades = TradeStore(trades_dir(base))
    return trades.counts().fills if trades.exists() else 0


def _unlink(path: Path, base: Path) -> None:
    """Remove ``path`` only when it is inside the data folder."""
    try:
        resolved = path.resolve()
        if resolved.is_relative_to(base.resolve()) and resolved.is_file():
            resolved.unlink()
    except OSError:
        log.warning("could not remove %s", path, exc_info=True)


def _remove_folder(folder: Path, base: Path, *, keep: bool) -> None:
    """Remove ``folder`` (or, with ``keep``, everything in it) when it is in the data folder."""
    try:
        resolved = folder.resolve()
        if not resolved.is_relative_to(base.resolve()) or resolved == base.resolve():
            return
        if not keep:
            shutil.rmtree(resolved, ignore_errors=True)
            return
        for child in resolved.iterdir():
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child, ignore_errors=True)
            else:
                child.unlink(missing_ok=True)
    except OSError:
        log.warning("could not remove everything in %s", folder, exc_info=True)


def _forget_in_job_state(conn: Any, target_ids: set[str]) -> None:
    """Drop what scheduled jobs remembered per target (keyed by its id) for ``target_ids``."""
    if not target_ids:
        return
    for job, key, value in conn.execute("SELECT job, key, value FROM job_state").fetchall():
        try:
            data = json.loads(value)
        except ValueError:
            continue
        if isinstance(data, dict) and target_ids & data.keys():
            kept = {k: v for k, v in data.items() if k not in target_ids}
            conn.execute(
                "UPDATE job_state SET value = ? WHERE job = ? AND key = ?",
                (json.dumps(kept, sort_keys=True, default=str), job, key),
            )


def apply(store: Store, plan: DeletePlan) -> int:
    """Delete what ``plan`` lists. Returns the number of records removed."""
    base = store.path.parent
    removed = 0
    with store.transaction() as conn:
        if plan.everything:
            for table in EVERYTHING_TABLES:
                removed += conn.execute(f"DELETE FROM {table}").rowcount  # noqa: S608
            from questionme.schedule.health import SCHEDULER_STATE

            sched = ",".join("?" for _ in KEPT_SCHEDULER_KEYS)
            jobs = ",".join("?" for _ in KEPT_JOB_KEYS)
            conn.execute(
                f"DELETE FROM job_state WHERE NOT (job = ? AND key IN ({sched})) "  # noqa: S608
                f"AND key NOT IN ({jobs})",
                (SCHEDULER_STATE, *KEPT_SCHEDULER_KEYS, *KEPT_JOB_KEYS),
            )
        else:
            _forget_in_job_state(conn, set(plan.ids.get("targets") or []))
            for pid in plan.unlink_problems:
                problem = store.problems.get(pid)
                if problem is not None:
                    # Back to "not linked yet" (a link records who made it, so both go).
                    store.problems.update(
                        problem.model_copy(update={"earlier_question_id": None, "linked_by": None})
                    )
            for table in DELETE_ORDER:
                ids = plan.ids.get(table) or []
                for start in range(0, len(ids), 500):
                    chunk = ids[start : start + 500]
                    marks = ",".join("?" for _ in chunk)
                    removed += conn.execute(
                        f"DELETE FROM {table} WHERE id IN ({marks})",  # noqa: S608
                        chunk,
                    ).rowcount
    for path in plan.files:
        _unlink(path, base)
    for folder in plan.folders:
        _remove_folder(folder, base, keep=folder.name in EMPTIED_FOLDERS)
    if plan.everything:
        from questionme.brokers.store import TradeStore, trades_dir

        # The fills only: a broker sign-in is a key, and keys stay
        # (``questionme trades forget`` removes it).
        TradeStore(trades_dir(base)).forget(None)
    # Deleted rows can linger in free pages and the write-ahead log until both are rewritten.
    compact(store)
    return removed


def compact(store: Store) -> bool:
    """Rewrite the database so deleted rows leave no trace in free pages or the write-ahead
    log. ``False`` when another process (the MCP server, the scheduler) holds it busy: the
    rows are deleted either way, and SQLite reuses their pages."""
    import sqlite3

    try:
        store.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        store.execute("VACUUM")
        store.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except sqlite3.OperationalError:
        log.warning("could not compact the database after deleting", exc_info=True)
        return False
    return True


__all__ = [
    "CONTENT_FOLDERS",
    "EMPTIED_FOLDERS",
    "KEPT_FOLDERS",
    "DeletePlan",
    "apply",
    "compact",
    "find_target",
    "plan_everything",
    "plan_target",
]
