"""tastytrade transaction history (CSV).

Export from the tastytrade app: History > Transactions, pick the range, then the CSV
button. Columns include ``Date, Type, Action, Symbol, Instrument Type, Description, Value,
Quantity, Average Price, Commissions, Fees, Multiplier, Underlying Symbol, Expiration Date,
Strike Price, Call or Put, Order #`` (newer files add ``Sub Type``, ``Root Symbol``,
``Total`` and ``Currency``). ``Average Price`` is per contract for options, so the price
is worked out from ``Value``. ``Action`` is ``BUY_TO_OPEN``, ``SELL_TO_CLOSE`` and so on;
``Receive Deliver`` rows with an expiration, assignment or exercise sub type close options
without a trade. ``Date`` carries the time and its offset.
"""

from __future__ import annotations

from decimal import Decimal

from questionme.brokers.importers.base import (
    FillBuilder,
    Importer,
    ImportOptions,
    ImportResult,
    Row,
    Sample,
    decode,
    header_score,
    read_rows,
)
from questionme.brokers.parsing import (
    ParseError,
    option_from_text,
    parse_datetime,
    parse_day,
    stock,
    to_decimal,
)
from questionme.brokers.schema import AssetClass, Effect, FillEvent, Instrument, OptionRight, Side
from questionme.i18n import N_

_REQUIRED = ("Date", "Type", "Action", "Symbol", "Instrument Type", "Quantity")
_OPTIONAL = (
    "Value",
    "Average Price",
    "Commissions",
    "Fees",
    "Multiplier",
    "Underlying Symbol",
    "Expiration Date",
    "Strike Price",
    "Call or Put",
    "Order #",
    "Sub Type",
)

_ACTIONS: dict[str, tuple[Side, Effect]] = {
    "buy_to_open": (Side.BUY, Effect.OPEN),
    "sell_to_open": (Side.SELL, Effect.OPEN),
    "buy_to_close": (Side.BUY, Effect.CLOSE),
    "sell_to_close": (Side.SELL, Effect.CLOSE),
    "buy": (Side.BUY, Effect.UNKNOWN),
    "sell": (Side.SELL, Effect.UNKNOWN),
}
_SUBTYPES = {
    "expiration": FillEvent.EXPIRATION,
    "assignment": FillEvent.ASSIGNMENT,
    "exercise": FillEvent.EXERCISE,
    "cash settled assignment": FillEvent.ASSIGNMENT,
    "cash settled exercise": FillEvent.EXERCISE,
}


def _instrument(row: Row) -> Instrument | None:
    kind = (row.get("Instrument Type") or "").lower()
    multiplier = to_decimal(row.get("Multiplier"))
    if "option" in kind and "future" not in kind:
        right = (row.get("Call or Put") or "").upper()
        strike = to_decimal(row.get("Strike Price"))
        expiry = parse_day(row.get("Expiration Date") or "")
        under = row.get("Underlying Symbol", "Root Symbol")
        if right[:1] in ("C", "P") and strike and expiry and under:
            return Instrument(
                asset_class=AssetClass.OPTION,
                symbol=under,
                right=OptionRight.CALL if right.startswith("C") else OptionRight.PUT,
                strike=strike,
                expiry=expiry,
                multiplier=multiplier or Decimal(100),
            )
        return option_from_text(row.get("Symbol") or "", multiplier)
    if kind in ("equity", "stock", "etf", ""):
        return stock(row.get("Symbol") or "")
    if "crypto" in kind:
        return stock((row.get("Symbol") or "").replace("/", "-"), AssetClass.CRYPTO)
    if "future" in kind:
        found = stock((row.get("Symbol") or "").lstrip("/").split(" ")[0], AssetClass.FUTURE)
        if found is not None and multiplier:
            found = found.model_copy(update={"multiplier": multiplier})
        return found
    return None


def _price(row: Row, instrument: Instrument, qty: Decimal) -> Decimal | None:
    """Per-share price. ``Value`` is quantity x price x multiplier (negative for a buy), so
    it gives the price for options and shares alike; ``Average Price`` is per contract for
    options (``-162.00`` for a $1.62 premium), so it is divided by the multiplier."""
    value = to_decimal(row.get("Value"))
    if value is not None and value != 0 and qty != 0:
        return abs(value) / (abs(qty) * instrument.multiplier)
    average = to_decimal(row.get("Average Price"))
    if average is None:
        return None
    return abs(average) / instrument.multiplier if instrument.is_option else abs(average)


def _add(out: FillBuilder, row: Row, options: ImportOptions) -> None:
    kind = (row.get("Type") or "").lower()
    action = (row.get("Action") or "").lower().replace(" ", "_")
    sub = (row.get("Sub Type") or "").lower()
    event = FillEvent.TRADE
    if kind == "receive deliver" and sub in _SUBTYPES:
        event = _SUBTYPES[sub]
    elif kind != "trade" or action not in _ACTIONS:
        out.ignore()  # money movement, dividends, other receive-deliver rows
        return
    side, effect = _ACTIONS.get(action, (Side.SELL, Effect.CLOSE))
    if event is not FillEvent.TRADE:
        effect = Effect.CLOSE
    instrument = _instrument(row)
    if instrument is None:
        raise ParseError(f"cannot read the instrument {(row.get('Symbol') or '')[:40]!r}")
    qty = to_decimal(row.get("Quantity"))
    if qty is None or qty == 0:
        raise ParseError("no quantity")
    when, known = parse_datetime(row.get("Date") or "", options.tz)
    fees = [to_decimal(row.get("Commissions")), to_decimal(row.get("Fees"))]
    total_fees = sum((abs(f) for f in fees if f is not None), Decimal(0))
    price = _price(row, instrument, qty)
    out.add(
        row=row.number,
        instrument=instrument,
        side=side,
        quantity=abs(qty),
        price=price if event is FillEvent.TRADE else None,
        executed_at=when,
        time_known=known,
        effect=effect,
        event=event,
        fees=total_fees or None,
        order_id=row.get("Order #"),
    )


class TastytradeCsv(Importer):
    name = "tastytrade_csv"
    broker = "tastytrade"
    title = N_("tastytrade transaction history (CSV)")
    how_to_export = N_(
        "tastytrade app: History > Transactions, pick the range, then the CSV button."
    )
    verified = N_(
        "Column names and BUY_TO_OPEN-style actions from public descriptions of the export; "
        "check your first import with --dry-run."
    )

    def sniff(self, sample: Sample) -> int:
        return header_score(sample, _REQUIRED, _OPTIONAL)

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        out = FillBuilder(self, name=name, data=data, options=options)
        for row in read_rows(decode(data), _REQUIRED):
            try:
                _add(out, row, options)
            except (ParseError, ValueError) as exc:
                out.skip(row.number, str(exc))
        return out.done()
