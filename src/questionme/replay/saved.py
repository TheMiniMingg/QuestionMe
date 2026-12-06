"""Run a past review again on exactly what it read (Roadmap v3: "from step 2 on,
QuestionMe's own snapshots make replays exact").

Every review keeps a copy of each item it reads in the data folder's ``blobs/`` (secrets
already removed, deduplicated by content and locator), and its log
(``review-logs/<id>.json``) records the hash of every read and what every listing returned.
:func:`replay_review` serves those copies, and only those, to a new run of the review:

* each read the original made is answered with the copy of what it got (a locator read
  twice is answered in the same order);
* anything the original did not read is refused, so the replay can never see newer data;
* the replay runs in its own store under ``replays/``, so its questions never join yours,
  and its model calls count toward your spend limits like any other review.

The model, packs, calculations and settings are today's: a replay shows what QuestionMe
would ask now about what that review saw. Memory of earlier reviews is left out.
"""

from __future__ import annotations

import dataclasses
import logging
import shutil
import tempfile
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import Field

from questionme.connectors.base import ConnectorError, ConnectorInfo, FetchedItem, ItemRef
from questionme.connectors.snapshots import BLOB_DIRNAME, BlobStore
from questionme.i18n import tr
from questionme.replay.recorded import canonical as _canonical
from questionme.replay.run import ReplayQuestion
from questionme.schemas import Actor, QMModel, ReviewStatus, SnapshotItem
from questionme.store import Store

log = logging.getLogger(__name__)

REPLAYS_DIRNAME = "replays"


class ReplayUnavailableError(ValueError):
    """The review cannot be replayed (no log, no saved copies, or still running)."""


@dataclass
class SavedRead:
    """What one locator returned to the original review, in the order it was read."""

    locator: str
    """The locator as the original asked for it (the key of its copies)."""
    hashes: list[str] = field(default_factory=list)


@dataclass
class SavedReads:
    """Every read and listing a review made, by the connector that answered it."""

    review_id: str
    reads: dict[str, dict[str, SavedRead]] = field(default_factory=dict)
    """connector name -> canonical locator -> what was read."""
    listings: dict[str, dict[str, list[ItemRef]]] = field(default_factory=dict)
    """connector name -> canonical locator -> what the listing returned."""
    unhashed: int = 0
    """Reads logged without a hash (a review from before copies were kept)."""

    @property
    def count(self) -> int:
        return sum(len(r.hashes) for per in self.reads.values() for r in per.values())

    def missing(self, blobs: BlobStore) -> list[str]:
        """Locators whose copy is gone (deleted, or never written)."""
        out: list[str] = []
        for per in self.reads.values():
            for read in per.values():
                if not all(_has(blobs, h, read.locator) for h in read.hashes):
                    out.append(read.locator)
        return sorted(out)


def canonical(locator: str) -> str:
    """One spelling per call (MCP arguments sorted); a locator that does not parse is kept
    as it is."""
    try:
        return _canonical(locator)
    except Exception:  # not an MCP locator the client can parse
        return locator


def _has(blobs: BlobStore, digest: str, locator: str) -> bool:
    try:
        return blobs.has(digest, locator)
    except ValueError:
        return False


def saved_reads(store: Store, review_id: str) -> SavedReads:
    """What review ``review_id`` read, from its log. Raises :class:`ReplayUnavailableError`
    when it has no log or read nothing that was kept."""
    from questionme.review.loop import LoopReport, review_log_path
    from questionme.review.transparency import log_dir_for

    path = review_log_path(log_dir_for(store), review_id)
    try:
        report = LoopReport.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ReplayUnavailableError(
            tr("Review {id} has no log in the data folder, so it cannot be replayed.", id=review_id)
        ) from exc
    out = SavedReads(review_id=review_id)
    reads: dict[str, dict[str, SavedRead]] = defaultdict(dict)
    listings: dict[str, dict[str, list[ItemRef]]] = defaultdict(dict)
    for call in report.tool_calls:
        if not call.get("ok") or not isinstance(call.get("locator"), str):
            continue
        if call.get("reused"):
            continue  # a repeat handed back an earlier read's copy; nothing was read
        locator = str(call["locator"])
        connector = str(call.get("connector") or "source")
        if call.get("kind") == "fetch":
            digest = call.get("content_hash")
            if not isinstance(digest, str):
                out.unhashed += 1
                continue
            read = reads[connector].setdefault(canonical(locator), SavedRead(locator=locator))
            read.hashes.append(digest)
        elif call.get("kind") == "list" and isinstance(call.get("listed"), list):
            listings[connector][canonical(locator)] = [
                ItemRef.model_validate(i) for i in _items(call["listed"])
            ]
    out.reads, out.listings = dict(reads), dict(listings)
    if not out.count:
        raise ReplayUnavailableError(
            tr(
                "Review {id} ran before QuestionMe kept copies of what reviews read, so it "
                "cannot be replayed exactly.",
                id=review_id,
            )
            if out.unhashed
            else tr("Review {id} read nothing, so there is nothing to replay.", id=review_id)
        )
    return out


