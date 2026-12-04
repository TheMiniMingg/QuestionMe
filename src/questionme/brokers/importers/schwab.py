"""Charles Schwab transaction history (CSV or JSON), including accounts moved from TD Ameritrade.

Export from schwab.com: Accounts > History > Transactions, choose the account and dates,
then Export (CSV or JSON). Columns: ``Date, Action, Symbol, Description, Quantity, Price,
Fees & Comm, Amount``. A banner line above the header and a "Transactions Total" row at the
bottom are skipped. The export gives dates only (no time of day), so checks against a plan's
deadline compare whole days. ``Buy to Open``, ``Sell to Close`` and the other option actions
say whether a fill opened or closed a position; ``Expired`` and ``Assigned`` are recorded as
such. A date written ``12/02/2026 as of 11/29/2026`` is read as the "as of" date, when the
trade took effect (the first date is when Schwab posted it).
"""

from __future__ import annotations

import json

from questionme.brokers.importers.base import (
    FillBuilder,
    Importer,
    ImportFormatError,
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
    norm_header,
    option_from_text,
    parse_datetime,
    stock,
    to_decimal,
)
from questionme.brokers.schema import Effect, FillEvent, Side
from questionme.i18n import N_

_REQUIRED = ("Date", "Action", "Symbol", "Quantity", "Price")
_OPTIONAL = ("Description", "Fees & Comm", "Amount")

_ACTIONS: dict[str, tuple[Side, Effect, FillEvent]] = {
    "buy": (Side.BUY, Effect.UNKNOWN, FillEvent.TRADE),
    "sell": (Side.SELL, Effect.UNKNOWN, FillEvent.TRADE),
    "buy to open": (Side.BUY, Effect.OPEN, FillEvent.TRADE),
    "sell to open": (Side.SELL, Effect.OPEN, FillEvent.TRADE),
    "buy to close": (Side.BUY, Effect.CLOSE, FillEvent.TRADE),
    "sell to close": (Side.SELL, Effect.CLOSE, FillEvent.TRADE),
    "sell short": (Side.SELL, Effect.OPEN, FillEvent.TRADE),
    "buy to cover": (Side.BUY, Effect.CLOSE, FillEvent.TRADE),
}
#: Rows that change an option position without a trade. The side is filled in from the
#: position it closes, so it is recorded as unknown-direction closes.
_EVENTS = {
    "expired": FillEvent.EXPIRATION,
    "assigned": FillEvent.ASSIGNMENT,
    "exchange or exercise": FillEvent.EXERCISE,
    "exercise": FillEvent.EXERCISE,
}


def _add(out: FillBuilder, row: Row, options: ImportOptions) -> None:
    action = " ".join((row.get("Action") or "").lower().split())
    symbol = row.get("Symbol") or ""
    if action in _EVENTS:
        instrument = option_from_text(symbol) or option_from_text(row.get("Description") or "")
        if instrument is None:
            out.ignore()
            return
        qty = to_decimal(row.get("Quantity"))
        when, known = parse_datetime(row.get("Date") or "", options.tz)
        if qty is None or qty == 0:
            raise ParseError("an expiration or assignment without a quantity")
        # Schwab signs the quantity by the position: a long position expiring is a sell.
        side = Side.SELL if qty > 0 else Side.BUY
        out.add(
            row=row.number,
            instrument=instrument,
            side=side,
            quantity=abs(qty),
            price=None,
            executed_at=when,
            time_known=known,
            effect=Effect.CLOSE,
            event=_EVENTS[action],
        )
        return
    if action not in _ACTIONS:
        out.ignore()  # dividends, interest, transfers, journal entries
        return
    side, effect, event = _ACTIONS[action]
    instrument = option_from_text(symbol) or option_from_text(row.get("Description") or "")
    if instrument is None:
        instrument = stock(symbol)
    if instrument is None:
        raise ParseError(f"cannot read the symbol {symbol[:30]!r}")
    qty = to_decimal(row.get("Quantity"))
    if qty is None:
        raise ParseError("no quantity")
    when, known = parse_datetime(row.get("Date") or "", options.tz)
    out.add(
        row=row.number,
        instrument=instrument,
        side=side,
        quantity=abs(qty),
        price=to_decimal(row.get("Price")),
        executed_at=when,
        time_known=known,
        effect=effect,
        event=event,
        fees=to_decimal(row.get("Fees & Comm", "Fees & Commissions", "Commission")),
    )


class SchwabCsv(Importer):
    name = "schwab_csv"
    broker = "schwab"
    title = N_("Charles Schwab transaction history (CSV)")
    how_to_export = N_(
        "schwab.com > Accounts > History > Transactions: pick the account and dates, "
        "then Export > CSV. Exports stop at 1,500 rows, so split long ranges by quarter."
    )
    verified = N_(
        "Column layout from public descriptions of Schwab's export (banner line, Transactions "
        "Total footer, 'as of' dates); check your first import with --dry-run."
    )

    def sniff(self, sample: Sample) -> int:
        score = header_score(sample, _REQUIRED, _OPTIONAL)
        if not score:
            return 0
        bonus = 15 if any("feescomm" in c for c in sample.header_keys) else 0
        return min(100, score + bonus)

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        out = FillBuilder(self, name=name, data=data, options=options)
        for row in read_rows(decode(data), _REQUIRED):
            if (row.get("Date") or "").lower().startswith("transactions total"):
                continue
            try:
                _add(out, row, options)
            except (ParseError, ValueError) as exc:
                out.skip(row.number, str(exc))
        return out.done()


class SchwabJson(Importer):
    name = "schwab_json"
    broker = "schwab"
    title = N_("Charles Schwab transaction history (JSON)")
    how_to_export = N_("As for the CSV, choosing JSON in the Export dialog.")
    verified = N_("The JSON export carries the same fields as the CSV, in BrokerageTransactions.")
    suffixes = (".json",)

    def sniff(self, sample: Sample) -> int:
        return 90 if '"BrokerageTransactions"' in sample.text[:20000] else 0

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        try:
            doc = json.loads(decode(data))
        except ValueError as exc:
            raise ImportFormatError(f"not JSON: {exc}") from None
        rows = doc.get("BrokerageTransactions") if isinstance(doc, dict) else None
        if not isinstance(rows, list):
            raise ImportFormatError("no BrokerageTransactions list")
        out = FillBuilder(self, name=name, data=data, options=options)
        for n, item in enumerate(rows, start=1):
            if not isinstance(item, dict):
                out.skip(n, "not a transaction record")
                continue
            row = Row(
                n, {norm_header(str(k)): "" if v is None else str(v) for k, v in item.items()}
            )
            try:
                _add(out, row, options)
            except (ParseError, ValueError) as exc:
                out.skip(n, str(exc))
        return out.done()
