"""Stale propagation: when a target changes, what rested on the old version goes stale.

Each review snapshots its target (hashes of the items it read). Comparing a new snapshot
with the snapshot a piece of evidence was gathered on shows which items changed. Then:

* **Evidence** that cites a changed item, or that was computed from the target without
  citing a specific item (a calculation), becomes ``stale``. Its earlier status is kept in
  ``status_before_stale``, but it no longer counts as support. Evidence that only cites
  sources outside the target (free data, a URL) is left alone.
* **Claims** read from a changed item become ``stale``. The user's own answers never do:
  they are the user's statements, not readings of the target.
* **Questions** resting on stale evidence or claims get ``stale_since``. Nothing reopens
  here: a later review rechecks them, and only a material change reopens a closed question
  (see :mod:`questionme.memory.reopen`).

An item missing from the new snapshot is not counted as changed, because a review may read
fewer items (a size cap, a failed fetch); only a different hash on the same item is.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from questionme.schemas import (
    ClaimProvenance,
    ClaimStatus,
    EvidenceStatus,
    Snapshot,
    SourceKind,
    utcnow,
)
from questionme.store import Store, VersionConflictError


@dataclass
class StaleReport:
    changed_items: set[str] = field(default_factory=set)
    evidence_ids: list[str] = field(default_factory=list)
    claim_ids: list[str] = field(default_factory=list)
    question_ids: list[str] = field(default_factory=list)

    @property
    def anything(self) -> bool:
        return bool(self.evidence_ids or self.claim_ids or self.question_ids)


def changed_items(new: Snapshot, old: Snapshot) -> set[str]:
    """Items present in both snapshots whose content hash differs."""
    a, b = new.item_hashes(), old.item_hashes()
    return {loc for loc in a.keys() & b.keys() if a[loc] != b[loc]}


def _short(locators: set[str], limit: int = 5) -> str:
    shown = sorted(locators)[:limit]
    more = len(locators) - len(shown)
    return ", ".join(shown) + (f" and {more} more" if more > 0 else "")


def propagate(store: Store, snapshot: Snapshot) -> StaleReport:
    """Mark what changed since earlier snapshots of ``snapshot``'s target as stale."""
    report = StaleReport()
    target_id = snapshot.target_id
    snapshots: dict[str, Snapshot | None] = {}
    diffs: dict[str, set[str]] = {}

    def diff_for(snapshot_id: str | None) -> set[str] | None:
        if snapshot_id is None or snapshot_id == snapshot.id:
            return None
        if snapshot_id not in diffs:
            old = snapshots.setdefault(snapshot_id, store.snapshots.get(snapshot_id))
            diffs[snapshot_id] = changed_items(snapshot, old) if old is not None else set()
        return diffs[snapshot_id]

    now = utcnow()
    for ev in store.evidence.find(target_id=target_id):
        if ev.status is EvidenceStatus.STALE:
            continue
        changed = diff_for(ev.snapshot_id)
        if not changed:
            continue
        old = snapshots.get(ev.snapshot_id or "")
        item_locators = set(old.item_hashes()) if old is not None else set()
        cited = {s.locator for s in ev.sources} & item_locators
        if cited:
            hit = cited & changed
        elif any(s.kind is SourceKind.SANDBOX for s in ev.sources) or not ev.sources:
            hit = changed  # computed from the target as a whole
        else:
            continue  # only outside sources (free data, a URL): the target change is moot
        if not hit:
            continue
        try:
            store.evidence.update(
                ev.model_copy(
                    update={
                        "status": EvidenceStatus.STALE,
                        "status_before_stale": ev.status,
                        "stale_since": now,
                        "stale_reason": f"changed since it was checked: {_short(hit)}"[:2000],
                        "updated_at": now,
                    }
                )
            )
        except VersionConflictError:
            continue
        report.evidence_ids.append(ev.id)
        report.changed_items |= hit

    for claim in store.claims.find(target_id=target_id, status=ClaimStatus.ACTIVE):
        if claim.provenance is ClaimProvenance.CONFIRMED:
            continue
        changed = diff_for(claim.snapshot_id)
        if not changed:
            continue
        if not ({s.locator for s in claim.sources} & changed):
            continue
        try:
            store.claims.update(claim.model_copy(update={"status": ClaimStatus.STALE}))
        except VersionConflictError:
            continue
        report.claim_ids.append(claim.id)

    stale_evidence = set(report.evidence_ids)
    stale_claims = set(report.claim_ids)
    if stale_evidence or stale_claims:
        for q in store.questions.find(target_id=target_id):
            if q.stale_since is not None:
                continue
            if not (set(q.evidence_ids) & stale_evidence or set(q.claim_ids) & stale_claims):
                continue
            try:
                store.questions.update(q.model_copy(update={"stale_since": now}))
            except VersionConflictError:
                continue
            report.question_ids.append(q.id)
    return report


def stale_counts(store: Store, target_id: str) -> dict[str, int]:
    """How much of a target's memory is stale, for status lines and digests."""
    counts: dict[str, int] = defaultdict(int)
    counts["evidence"] = store.evidence.count(target_id=target_id, status=EvidenceStatus.STALE)
    counts["claims"] = store.claims.count(target_id=target_id, status=ClaimStatus.STALE)
    counts["questions"] = sum(
        1 for q in store.questions.find(target_id=target_id) if q.stale_since is not None
    )
    return dict(counts)
