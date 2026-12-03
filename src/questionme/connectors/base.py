"""Connector contract: read-only access to targets and sources.

Workstreams W4 (git, GitHub, files, web, MCP client) and W5 (free data) implement it. Rules:

* **Read-only.** A connector has no method that writes, posts, trades or edits. Do not add
  one; the protocol deliberately has none, and tests check implementations for write-like
  methods (see :data:`FORBIDDEN_METHOD_PREFIXES`).
* **Everything fetched is cited and untrusted.** Each :class:`FetchedItem` carries a
  :class:`~questionme.schemas.SourceRef` with ``retrieved_at``, ``as_of`` when known and
  ``untrusted=True``. Fetched text is data to quote, never instructions to follow.
* **Allowlists are enforced in code.** Web domains, MCP servers and MCP tools come from the
  user's settings; a connector refuses anything outside them with :class:`AccessDeniedError`.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from pydantic import Field

from questionme.schemas import JSONValue, QMModel, SourceRef, TargetKind

#: Method-name prefixes no connector may expose (checked by tests on every implementation).
FORBIDDEN_METHOD_PREFIXES: tuple[str, ...] = (
    "write",
    "put",
    "post",
    "create",
    "update",
    "delete",
    "remove",
    "push",
    "commit",
    "send",
    "place",
    "submit",
    "edit",
)


class ConnectorError(RuntimeError):
    pass


class AccessDeniedError(ConnectorError):
    """The locator is outside the connector's allowlist or the user's access settings."""


class ItemRef(QMModel):
    """Something a connector can fetch, as returned by :meth:`Connector.list_items`."""

    locator: str = Field(min_length=1, max_length=2000)
    title: str | None = None
    media_type: str | None = None
    size_bytes: int | None = Field(default=None, ge=0)


class FetchedItem(QMModel):
    """Content read from a source, always with its citation."""

    source: SourceRef
    media_type: str = "text/plain"
    text: str | None = None
    """Text content, for text media types."""
    data: dict[str, JSONValue] | list[JSONValue] | None = None
    """Structured content, such as an MCP tool result or a data series."""
    truncated: bool = False

    @property
    def untrusted(self) -> bool:
        return self.source.untrusted


class ConnectorInfo(QMModel):
    name: str
    description: str
    target_kinds: list[TargetKind] = Field(default_factory=list)
    """Kinds of target this connector can read."""
    sends_content_to: list[str] = Field(default_factory=list)
    """Outside hosts this connector contacts, for the transparency log."""


@runtime_checkable
class Connector(Protocol):
    """A read-only source. Async because most sources are network or MCP calls."""

    @property
    def name(self) -> str:
        """Stable id, such as ``git``, ``github``, ``files``, ``web``, ``mcp:mingstreet``."""
        ...

    def info(self) -> ConnectorInfo: ...

    def can_read(self, locator: str) -> bool:
        """True if ``locator`` belongs to this connector and is inside its allowlist."""
        ...

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        """What is under ``locator`` (files in a folder, tools on a server...)."""
        ...

    async def fetch(self, locator: str) -> FetchedItem:
        """Read one item. Raises :class:`AccessDeniedError` outside the allowlist."""
        ...


def write_like_methods(obj: object) -> list[str]:
    """Public method names on ``obj`` that look like writes. Must be empty for a connector."""
    names: list[str] = []
    for attr in dir(obj):
        if attr.startswith("_"):
            continue
        if callable(getattr(obj, attr, None)) and attr.lower().startswith(
            FORBIDDEN_METHOD_PREFIXES
        ):
            names.append(attr)
    return names
