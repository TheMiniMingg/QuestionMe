"""Plans, signals and journal notes: what a trade is compared with.

A **plan** is a trade someone meant to make: a contract (or legs), a side, a size, a price
range and a deadline, such as a pick from a research tool or a line in a trading plan. A
**signal** is a directional call on a symbol (bullish, bearish, exit). A **journal note** is
something the user wrote down, with its time.

Plans come from plan sources the user configures (``[trades.plans]`` in settings):

* ``file``: a TOML or JSON file (format below), for anyone;
* a plugin: any installed package can add a source through the ``questionme.plan_sources``
  entry-point group. Each entry point is a callable ``(config, context) -> PlanSource``.
  The private Mingstreet package adds one that reads Mingstreet's picks, trade
  instructions and journal through the Mingstreet MCP connector.

The plans file::

    [[plan]]
    id = "2026-12-01-fake-put"
    title = "FAKE Jan 2027 $35 put"
    action = "open"                  # open (an entry) or close (an exit)
    symbol = "FAKE"
    right = "put"                    # leave out right, strike and expiry for shares
    strike = 35
    expiry = "2027-01-15"
    side = "buy"
    quantity = 2                     # contracts or shares
    price_low = 1.50                 # the range you meant to pay (per share)
    price_high = 1.70
    max_cost = 400                   # dollars, optional
    created_at = "2026-12-01T09:00:00-05:00"
    valid_until = "2026-12-01T16:00:00-05:00"
    direction = "bearish"            # optional; worked out for single-leg trades

    [[signal]]
    symbol = "FAKE"
    direction = "bearish"            # bullish, bearish, neutral, exit or avoid
    at = "2026-11-30T15:30:00-05:00"
    title = "Momentum turned down"

    [[note]]
    at = "2026-12-01T08:30:00-05:00"
    symbols = ["FAKE"]
    text = "Expecting FAKE to fade into earnings."

Multi-leg plans list ``legs = [{symbol, right, strike, expiry, side, ratio}]`` instead of
the single contract fields; ``price_low`` and ``price_high`` are then the net per spread.
"""

from __future__ import annotations

import asyncio
import json
import logging
import tomllib
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from importlib import metadata
from pathlib import Path
from typing import Any, Literal, Protocol, Self

from pydantic import AwareDatetime, Field, ValidationError, model_validator

from questionme.brokers.parsing import parse_datetime, parse_day, stock, to_decimal
from questionme.brokers.schema import AssetClass, Instrument, OptionRight, Side
from questionme.brokers.settings import PlanSourceConfig
from questionme.connectors.base import FetchedItem
from questionme.i18n import tr
from questionme.schemas import QMModel

log = logging.getLogger(__name__)

ENTRY_POINT_GROUP = "questionme.plan_sources"
MAX_PLAN_FILE_BYTES = 5 * 1024 * 1024

Direction = Literal["bullish", "bearish", "neutral"]
SignalDirection = Literal["bullish", "bearish", "neutral", "exit", "avoid"]


def exposure(instrument: Instrument, side: Side) -> Direction:
    """Which way a single leg bets: a bought put or a sold call is bearish."""
    long = side is Side.BUY
    if instrument.is_option and instrument.right is OptionRight.PUT:
        return "bearish" if long else "bullish"
    return "bullish" if long else "bearish"


def combined_bet(legs: Sequence[tuple[Instrument, Side]]) -> Direction | None:
    """Which way legs traded together bet, or ``None`` when that needs more than the legs.

    One leg bets its own way. A vertical (two options of one right and expiry, one bought
    and one sold) bets the way of its lower-strike call or higher-strike put, the leg nearer
    the money, whose value moves more: a bull call spread is bullish although its short call
    alone is bearish. Anything else (a straddle, a condor, stock with options) is ``None``.
    """
    if len(legs) == 1:
        return exposure(*legs[0])
    if len(legs) != 2:
        return None
    (a, side_a), (b, side_b) = legs
    if not (a.is_option and b.is_option) or side_a is side_b:
        return None
    if a.right is not b.right or a.expiry != b.expiry or a.strike is None or b.strike is None:
        return None
    if a.strike == b.strike:
        return None
    lower_first = a.strike < b.strike
    nearer = (a, side_a) if lower_first == (a.right is OptionRight.CALL) else (b, side_b)
    return exposure(*nearer)


