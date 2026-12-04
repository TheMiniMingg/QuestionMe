"""Robinhood account activity report (CSV).

Request it in the app: Account > Menu > Reports and statements > Reports > Generate new
report (it can take a few hours). Columns: ``Activity Date, Process Date, Settle Date,
Instrument, Description, Trans Code, Quantity, Price, Amount``. Options are written in the
description (``NKE 1/15/2027 Put $35.00``) with trans codes ``BTO``, ``STO``, ``BTC``,
``STC``, ``OEXP`` (expired) and ``OASGN`` (assigned). Dates only, no time of day.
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

_REQUIRED = ("Activity Date", "Instrument", "Trans Code", "Quantity", "Price")
_OPTIONAL = ("Process Date", "Settle Date", "Description", "Amount")

_CODES: dict[str, tuple[Side, Effect, FillEvent]] = {
    "BUY": (Side.BUY, Effect.UNKNOWN, FillEvent.TRADE),
    "SELL": (Side.SELL, Effect.UNKNOWN, FillEvent.TRADE),
    "BTO": (Side.BUY, Effect.OPEN, FillEvent.TRADE),
    "STO": (Side.SELL, Effect.OPEN, FillEvent.TRADE),
    "BTC": (Side.BUY, Effect.CLOSE, FillEvent.TRADE),
    "STC": (Side.SELL, Effect.CLOSE, FillEvent.TRADE),
    "OEXP": (Side.SELL, Effect.CLOSE, FillEvent.EXPIRATION),
    "OASGN": (Side.BUY, Effect.CLOSE, FillEvent.ASSIGNMENT),
    "OEXCS": (Side.SELL, Effect.CLOSE, FillEvent.EXERCISE),
}


def _add(out: FillBuilder, row: Row, options: ImportOptions) -> None:
    code = (row.get("Trans Code") or "").upper()
    if code not in _CODES:
        out.ignore()  # CDIV, ACH, INT, GOLD, SLIP, ...
        return
    side, effect, event = _CODES[code]
    description = row.get("Description") or ""
    symbol = row.get("Instrument") or ""
    option_codes = {"BTO", "STO", "BTC", "STC", "OEXP", "OASGN", "OEXCS"}
    instrument = option_from_text(description) if code in option_codes else None
    if instrument is None and code in option_codes:
        raise ParseError(f"cannot read the option in {description[:60]!r}")
    if instrument is None:
        instrument = stock(symbol)
    if instrument is None:
        raise ParseError(f"cannot read the symbol {symbol[:30]!r}")
    qty = to_decimal(row.get("Quantity"))
    if qty is None or qty == 0:
        raise ParseError("no quantity")
    when, known = parse_datetime(row.get("Activity Date") or "", options.tz)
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
    )


class RobinhoodCsv(Importer):
    name = "robinhood_csv"
    broker = "robinhood"
    title = N_("Robinhood account activity report (CSV)")
    how_to_export = N_(
        "App: Account > Menu > Reports and statements > Reports > Generate new report, "
        "then download the CSV when it is ready."
    )
    verified = N_(
        "Column names and trans codes from public descriptions of the report (Robinhood "
        "publishes no column list); check your first import with --dry-run."
    )

    def sniff(self, sample: Sample) -> int:
        return header_score(sample, _REQUIRED, _OPTIONAL)

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        out = FillBuilder(self, name=name, data=data, options=options)
        for row in read_rows(decode(data), _REQUIRED):
            if not (row.get("Activity Date") or "")[:1].isdigit():
                continue  # the disclaimer line at the end
            try:
                _add(out, row, options)
            except (ParseError, ValueError) as exc:
                out.skip(row.number, str(exc))
        return out.done()
