"""Recorded reads: replay offline from answers saved once, so a replay can run again.

A :class:`RecordedBundle` maps locators to the answers a source gave. Record one with
:class:`RecordingConnector` wrapped around a live connector (inside the point-in-time
wrapper, so it saves what the source answered to the clipped call), then serve it with
:class:`RecordedConnector` under the same point-in-time rules. The rules run again on every
replay, so a bundle recorded with older, looser rules is still checked by the current ones.

Bundles hold real data from the source. Keep them out of every public repository; the public
repo's data-file guard refuses them. A bundle file may begin with ``#`` comment lines (a
private repository's marker line goes there); the rest is JSON.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from questionme.connectors._common import make_item
from questionme.connectors.base import (
    Connector,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.mcp_client import mcp_locator, parse_mcp_locator
from questionme.replay.pointintime import _payload_as_of
from questionme.schemas import JSONValue, QMModel, SourceKind, utcnow

BUNDLE_FORMAT = "questionme-replay-bundle/1"


def canonical(locator: str) -> str:
    """One spelling per call: MCP arguments sorted and encoded the way the client does."""
    if locator.startswith("mcp:"):
        loc = parse_mcp_locator(locator)
        return mcp_locator(loc.server, loc.tool, loc.arguments)
    return locator


class RecordedRead(QMModel):
    locator: str = Field(min_length=1)
    data: dict[str, JSONValue] | list[JSONValue] | None = None
    text: str | None = None
    recorded_at: datetime | None = None


class RecordedBundle(QMModel):
    format: Literal["questionme-replay-bundle/1"] = BUNDLE_FORMAT
    connector: str = Field(min_length=1)
    """The connector this bundle stands in for, such as ``mcp:mingstreet``."""
    prefix: str = Field(min_length=1)
    """Locators this bundle answers start with this, such as ``mcp:mingstreet/``."""
    note: str = ""
    reads: list[RecordedRead] = Field(default_factory=list)

    def lookup(self, locator: str) -> RecordedRead | None:
        key = canonical(locator)
        for read in self.reads:
            if canonical(read.locator) == key:
                return read
        return None

    @classmethod
    def load(cls, path: Path) -> RecordedBundle:
        lines = path.read_text(encoding="utf-8").splitlines()
        while lines and (not lines[0].strip() or lines[0].lstrip().startswith("#")):
            lines.pop(0)
        return cls.model_validate(json.loads("\n".join(lines)))

    def save(self, path: Path, *, header: str | None = None) -> Path:
        body = json.dumps(self.model_dump(mode="json"), indent=1, ensure_ascii=False)
        path.write_text((f"{header.rstrip()}\n" if header else "") + body + "\n", "utf-8")
        return path


class RecordedConnector:
    """Answers from a bundle; any call not in it fails (it is never fetched live)."""

    def __init__(self, bundle: RecordedBundle, *, kind: SourceKind = SourceKind.MCP_TOOL) -> None:
        self.bundle = bundle
        self._kind = kind

    @property
    def name(self) -> str:
        return self.bundle.connector

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description=f"Recorded answers from {self.bundle.connector} (offline replay).",
        )

    def can_read(self, locator: str) -> bool:
        return locator.startswith(self.bundle.prefix)

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        return [
            ItemRef(locator=r.locator) for r in self.bundle.reads if r.locator.startswith(locator)
        ][:limit]

    async def fetch(self, locator: str) -> FetchedItem:
        read = self.bundle.lookup(locator)
        if read is None:
            raise ConnectorError(f"{locator} was not recorded for this replay")
        if read.data is not None:
            raw = json.dumps(read.data, indent=1, ensure_ascii=False)
            return make_item(
                kind=self._kind,
                locator=canonical(locator),
                raw=raw,
                title=self.name,
                as_of=_payload_as_of(read.data),
                media_type="application/json",
                data=read.data,
            )
        return make_item(
            kind=self._kind, locator=canonical(locator), raw=read.text or "", title=self.name
        )


class RecordingConnector:
    """Passes reads through to ``inner`` and keeps each answer for a bundle."""

    def __init__(self, inner: Connector, *, prefix: str | None = None) -> None:
        self._inner = inner
        self._prefix = prefix or f"{inner.name}/"
        self._reads: dict[str, RecordedRead] = {}

    @property
    def name(self) -> str:
        return self._inner.name

    def info(self) -> ConnectorInfo:
        return self._inner.info()

    def can_read(self, locator: str) -> bool:
        return self._inner.can_read(locator)

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        return await self._inner.list_items(locator, limit=limit)

    async def fetch(self, locator: str) -> FetchedItem:
        item = await self._inner.fetch(locator)
        data: Any = item.data
        self._reads[canonical(locator)] = RecordedRead(
            locator=canonical(locator),
            data=data,
            text=None if data is not None else item.text,
            recorded_at=utcnow(),
        )
        return item

    def bundle(self, *, note: str = "") -> RecordedBundle:
        return RecordedBundle(
            connector=self._inner.name,
            prefix=self._prefix,
            note=note,
            reads=list(self._reads.values()),
        )