class PlanLeg(QMModel):
    instrument: Instrument
    side: Side
    ratio: Decimal = Field(default=Decimal(1), gt=0)


class Plan(QMModel):
    id: str = Field(min_length=1, max_length=120)
    source: str = Field(min_length=1, max_length=60)
    action: Literal["open", "close"] = "open"
    title: str = Field(min_length=1, max_length=300)
    legs: list[PlanLeg] = Field(min_length=1, max_length=8)
    quantity: Decimal | None = Field(default=None, gt=0)
    price_low: Decimal | None = Field(default=None, ge=0)
    price_high: Decimal | None = Field(default=None, ge=0)
    max_cost: Decimal | None = Field(default=None, gt=0)
    created_at: AwareDatetime | None = None
    valid_from: AwareDatetime | None = None
    valid_until: AwareDatetime | None = None
    status: Literal["active", "blocked", "cancelled", "done"] = "active"
    blocked_by: list[str] = Field(default_factory=list, max_length=20)
    direction: Direction | None = None
    locator: str | None = Field(default=None, max_length=500)
    """Where the plan was read (a file path or connector locator), cited as evidence."""
    note: str | None = Field(default=None, max_length=500)

    @property
    def symbol(self) -> str:
        return self.legs[0].instrument.symbol

    @property
    def single(self) -> PlanLeg | None:
        return self.legs[0] if len(self.legs) == 1 else None

    def bets(self) -> Direction | None:
        if self.direction is not None:
            return self.direction
        return combined_bet([(leg.instrument, leg.side) for leg in self.legs])

    @model_validator(mode="after")
    def _range_in_order(self) -> Self:
        if (
            self.price_low is not None
            and self.price_high is not None
            and self.price_low > self.price_high
        ):
            raise ValueError("price_low is above price_high")
        return self


class Signal(QMModel):
    source: str = Field(min_length=1, max_length=60)
    symbol: str = Field(min_length=1, max_length=20)
    direction: SignalDirection
    at: AwareDatetime
    title: str = Field(default="", max_length=300)
    locator: str | None = Field(default=None, max_length=500)


class JournalNote(QMModel):
    source: str = Field(min_length=1, max_length=60)
    at: AwareDatetime
    text: str = Field(min_length=1, max_length=2000)
    symbols: list[str] = Field(default_factory=list, max_length=50)
    locator: str | None = Field(default=None, max_length=500)


@dataclass
class PlanBundle:
    plans: list[Plan] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    notes: list[JournalNote] = field(default_factory=list)
    provides: set[str] = field(default_factory=set)
    """Kinds the configured sources gave (``plans``, ``signals``, ``journal``): a check for a
    missing journal note runs only when some source keeps a journal."""
    sources: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    read: set[str] | None = None
    """Set by a source's ``load`` when it read less than it ``provides`` (one of its reads
    failed): only these kinds count as given. ``None``: everything it provides."""
    complete: bool = True
    """False when a configured source failed or read less than it provides. Then nothing is
    said to be missing (no plan, no journal note): it may be in what could not be read."""

    def merge(self, other: PlanBundle) -> None:
        self.plans += other.plans
        self.signals += other.signals
        self.notes += other.notes
        self.provides |= other.provides
        self.sources += other.sources
        self.warnings += other.warnings
        self.complete = self.complete and other.complete


class PlanSource(Protocol):
    """A source of plans, signals and journal notes.

    ``provides`` is what the source can give. When one of its reads fails, ``load`` sets the
    returned bundle's ``read`` to what it did read (or raises when it read nothing), so that
    a journal that could not be read does not look like a journal with no note.
    """

    name: str
    provides: frozenset[str]

    async def load(self, since: datetime, until: datetime) -> PlanBundle: ...


Fetch = Callable[[str], Awaitable[FetchedItem]]


@dataclass
class PlanContext:
    """What a plan source may use: a read-only fetch through the user's connectors."""

    fetch: Fetch | None = None
    tz: str | None = None


# --------------------------------------------------------------------------------------
# The plans file
# --------------------------------------------------------------------------------------


class PlanFileError(ValueError):
    pass


