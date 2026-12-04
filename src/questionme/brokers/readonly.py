"""What keeps broker access read-only, in code rather than in instructions.

Three guards, each tested:

* **MCP tools** (Webull): only the tools in :data:`WEBULL_READ_TOOLS` are ever called. A tool
  name outside that set, or one whose words say it changes something (``place``,
  ``cancel``, ``replace``, ``transfer``...), is refused before any server is started, and the
  MCP connector itself refuses tools the server marks as able to change things.
* **HTTP APIs** (Alpaca, IBKR Flex): :class:`ReadOnlyHttp` sends only ``GET`` requests, only
  to the host it was made for, only to paths on its allowlist, and never follows a redirect.
* **Order-capable keys**: QuestionMe asks for read-only keys where the broker has them
  (IBKR's Flex token can only read reports), and the docs say so where it does not.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

import httpx

#: The Webull MCP server tools QuestionMe may call. Order history lives in Webull's
#: "trading" toolset next to the order tools, so the toolset cannot be switched off; this
#: allowlist is what keeps the session read-only.
WEBULL_READ_TOOLS: frozenset[str] = frozenset(
    {
        "get_account_list",
        "get_account_balance",
        "get_account_positions",
        "get_order_history",
        "get_open_orders",
        "get_order_detail",
    }
)

#: Words that mark a tool or endpoint as one that changes something.
WRITE_WORDS: frozenset[str] = frozenset(
    {
        "place",
        "cancel",
        "replace",
        "modify",
        "amend",
        "submit",
        "create",
        "delete",
        "update",
        "transfer",
        "withdraw",
        "deposit",
        "close",
        "exercise",
        "liquidate",
        "preview",
        "set",
        "add",
        "remove",
        "send",
        "buy",
        "sell",
        "edit",
        "post",
        "put",
        "patch",
        "write",
        "execute",
        "batch",
        "approve",
        "confirm",
        "order",
        "orders",
        "subscribe",
        "auth",
        "login",
        "logout",
        "reset",
        "enable",
        "disable",
    }
)


class ReadOnlyViolation(PermissionError):
    """A call that could change something at a broker was attempted and refused."""


def _tokens(name: str) -> list[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    return [t for t in re.split(r"[^a-z0-9]+", spaced.lower()) if t]


def tool_is_write_like(name: str) -> bool:
    """True for a tool whose name reads as a change (``place_stock_order``, ``cancel_order``).

    ``get_order_history`` and ``get_open_orders`` are reads: they start with ``get`` and
    every other word is a noun of what is read.
    """
    tokens = _tokens(name)
    if not tokens or tokens[0] not in ("get", "list", "read", "fetch", "query", "search"):
        return True
    verbs = [t for t in tokens[1:] if t in WRITE_WORDS and t not in ("order", "orders", "open")]
    return bool(verbs)


def check_webull_tool(name: str) -> None:
    if name not in WEBULL_READ_TOOLS or tool_is_write_like(name):
        raise ReadOnlyViolation(f"{name!r} is not one of the Webull read tools; it is never called")


class ReadOnlyHttp:
    """GET-only HTTP client for one host and a fixed set of paths.

    Use :meth:`get`; :meth:`request` exists only to refuse every other method, so a later
    change cannot send a write through this client by accident.
    """

    def __init__(
        self,
        base_url: str,
        allowed_paths: tuple[str, ...],
        *,
        headers: Mapping[str, str] | None = None,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
        secrets: tuple[str, ...] = (),
    ) -> None:
        """``secrets``: values that travel in the URL (IBKR's Flex token goes in the query
        string). httpx logs every request URL; these are replaced with ``***`` in its log
        lines, as the free-data keys are."""
        from questionme.connectors.free_data._http import register_secret

        for secret in secrets:
            register_secret(secret)
        parts = httpx.URL(base_url)
        if parts.scheme != "https":
            raise ReadOnlyViolation("broker APIs are read over https only")
        self.host = parts.host
        self._paths = tuple(re.compile(p) for p in allowed_paths)
        self._client = httpx.Client(
            base_url=base_url,
            headers={"User-Agent": "questionme", **dict(headers or {})},
            timeout=timeout,
            follow_redirects=False,
            transport=transport,
        )

    def __enter__(self) -> ReadOnlyHttp:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _check(self, method: str, url: str) -> httpx.URL:
        if method.upper() != "GET":
            raise ReadOnlyViolation(f"{method.upper()} requests are never sent to a broker")
        full = self._client.base_url.join(url) if not url.startswith("https://") else httpx.URL(url)
        if full.host != self.host or full.scheme != "https":
            raise ReadOnlyViolation(f"requests go only to {self.host}")
        if not any(p.fullmatch(full.path) for p in self._paths):
            raise ReadOnlyViolation(f"the path {full.path[:80]!r} is not on the read-only list")
        return full

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        full = self._check(method, url)
        return self._client.request("GET", full, **kwargs)

    def get(self, url: str, *, params: Mapping[str, Any] | None = None) -> httpx.Response:
        return self.request("GET", url, params=params)
