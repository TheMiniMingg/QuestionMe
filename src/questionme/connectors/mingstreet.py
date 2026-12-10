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
from dataclasses import dataclass, field

from questionme.connectors.base import AccessDeniedError, ConnectorError, FetchedItem
from questionme.connectors.mcp_client import McpServerConfig, mcp_locator
from questionme.i18n import N_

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
    "get_event_desk",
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

#: What each read of a target's plan stands for, as the source check names what went
#: unchecked when one cannot be read (``questionme.review.sources``).
PLAN_READ_LABELS: dict[str, str] = {
    "get_top_picks": N_("the pick itself"),
    "get_stock": N_("the stock's research file"),
    "get_track_record": N_("the picks' track record"),
    "get_event_risk": N_("the events ahead"),
    "get_book_exposure": N_("the position in the book"),
    "get_earnings_setup": N_("the earnings setup"),
    "get_event_desk": N_("the event desk's card"),
    "get_data_health": N_("Mingstreet's own data-health check"),
    "get_feature": N_("the page itself"),
}

#: Plan reads that every site build refreshes (several times a trading day). A plan read
#: from these that is older than the last full trading session missed at least a whole
#: day of builds, which the source check raises as stale. Pages (``get_feature``) are left
#: out: some are built less often on purpose.
DAILY_TOOLS: frozenset[str] = frozenset(
    {
        "get_top_picks",
        "get_stock",
        "get_book_exposure",
        "get_event_risk",
        "get_earnings_setup",
        "get_event_desk",
        "get_data_health",
    }
)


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
    """``feature``, ``engine``, ``top_pick``, ``stock``, ``position`` (a name in the open
    book, with its events ahead)."""
    key: str

    @property
    def locator(self) -> str:
        return f"{TARGET_SCHEME}{self.kind}/{self.key}"


def parse_target(locator: str) -> MingstreetTarget:
    """Parse ``mingstreet:<kind>/<key>``, such as ``mingstreet:top_pick/NVDA``."""
    if not locator.startswith(TARGET_SCHEME):
        raise ValueError(f"not a Mingstreet target: {locator!r}")
    kind, _, key = locator[len(TARGET_SCHEME) :].partition("/")
    if kind in ("top_pick", "stock", "position"):
        key = key.upper()
        if not _SYMBOL.fullmatch(key):
            raise ValueError(f"not a symbol: {key!r}")
    elif kind in ("feature", "engine"):
        if not _FEATURE.fullmatch(key):
            raise ValueError(f"not a feature or engine id: {key!r}")
    else:
        raise ValueError(f"unknown Mingstreet target kind: {kind!r}")
    return MingstreetTarget(kind, key)


def _call(tool: str, **arguments: object) -> str:
    return mcp_locator(SERVER_NAME, tool, dict(arguments) or None)


#: Pages Mingstreet reads with a tool of their own rather than ``get_feature`` (their
#: ``read_with`` in ``list_features``), where that tool needs no argument. ``get_feature``
#: answers these with an error: the data-health review of 2026-12-08 read
#: ``update-checker`` that way and saw nothing.
FEATURE_READ_TOOLS: dict[str, str] = {
    "update-checker": "get_data_health",
    "picks": "get_top_picks",
    "open-picks": "get_track_record",
    "track": "get_track_record",
    "my-trades": "get_book_exposure",
    "owner-settings": "get_site_settings",
    "running-costs": "get_running_costs",
    "prediction-markets": "get_prediction_markets",
    "ai-disruption": "get_ai_launches",
    "tickers": "get_stock_grades",
}


def _feature_read(feature_id: str) -> str:
    """The read that answers a page: its own tool where it has one, else ``get_feature``."""
    tool = FEATURE_READ_TOOLS.get(feature_id)
    return _call(tool) if tool else _call("get_feature", feature_id=feature_id)


def _base_plan(target: MingstreetTarget) -> list[str]:
    health = _call("get_data_health", problems_only=True)
    if target.kind == "feature":
        main = _feature_read(target.key)
        # The data-health page is read whole; its problems-only view would repeat it.
        return [main] if main.startswith(_call("get_data_health")) else [main, health]
    if target.kind == "engine":
        return [_call("get_feature", feature_id="engines", path="compare"), health]
    if target.kind == "top_pick":
        return [
            _call("get_top_picks", symbol=target.key),
            _call("get_stock", ticker=target.key),
            _call("get_track_record", recent_closed=15),
            _call("get_event_risk", symbols=[target.key]),
            health,
        ]
    if target.kind == "position":
        return [
            _call("get_event_risk", symbols=[target.key]),
            _call("get_book_exposure", symbol=target.key),
            _call("get_earnings_setup", symbol=target.key),
            # The event desk's card for it: the book's dollars per scenario, and what the
            # desk said before past events and what happened.
            _call("get_event_desk", symbol=target.key, kind="earnings", journal=5),
            _call("get_stock", ticker=target.key),
            health,
        ]
    return [_call("get_stock", ticker=target.key), health]