def logged_copies(path: Path) -> set[tuple[str, str]]:
    """(hash, locator) of every copy the review log at ``path`` names (empty when it cannot
    be read)."""
    import json

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    calls = data.get("tool_calls") if isinstance(data, dict) else None
    out: set[tuple[str, str]] = set()
    for call in calls if isinstance(calls, list) else []:
        if (
            isinstance(call, dict)
            and call.get("kind") == "fetch"
            and isinstance(call.get("content_hash"), str)
            and isinstance(call.get("locator"), str)
        ):
            out.add((call["content_hash"], call["locator"]))
    return out


def _items(value: Any) -> list[dict[str, Any]]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


class SavedCopiesConnector:
    """Answers with the copies of what one connector returned to the original review.

    With ``claims_all`` it stands for everything the original did not read, and refuses it.
    """

    def __init__(
        self,
        name: str,
        reads: dict[str, SavedRead],
        listings: dict[str, list[ItemRef]],
        blobs: BlobStore,
        *,
        claims_all: bool = False,
    ) -> None:
        self._name = name
        self._reads = reads
        self._listings = listings
        self._blobs = blobs
        self._claims_all = claims_all
        self._served: dict[str, int] = defaultdict(int)
        self.served: list[str] = []
        self.refused: list[str] = []

    @property
    def name(self) -> str:
        return self._name

    def info(self) -> ConnectorInfo:
        if self._claims_all:
            return ConnectorInfo(
                name=self._name,
                description="This is a replay: anything the original review did not read "
                "is refused.",
            )
        return ConnectorInfo(
            name=self._name,
            description=f"Copies of what {self._name} returned to the original review "
            "(replay; nothing else can be read).",
        )

    def can_read(self, locator: str) -> bool:
        key = canonical(locator)
        return self._claims_all or key in self._reads or key in self._listings

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        listed = self._listings.get(canonical(locator))
        if listed is None:
            self.refused.append(locator)
            raise ConnectorError(_not_read(locator))
        return listed[:limit]

    async def fetch(self, locator: str) -> FetchedItem:
        key = canonical(locator)
        read = self._reads.get(key)
        if read is None:
            self.refused.append(locator)
            raise ConnectorError(_not_read(locator))
        n = self._served[key]
        self._served[key] = n + 1
        digest = read.hashes[min(n, len(read.hashes) - 1)]
        try:
            item = self._blobs.get(SnapshotItem(locator=read.locator, content_hash=digest))
        except ValueError:
            item = None
        if item is None:
            self.refused.append(locator)
            raise ConnectorError(
                f"the copy of {locator} that the original review read is gone (deleted?)"
            )
        self.served.append(locator)
        return item


def _not_read(locator: str) -> str:
    return (
        f"the original review did not read {locator}, so this replay cannot "
        "(it sees only what that review saw)"
    )


def copies_connectors(reads: SavedReads, blobs: BlobStore) -> list[SavedCopiesConnector]:
    """One connector per connector the original used, then one that refuses the rest."""
    names = sorted({*reads.reads, *reads.listings})
    out = [
        SavedCopiesConnector(n, reads.reads.get(n, {}), reads.listings.get(n, {}), blobs)
        for n in names
    ]
    out.append(SavedCopiesConnector("not-read", {}, {}, blobs, claims_all=True))
    return out


class OriginalQuestion(QMModel):
    id: str
    text: str
    severity: str


class ReviewReplay(QMModel):
    """One replay of a past review: its questions next to the original's."""

    review_id: str
    replay_review_id: str
    status: str
    stop_reason: str | None = None
    error: str | None = None
    questions: list[ReplayQuestion] = Field(default_factory=list)
    original_questions: list[OriginalQuestion] = Field(default_factory=list)
    reads: int = 0
    """Reads the original made (each served from its copy when the replay asks)."""
    served: int = 0
    refused: list[str] = Field(default_factory=list)
    """What the replay asked for that the original never read (or whose copy is gone)."""
    missing_copies: list[str] = Field(default_factory=list)
    cost_usd: str = "0"
    original_cost_usd: str = "0"
    store_dir: str | None = None