def _instrument(raw: dict[str, Any]) -> Instrument:
    symbol = str(raw.get("symbol") or "").strip()
    right = str(raw.get("right") or "").strip().lower()
    if right:
        strike = to_decimal(raw.get("strike"))
        expiry = parse_day(str(raw.get("expiry") or ""))
        if right[:1] not in ("c", "p") or strike is None or expiry is None:
            raise PlanFileError("an option needs right (call or put), strike and expiry")
        return Instrument(
            asset_class=AssetClass.OPTION,
            symbol=symbol,
            right=OptionRight.CALL if right.startswith("c") else OptionRight.PUT,
            strike=strike,
            expiry=expiry,
            multiplier=to_decimal(raw.get("multiplier")) or Decimal(100),
        )
    found = stock(symbol)
    if found is None:
        raise PlanFileError(f"{symbol[:20]!r} is not a symbol")
    return found


def _side(text: object) -> Side:
    t = str(text or "").strip().lower()
    if t in ("buy", "long", "b"):
        return Side.BUY
    if t in ("sell", "short", "s"):
        return Side.SELL
    raise PlanFileError(f"side must be buy or sell, not {t[:10]!r}")


def _time(value: object, tz: str | None) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return parse_datetime(value, tz)[0]
    return parse_datetime(str(value), tz)[0]


def plan_from_dict(
    raw: dict[str, Any], *, source: str, tz: str | None, locator: str | None
) -> Plan:
    legs_raw = raw.get("legs")
    if legs_raw:
        if not isinstance(legs_raw, list):
            raise PlanFileError("legs must be a list")
        legs = [
            PlanLeg(
                instrument=_instrument(leg),
                side=_side(leg.get("side")),
                ratio=to_decimal(leg.get("ratio")) or Decimal(1),
            )
            for leg in legs_raw
            if isinstance(leg, dict)
        ]
    else:
        legs = [PlanLeg(instrument=_instrument(raw), side=_side(raw.get("side", "buy")))]
    title = str(raw.get("title") or legs[0].instrument.describe())
    try:
        return Plan(
            id=str(raw.get("id") or f"{source}:{title}")[:120],
            source=source,
            action=raw.get("action", "open"),
            title=title[:300],
            legs=legs,
            quantity=to_decimal(raw.get("quantity")),
            price_low=to_decimal(raw.get("price_low")),
            price_high=to_decimal(raw.get("price_high")),
            max_cost=to_decimal(raw.get("max_cost")),
            created_at=_time(raw.get("created_at"), tz),
            valid_from=_time(raw.get("valid_from"), tz),
            valid_until=_time(raw.get("valid_until"), tz),
            status=raw.get("status", "active"),
            blocked_by=[str(b)[:200] for b in raw.get("blocked_by") or []],
            direction=raw.get("direction"),
            locator=locator,
            note=str(raw["note"])[:500] if raw.get("note") else None,
        )
    except ValidationError as exc:
        raise PlanFileError(f"{exc.error_count()} problem(s): {exc.errors()[0]['msg']}") from None


