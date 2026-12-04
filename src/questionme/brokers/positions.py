"""Fills grouped into positions: from the first fill that opens one to the fill that ends it.

Exports rarely say whether a fill opened or closed something (Webull never does), so the
grouping works it out from the running quantity of each contract in each account: a fill
that moves the quantity away from zero adds to the position, one that moves it toward zero
reduces it, and one that crosses zero closes the position and opens a new one the other way.
An expiration, assignment or exercise removes an option's contracts, whichever way; the
shares it delivers or takes count like a buy or a sale. When the export has no time of day,
fills on the same day are ordered opens first, then buys before sells.

A position whose first fill closes something (bought or sold before the imported history
begins) is marked ``opened_before_data`` and only its exit is checked. That includes a sale
of shares with nothing held when the export does not say whether it was a short sale: a
sale of shares bought before the history begins is far more common than an unmarked short
sale (exports mark short sales as such). The same goes for the part of such a sale beyond
what the imported history holds: selling 150 shares with 50 bought in the history closes
the 50 and sells 100 held from before it, rather than opening a short. An option sold with
nothing held opens a short position, since selling options to open is common; exports that
say open or close settle it.

An option still held after its expiry with no expiration, assignment or exercise in the
history (Webull's exports and API list none) is taken as gone at the close of its expiry day
(``expired_at``), whichever of the three it was. An event that gives only its date sorts
after that day's timed fills.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from decimal import Decimal

from questionme.brokers.schema import Effect, Fill, FillEvent, Instrument, Side
from questionme.i18n import tr
from questionme.schedule.calendar import MARKET_TZ

#: When an option expires: the close of its expiry day (16:00 ET). One still held with no
#: event recorded is taken as gone :data:`EXPIRY_MARGIN` later (some trade until 16:15).
EXPIRY_CLOSE = time(16, 0)
EXPIRY_MARGIN = timedelta(minutes=30)


@dataclass
class Position:
    broker: str
    account: str | None
    instrument: Instrument
    side: Side
    """BUY for a long position, SELL for a short one."""
    entries: list[Fill] = field(default_factory=list)
    exits: list[Fill] = field(default_factory=list)
    open_quantity: Decimal = Decimal(0)
    opened_before_data: bool = False
    expired_at: datetime | None = None
    """Set for an option still held after its expiry day with no event recorded for it."""

    @property
    def id(self) -> str:
        first = (self.entries or self.exits)[0]
        raw = f"{self.broker}|{self.account}|{self.instrument.key}|{first.id}"
        return "pos_" + hashlib.sha256(raw.encode()).hexdigest()[:20]

    @property
    def opened_at(self) -> datetime:
        return (self.entries or self.exits)[0].executed_at

    @property
    def time_known(self) -> bool:
        return all(f.time_known for f in self.entries[:1] or self.exits[:1])

    @property
    def closed_at(self) -> datetime | None:
        if self.exits and self.open_quantity == 0:
            return self.exits[-1].executed_at
        return self.expired_at

    @property
    def quantity(self) -> Decimal:
        return sum((f.quantity for f in self.entries), Decimal(0))

    @staticmethod
    def _average(fills: list[Fill]) -> Decimal | None:
        priced = [f for f in fills if f.price is not None and f.event is FillEvent.TRADE]
        qty = sum((f.quantity for f in priced), Decimal(0))
        if (
            not priced
            or qty == 0
            or len(priced) != len([f for f in fills if f.event is FillEvent.TRADE])
        ):
            return None
        return sum((f.price * f.quantity for f in priced if f.price is not None), Decimal(0)) / qty

    @property
    def average_entry(self) -> Decimal | None:
        return self._average(self.entries)

    @property
    def average_exit(self) -> Decimal | None:
        return self._average(self.exits)

    @property
    def entry_fees(self) -> Decimal | None:
        fees = [f.fees for f in self.entries if f.fees is not None]
        return sum(fees, Decimal(0)) if fees else None

    @property
    def closed_by(self) -> FillEvent | None:
        if self.closed_at is None:
            return None
        if self.open_quantity > 0:  # still held when it expired, with nothing recorded
            return FillEvent.EXPIRATION
        return self.exits[-1].event

    def describe(self) -> str:
        verb = "long" if self.side is Side.BUY else "short"
        return f"{verb} {self.instrument.describe()}"

    def shown(self) -> str:
        """:meth:`describe` in the current language."""
        if self.side is Side.BUY:
            return tr("long {instrument}", instrument=self.instrument.shown())
        return tr("short {instrument}", instrument=self.instrument.shown())


def _order_key(fill: Fill) -> tuple[datetime, int, int, int, str]:
    effect_rank = {Effect.OPEN: 0, Effect.UNKNOWN: 1, Effect.CLOSE: 2}[fill.effect]
    event_rank = 0 if fill.event is FillEvent.TRADE else 1
    # Buys before sells matters only when the export gives no time of day.
    side_rank = 0 if fill.time_known or fill.side is Side.BUY else 1
    at = fill.executed_at
    if not fill.time_known and fill.event is not FillEvent.TRADE:
        # An expiration dated 2026-12-04 happened after that day's trades, timed or not.
        at = datetime.combine(at.astimezone(MARKET_TZ).date(), time(23, 59, 59), MARKET_TZ)
    return (at, event_rank, effect_rank, side_rank, fill.id)


def expiry_close(instrument: Instrument) -> datetime | None:
    """When an option expires: :data:`EXPIRY_CLOSE` ET on its expiry day."""
    if not instrument.is_option or instrument.expiry is None:
        return None
    return datetime.combine(instrument.expiry, EXPIRY_CLOSE, MARKET_TZ)


def build_positions(fills: Iterable[Fill], *, now: datetime | None = None) -> list[Position]:
    """Positions from fills (any order, any accounts), oldest opening first.

    With ``now``, an option position still open after its expiry day is marked
    ``expired_at`` (the history recorded no expiration, assignment or exercise for it)."""
    by_key: dict[tuple[str, str | None, str], list[Fill]] = defaultdict(list)
    for f in fills:
        by_key[(f.broker, f.account, f.instrument.key)].append(f)
    out: list[Position] = []
    for (broker, account, _), group in by_key.items():
        group.sort(key=_order_key)
        current: Position | None = None
        net = Decimal(0)  # positive long, negative short
        for f in group:
            signed = f.quantity if f.side is Side.BUY else -f.quantity
            if f.event is not FillEvent.TRADE and f.instrument.is_option:
                # Expiration, assignment, exercise: removes the contracts, whichever way.
                if current is None or net == 0:
                    pos = Position(
                        broker,
                        account,
                        f.instrument,
                        Side.SELL if f.side is Side.BUY else Side.BUY,
                        exits=[f],
                        opened_before_data=True,
                    )
                    out.append(pos)
                    continue
                current.exits.append(f)
                take = min(f.quantity, abs(net))
                net = net - take if net > 0 else net + take
                current.open_quantity = abs(net)
                if net == 0:
                    current = None
                continue
            if net == 0:
                if f.effect is Effect.CLOSE or _unmarked_share_sale(f):
                    pos = Position(
                        broker,
                        account,
                        f.instrument,
                        Side.SELL if f.side is Side.BUY else Side.BUY,
                        exits=[f],
                        opened_before_data=True,
                    )
                    out.append(pos)
                    continue
                current = Position(broker, account, f.instrument, f.side, entries=[f])
                net = signed
                current.open_quantity = abs(net)
                out.append(current)
                continue
            assert current is not None
            if (net > 0) == (signed > 0):
                current.entries.append(f)
                net += signed
                current.open_quantity = abs(net)
                continue
            # Reduces, closes or flips the position.
            if abs(signed) <= abs(net):
                current.exits.append(f)
                net += signed
                current.open_quantity = abs(net)
                if net == 0:
                    current = None
                continue
            # Crosses zero: the part that closes, then the rest.
            closing = abs(net)
            current.exits.append(f.model_copy(update={"quantity": closing}))
            current.open_quantity = Decimal(0)
            rest = f.model_copy(update={"quantity": f.quantity - closing})
            if f.effect is Effect.CLOSE or _unmarked_share_sale(f):
                # The rest closes a holding from before the imported history, not a new
                # position the other way (see the module docstring).
                out.append(
                    Position(
                        broker,
                        account,
                        f.instrument,
                        Side.SELL if f.side is Side.BUY else Side.BUY,
                        exits=[rest],
                        opened_before_data=True,
                    )
                )
                current, net = None, Decimal(0)
                continue
            current = Position(broker, account, f.instrument, f.side, entries=[rest])
            net = rest.quantity if f.side is Side.BUY else -rest.quantity
            current.open_quantity = abs(net)
            out.append(current)
    if now is not None:
        for pos in out:
            gone = expiry_close(pos.instrument)
            if pos.open_quantity > 0 and gone is not None and now >= gone + EXPIRY_MARGIN:
                pos.expired_at = gone
    return sorted(out, key=lambda p: (p.opened_at, p.id))


def _unmarked_share_sale(f: Fill) -> bool:
    return (
        f.side is Side.SELL
        and f.effect is Effect.UNKNOWN
        and f.event is FillEvent.TRADE
        and not f.instrument.is_option
    )
