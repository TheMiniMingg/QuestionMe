"""E*TRADE (Morgan Stanley) transaction history (CSV).

Export from etrade.com: Accounts > Transactions, pick the range, then Download (CSV). A
``For Account:`` line and a blank line come before the header ``TransactionDate,
TransactionType, SecurityType, Symbol, Quantity, Amount, Price, Commission, Description``.
Dates are ``MM/DD/YY`` without a time. Options (``SecurityType`` ``OPTN``) are written as
``NKE Jan 15 '27 $35 Put``.
"""

from __future__ import annotations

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
    stock,
    to_decimal,
)
from questionme.brokers.schema import Effect, FillEvent, Side
from questionme.i18n import N_

_REQUIRED = ("TransactionDate", "TransactionType", "Symbol", "Quantity", "Price")
_OPTIONAL = ("SecurityType", "Amount", "Commission", "Description")

_TYPES: dict[str, tuple[Side, Effect, FillEvent]] = {
    "bought": (Side.BUY, Effect.UNKNOWN, FillEvent.TRADE),
    "sold": (Side.SELL, Effect.UNKNOWN, FillEvent.TRADE),
    "bought to open": (Side.BUY, Effect.OPEN, FillEvent.TRADE),
    "sold to open": (Side.SELL, Effect.OPEN, FillEvent.TRADE),
    "sold short": (Side.SELL, Effect.OPEN, FillEvent.TRADE),
    "bought to close": (Side.BUY, Effect.CLOSE, FillEvent.TRADE),
    "bought to cover": (Side.BUY, Effect.CLOSE, FillEvent.TRADE),
    "sold to close": (Side.SELL, Effect.CLOSE, FillEvent.TRADE),
    "option expiration": (Side.SELL, Effect.CLOSE, FillEvent.EXPIRATION),
    "option expired": (Side.SELL, Effect.CLOSE, FillEvent.EXPIRATION),
    "option assignment": (Side.BUY, Effect.CLOSE, FillEvent.ASSIGNMENT),
    "option assigned": (Side.BUY, Effect.CLOSE, FillEvent.ASSIGNMENT),
    "option exercise": (Side.SELL, Effect.CLOSE, FillEvent.EXERCISE),
}


def _add(out: FillBuilder, row: Row, options: ImportOptions) -> None:
    kind = " ".join((row.get("TransactionType") or "").lower().split())
    if kind not in _TYPES:
        out.ignore()
        return
    side, effect, event = _TYPES[kind]
    symbol = row.get("Symbol") or ""
    is_option = (row.get("SecurityType") or "").upper().startswith("OPT")
    instrument = option_from_text(symbol) or option_from_text(row.get("Description") or "")
    if instrument is None and is_option:
        raise ParseError(f"cannot read the option {symbol[:40]!r}")
    if instrument is None:
        instrument = stock(symbol)
    if instrument is None:
        raise ParseError(f"cannot read the symbol {symbol[:30]!r}")
    qty = to_decimal(row.get("Quantity"))
    if qty is None or qty == 0:
        raise ParseError("no quantity")
    when, known = parse_datetime(row.get("TransactionDate") or "", options.tz)
    out.add(
        row=row.number,
        instrument=instrument,
        side=side,
        quantity=abs(qty),
        price=to_decimal(row.get("Price")) if event is FillEvent.TRADE else None,
        executed_at=when,
        time_known=known,
        effect=effect,
        event=event,
        fees=to_decimal(row.get("Commission")),
    )


class EtradeCsv(Importer):
    name = "etrade_csv"
    broker = "etrade"
    title = N_("E*TRADE transaction history (CSV)")
    how_to_export = N_("etrade.com > Accounts > Transactions: pick the range, then Download (CSV).")
    verified = N_(
        "Column names from public descriptions of E*TRADE's download (no official "
        "specification); check your first import with --dry-run."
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
