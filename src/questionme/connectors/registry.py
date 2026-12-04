"""One place to reach every configured connector, and the settings that build them."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import Field

from questionme.connectors.base import (
    AccessDeniedError,
    Connector,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    write_like_methods,
)
from questionme.connectors.mcp_client import (
    McpConnector,
    McpServerConfig,
    SecretProvider,
    env_secret,
)
from questionme.schemas import QMModel


class ConnectorSettings(QMModel):
    """What the user allowed QuestionMe to read. Holds names of secrets, never secrets.

    Embedded in the user's settings file by the settings module; every list is an allowlist
    and empty means nothing of that kind is readable.
    """

    files_roots: list[str] = Field(default_factory=list)
    git_repos: list[str] = Field(default_factory=list)
    github_repos: list[str] = Field(default_factory=list)
    """``owner/repo`` names."""
    github_token_secret: str | None = None
    """Name of the secret holding a read-only GitHub token (environment variable or keychain
    item). Unset reads public repositories without a token."""
    github_allow_write_scoped_token: bool = False
    web_domains: list[str] = Field(default_factory=list)
    mcp_servers: list[McpServerConfig] = Field(default_factory=list)


def connector_settings(settings: Any) -> ConnectorSettings | None:
    """The user's connector settings, whether settings keep them as a model or as plain
    data (``Settings.connectors`` is a dict, read through ``connector_settings()``)."""
    reader = getattr(settings, "connector_settings", None)
    conn = reader() if callable(reader) else getattr(settings, "connectors", None)
    if isinstance(conn, dict):
        conn = ConnectorSettings.model_validate(conn)
    return conn if isinstance(conn, ConnectorSettings) else None


@dataclass(frozen=True)
class FetchOutcome:
    """The result of one locator in a batch: an item, or why it could not be read."""

    locator: str
    item: FetchedItem | None = None
    error: str | None = None
    denied: bool = False

    @property
    def ok(self) -> bool:
        return self.item is not None


class ConnectorRegistry:
    """Routes a locator to the connector that can read it. Refuses connectors that can write."""

    def __init__(self, connectors: Iterable[Connector] = ()) -> None:
        self._connectors: list[Connector] = []
        for connector in connectors:
            self.add(connector)

    def add(self, connector: Connector) -> None:
        if not isinstance(connector, Connector):
            raise TypeError(f"{connector!r} does not implement the Connector protocol")
        leaks = write_like_methods(connector)
        if leaks:
            raise TypeError(f"connector {connector.name} exposes write-like methods: {leaks}")
        if any(c.name == connector.name for c in self._connectors):
            raise ValueError(f"a connector named {connector.name} is already registered")
        self._connectors.append(connector)

    @property
    def connectors(self) -> tuple[Connector, ...]:
        return tuple(self._connectors)

    def info(self) -> list[ConnectorInfo]:
        return [c.info() for c in self._connectors]

    def hosts_contacted(self) -> list[str]:
        """Every outside host any connector may send requests to (for the transparency log)."""
        return sorted({h for c in self._connectors for h in c.info().sends_content_to})

    def for_locator(self, locator: str) -> Connector:
        for connector in self._connectors:
            if connector.can_read(locator):
                return connector
        raise AccessDeniedError(f"no allowed connector can read {locator!r}")

    def can_read(self, locator: str) -> bool:
        return any(c.can_read(locator) for c in self._connectors)

    async def fetch(self, locator: str) -> FetchedItem:
        return await self.for_locator(locator).fetch(locator)

    async def fetch_all(self, locators: Sequence[str]) -> list[FetchOutcome]:
        """Fetch many locators; failures are reported per locator, never raised.

        Locators for one MCP server share a session. Results come back in input order.
        """
        outcomes: dict[int, FetchOutcome] = {}
        groups: dict[str, list[int]] = {}
        for i, locator in enumerate(locators):
            try:
                connector = self.for_locator(locator)
            except AccessDeniedError as exc:
                outcomes[i] = FetchOutcome(locator, error=str(exc), denied=True)
                continue
            groups.setdefault(connector.name, []).append(i)

        async def run_group(name: str, indexes: list[int]) -> None:
            connector = next(c for c in self._connectors if c.name == name)
            if isinstance(connector, McpConnector):
                try:
                    async with connector.session() as reader:
                        for i in indexes:
                            outcomes[i] = await _one(locators[i], reader.fetch)
                except Exception as exc:  # a dead server fails its own sources, not the batch
                    for i in indexes:
                        outcomes.setdefault(i, FetchOutcome(locators[i], error=_describe(exc)))
                return
            for i in indexes:
                outcomes[i] = await _one(locators[i], connector.fetch)

        await asyncio.gather(*(run_group(n, idx) for n, idx in groups.items()))
        return [outcomes[i] for i in range(len(locators))]


async def _one(locator: str, fetch: Callable[[str], Awaitable[FetchedItem]]) -> FetchOutcome:
    try:
        item = await fetch(locator)
    except AccessDeniedError as exc:
        return FetchOutcome(locator, error=str(exc), denied=True)
    except Exception as exc:  # one bad source must not sink the batch
        return FetchOutcome(locator, error=_describe(exc))
    return FetchOutcome(locator, item=item)


def _describe(exc: BaseException) -> str:
    """Our own errors keep their message; anything else is named by type only, because its
    text may come from the source (untrusted) or hold a local path."""
    if isinstance(exc, ConnectorError):
        return str(exc)
    return f"unexpected {type(exc).__name__} while reading"


def build_registry(
    settings: ConnectorSettings, *, secrets: SecretProvider = env_secret
) -> ConnectorRegistry:
    """Connectors for everything the settings allow, and nothing else."""
    from questionme.connectors.files import FilesConnector
    from questionme.connectors.git import LocalGitConnector
    from questionme.connectors.github import GitHubConnector
    from questionme.connectors.web import WebConnector

    registry = ConnectorRegistry()
    if settings.files_roots:
        registry.add(FilesConnector(settings.files_roots))
    if settings.git_repos:
        registry.add(LocalGitConnector(settings.git_repos))
    if settings.github_repos:
        secret_name = settings.github_token_secret

        def token() -> str | None:
            return secrets(secret_name) if secret_name else None

        registry.add(
            GitHubConnector(
                settings.github_repos,
                token=token,
                allow_write_scoped_token=settings.github_allow_write_scoped_token,
            )
        )
    if settings.web_domains:
        registry.add(WebConnector(settings.web_domains))
    for server in settings.mcp_servers:
        registry.add(McpConnector(server, secrets=secrets))
    return registry
