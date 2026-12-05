"""Read-only adapters that pull fills from a broker instead of an export file.

Built only for sources the user turned on (:meth:`TradeSettings.active_sources`); see
:mod:`questionme.brokers.readonly` for what keeps each one read-only.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Protocol

import httpx

from questionme.brokers.adapters.alpaca import AdapterError, AlpacaAdapter
from questionme.brokers.adapters.ibkr_flex import IbkrFlexAdapter
from questionme.brokers.adapters.webull_mcp import WebullMcpAdapter, server_config, token_dir
from questionme.brokers.importers.base import ImportOptions, ImportResult
from questionme.brokers.parsing import DEFAULT_TZ
from questionme.brokers.settings import TradeSourceConfig
from questionme.connectors.mcp_client import McpConnector, SessionFactory

SecretLookup = Callable[[str], str | None]


class TradeAdapter(Protocol):
    kind: str

    async def fetch(self, since: datetime, until: datetime) -> ImportResult: ...


def build_adapter(
    cfg: TradeSourceConfig,
    *,
    secrets: SecretLookup,
    trades_folder: Path,
    transport: httpx.BaseTransport | None = None,
    session_factory: SessionFactory | None = None,
) -> TradeAdapter:
    """The adapter for an API source. Raises :class:`AdapterError` when a secret is missing."""
    options = ImportOptions(tz=cfg.tz or DEFAULT_TZ, account=cfg.account)

    def need(name: str | None, what: str) -> str:
        value = secrets(name) if name else None
        if not value:
            raise AdapterError(f"{what} for source {cfg.name} is not set (secret {name!r})")
        return value

    if cfg.kind == "alpaca_api":
        return AlpacaAdapter(
            key_id=need(cfg.key_secret, "the Alpaca key id"),
            secret_key=need(cfg.secret_secret, "the Alpaca secret key"),
            paper=cfg.paper,
            options=options,
            transport=transport,
        )
    if cfg.kind == "ibkr_flex":
        assert cfg.query_id is not None
        return IbkrFlexAdapter(
            token=need(cfg.key_secret, "the IBKR Flex token"),
            query_id=cfg.query_id,
            options=options,
            transport=transport,
        )
    if cfg.kind == "webull_mcp":
        assert cfg.key_secret
        assert cfg.secret_secret
        need(cfg.key_secret, "the Webull app key")
        need(cfg.secret_secret, "the Webull app secret")
        server = server_config(
            key_secret=cfg.key_secret,
            secret_secret=cfg.secret_secret,
            region=cfg.region,
            token_dir=token_dir(trades_folder, cfg.name, create=True, paper=cfg.webull_paper),
            command=cfg.command,
            args=cfg.args or None,
            paper=cfg.webull_paper,
        )
        connector = McpConnector(server, secrets=secrets, session_factory=session_factory)
        return WebullMcpAdapter(connector, options=options, account_ids=cfg.account_ids)
    raise AdapterError(f"source {cfg.name} is a {cfg.kind} source, not an API")


__all__ = ["AdapterError", "TradeAdapter", "build_adapter"]