def read_plans_file(path: Path, *, source: str, tz: str | None = None) -> PlanBundle:
    path = path.expanduser()
    if not path.is_file():
        raise PlanFileError(tr("{path} is not a file", path=path))
    if path.stat().st_size > MAX_PLAN_FILE_BYTES:
        raise PlanFileError(tr("{file} is over {size} MB", file=path.name, size=5))
    raw_text = path.read_text(encoding="utf-8")
    try:
        doc = json.loads(raw_text) if path.suffix.lower() == ".json" else tomllib.loads(raw_text)
    except (ValueError, tomllib.TOMLDecodeError) as exc:
        raise PlanFileError(
            tr("{file} could not be read: {error}", file=path.name, error=exc)
        ) from None
    if not isinstance(doc, dict):
        raise PlanFileError(
            tr("{file} must hold [[plan]], [[signal]] and [[note]] tables", file=path.name)
        )
    bundle = PlanBundle(provides={"plans", "signals", "journal"}, sources=[source])
    locator = f"file:{path.resolve()}"
    for i, raw in enumerate(doc.get("plan") or doc.get("plans") or [], start=1):
        try:
            bundle.plans.append(plan_from_dict(raw, source=source, tz=tz, locator=locator))
        except (PlanFileError, ValueError) as exc:
            bundle.warnings.append(
                tr("{file}: plan {number} skipped: {error}", file=path.name, number=i, error=exc)
            )
    for i, raw in enumerate(doc.get("signal") or doc.get("signals") or [], start=1):
        try:
            at = _time(raw.get("at"), tz)
            if at is None:
                raise PlanFileError("a signal needs at")
            bundle.signals.append(
                Signal(
                    source=source,
                    symbol=str(raw.get("symbol") or "").upper(),
                    direction=raw.get("direction"),
                    at=at,
                    title=str(raw.get("title") or "")[:300],
                    locator=locator,
                )
            )
        except (PlanFileError, ValueError) as exc:
            bundle.warnings.append(
                tr(
                    "{file}: signal {number} skipped: {error}",
                    file=path.name,
                    number=i,
                    error=str(exc)[:200],
                )
            )
    for i, raw in enumerate(doc.get("note") or doc.get("notes") or [], start=1):
        try:
            at = _time(raw.get("at"), tz)
            if at is None:
                raise PlanFileError("a note needs at")
            bundle.notes.append(
                JournalNote(
                    source=source,
                    at=at,
                    text=str(raw.get("text") or "")[:2000],
                    symbols=[str(s).upper() for s in raw.get("symbols") or []],
                    locator=locator,
                )
            )
        except (PlanFileError, ValueError) as exc:
            bundle.warnings.append(
                tr(
                    "{file}: note {number} skipped: {error}",
                    file=path.name,
                    number=i,
                    error=str(exc)[:200],
                )
            )
    return bundle


class FilePlanSource:
    provides = frozenset({"plans", "signals", "journal"})

    def __init__(self, config: PlanSourceConfig, context: PlanContext) -> None:
        assert config.path is not None
        self.name = config.name
        self.path = config.path
        self.tz = context.tz

    async def load(self, since: datetime, until: datetime) -> PlanBundle:
        return await asyncio.to_thread(read_plans_file, self.path, source=self.name, tz=self.tz)


# --------------------------------------------------------------------------------------
# Building and loading sources
# --------------------------------------------------------------------------------------

Factory = Callable[[PlanSourceConfig, PlanContext], PlanSource]


def plugin_factories() -> dict[str, Factory]:
    found: dict[str, Factory] = {}
    for ep in metadata.entry_points(group=ENTRY_POINT_GROUP):
        try:
            found[ep.name] = ep.load()
        except Exception:
            log.exception("could not load plan source %s", ep.value)
    return found


def build_sources(
    configs: Sequence[PlanSourceConfig],
    context: PlanContext,
    *,
    factories: dict[str, Factory] | None = None,
) -> tuple[list[PlanSource], list[str]]:
    """Sources for the configured (and enabled) plan sources, and why any could not be made."""
    makers: dict[str, Factory] = {"file": FilePlanSource}
    if any(c.kind != "file" for c in configs):
        makers |= factories if factories is not None else plugin_factories()
    sources: list[PlanSource] = []
    problems: list[str] = []
    for cfg in configs:
        maker = makers.get(cfg.kind)
        if maker is None:
            problems.append(
                tr(
                    "plan source {name}: no installed plan source is called {kind}",
                    name=cfg.name,
                    kind=repr(cfg.kind),
                )
            )
            continue
        try:
            sources.append(maker(cfg, context))
        except Exception as exc:
            problems.append(tr("plan source {name}: {error}", name=cfg.name, error=str(exc)[:200]))
    return sources, problems


async def load_all(sources: Iterable[PlanSource], since: datetime, until: datetime) -> PlanBundle:
    """Every source's plans; a source that fails is a warning, not a failed run."""
    bundle = PlanBundle()
    for source in sources:
        try:
            got = await source.load(since, until)
        except Exception as exc:
            bundle.warnings.append(
                tr(
                    "plan source {name} could not be read: {error}",
                    name=source.name,
                    error=str(exc)[:200],
                )
            )
            bundle.complete = False
            continue
        declared = set(source.provides)
        got.provides = declared if got.read is None else got.read & declared
        got.complete = got.complete and got.provides == declared
        bundle.merge(got)
    return bundle
