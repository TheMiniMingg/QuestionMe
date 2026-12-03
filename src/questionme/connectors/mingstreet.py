"""Mingstreet preset: the first MCP server QuestionMe reads.

This module holds only public, non-private facts about the Mingstreet MCP server (its tool
names and response envelope) and the default read plan for each kind of Mingstreet target.
It holds no URL, credential, data or setting; those live in the user's settings or in the
private companion repository.

Every Mingstreet tool answers with an envelope like ``{"schema_version", "tool", "source",
"as_of", "generated_at", "warnings", "limitations", "results"}``. ``as_of`` is when the saved
research was built (it becomes the item's ``as_of``); ``generated_at`` is when the answer was
produced and is left out of the content hash; a ``TRIMMED`` warning marks the item truncated.
"""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from questionme.connectors.base import ConnectorError, FetchedItem
from questionme.connectors.mcp_client import McpServerConfig, mcp_locator

SERVER_NAME = "mingstreet"
TARGET_SCHEME = "mingstreet:"

#: Read tools QuestionMe may call by default. Left out on purpose: the private Sports tools
#: (out of scope until roadmap step 6), ``get_trade_instructions`` (order-ready fields for a
#: broker agent; QuestionMe never needs to be one step from an order) and anything that
#: builds or saves something. Users can narrow this list in settings; widening it is their call.
READ_TOOLS: tuple[str, ...] = (
    "list_features",
    "get_feature",
    "search",
    "fetch",
    "get_stock",
    "get_stock_grades",
    "compare_stocks",
    "get_price_history",
    "get_live_quotes",
    "get_option_chain",
    "scan_options",
    "screen_wide",
    "price_strategy",
    "value_stock",
    "get_top_picks",
    "get_near_misses",
    "get_track_record",
    "get_book_exposure",
    "evaluate_position",
    "stress_book",
    "whats_changed_for_me",
    "get_house_view",
    "get_journal",
    "get_data_health",
    "get_event_risk",
    "get_earnings_setup",
    "get_prediction_markets",
    "get_odds_reactions",
    "get_ai_exposure",
    "get_ai_launches",
    "get_ai_capability_board",
    "get_running_costs",
    "get_site_settings",
)

TRUNCATION_MARKERS = ("TRIMMED",)
VOLATILE_KEYS = ("generated_at",)


def server_config(
    *,
    url: str | None = None,
    command: str | None = None,
    args: list[str] | None = None,
    header_secrets: dict[str, str] | None = None,
    allowed_tools: list[str] | None = None,
) -> McpServerConfig:
    """Config for the Mingstreet server with the preset allowlist and envelope rules.

    Give ``url`` (streamable HTTP; the token comes from ``header_secrets``, for example
    ``{"Authorization": "MINGSTREET_MCP_AUTH"}``) or ``command`` (a local stdio bridge).
    """
    tools = list(READ_TOOLS) if allowed_tools is None else allowed_tools
    return McpServerConfig(
        name=SERVER_NAME,
        transport="stdio" if command else "http",
        url=url,
        command=command,
        args=list(args or []),
        header_secrets=dict(header_secrets or {}),
        allowed_tools=tools,
        truncation_markers=list(TRUNCATION_MARKERS),
        volatile_keys=list(VOLATILE_KEYS),
    )


# --------------------------------------------------------------------------------------
# Target read plans
# --------------------------------------------------------------------------------------

_SYMBOL = re.compile(r"^[A-Z][A-Z0-9.\-]{0,7}$")
_FEATURE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")


@dataclass(frozen=True)
class MingstreetTarget:
    kind: str
    """``feature``, ``engine``, ``top_pick``, ``stock``."""
    key: str

    @property
    def locator(self) -> str:
        return f"{TARGET_SCHEME}{self.kind}/{self.key}"


def parse_target(locator: str) -> MingstreetTarget:
    """Parse ``mingstreet:<kind>/<key>``, such as ``mingstreet:top_pick/NVDA``."""
    if not locator.startswith(TARGET_SCHEME):
        raise ValueError(f"not a Mingstreet target: {locator!r}")
    kind, _, key = locator[len(TARGET_SCHEME) :].partition("/")
    if kind in ("top_pick", "stock"):
        key = key.upper()
        if not _SYMBOL.fullmatch(key):
            raise ValueError(f"not a symbol: {key!r}")
    elif kind in ("feature", "engine"):
        if not _FEATURE.fullmatch(key):
            raise ValueError(f"not a feature or engine id: {key!r}")
    else:
        raise ValueError(f"unknown Mingstreet target kind: {kind!r}")
    return MingstreetTarget(kind, key)


def read_plan(locator: str) -> list[str]:
    """MCP locators to read first for a Mingstreet target (the snapshot set).

    A starting set, not a ceiling: the review loop reads more as its hypotheses need. Data
    health is always included because a stale or failing feed changes what every other
    number means.
    """
    target = parse_target(locator)

    def call(tool: str, **arguments: object) -> str:
        return mcp_locator(SERVER_NAME, tool, dict(arguments) or None)

    health = call("get_data_health", problems_only=True)
    if target.kind == "feature":
        return [call("get_feature", feature_id=target.key), health]
    if target.kind == "engine":
        # The engine's own entry is found by id at read time: see resolve_read_plan.
        return [call("get_feature", feature_id="engines", path="compare"), health]
    if target.kind == "top_pick":
        return [
            call("get_top_picks", symbol=target.key),
            call("get_stock", ticker=target.key),
            call("get_track_record", recent_closed=15),
            call("get_event_risk", symbols=[target.key]),
            health,
        ]
    return [call("get_stock", ticker=target.key), health]


async def resolve_read_plan(
    locator: str, fetch: Callable[[str], Awaitable[FetchedItem]]
) -> list[str]:
    """:func:`read_plan` with the parts that need a lookup filled in.

    Mingstreet addresses an engine's entry by its position in the engines list
    (``engines.<i>``), not by id, so for an engine target this reads the engines comparison,
    finds the engine's position by id, and adds a read of exactly that entry.
    """
    plan = read_plan(locator)
    target = parse_target(locator)
    if target.kind != "engine":
        return plan
    compare = await fetch(plan[0])
    rows = compare.data.get("results") if isinstance(compare.data, dict) else None
    if isinstance(rows, dict):
        rows = rows.get("compare")
    ids = [row.get("id") if isinstance(row, dict) else None for row in rows or []]
    if target.key not in ids:
        raise ConnectorError(f"Mingstreet lists no engine with id {target.key!r}")
    entry = mcp_locator(
        SERVER_NAME,
        "get_feature",
        {"feature_id": "engines", "path": f"engines.{ids.index(target.key)}"},
    )
    return [plan[0], entry, *plan[1:]]
