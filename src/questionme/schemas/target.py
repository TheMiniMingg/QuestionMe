"""Targets (what is reviewed) and snapshots (a dated record of what it looked like)."""

from __future__ import annotations

from enum import StrEnum
from typing import ClassVar

from pydantic import AwareDatetime, Field

from questionme.schemas.common import (
    JSONValue,
    QMModel,
    Record,
    RecordId,
    SourceRef,
    stable_id,
    utcnow,
)


class TargetKind(StrEnum):
    TRADE_IDEA = "trade_idea"
    POSITION = "position"
    DECISION = "decision"
    ENGINE = "engine"
    REPO = "repo"
    CODE_CHANGE = "code_change"
    DOCUMENT = "document"
    DATASET = "dataset"
    MCP_RESOURCE = "mcp_resource"
    OTHER = "other"


class GateState(StrEnum):
    """Understanding gate (Roadmap v3, "Core concepts")."""

    UNKNOWN = "unknown"
    """Discover the target; context questions only."""
    PARTIAL = "partial"
    """Investigate; narrow questions where prerequisites are met, or labelled hypotheticals."""
    READY = "ready"
    """Substantive questions, each with evidence or an explicit hypothetical premise."""
    STALE = "stale"
    """Refresh first; hold dependent questions."""
    DISPUTED = "disputed"
    """Clarify first; hold dependent questions."""


def normalize_locator(locator: str) -> str:
    """Canonical form of a locator for stable IDs (trimmed; trailing slashes dropped)."""
    loc = locator.strip()
    while len(loc) > 1 and loc.endswith("/"):
        loc = loc[:-1]
    return loc


SHORT_NAME_MAX = 80


def short_locator(locator: str) -> str:
    """A locator shortened for display: ``file:/Users/me/code/backtest`` -> ``backtest``,
    ``https://example.com/a/b/report`` -> ``example.com/…/report``. Others (``owner/repo``,
    ``mcp:`` resources) are already short and are kept, up to :data:`SHORT_NAME_MAX`."""
    from urllib.parse import urlsplit

    loc = normalize_locator(locator)
    out = loc
    if loc.startswith(("http://", "https://")):
        parts = urlsplit(loc)
        segments = [s for s in parts.path.split("/") if s]
        if len(segments) > 1:
            out = f"{parts.netloc}/…/{segments[-1]}"
        else:
            out = parts.netloc + "".join(f"/{s}" for s in segments)
    else:
        path = loc.split(":", 1)[1] if loc.startswith(("file:", "git:")) else loc
        if path.startswith(("/", "~", ".")) or (len(path) > 2 and path[1] == ":"):
            out = path.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1] or loc
    return out if len(out) <= SHORT_NAME_MAX else out[: SHORT_NAME_MAX - 1] + "…"


class Target(Record):
    """Anything QuestionMe reviews: a trade idea, a position, an engine, a repo, a document.

    The ID is stable: the same ``kind`` and ``locator`` always give the same ID, so repeated
    reviews of one thing share history. Use :meth:`Target.create`.
    """

    kind_name: ClassVar[str] = "target"

    kind: TargetKind
    name: str = Field(min_length=1, max_length=300)
    locator: str = Field(min_length=1, max_length=2000)
    """How a connector finds it: a path, ``owner/repo``, ``mingstreet:top_pick/NVDA`` etc."""
    connector: str | None = Field(default=None, max_length=100)
    """Name of the connector that reads it (``git``, ``github``, ``mcp:mingstreet``...)."""
    declared_intent: str | None = Field(default=None, max_length=4000)
    """What the user said they want from it, verbatim. Other intents live in Claims."""
    gate_state: GateState = GateState.UNKNOWN
    attributes: dict[str, JSONValue] = Field(default_factory=dict)
    updated_at: AwareDatetime = Field(default_factory=utcnow)

    @property
    def short_name(self) -> str:
        """The name to show in lists, notifications and page titles.

        The name you gave it, or else the telling part of its locator: a folder's or file's
        own name rather than its whole path, a site's host and last path part.
        """
        if self.name != self.locator:
            return self.name
        return short_locator(self.locator)

    @staticmethod
    def stable_id_for(kind: TargetKind, locator: str) -> str:
        return stable_id("tgt", str(kind), normalize_locator(locator))

    @classmethod
    def create(
        cls, kind: TargetKind, locator: str, name: str | None = None, **fields: object
    ) -> Target:
        return cls(
            id=cls.stable_id_for(kind, locator),
            kind=kind,
            locator=normalize_locator(locator),
            name=name or normalize_locator(locator),
            **fields,  # pyright: ignore[reportArgumentType]
        )


class SnapshotItem(QMModel):
    """One part of a target at snapshot time (a file, a dataset, a tool result)."""

    locator: str = Field(min_length=1, max_length=2000)
    content_hash: str
    source: SourceRef | None = None


class Snapshot(Record):
    """Immutable, dated record of a target's state, so later replays are exact.

    The snapshot stores hashes and citations, not bulk content. A change in an item's hash
    between snapshots is how dependent evidence becomes stale.
    """

    kind_name: ClassVar[str] = "snapshot"

    target_id: RecordId
    taken_at: AwareDatetime = Field(default_factory=utcnow)
    version_label: str | None = Field(default=None, max_length=200)
    """Git SHA, dataset build time or similar, when the source has one."""
    parent_id: RecordId | None = None
    """The previous snapshot of the same target."""
    summary: str | None = Field(default=None, max_length=8000)
    items: list[SnapshotItem] = Field(default_factory=list)
    sources: list[SourceRef] = Field(default_factory=list)

    def item_hashes(self) -> dict[str, str]:
        return {item.locator: item.content_hash for item in self.items}

    def changed_since(self, older: Snapshot) -> set[str]:
        """Locators added, removed or changed relative to ``older``."""
        new, old = self.item_hashes(), older.item_hashes()
        return {loc for loc in new.keys() | old.keys() if new.get(loc) != old.get(loc)}