def target_reads(target: MingstreetTarget) -> list[str]:
    """Every read a target's name stands for, without lookups: what listing the name gives.
    For an engine that starts with the engines comparison (its own entry is found there)."""
    return _base_plan(target)


def target_read(target: MingstreetTarget) -> str:
    """The one read that answers a fetch of a target's name: the target as Mingstreet itself
    describes it. A review's plan may name the target instead of one of its reads; no
    connector reads a name, so this is read in its place."""
    if target.kind == "feature":
        return _feature_read(target.key)
    if target.kind == "engine":
        return _call("get_feature", feature_id="engines", path="compare")
    if target.kind == "top_pick":
        return _call("get_top_picks", symbol=target.key)
    if target.kind == "position":
        return _call("get_book_exposure", symbol=target.key)
    return _call("get_stock", ticker=target.key)


def read_plan(locator: str) -> list[str]:
    """MCP locators to read first for a Mingstreet target that needs no lookup.

    A starting set, not a ceiling: the review loop reads more as its hypotheses need. Data
    health is always included because a stale or failing feed changes what every other
    number means. Engine targets need a lookup (Mingstreet addresses an engine by position,
    not id), so they are refused here: use :func:`resolve_read_plan`.
    """
    target = parse_target(locator)
    if target.kind == "engine":
        raise ValueError("an engine target needs resolve_read_plan (its entry is found by id)")
    return _base_plan(target)


def left_the_list(error: BaseException) -> bool:
    """Whether ``error`` is Mingstreet saying a symbol is not on the current Top Picks list
    (its ``NOT_FOUND`` answer to ``get_top_picks`` with a ``symbol``)."""
    from questionme.connectors.health import AlreadyFailedError
    from questionme.connectors.mcp_client import McpToolError

    if isinstance(error, AlreadyFailedError) and error.first is not None:
        error = error.first
    return isinstance(error, McpToolError) and error.code == "NOT_FOUND"


#: The tool a ``USE_TOOL`` answer names: ``Read "update-checker" with get_data_health.``
_NAMED_TOOL = re.compile(r"\bwith ([a-z][a-z0-9_]{1,60})\b")


def named_tool(error: BaseException | None) -> str | None:
    """The read tool Mingstreet names when it answers a read with ``USE_TOOL`` (a page that
    has a tool of its own, read with ``get_feature``), when it is one of :data:`READ_TOOLS`.
    The trial of 2026-12-09 made three such reads; each answer named the right tool.

    The server's text is untrusted: only a name on QuestionMe's own list is taken, and it
    is only used to choose a read the review could have planned itself."""
    import json

    from questionme.connectors.health import AlreadyFailedError
    from questionme.connectors.mcp_client import McpToolError

    if isinstance(error, AlreadyFailedError) and error.first is not None:
        error = error.first
    if not isinstance(error, McpToolError) or error.code != "USE_TOOL":
        return None
    try:
        data = json.loads(error.detail)
    except ValueError:
        return None
    found = data.get("error") if isinstance(data, dict) else None
    message = found.get("message") if isinstance(found, dict) else None
    if not isinstance(message, str):
        return None
    match = _NAMED_TOOL.search(message[:300])
    if match is None or match.group(1) not in READ_TOOLS:
        return None
    return match.group(1)


def redirected_read(locator: str, tool: str, schema: dict[str, object] | None) -> str | None:
    """``locator`` read with ``tool`` instead: the arguments ``tool`` takes are kept and
    the rest dropped. ``None`` when ``tool`` needs an argument the read did not have, when
    its arguments are not known, or when it is the tool already used."""
    from questionme.connectors.mcp_client import parse_mcp_locator

    try:
        loc = parse_mcp_locator(locator)
    except (ValueError, AccessDeniedError):
        return None
    if loc.server != SERVER_NAME or loc.tool is None or loc.tool == tool or schema is None:
        return None
    properties = schema.get("properties")
    names = set(properties) if isinstance(properties, dict) else set()
    kept = {k: v for k, v in (loc.arguments or {}).items() if k in names}
    required = schema.get("required")
    if isinstance(required, list) and any(r not in kept for r in required):
        return None
    return mcp_locator(SERVER_NAME, tool, kept or None)


