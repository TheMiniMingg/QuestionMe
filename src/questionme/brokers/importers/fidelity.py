"""Fidelity account history (CSV).

Export from fidelity.com: Accounts & Trade > Activity & Orders > History, pick the range,
then Download (``Accounts_History.csv``). Blank lines come before the header and a
disclaimer follows the rows; both are skipped. Fidelity has renamed columns over time
(``Price ($)`` and ``Price``, ``Commission ($)`` and ``Commission``), and both forms are read.
The action text says what happened: ``YOU BOUGHT``, ``YOU SOLD``, ``YOU BOUGHT OPENING
TRANSACTION``, ``YOU SOLD CLOSING TRANSACTION``, ``EXPIRED``, ``ASSIGNED``. Options appear as
``-NKE270115P35`` in the Symbol column. Dates only, no time of day.
"""

from __future__ import annotations

import re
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
    stock,
    to_decimal,
    underlying_in_parens,
)
from questionme.brokers.schema import Effect, FillEvent, Instrument, Side
from questionme.i18n import N_

_REQUIRED = ("Run Date", "Action", "Symbol", "Quantity")
_OPTIONAL = (
    "Description",
    "Type",
    "Price ($)",
    "Price",
    "Commission ($)",
    "Commission",
    "Fees ($)",
    "Fees",
    "Amount ($)",
    "Amount",
    "Settlement Date",
    "Account",
)

_OPTION_ACTION = re.compile(
    r"\b(?P<r>CALL|PUT)\s+\((?P<root>[A-Z][A-Z0-9.]{0,5})\).*?\b(?P<mon>JAN|FEB|MAR|APR|MAY|JUN|"
    r"JUL|AUG|SEP|OCT|NOV|DEC)\s+(?P<dd>\d{1,2})\s+(?P<y>\d{2})\s+\$(?P<k>\d+(?:\.\d+)?)",
)


def _option_from_action(text: str) -> Instrument | None:
    m = _OPTION_ACTION.search(text.upper())
    if not m:
        return None
    return option_from_text(
        f"{m.group('root')} {m.group('mon')} {m.group('dd')} {m.group('y')} ${m.group('k')} "
        f"{m.group('r')}"
    )


def _classify(action: str) -> tuple[Side, Effect, FillEvent] | None:
    a = action.upper()
    if a.startswith("EXPIRED"):
        return Side.SELL, Effect.CLOSE, FillEvent.EXPIRATION
    if a.startswith("ASSIGNED"):
        return Side.BUY, Effect.CLOSE, FillEvent.ASSIGNMENT
    if a.startswith("EXERCISED") or a.startswith("YOU EXERCISED"):
        return Side.SELL, Effect.CLOSE, FillEvent.EXERCISE
    bought = a.startswith(("YOU BOUGHT", "BOUGHT"))
    if (bought or a.startswith(("YOU SOLD", "SOLD"))) and ("ASSIGNED" in a or "EXERCISED" in a):
        # "YOU BOUGHT ASSIGNED PUTS AS OF ...": the shares an assignment or exercise delivered,
        # not a trade decision.
        event = FillEvent.ASSIGNMENT if "ASSIGNED" in a else FillEvent.EXERCISE
        return (Side.BUY if bought else Side.SELL), Effect.UNKNOWN, event
    effect = Effect.UNKNOWN
    if "OPENING TRANSACTION" in a:
        effect = Effect.OPEN
    elif "CLOSING TRANSACTION" in a:
        effect = Effect.CLOSE
    if a.startswith("YOU BOUGHT") or a.startswith("BOUGHT"):
        return Side.BUY, effect, FillEvent.TRADE
    if a.startswith("YOU SOLD") or a.startswith("SOLD"):
        if "SHORT" in a and effect is Effect.UNKNOWN:
            effect = Effect.OPEN
        return Side.SELL, effect, FillEvent.TRADE
    return None


def _add(out: FillBuilder, row: Row, options: ImportOptions) -> None:
    action = row.get("Action") or ""
    kind = _classify(action)
    if kind is None:
        out.ignore()  # dividends, reinvestments, transfers, interest, fees
        return
    side, effect, event = kind
    symbol = (row.get("Symbol") or "").strip()
    instrument = option_from_text(symbol) or _option_from_action(action)
    if instrument is None:
        instrument = stock(symbol) or stock(underlying_in_parens(action) or "")
    if instrument is None:
        raise ParseError(f"cannot read the symbol {symbol[:30]!r}")
    qty = to_decimal(row.get("Quantity"))
    if qty is None or qty == 0:
        raise ParseError("no quantity")
    if event is not FillEvent.TRADE:
        side = Side.SELL if qty < 0 else Side.BUY
    when, known = parse_datetime(row.get("Run Date") or "", options.tz)
    fees = sum(
        (
            abs(v)
            for v in (
                to_decimal(row.get("Commission ($)", "Commission")),
                to_decimal(row.get("Fees ($)", "Fees")),
            )
            if v is not None
        ),
        start=Decimal(0),
    )
    out.add(
        row=row.number,
        instrument=instrument,
        side=side,
        quantity=abs(qty),
        price=to_decimal(row.get("Price ($)", "Price")) if event is FillEvent.TRADE else None,
        executed_at=when,
        time_known=known,
        effect=effect,
        event=event,
        fees=fees if fees else None,
        account=row.get("Account Number", "Account"),
    )


class FidelityCsv(Importer):
    name = "fidelity_csv"
    broker = "fidelity"
    title = N_("Fidelity account history (CSV)")
    how_to_export = N_(
        "fidelity.com > Accounts & Trade > Activity & Orders > History: pick the range, then "
        "Download (Accounts_History.csv)."
    )
    verified = N_(
        "Column and action names from public descriptions of Fidelity's export (no official "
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
                if not re.match(r"^\s*\d", row.get("Run Date") or ""):
                    continue  # the disclaimer and "Date downloaded" lines after the rows
                out.skip(row.number, str(exc))
        return out.done()
