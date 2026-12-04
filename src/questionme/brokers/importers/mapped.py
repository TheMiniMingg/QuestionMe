"""Any broker's CSV, with a small mapping file that says which column is which.

For brokers without a built-in importer. Write a TOML file (``questionme trades mapping``
prints a starting point) and pass it with ``questionme trades import FILE --mapping
my-broker.toml``::

    [columns]
    date = "Trade Date"        # required: date, or date and time
    time = "Time"              # optional: time of day when it has its own column
    symbol = "Symbol"          # required: ticker, OCC option symbol or option text
    side = "Action"            # required unless the quantity is signed (negative = sell)
    quantity = "Qty"           # required
    price = "Price"
    fees = ["Commission", "Fees"]
    order_id = "Order ID"
    trade_id = "Execution ID"  # the broker's own id for the fill, when it has one
    account = "Account"
    # For options in separate columns (otherwise they are read from the symbol):
    underlying = "Underlying"
    expiry = "Expiration"
    strike = "Strike"
    right = "Call/Put"

    [values]                   # optional: extra spellings, added to the defaults below
    buy = ["BOT"]
    sell = ["SLD"]
    open = ["O"]
    close = ["C"]
    expiration = ["EXPIRED"]
    assignment = ["ASSIGNED"]
    exercise = ["EXERCISED"]

    [options]
    timezone = "America/Chicago"   # for times written without one (default US Eastern)
    delimiter = ","

Rows whose side is not a known buy or sell spelling are counted as "not trades", and the
import lists those spellings so you can add any that are trades.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from questionme.brokers.importers.base import (
    FillBuilder,
    Importer,
    ImportFormatError,
    ImportOptions,
    ImportResult,
    Row,
    Sample,
    decode,
    read_rows,
)
from questionme.brokers.parsing import (
    ParseError,
    option_from_text,
    parse_datetime,
    parse_day,
    stock,
    to_decimal,
    zone,
)
from questionme.brokers.schema import AssetClass, Effect, FillEvent, Instrument, OptionRight, Side
from questionme.i18n import N_

COLUMNS = (
    "date",
    "time",
    "symbol",
    "side",
    "quantity",
    "price",
    "fees",
    "order_id",
    "trade_id",
    "account",
    "underlying",
    "expiry",
    "strike",
    "right",
    "multiplier",
)
REQUIRED = ("date", "symbol", "quantity")
VALUE_KEYS = ("buy", "sell", "open", "close", "expiration", "assignment", "exercise")

#: Spellings understood without a ``[values]`` table (compared without case or spaces).
DEFAULT_VALUES: dict[str, tuple[str, ...]] = {
    "buy": (
        "buy",
        "bought",
        "b",
        "bot",
        "bto",
        "btc",
        "buy to open",
        "buy to close",
        "buy to cover",
        "buytoopen",
        "buytoclose",
        "cover",
        "long",
    ),
    "sell": (
        "sell",
        "sold",
        "s",
        "sld",
        "sto",
        "stc",
        "sell to open",
        "sell to close",
        "sell short",
        "short",
        "ss",
        "selltoopen",
        "selltoclose",
        "sellshort",
    ),
    "open": (
        "bto",
        "sto",
        "buy to open",
        "sell to open",
        "sell short",
        "short",
        "ss",
        "o",
        "open",
        "opening",
        "buytoopen",
        "selltoopen",
        "sellshort",
    ),
    "close": (
        "btc",
        "stc",
        "buy to close",
        "sell to close",
        "buy to cover",
        "cover",
        "c",
        "close",
        "closing",
        "buytoclose",
        "selltoclose",
    ),
    "expiration": ("expired", "expiration", "expire", "option expiration", "oexp"),
    "assignment": ("assigned", "assignment", "option assignment", "oasgn"),
    "exercise": ("exercised", "exercise", "option exercise", "oexcs"),
}

MAPPING_TEMPLATE = __doc__.split("::", 1)[1].split("Rows whose side", 1)[0]  # type: ignore[union-attr]


def _key(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").split())


class MappingSpec:
    """A checked mapping: column names, value spellings and options."""

    def __init__(self, raw: Mapping[str, Any]) -> None:
        unknown = sorted(set(raw) - {"columns", "values", "options"})
        if unknown:
            raise ImportFormatError(f"unknown tables in the mapping: {unknown}")
        columns = raw.get("columns")
        if not isinstance(columns, Mapping):
            raise ImportFormatError("the mapping needs a [columns] table")
        bad = sorted(set(columns) - set(COLUMNS))
        if bad:
            raise ImportFormatError(f"unknown columns in the mapping: {bad}; known: {COLUMNS}")
        self.columns: dict[str, tuple[str, ...]] = {}
        for key, value in columns.items():
            names = (value,) if isinstance(value, str) else value
            if not isinstance(names, list | tuple) or not all(
                isinstance(n, str) and n.strip() and len(n) <= 200 for n in names
            ):
                raise ImportFormatError(f"columns.{key} must be a column name or a list of them")
            self.columns[key] = tuple(names)
        missing = [k for k in REQUIRED if k not in self.columns]
        if missing:
            raise ImportFormatError(f"the mapping must name these columns: {missing}")
        values = raw.get("values", {})
        if not isinstance(values, Mapping) or set(values) - set(VALUE_KEYS):
            raise ImportFormatError(f"[values] may only hold {VALUE_KEYS}")
        self.values: dict[str, frozenset[str]] = {}
        for key in VALUE_KEYS:
            extra = values.get(key, [])
            if isinstance(extra, str):
                extra = [extra]
            if not isinstance(extra, list) or not all(isinstance(v, str) for v in extra):
                raise ImportFormatError(f"values.{key} must be a list of spellings")
            self.values[key] = frozenset(_key(v) for v in (*DEFAULT_VALUES[key], *extra))
        options = raw.get("options", {})
        if not isinstance(options, Mapping) or set(options) - {"timezone", "delimiter"}:
            raise ImportFormatError("[options] may only hold timezone and delimiter")
        self.tz: str | None = options.get("timezone")
        if self.tz is not None:
            zone(str(self.tz))  # raises on an unknown zone
        delimiter = options.get("delimiter", ",")
        if delimiter == "\\t":
            delimiter = "\t"
        if not isinstance(delimiter, str) or len(delimiter) != 1:
            raise ImportFormatError("options.delimiter must be one character")
        self.delimiter = delimiter

    def get(self, row: Row, key: str) -> str | None:
        names = self.columns.get(key)
        return row.get(*names) if names else None

    def all(self, row: Row, key: str) -> list[str]:
        return [v for n in self.columns.get(key, ()) if (v := row.get(n)) is not None]

    def required_headers(self) -> tuple[str, ...]:
        return tuple(self.columns[k][0] for k in REQUIRED)


class MappedCsv(Importer):
    name = "mapped_csv"
    broker = "other"
    title = N_("Any broker's CSV, with a mapping file (--mapping)")
    how_to_export = N_(
        "Export your broker's trade history as CSV, then write a mapping file naming its "
        "columns (`questionme trades mapping` prints a template)."
    )
    verified = N_("Reads only the columns your mapping names.")

    def sniff(self, sample: Sample) -> int:
        return 0  # used only when asked for, with a mapping

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        if not options.mapping:
            raise ImportFormatError("the mapped CSV importer needs a mapping file (--mapping)")
        mapping = MappingSpec(options.mapping)
        tz = mapping.tz or options.tz
        out = FillBuilder(self, name=name, data=data, options=options)
        unknown_sides: Counter[str] = Counter()
        for row in read_rows(decode(data), mapping.required_headers(), delimiter=mapping.delimiter):
            try:
                _add(out, row, mapping, tz, unknown_sides)
            except (ParseError, ValueError) as exc:
                out.skip(row.number, str(exc))
        if unknown_sides:
            listed = ", ".join(f"{k!r} ({n})" for k, n in unknown_sides.most_common(8))
            out.result.warnings.append(
                f"rows with these sides were counted as not trades: {listed}. If any are "
                "trades, add them under [values] buy or sell in the mapping."
            )
        return out.done()


def _side_and_kind(text: str, mapping: MappingSpec) -> tuple[Side | None, Effect, FillEvent]:
    key = _key(text)
    compact = key.replace(" ", "")
    effect = Effect.UNKNOWN
    if key in mapping.values["open"] or compact in mapping.values["open"]:
        effect = Effect.OPEN
    elif key in mapping.values["close"] or compact in mapping.values["close"]:
        effect = Effect.CLOSE
    for event_key, event in (
        ("expiration", FillEvent.EXPIRATION),
        ("assignment", FillEvent.ASSIGNMENT),
        ("exercise", FillEvent.EXERCISE),
    ):
        if key in mapping.values[event_key]:
            return None, Effect.CLOSE, event
    if key in mapping.values["buy"] or compact in mapping.values["buy"]:
        return Side.BUY, effect, FillEvent.TRADE
    if key in mapping.values["sell"] or compact in mapping.values["sell"]:
        return Side.SELL, effect, FillEvent.TRADE
    return None, effect, FillEvent.TRADE


def _instrument(row: Row, mapping: MappingSpec) -> Instrument | None:
    multiplier = to_decimal(mapping.get(row, "multiplier"))
    under = mapping.get(row, "underlying")
    expiry = parse_day(mapping.get(row, "expiry") or "")
    strike = to_decimal(mapping.get(row, "strike"))
    right = (mapping.get(row, "right") or "").strip().upper()
    if under and expiry and strike and right[:1] in ("C", "P"):
        return Instrument(
            asset_class=AssetClass.OPTION,
            symbol=under,
            right=OptionRight.CALL if right.startswith("C") else OptionRight.PUT,
            strike=strike,
            expiry=expiry,
            multiplier=multiplier or Decimal(100),
        )
    symbol = mapping.get(row, "symbol") or ""
    return option_from_text(symbol, multiplier) or stock(symbol)


def _add(
    out: FillBuilder, row: Row, mapping: MappingSpec, tz: str, unknown_sides: Counter[str]
) -> None:
    qty = to_decimal(mapping.get(row, "quantity"))
    side_text = mapping.get(row, "side")
    if "side" in mapping.columns:
        side, effect, event = _side_and_kind(side_text or "", mapping)
        if side is None and event is FillEvent.TRADE:
            unknown_sides[(side_text or "(blank)")[:30]] += 1
            out.ignore()
            return
    else:
        side, effect, event = None, Effect.UNKNOWN, FillEvent.TRADE
    if qty is None or qty == 0:
        raise ParseError("no quantity")
    if side is None:
        side = Side.SELL if qty < 0 else Side.BUY
    instrument = _instrument(row, mapping)
    if instrument is None:
        raise ParseError(f"cannot read the symbol {(mapping.get(row, 'symbol') or '')[:40]!r}")
    when_text = mapping.get(row, "date") or ""
    time_text = mapping.get(row, "time")
    if time_text:
        when_text = f"{when_text} {time_text}"
    executed_at, known = parse_datetime(when_text, tz)
    fees = [to_decimal(v) for v in mapping.all(row, "fees")]
    price = to_decimal(mapping.get(row, "price"))
    out.add(
        row=row.number,
        instrument=instrument,
        side=side,
        quantity=abs(qty),
        price=abs(price) if price is not None and event is FillEvent.TRADE else None,
        executed_at=executed_at,
        time_known=known,
        effect=effect,
        event=event,
        fees=sum((abs(f) for f in fees if f is not None), Decimal(0)) or None,
        account=mapping.get(row, "account"),
        order_id=mapping.get(row, "order_id"),
        broker_ref=mapping.get(row, "trade_id"),
    )
