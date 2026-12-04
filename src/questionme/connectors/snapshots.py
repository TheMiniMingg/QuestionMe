"""Dated snapshots of what a target looked like when it was reviewed.

A :class:`~questionme.schemas.Snapshot` record (in the store) holds the hash and citation of
every part read. The content itself goes to a content-addressed blob folder inside the data
folder, so a later replay can see exactly what the review saw, and two snapshots of an
unchanged source share one blob. Both live outside every git working tree.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from questionme.config.paths import data_dir, ensure_outside_git
from questionme.connectors.base import FetchedItem
from questionme.connectors.registry import ConnectorRegistry, FetchOutcome
from questionme.i18n import N_
from questionme.schemas import Snapshot, SnapshotItem, SourceRef, Target, utcnow
from questionme.store import Store

BLOB_DIRNAME = "blobs"
_HASH = re.compile(r"^(sha256):([0-9a-f]{64})$")


class BlobStore:
    """Copies of fetched items, keyed by ``content_hash`` and locator.

    The key includes the locator because the same bytes read from two places are two
    different items (a different citation, and a connector may clean or cut them
    differently), so one must never be replayed as the other. An unchanged source read
    again shares its blob with the earlier snapshot.
    """

    def __init__(self, root: Path | None = None) -> None:
        base = root if root is not None else data_dir() / BLOB_DIRNAME
        self.root = ensure_outside_git(base, purpose=N_("snapshot folder"))

    def _path(self, digest: str, locator: str) -> Path:
        match = _HASH.fullmatch(digest)
        if not match:
            raise ValueError(f"not a content hash: {digest!r}")
        algo, hexdigest = match.groups()
        name = hashlib.sha256(locator.encode("utf-8")).hexdigest()
        return self.root / algo / hexdigest[:2] / hexdigest / name

    def path_for(self, digest: str, locator: str) -> Path:
        """Where the copy of ``locator`` with hash ``digest`` is (or would be) kept."""
        return self._path(digest, locator)

    def has(self, digest: str, locator: str) -> bool:
        return self._path(digest, locator).exists()

    def put(self, item: FetchedItem, *, locator: str | None = None) -> str:
        """Store ``item`` (text, data and citation) under its hash; returns the hash.

        ``locator``: the address it was read from, when the connector cites it under
        another spelling (a review keeps copies under the locator it asked for)."""
        digest = item.source.content_hash
        if digest is None:
            raise ValueError("item has no content hash")
        path = self._path(digest, locator or item.source.locator)
        if path.exists():
            return digest
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        body = item.model_dump_json().encode("utf-8")
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(body)
            os.chmod(tmp, 0o600)
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
        return digest

    def get(self, entry: SnapshotItem) -> FetchedItem | None:
        """The content a snapshot entry saw, cited as that snapshot cited it."""
        path = self._path(entry.content_hash, entry.locator)
        if not path.exists():
            return None
        item = FetchedItem.model_validate_json(path.read_bytes())
        if entry.source is not None:
            # Same bytes, but this snapshot's own citation (its retrieval time, for one).
            item = item.model_copy(update={"source": entry.source})
        return item


@dataclass
class SnapshotResult:
    snapshot: Snapshot
    items: list[FetchedItem] = field(default_factory=list)
    failures: list[FetchOutcome] = field(default_factory=list)
    changed: set[str] | None = None
    """Locators added, removed or changed since the parent snapshot (``None`` if first)."""


def build_snapshot(
    target: Target,
    items: Sequence[FetchedItem],
    *,
    parent: Snapshot | None = None,
    version_label: str | None = None,
    summary: str | None = None,
) -> Snapshot:
    """A snapshot record for ``items`` (not saved). Every item must be cited and hashed."""
    snap_items: dict[str, SnapshotItem] = {}
    sources: list[SourceRef] = []
    for item in items:
        source = item.source
        if source.content_hash is None:
            raise ValueError(f"{source.locator} has no content hash")
        if not source.untrusted:
            raise ValueError(f"{source.locator} is fetched content and must be untrusted")
        snap_items[source.locator] = SnapshotItem(
            locator=source.locator, content_hash=source.content_hash, source=source
        )
        sources.append(source)
    if version_label is None:
        dated = [s.as_of for s in sources if s.as_of is not None]
        version_label = f"as_of:{max(dated).isoformat()}" if dated else None
    return Snapshot(
        id=Snapshot.make_id(),
        target_id=target.id,
        taken_at=utcnow(),
        version_label=version_label,
        parent_id=parent.id if parent else None,
        summary=summary,
        items=list(snap_items.values()),
        sources=sources,
    )


def latest_snapshot(store: Store, target_id: str) -> Snapshot | None:
    found = store.snapshots.find(target_id=target_id, order_by="taken_at", descending=True, limit=1)
    return found[0] if found else None


async def snapshot_target(
    store: Store,
    registry: ConnectorRegistry,
    target: Target,
    locators: Sequence[str],
    *,
    blobs: BlobStore | None = None,
    version_label: str | None = None,
    prefetched: Sequence[FetchedItem] = (),
    note: str | None = None,
) -> SnapshotResult:
    """Read ``locators`` for ``target``, save a dated snapshot, and keep the content.

    Sources that fail are listed in the snapshot's summary (and returned), so a review knows
    what it could not see; the snapshot still records everything that was read. The target is
    saved first if the store does not have it yet. ``prefetched`` items (already read, for
    example while planning) are stored as they are instead of being read again; ``note`` is
    added to the summary.
    """
    ready = {item.source.locator: item for item in prefetched}
    outcomes = await registry.fetch_all([loc for loc in locators if loc not in ready])
    outcomes = [FetchOutcome(loc, item=item) for loc, item in ready.items()] + outcomes
    items = [o.item for o in outcomes if o.item is not None]
    failures = [o for o in outcomes if o.item is None]
    blob_store = blobs if blobs is not None else BlobStore()
    for item in items:
        blob_store.put(item)
    lines: list[str] = [note] if note else []
    if failures:
        lines.append(f"{len(failures)} of {len(outcomes)} sources could not be read:")
        lines += [f"- {f.locator}: {(f.error or '')[:300]}" for f in failures]
    summary = "\n".join(lines)[:8000] if lines else None
    with store.transaction():
        if store.targets.get(target.id) is None:
            store.targets.add(target)
        parent = latest_snapshot(store, target.id)
        snapshot = build_snapshot(
            target, items, parent=parent, version_label=version_label, summary=summary
        )
        store.snapshots.add(snapshot)
    return SnapshotResult(
        snapshot=snapshot,
        items=items,
        failures=failures,
        changed=snapshot.changed_since(parent) if parent else None,
    )


def snapshot_manifest(snapshot: Snapshot) -> str:
    """Plain JSON summary of a snapshot (locators, hashes, dates) for bundles and logs."""
    return json.dumps(
        {
            "id": snapshot.id,
            "target_id": snapshot.target_id,
            "taken_at": snapshot.taken_at.isoformat(),
            "version_label": snapshot.version_label,
            "parent_id": snapshot.parent_id,
            "items": [
                {
                    "locator": i.locator,
                    "content_hash": i.content_hash,
                    "as_of": i.source.as_of.isoformat() if i.source and i.source.as_of else None,
                    "retrieved_at": i.source.retrieved_at.isoformat() if i.source else None,
                }
                for i in snapshot.items
            ],
        },
        indent=1,
    )
