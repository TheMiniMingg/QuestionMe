"""Read-only connectors: local files, git, GitHub, allowlisted web pages and MCP servers.

Every connector implements :class:`~questionme.connectors.base.Connector`, has no write
method, and returns :class:`~questionme.connectors.base.FetchedItem` objects whose source is
cited, timestamped and untrusted. See ``docs/connectors.md``.
"""

from questionme.connectors.base import (
    AccessDeniedError,
    Connector,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.locators import to_locator
from questionme.connectors.registry import (
    ConnectorRegistry,
    ConnectorSettings,
    FetchOutcome,
    build_registry,
)

__all__ = [
    "AccessDeniedError",
    "Connector",
    "ConnectorError",
    "ConnectorInfo",
    "ConnectorRegistry",
    "ConnectorSettings",
    "FetchOutcome",
    "FetchedItem",
    "ItemRef",
    "build_registry",
    "to_locator",
]
