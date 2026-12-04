"""The one shape every broker's trades take inside QuestionMe.

Importers and read-only adapters turn a broker's own export or API answer into
:class:`Fill` records. Everything downstream (the trade store, the positions, the
trade-vs-plan check) reads only this shape, so adding a broker never touches them.

Money is :class:`~decimal.Decimal`, never binary floating point. Account numbers are never
kept: only a masked label (``…1234``) or a name the user chose.
"""

from __future__ import annotations

import hashlib
import re
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import AwareDatetime, Field, field_validator, model_validator

from questionme.i18n import N_, tr, trc
from questionme.schemas import QMModel

_SYMBOL = re.compile(r"^[A-Z0-9][A-Z0-9.\-/^=]{0,19}$")
_SLUG = r"^[a-z][a-z0-9_\-]{0,39}$"


class AssetClass(StrEnum):
    STOCK = "stock"
    """Shares and exchange-traded funds."""
    OPTION = "option"
    FUTURE = "future"
    CRYPTO = "crypto"
    FUND = "fund"
    """Mutual funds."""
    OTHER = "other"


class OptionRight(StrEnum):
    CALL = "call"
    PUT = "put"


class Side(StrEnum):
    BUY = "buy"
    SELL = "sell"


class Effect(StrEnum):
    """Whether a fill opened or closed a position (``unknown`` when the broker does not say)."""

    OPEN = "open"
    CLOSE = "close"
    UNKNOWN = "unknown"


class FillEvent(StrEnum):
    TRADE = "trade"
    EXPIRATION = "expiration"
    ASSIGNMENT = "assignment"
    EXERCISE = "exercise"


_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def money(value: Decimal | None) -> str:
    """``1.5`` -> ``$1.50``; whole dollars over 100 lose the cents."""
    if value is None:
        return "?"
    q = value.quantize(Decimal("0.01"))
    if q == q.to_integral_value() and abs(q) >= 100:
        return f"${q:,.0f}"
    return f"${q:,.2f}"


def plain(value: Decimal) -> str:
    """A decimal without trailing zeros (``35.00`` -> ``35``, ``2.50`` -> ``2.5``)."""
    text = format(value.normalize(), "f")
    return text


class Instrument(QMModel):
    asset_class: AssetClass
    symbol: str
    """The ticker; for an option, its underlying's ticker."""
    right: OptionRight | None = None
    strike: Decimal | None = Field(default=None, gt=0)
    expiry: date | None = None
    multiplier: Decimal = Field(default=Decimal(1), gt=0)
    """Shares per contract for options (usually 100), contract size for futures."""

    @model_validator(mode="before")
    @classmethod
    def _defaults(cls, data: Any) -> Any:
        if isinstance(data, dict):
            data = dict(data)
            symbol = data.get("symbol")
            if isinstance(symbol, str):
                data["symbol"] = symbol.strip().upper().lstrip("$")
            if data.get("asset_class") in (AssetClass.OPTION, "option") and data.get(
                "multiplier"
            ) in (None, ""):
                data["multiplier"] = Decimal(100)
            if data.get("multiplier") in (None, ""):
                data.pop("multiplier", None)
        return data

    @field_validator("symbol")
    @classmethod
    def _symbol(cls, value: str) -> str:
        if not _SYMBOL.match(value):
            raise ValueError(f"{value!r} is not a ticker")
        return value

    @model_validator(mode="after")
    def _option_fields(self) -> Self:
        option = self.asset_class is AssetClass.OPTION
        fields = (self.right, self.strike, self.expiry)
        if option and any(f is None for f in fields):
            raise ValueError("an option needs its right (call or put), strike and expiry")
        if not option and any(f is not None for f in fields):
            raise ValueError("only options have a right, strike and expiry")
        return self

    @property
    def is_option(self) -> bool:
        return self.asset_class is AssetClass.OPTION

    @property
    def key(self) -> str:
        """Stable text key: ``NKE`` or ``NKE 2027-01-15 35 P``."""
        if not self.is_option:
            return (
                f"{self.symbol}"
                if self.asset_class is AssetClass.STOCK
                else (f"{self.symbol} ({self.asset_class.value})")
            )
        assert self.right
        assert self.strike
        assert self.expiry
        right = self.right.value[0].upper()
        return f"{self.symbol} {self.expiry.isoformat()} {plain(self.strike)} {right}"

    @property
    def occ(self) -> str | None:
        """The OCC option symbol (``NKE270115P00035000``), for options."""
        if not self.is_option:
            return None
        assert self.right
        assert self.strike
        assert self.expiry
        strike = int((self.strike * 1000).to_integral_value())
        return f"{self.symbol}{self.expiry:%y%m%d}{self.right.value[0].upper()}{strike:08d}"

    def describe(self) -> str:
        """``NKE 2027-01-15 $35 put`` or ``NKE shares``."""
        if self.is_option:
            assert self.right
            assert self.strike
            assert self.expiry
            return (
                f"{self.symbol} {self.expiry.isoformat()} {money(self.strike)} {self.right.value}"
            )
        if self.asset_class is AssetClass.STOCK:
            return f"{self.symbol} shares"
        return f"{self.symbol} ({self.asset_class.value})"

    def shown(self) -> str:
        """:meth:`describe` in the current language (``describe`` stays English for data)."""
        if self.is_option:
            assert self.right
            assert self.strike
            assert self.expiry
            values = {
                "symbol": self.symbol,
                "expiry": self.expiry.isoformat(),
                "strike": money(self.strike),
            }
            if self.right is OptionRight.CALL:
                return tr("{symbol} {expiry} {strike} call", **values)
            return tr("{symbol} {expiry} {strike} put", **values)
        if self.asset_class is AssetClass.STOCK:
            return tr("{symbol} shares", symbol=self.symbol)
        return f"{self.symbol} ({self.asset_class.value})"