def original_cost(store: Store, review_id: str) -> Decimal:
    row = store.fetchone(
        "SELECT COALESCE(SUM(cost_micros), 0) FROM cost_records WHERE review_id = ?",
        (review_id,),
    )
    return Decimal(int(row[0]) if row else 0) / Decimal(1_000_000)


def check_replayable(store: Store, review_id: str) -> tuple[SavedReads, list[str]]:
    """The reads to serve and the locators whose copies are gone. Raises
    :class:`ReplayUnavailableError` when the review cannot be replayed."""
    review = store.reviews.get(review_id)
    if review is None:
        raise ReplayUnavailableError(tr("No review {id}.", id=review_id))
    if review.status in (ReviewStatus.QUEUED, ReviewStatus.RUNNING):
        raise ReplayUnavailableError(
            tr("Review {id} has not finished yet; replay it once it has.", id=review_id)
        )
    reads = saved_reads(store, review_id)
    blobs = BlobStore(store.path.parent / BLOB_DIRNAME)
    missing = reads.missing(blobs)
    if len(missing) == len({r.locator for per in reads.reads.values() for r in per.values()}):
        raise ReplayUnavailableError(
            tr(
                "The copies of what review {id} read are gone (deleted with `questionme "
                "delete`?), so it cannot be replayed.",
                id=review_id,
            )
        )
    return reads, missing


def _work_dir(store: Store, review_id: str, work_dir: Path | None) -> Path:
    base = work_dir if work_dir is not None else store.path.parent / REPLAYS_DIRNAME
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=f"{review_id}-", dir=base))


async def replay_review(
    store: Store,
    review_id: str,
    config: Any,
    *,
    work_dir: Path | None = None,
    keep_store: bool = False,
) -> ReviewReplay:
    """Run review ``review_id`` again on the copies of what it read.

    ``config`` is the :class:`~questionme.review.engine.EngineConfig` to run with (today's
    model and packs; its connectors are replaced by the saved copies). The model layer in
    it should be built on ``store`` so the replay's cost counts toward the user's limits.
    """
    from questionme.review.engine import EngineConfig, build_engine
    from questionme.review.loop import ReviewLoop
    from questionme.review.service import create_review

    if not isinstance(config, EngineConfig):
        raise TypeError("replay_review needs an EngineConfig")
    reads, missing = check_replayable(store, review_id)
    original = store.reviews.require(review_id)
    target = store.targets.require(original.target_id)
    blobs = BlobStore(store.path.parent / BLOB_DIRNAME)
    sources = copies_connectors(reads, blobs)
    folder = _work_dir(store, review_id, work_dir)
    try:
        with Store.open(folder) as work:
            work.targets.add(target)
            decision_id = target.attributes.get("decision_id")
            if isinstance(decision_id, str):
                decision = store.decisions.get(decision_id)
                if decision is not None:
                    work.decisions.add(decision)
            for result in store.exam_results.find():
                work.exam_results.add(result)
            review = create_review(
                work,
                target,
                requested_by=Actor.user(),
                depth=original.depth,
                angle=original.angle,
                max_questions=original.max_questions,
                budget=original.budget,
                scope=original.scope,
            )
            engine = build_engine(
                work,
                review,
                dataclasses.replace(
                    config,
                    connectors=sources,
                    log_dir=folder / "review-logs",
                    memory=False,
                    keep_copies=False,
                    # Saved copies, not the sources: their health was checked when read.
                    check_sources=False,
                ),
            )
            done = await ReviewLoop(work, engine).run(review.id)
            questions = [work.questions.require(i) for i in done.question_ids]
            originals = [store.questions.get(i) for i in original.question_ids]
            return ReviewReplay(
                review_id=review_id,
                replay_review_id=review.id,
                status=done.status.value,
                stop_reason=done.stop_reason.value if done.stop_reason else None,
                error=done.error,
                questions=[
                    ReplayQuestion(
                        id=q.id,
                        text=q.text,
                        why_it_matters=q.why_it_matters,
                        severity=q.severity.value,
                        domains=[d.value for d in q.domains],
                        check_id=q.provenance.check_id,
                        priorities=list(q.priorities),
                    )
                    for q in questions
                ],
                original_questions=[
                    OriginalQuestion(id=q.id, text=q.text, severity=q.severity.value)
                    for q in originals
                    if q is not None
                ],
                reads=reads.count,
                served=sum(len(c.served) for c in sources),
                refused=sorted({loc for c in sources for loc in c.refused}),
                missing_copies=missing,
                cost_usd=str(done.budget_used.cost_usd),
                original_cost_usd=str(original_cost(store, review_id)),
                store_dir=str(folder) if keep_store else None,
            )
    finally:
        if not keep_store:
            shutil.rmtree(folder, ignore_errors=True)