@dataclass
class ReadPlan:
    """Locators to snapshot, plus items already read while making the plan."""

    locators: list[str]
    prefetched: list[FetchedItem] = field(default_factory=list)
    note: str | None = None
    """Why the plan is smaller than usual, when a lookup could not be made."""
    gone: list[str] = field(default_factory=list)
    """Reads that failed because the target itself has moved on (a Top Pick traded or
    dropped since it was picked is no longer on the current list): a fact about the
    target, never a source that could not be read."""
    gone_note: str | None = None
    """What moved on, for the review to know (English, written by QuestionMe)."""


async def _top_pick_plan(
    target: MingstreetTarget, plan: list[str], fetch: Callable[[str], Awaitable[FetchedItem]]
) -> ReadPlan:
    """Read the pick first. A pick traded, closed or dropped since it was picked is no
    longer on the current list (Mingstreet answers ``NOT_FOUND``): the review then reads
    the rest of the plan, the track record that holds its trade included, and is told
    the pick moved on. The trial of 2026-12-08 raised two such picks (QQQ and CRWV) as
    sources it could not read."""
    pick = plan[0]
    try:
        item = await fetch(pick)
    except AccessDeniedError:
        raise
    except ConnectorError as exc:
        if left_the_list(exc):
            return ReadPlan(
                plan[1:],
                gone=[pick],
                gone_note=(
                    f"Mingstreet says {target.key} is not on the current Top Picks list: it "
                    "was traded, closed or dropped since it was picked. An open or closed "
                    "trade on it is in the track record."
                ),
            )
        return ReadPlan(plan)  # the failure is examined with the target's other reads
    return ReadPlan(plan, prefetched=[item])


async def resolve_read_plan(
    locator: str, fetch: Callable[[str], Awaitable[FetchedItem]]
) -> ReadPlan:
    """The read plan for any Mingstreet target, with lookups done.

    For an engine this reads the engines comparison, finds the engine's position by id,
    reads exactly that entry and checks the entry's id, so the snapshot never stores another
    engine's numbers under this target (the list can change between reads). Both reads are
    returned in ``prefetched`` and stored as they are. If the server fails, or its answer is
    cut or not shaped as expected, the plan falls back to the base reads with a ``note``, so
    the snapshot still records what failed. A refused read (no Mingstreet connector, or the
    tool not allowed) is raised, as is an id that a complete engines list does not contain.
    """
    target = parse_target(locator)
    plan = _base_plan(target)
    if target.kind == "top_pick":
        return await _top_pick_plan(target, plan, fetch)
    if target.kind != "engine":
        return ReadPlan(plan)
    try:
        compare = await fetch(plan[0])
    except AccessDeniedError:
        raise
    except ConnectorError as exc:
        return ReadPlan(plan, note=f"engine lookup failed: {exc}")
    rows = compare.data.get("results") if isinstance(compare.data, dict) else None
    if isinstance(rows, dict):
        rows = rows.get("compare")
    if not isinstance(rows, list):
        return ReadPlan(plan, note="engine lookup failed: the engines list had an unexpected shape")
    ids = [row.get("id") if isinstance(row, dict) else None for row in rows]
    if target.key not in ids:
        if compare.truncated:
            return ReadPlan(plan, note="engine lookup failed: the engines list came back cut")
        raise ConnectorError(f"Mingstreet lists no engine with id {target.key!r}")
    entry_locator = _call(
        "get_feature", feature_id="engines", path=f"engines.{ids.index(target.key)}"
    )
    try:
        entry = await fetch(entry_locator)
    except AccessDeniedError:
        raise
    except ConnectorError as exc:
        return ReadPlan(plan, prefetched=[compare], note=f"engine lookup failed: {exc}")
    found = entry.data.get("results") if isinstance(entry.data, dict) else None
    if not isinstance(found, dict) or found.get("id") != target.key:
        return ReadPlan(
            plan,
            prefetched=[compare],
            note="engine lookup failed: the engines list changed between reads; try again",
        )
    return ReadPlan([plan[0], entry_locator, *plan[1:]], prefetched=[compare, entry])