class FillSource(QMModel):
    kind: Literal["file", "api", "mcp"]
    name: str = Field(min_length=1, max_length=80)
    """Importer or adapter, such as ``webull_csv`` or ``alpaca_api``."""
    file_name: str | None = Field(default=None, max_length=300)
    """The export's file name only (a full path could name the user)."""
    file_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    row: int | None = Field(default=None, ge=1)


class Fill(QMModel):
    """One execution (or an expiration, assignment or exercise) in one account."""

    id: str = Field(pattern=r"^fil_[0-9a-f]{24}$")
    broker: str = Field(pattern=_SLUG)
    account: str | None = Field(default=None, max_length=60)
    """A masked label such as ``…1234``, or a name the user gave the source. Never a full
    account number."""
    instrument: Instrument
    side: Side
    effect: Effect = Effect.UNKNOWN
    event: FillEvent = FillEvent.TRADE
    quantity: Decimal = Field(gt=0)
    """Shares or contracts, always positive (the side says which way)."""
    price: Decimal | None = Field(default=None, ge=0)
    """Per share or per unit; for options, the per-share premium."""
    fees: Decimal | None = Field(default=None, ge=0)
    executed_at: AwareDatetime
    time_known: bool = True
    """False when the export gives only the date (``executed_at`` is then that day's start
    in the export's time zone), so checks compare whole days."""
    order_id: str | None = Field(default=None, max_length=120)
    broker_ref: str | None = Field(default=None, max_length=120)
    """The broker's own execution or trade id, when it gives one."""
    source: FillSource
    warnings: list[str] = Field(default_factory=list)

    @property
    def notional(self) -> Decimal | None:
        if self.price is None:
            return None
        return self.price * self.quantity * self.instrument.multiplier

    def describe(self) -> str:
        verb = {
            FillEvent.TRADE: "bought" if self.side is Side.BUY else "sold",
            FillEvent.EXPIRATION: "expired",
            FillEvent.ASSIGNMENT: "assigned",
            FillEvent.EXERCISE: "exercised",
        }[self.event]
        price = (
            f" at {money(self.price)}"
            if self.price is not None and self.event is FillEvent.TRADE
            else ""
        )
        return f"{verb} {plain(self.quantity)} {self.instrument.describe()}{price}"

    def shown(self) -> str:
        """:meth:`describe` in the current language (Chinese counts option contracts in 张)."""
        values = {"quantity": plain(self.quantity), "instrument": self.instrument.shown()}
        buy = self.side is Side.BUY
        if self.event is FillEvent.EXPIRATION:
            text = N_("expired {quantity} {instrument}")
        elif self.event is FillEvent.ASSIGNMENT:
            text = N_("assigned {quantity} {instrument}")
        elif self.event is FillEvent.EXERCISE:
            text = N_("exercised {quantity} {instrument}")
        elif self.price is None:
            text = (
                N_("bought {quantity} {instrument}") if buy else N_("sold {quantity} {instrument}")
            )
        else:
            values["price"] = money(self.price)
            text = (
                N_("bought {quantity} {instrument} at {price}")
                if buy
                else N_("sold {quantity} {instrument} at {price}")
            )
        return trc("option", text, **values) if self.instrument.is_option else tr(text, **values)


def mask_account(value: str | None) -> str | None:
    """``U1234567`` -> ``…4567``. A short value keeps only its last two characters."""
    if value is None:
        return None
    text = re.sub(r"[^A-Za-z0-9]", "", str(value))
    if not text:
        return None
    tail = text[-4:] if len(text) > 6 else text[-2:]
    return f"…{tail}"


def fill_id(*parts: object) -> str:
    """A stable id from the parts that identify a fill (same row, same id, every import)."""
    raw = "\x1f".join("" if p is None else str(p) for p in parts)
    return "fil_" + hashlib.sha256(raw.encode()).hexdigest()[:24]


def make_fill(
    *,
    broker: str,
    account: str | None,
    instrument: Instrument,
    side: Side,
    quantity: Decimal,
    price: Decimal | None,
    executed_at: datetime,
    source: FillSource,
    effect: Effect = Effect.UNKNOWN,
    event: FillEvent = FillEvent.TRADE,
    fees: Decimal | None = None,
    time_known: bool = True,
    order_id: str | None = None,
    broker_ref: str | None = None,
    occurrence: int = 0,
    warnings: list[str] | None = None,
) -> Fill:
    """A :class:`Fill` whose id is stable across re-imports and overlapping exports.

    ``account`` is used as given: pass a masked number (:func:`mask_account`) or a name.

    With the broker's own execution id the id rests on it; otherwise on what the row says
    (time, contract, side, size, price, order) plus ``occurrence``, which tells apart two
    identical rows in one file (two partial fills in the same second).
    """
    if broker_ref:
        fid = fill_id(broker, account, "ref", broker_ref, event.value)
    else:
        fid = fill_id(
            broker,
            account,
            instrument.key,
            side.value,
            event.value,
            executed_at.isoformat(),
            plain(quantity),
            plain(price) if price is not None else None,
            order_id,
            occurrence,
        )
    return Fill(
        id=fid,
        broker=broker,
        account=account,
        instrument=instrument,
        side=side,
        effect=effect,
        event=event,
        quantity=quantity,
        price=price,
        fees=fees,
        executed_at=executed_at,
        time_known=time_known,
        order_id=order_id,
        broker_ref=broker_ref,
        source=source,
        warnings=list(warnings or []),
    )


def month_name(month: int) -> str:
    return _MONTHS[month - 1]
