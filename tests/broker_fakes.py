"""Fake fills, plans and settings for the broker tests (FAKE and ZZTP are not real tickers)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from questionme.brokers.importers.base import FillBuilder, ImportOptions
from questionme.brokers.importers.webull import WebullCsv
from questionme.brokers.schema import (
    AssetClass,
    Effect,
    Fill,
    FillEvent,
    Instrument,
    OptionRight,
    Side,
)
from questionme.schedule.calendar import MARKET_TZ

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "fake" / "brokers"


def et(day: int, hour: int = 9, minute: int = 45, month: int = 12) -> datetime:
    return datetime(2026, month, day, hour, minute, tzinfo=MARKET_TZ)


def put(strike: float = 35, symbol: str = "FAKE", expiry: date = date(2027, 1, 15)) -> Instrument:
    return Instrument(
        asset_class=AssetClass.OPTION,
        symbol=symbol,
        right=OptionRight.PUT,
        strike=Decimal(str(strike)),
        expiry=expiry,
        multiplier=Decimal(100),
    )


def call(strike: float = 45, symbol: str = "FAKE") -> Instrument:
    return Instrument(
        asset_class=AssetClass.OPTION,
        symbol=symbol,
        right=OptionRight.CALL,
        strike=Decimal(str(strike)),
        expiry=date(2027, 1, 15),
        multiplier=Decimal(100),
    )


def shares(symbol: str = "ZZTP") -> Instrument:
    return Instrument(asset_class=AssetClass.STOCK, symbol=symbol)


class Fills:
    """Builds fills the way an importer does (ids, source), one call per fill."""

    def __init__(self, account: str | None = "fake-acct") -> None:
        self._out = FillBuilder(
            WebullCsv(), name="fake.csv", data=b"fake", options=ImportOptions(account=account)
        )

    def add(
        self,
        instrument: Instrument,
        side: Side,
        quantity: float,
        price: float | None,
        when: datetime,
        *,
        effect: Effect = Effect.UNKNOWN,
        event: FillEvent = FillEvent.TRADE,
        time_known: bool = True,
        fees: float | None = None,
    ) -> Fill:
        return self._out.add(
            row=None,
            instrument=instrument,
            side=side,
            quantity=Decimal(str(quantity)),
            price=None if price is None else Decimal(str(price)),
            executed_at=when,
            time_known=time_known,
            effect=effect,
            event=event,
            fees=None if fees is None else Decimal(str(fees)),
        )

    @property
    def fills(self) -> list[Fill]:
        return self._out.done().fills
