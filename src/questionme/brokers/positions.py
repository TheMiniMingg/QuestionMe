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
sale (exports mark short sales as such). An option sold with nothing held opens a short
position, since selling options to open is common; exports that say open or close settle it.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from questionme.brokers.schema import Effect, Fill, FillEvent, Instrument, Side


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
        return self.exits[-1].executed_at if self.exits and self.open_quantity == 0 else None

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
        return self.exits[-1].event if self.closed_at is not None else None

    def describe(self) -> str:
        verb = "long" if self.side is Side.BUY else "short"
        return f"{verb} {self.instrument.describe()}"


def _order_key(fill: Fill) -> tuple[datetime, int, int, int, str]:
    effect_rank = {Effect.OPEN: 0, Effect.UNKNOWN: 1, Effect.CLOSE: 2}[fill.effect]
    event_rank = 0 if fill.event is FillEvent.TRADE else 1
    # Buys before sells matters only when the export gives no time of day.
    side_rank = 0 if fill.time_known or fill.side is Side.BUY else 1
    return (fill.executed_at, event_rank, effect_rank, side_rank, fill.id)


def build_positions(fills: Iterable[Fill]) -> list[Position]:
    """Positions from fills (any order, any accounts), oldest opening first."""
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
                unmarked_share_sale = (
                    f.side is Side.SELL
                    and f.effect is Effect.UNKNOWN
                    and f.event is FillEvent.TRADE
                    and not f.instrument.is_option
                )
                if f.effect is Effect.CLOSE or unmarked_share_sale:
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
            # Crosses zero: the part that closes, then a new position with the rest.
            closing = abs(net)
            current.exits.append(f.model_copy(update={"quantity": closing}))
            current.open_quantity = Decimal(0)
            rest = f.quantity - closing
            opened = f.model_copy(update={"quantity": rest})
            current = Position(broker, account, f.instrument, f.side, entries=[opened])
            net = rest if f.side is Side.BUY else -rest
            current.open_quantity = abs(net)
            out.append(current)
    return sorted(out, key=lambda p: (p.opened_at, p.id))
