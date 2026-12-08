"""Webull order history through Webull's official MCP server (``webull-openapi-mcp``).

The server is started on this computer (``uvx webull-openapi-mcp@<pinned version> serve``)
with the user's Webull OpenAPI key and secret, read from the keychain or environment and
passed only to that process. Only the read tools in
:data:`~questionme.brokers.readonly.WEBULL_READ_TOOLS` are called; order tools sit in the
same toolset as order history, so the allowlist (checked here and in the MCP connector) is
what keeps the session read-only. As a second guard the server is started with a symbol
whitelist no real symbol matches and a maximum order quantity of zero, so its own checks
would refuse an order even if one were ever asked for.

The tools answer in text (``Symbol:   NKE`` lines, one block per order). Each filled or
partly filled order becomes one fill at its average fill price; a multi-leg option order
becomes one fill per leg with no per-leg price (Webull reports the net price only).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from questionme.brokers.adapters.alpaca import AdapterError
from questionme.brokers.importers.base import FillBuilder, Importer, ImportOptions, ImportResult
from questionme.brokers.parsing import (
    ParseError,
    option_from_text,
    parse_datetime,
    parse_day,
    stock,
    to_decimal,
)
from questionme.brokers.readonly import WEBULL_READ_TOOLS, check_webull_tool
from questionme.brokers.schema import AssetClass, Effect, Instrument, OptionRight, Side
from questionme.connectors.mcp_client import McpConnector, McpServerConfig, mcp_locator

SERVER_NAME = "webull-trades"
DEFAULT_COMMAND = "uvx"
#: Pinned: the server holds the user's Webull key, which can trade, so a new release is not
#: run until it has been checked (its read tools, its order limits and its text format).
WEBULL_MCP_VERSION = "1.2.9"
DEFAULT_ARGS = (f"webull-openapi-mcp@{WEBULL_MCP_VERSION}", "serve")
#: A symbol no exchange lists: with it as the server's whitelist, the server refuses orders.
NO_ORDER_WHITELIST = "QUESTIONME-READ-ONLY"
#: The server's own order limits, all zero: any order it were asked for would be refused.
NO_ORDER_LIMITS = {
    "WEBULL_SYMBOL_WHITELIST": NO_ORDER_WHITELIST,
    "WEBULL_MAX_ORDER_QUANTITY": "0",
    "WEBULL_MAX_ORDER_NOTIONAL_USD": "0",
    "WEBULL_MAX_ORDER_NOTIONAL_HKD": "0",
    "WEBULL_MAX_ORDER_NOTIONAL_CNH": "0",
    "WEBULL_MAX_ORDER_NOTIONAL_JPY": "0",
}
WINDOW = timedelta(days=7)
#: Pages of order history read for one window at most (Webull pages with a cursor).
MAX_PAGES = 50
#: How Webull's server words a failed call (its tools answer errors as text, not as errors).
_ERROR = re.compile(
    r"^(Validation|Parameter|Server|Internal) error\b|^Error\b", re.IGNORECASE | re.MULTILINE
)
_NEXT_PAGE = re.compile(r"(?m)^Next pagination_key:\s*(\S{1,2048})\s*$")

_FILLED = {"FILLED", "PARTIAL_FILLED", "PARTIALLY_FILLED", "PARTIAL_FILL"}
_INTENTS = {
    "BUY_TO_OPEN": Effect.OPEN,
    "SELL_TO_OPEN": Effect.OPEN,
    "BUY_TO_CLOSE": Effect.CLOSE,
    "SELL_TO_CLOSE": Effect.CLOSE,
}


class _WebullApi(Importer):
    name = "webull_mcp"
    broker = "webull"
    title = "Webull (official MCP server)"
    how_to_export = "questionme trades enable --kind webull_mcp"

    def sniff(self, sample: object) -> int:  # type: ignore[override]
        return 0


def environment(paper: bool) -> str:
    """Webull's environment for a source: ``uat`` (its test environment, where paper trading
    keys work) or ``prod`` (live keys). Always set: Webull's server picks ``uat`` when it is
    not, and a key works only in its own environment (any other gives HTTP 401)."""
    return "uat" if paper else "prod"


def server_config(
    *,
    key_secret: str,
    secret_secret: str,
    region: str,
    token_dir: Path,
    command: str | None = None,
    args: list[str] | None = None,
    paper: bool = False,
) -> McpServerConfig:
    return McpServerConfig(
        name=SERVER_NAME,
        transport="stdio",
        command=command or DEFAULT_COMMAND,
        args=list(args or DEFAULT_ARGS),
        env_secrets={"WEBULL_APP_KEY": key_secret, "WEBULL_APP_SECRET": secret_secret},
        env={
            "WEBULL_REGION_ID": region,
            "WEBULL_ENVIRONMENT": environment(paper),
            "WEBULL_TOKEN_DIR": str(token_dir),
            **NO_ORDER_LIMITS,
        },
        cwd=token_dir,
        allowed_tools=sorted(WEBULL_READ_TOOLS),
        timeout_seconds=120,
    )


def signin_command(
    *,
    key: str,
    secret: str,
    region: str,
    token_dir: Path,
    command: str | None = None,
    args: list[str] | None = None,
    paper: bool = False,
) -> tuple[list[str], dict[str, str]]:
    """The program and environment for Webull's one-time sign-in (``webull-openapi-mcp
    auth``), which waits for the user to approve it in the Webull app and saves a token in
    ``token_dir``. Run in ``token_dir``, so no ``.env`` file from elsewhere is read."""
    import os

    env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}
    env |= {
        "WEBULL_APP_KEY": key,
        "WEBULL_APP_SECRET": secret,
        "WEBULL_REGION_ID": region,
        "WEBULL_ENVIRONMENT": environment(paper),
        "WEBULL_TOKEN_DIR": str(token_dir),
        **NO_ORDER_LIMITS,
    }
    rest = list(args or DEFAULT_ARGS)
    if "serve" in rest:
        rest[len(rest) - 1 - rest[::-1].index("serve")] = "auth"
    else:
        rest.append("auth")
    return [command or DEFAULT_COMMAND, *rest], env


def signin_failure_hint(output: str, *, name: str, region: str, paper: bool = False) -> str | None:
    """What a failed sign-in most likely means and what to do, from what Webull's program
    printed (Webull's own FAQ, "Why am I getting HTTP 401?"); None when it says nothing
    QuestionMe recognises. ``paper``: the source reads Webull's test environment."""
    from questionme.i18n import tr

    again = tr(
        "Store the right ones with `questionme trades keys {name}` (or in the Mac app, "
        "Settings, Trade reading), then run `questionme trades webull-signin {name}` again.",
        name=name,
    )
    if "x-signature" in output:
        return " ".join(
            [
                tr(
                    "Webull knows the app key but not the secret that came with it: the app "
                    "secret is wrong, has a space in it, or belongs to an older key (Webull "
                    "shows a secret only once, when the key is made; Reset Key makes a new "
                    "pair)."
                ),
                again,
            ]
        )
    if "x-timestamp" in output:
        return tr(
            "Webull refused the time on this computer: set the clock to update automatically "
            "(System Settings, General, Date & Time), then sign in again."
        )
    if "Invalid credentials" in output or "UNAUTHORIZED" in output or "HTTP Status: 401" in output:
        # Webull: "Invalid credentials ... correct environment" is a key used in the other
        # environment (live and paper keys each work only in their own) or a wrong key.
        if paper:
            why = tr(
                "Webull does not know this app key in its test environment, the one this "
                "source reads because Paper is on. Each key works only in its own "
                "environment: a live key needs Paper off (`questionme trades enable {name} "
                "--kind webull_mcp --live`, or turn off Paper trading keys in the Mac app). "
                "Otherwise the key was typed with a mistake, or it was reset since it was "
                "stored. This source's region: {region}.",
                name=name,
                region=region,
            )
        else:
            why = tr(
                "Webull does not know this app key in its live environment, the one this "
                "source reads (Paper is off). Each key works only in its own environment: a "
                "paper trading key (from the paperTrade part of Webull's Developer Console) "
                "needs Paper on (`questionme trades enable {name} --kind webull_mcp --paper`, "
                "or Paper trading keys in the Mac app). Otherwise: your API application is "
                "not approved yet (Webull says 1 to 2 business days), so there is no live key; "
                "the key was typed with a mistake; or Reset Key was pressed since it was "
                "stored, which stops the old key at once. This source's region: {region}.",
                name=name,
                region=region,
            )
        return " ".join([why, again])
    if "not registered" in output.lower() and "device" in output.lower():
        return tr(
            "Log in to the Webull mobile app with the account the API key belongs to, finish "
            "its device registration, then run `questionme trades webull-signin {name}` again.",
            name=name,
        )
    return None


# --------------------------------------------------------------------------------------
# Text parsing
# --------------------------------------------------------------------------------------

_KV = re.compile(r"^\s*([A-Za-z][A-Za-z %/.-]*?):\s+(.*?)\s*$")


def _fields(lines: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in lines:
        m = _KV.match(line)
        if m and m.group(1) not in out:
            value = m.group(2).strip()
            if value and value != "N/A":
                out[m.group(1).strip().lower()] = value
    return out


def parse_orders(text: str) -> list[dict[str, Any]]:
    """Orders in ``get_order_history`` text: one dict per order, with its ``legs``."""
    orders: list[dict[str, Any]] = []
    entries = re.split(r"^\[Order Entry \d+\]\s*$", text, flags=re.MULTILINE)[1:]
    for entry in entries:
        blocks = re.split(
            r"^\s*(?:\[Order Details\]|--- Order \d+ ---)\s*$", entry, flags=re.MULTILINE
        )
        for block in blocks[1:]:
            head, _, legs_text = block.partition("[Option Legs]")
            order: dict[str, Any] = dict(_fields(head.splitlines()))
            legs: list[dict[str, str]] = []
            for leg in re.split(r"^\s*Leg \d+:\s*$", legs_text, flags=re.MULTILINE)[1:]:
                legs.append(_fields(leg.splitlines()))
            order["legs"] = legs
            orders.append(order)
    return orders


def next_page_key(text: str) -> str | None:
    """The cursor for the next page of a ``get_order_history`` answer, if it has one."""
    found = _NEXT_PAGE.findall(text)
    return found[-1] if found else None


def utc_stamp(moment: datetime) -> str:
    """``moment`` as Webull's servers take it: an ISO 8601 UTC time ending in ``Z``, to
    the second (a time without a zone is taken as UTC)."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_account_ids(text: str) -> list[str]:
    return re.findall(r"(?m)^\s*\d+\.\s+ID:\s+(\S+)", text)


def _when(order: dict[str, Any], tz: str) -> tuple[datetime, bool]:
    stamp = order.get("filled timestamp")
    if stamp and re.fullmatch(r"\d{10,13}", stamp):
        return parse_datetime(stamp, tz)
    for key in ("filled time", "place time", "place timestamp"):
        if order.get(key):
            return parse_datetime(order[key], tz)
    raise ParseError("no fill time")


def _side(text: str | None) -> Side:
    t = (text or "").upper()
    if t.startswith("BUY"):
        return Side.BUY
    if t.startswith(("SELL", "SHORT")):
        return Side.SELL
    raise ParseError(f"unknown side {t[:20]!r}")


def _leg_instrument(leg: dict[str, Any], fallback: str | None) -> Instrument | None:
    symbol = leg.get("symbol") or fallback or ""
    right = (leg.get("option type") or "").upper()
    strike = to_decimal(leg.get("strike price"))
    expiry = parse_day(leg.get("expire date") or "")
    if right[:1] in ("C", "P") and strike and expiry and symbol:
        return Instrument(
            asset_class=AssetClass.OPTION,
            symbol=symbol,
            right=OptionRight.CALL if right.startswith("C") else OptionRight.PUT,
            strike=strike,
            expiry=expiry,
            multiplier=to_decimal(leg.get("multiplier")) or Decimal(100),
        )
    return option_from_text(symbol) or stock(symbol)


def add_orders(
    out: FillBuilder, orders: list[dict[str, Any]], options: ImportOptions, account: str
) -> None:
    for n, order in enumerate(orders, start=1):
        status = (order.get("status") or "").upper()
        filled = to_decimal(order.get("filled quantity"))
        if status not in _FILLED and not (filled and filled > 0):
            out.ignore()  # cancelled, working, rejected
            continue
        try:
            if not filled or filled <= 0:
                raise ParseError("no filled quantity")
            when, known = _when(order, options.tz)
            price = to_decimal(order.get("filled price"))
            effect = _INTENTS.get((order.get("position intent") or "").upper(), Effect.UNKNOWN)
            legs = order.get("legs") or []
            order_id = order.get("order id") or order.get("client order id")
            # Keyed by the order, so a partly filled order read again once it has filled
            # more replaces the earlier read instead of being added a second time.
            ref = f"order:{order_id}" if order_id else None
            if len(legs) <= 1:
                leg = legs[0] if legs else {}
                instrument = (
                    _leg_instrument(leg, order.get("symbol"))
                    if leg
                    else (
                        option_from_text(order.get("symbol") or "")
                        or stock(order.get("symbol") or "")
                    )
                )
                if instrument is None:
                    raise ParseError(f"cannot read the symbol {(order.get('symbol') or '')[:30]!r}")
                side_text = (leg.get("side") or order.get("side") or "").upper()
                if effect is Effect.UNKNOWN and side_text.startswith("SHORT"):
                    effect = Effect.OPEN
                out.add(
                    row=n,
                    instrument=instrument,
                    side=_side(side_text),
                    quantity=filled,
                    price=price,
                    executed_at=when,
                    time_known=known,
                    effect=effect,
                    account=account,
                    order_id=order_id,
                    broker_ref=ref,
                )
                continue
            for leg in legs:
                instrument = _leg_instrument(leg, order.get("symbol"))
                if instrument is None:
                    raise ParseError("cannot read a leg of a multi-leg order")
                ratio = to_decimal(leg.get("quantity")) or Decimal(1)
                leg_filled = to_decimal(leg.get("filled quantity"))
                leg_price = to_decimal(leg.get("filled price"))
                out.add(
                    row=n,
                    instrument=instrument,
                    side=_side(leg.get("side")),
                    quantity=leg_filled if leg_filled and leg_filled > 0 else filled * ratio,
                    price=leg_price,
                    executed_at=when,
                    time_known=known,
                    # A leg's own intent, else the order's: an order that closes a spread
                    # (SELL_TO_CLOSE) closes each of its legs.
                    effect=_INTENTS.get((leg.get("position intent") or "").upper(), effect),
                    account=account,
                    order_id=order_id,
                    broker_ref=f"{ref}:leg:{instrument.key}:{leg.get('side')}" if ref else None,
                    warnings=[]
                    if leg_price is not None
                    else [
                        f"one leg of a {len(legs)}-leg order filled at a net "
                        f"{price if price is not None else 'unknown'} per spread; Webull gave "
                        "no per-leg price"
                    ],
                )
        except (ParseError, ValueError) as exc:
            out.skip(n, str(exc))


# --------------------------------------------------------------------------------------
# The adapter
# --------------------------------------------------------------------------------------

Reader = Callable[[], AbstractAsyncContextManager[Any]]


class WebullMcpAdapter:
    kind = "webull_mcp"
    importer = _WebullApi()

    def __init__(
        self,
        connector: McpConnector,
        *,
        options: ImportOptions,
        account_ids: list[str] | None = None,
    ) -> None:
        if not connector.allowed_tools <= WEBULL_READ_TOOLS:
            raise AdapterError("the Webull server config allows tools beyond the read tools")
        self._connector = connector
        self._options = options
        self._accounts = list(account_ids or [])
        self._warnings: list[str] = []

    async def _call(self, reader: Any, tool: str, **arguments: Any) -> str:
        check_webull_tool(tool)
        item = await reader.fetch(mcp_locator(SERVER_NAME, tool, arguments or None))
        if item.truncated:
            raise AdapterError(f"Webull's answer to {tool} was cut short; use a shorter range")
        data = item.data
        if isinstance(data, dict) and isinstance(data.get("result"), str):
            return str(data["result"])
        return item.text or ""

    async def _history(
        self, reader: Any, account: str, start: datetime, end: datetime
    ) -> list[dict[str, Any]]:
        """Every order placed from ``start`` to ``end``, following Webull's page cursor.

        Webull's server (1.2.x) takes ``start_time`` and ``end_time`` as UTC timestamps and
        pages with an opaque ``pagination_key``. QuestionMe sent the older ``start``, ``end``
        and ``limit``, which it refuses (found in the first live trial, 2026-12-08)."""
        orders: list[dict[str, Any]] = []
        key: str | None = None
        seen: set[str] = set()
        for _ in range(MAX_PAGES):
            arguments: dict[str, Any] = {
                "account_id": account,
                "start_time": utc_stamp(start),
                "end_time": utc_stamp(end),
            }
            if key:
                arguments["pagination_key"] = key
            text = await self._call(reader, "get_order_history", **arguments)
            if "[Order Entry" not in text:
                if not text.strip().endswith("No data available.") and _ERROR.search(text[:600]):
                    raise AdapterError(f"Webull answered: {' '.join(text.split())[:200]}")
                return orders
            orders.extend(parse_orders(text))
            key = next_page_key(text)
            if key is None or key in seen:
                return orders
            seen.add(key)
        self._warnings.append(
            f"Webull had more than {MAX_PAGES} pages of orders from {utc_stamp(start)} to "
            f"{utc_stamp(end)}; later orders in that range may be missing"
        )
        return orders

    async def fetch(self, since: datetime, until: datetime) -> ImportResult:
        out = FillBuilder(self.importer, name=None, data=None, options=self._options, kind="mcp")
        # Raised after the session closes: the session wraps whatever escapes it as a server
        # failure, which hid what Webull answered.
        failed: AdapterError | None = None
        try:
            async with self._connector.session() as reader:
                try:
                    await self._read(reader, out, since, until)
                except AdapterError as exc:
                    failed = exc
        except AdapterError:
            raise
        except Exception as exc:
            raise AdapterError(f"Webull's MCP server could not be read: {str(exc)[:300]}") from None
        if failed is not None:
            raise failed
        result = out.done()
        result.warnings.extend(self._warnings)
        return result

    async def _read(self, reader: Any, out: FillBuilder, since: datetime, until: datetime) -> None:
        accounts = self._accounts
        if not accounts:
            accounts = parse_account_ids(await self._call(reader, "get_account_list"))
        if not accounts:
            raise AdapterError("the Webull key can see no accounts")
        for account in accounts:
            start = since
            while start <= until:
                end = min(start + WINDOW, until)
                orders = await self._history(reader, account, start, end)
                add_orders(out, orders, self._options, account)
                # Webull's range includes both ends: the next one starts a second later, so
                # an order at the boundary is not read twice.
                start = end + timedelta(seconds=1)


TOKEN_FOLDER = "webull-token"  # noqa: S105 - a folder name


def token_dir(
    trades_folder: Path, source: str, *, create: bool = False, paper: bool = False
) -> Path:
    """Where Webull's sign-in token for one source is kept (inside the trades folder, so
    ``questionme trades forget`` deletes it). Created readable only by this user. A paper
    source's token has its own folder: a token works only in the environment it was made
    in, so switching a source between live and paper never hands Webull the other one."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", source):
        raise ValueError(f"not a source name: {source[:40]!r}")
    path = trades_folder / TOKEN_FOLDER / source
    if paper:
        path = path / "paper"
    if create:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        for folder in (path, *list(path.parents)[: 2 if paper else 1]):
            folder.chmod(0o700)
    return path


__all__ = [
    "WebullMcpAdapter",
    "add_orders",
    "next_page_key",
    "parse_account_ids",
    "parse_orders",
    "server_config",
    "signin_command",
    "token_dir",
    "utc_stamp",
]
