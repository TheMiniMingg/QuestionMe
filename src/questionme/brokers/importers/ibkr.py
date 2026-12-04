"""Interactive Brokers: Activity Flex Query (XML or CSV) and the Activity Statement CSV.

A Flex Query with a Trades section (execution detail) is the most complete export any
broker offers: open or close, the order id, commissions and the contract in separate fields.
Make one in Client Portal under Performance & Reports > Flex Queries, with the Trades
section at Execution level, and run it as XML or CSV. The same query can be pulled
automatically through the read-only Flex Web Service (``brokers/adapters/ibkr_flex.py``).

The Activity Statement CSV (Reports > Statements > Activity, Download CSV) puts several
sections in one file; only its ``Trades`` rows at ``Order`` level are read.

Times are read in the time zone the import is given (US Eastern by default); Flex lets you
pick the date and time format, and every one it offers is read. Slash dates (``02/12/2026``)
are read as month/day or day/month from the file's own dates (a day above 12 settles it); a
file whose slash dates could be either is refused rather than guessed: choose ``yyyyMMdd``
or ``yyyy-MM-dd`` in the Flex Query.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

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
    parse_day,
    stock,
    to_decimal,
)
from questionme.brokers.schema import AssetClass, Effect, FillEvent, Instrument, OptionRight, Side
from questionme.i18n import N_

_ASSET = {
    "STK": AssetClass.STOCK,
    "STOCKS": AssetClass.STOCK,
    "ETF": AssetClass.STOCK,
    "OPT": AssetClass.OPTION,
    "EQUITYANDINDEXOPTIONS": AssetClass.OPTION,
    "FUT": AssetClass.FUTURE,
    "FUTURES": AssetClass.FUTURE,
    "FOP": AssetClass.OTHER,
    "CRYPTO": AssetClass.CRYPTO,
    "FUND": AssetClass.FUND,
}
#: Levels of detail that summarise executions (reading them too would count fills twice).
_SUMMARY_LEVELS = {"ORDER", "SYMBOL_SUMMARY", "ASSET_SUMMARY", "CLOSED_LOT", "WASH_SALE"}


def refuse_dtd(text: str) -> None:
    head = text[:4096].upper()
    if "<!DOCTYPE" in head or "<!ENTITY" in head:
        raise ImportFormatError("XML with a DTD or entities is refused (it is not a Flex file)")


def _instrument(row: Row) -> Instrument:
    category = norm_header(row.get("assetCategory", "AssetClass", "Asset Category") or "STK")
    asset = _ASSET.get(category.upper(), AssetClass.OTHER)
    multiplier = to_decimal(row.get("multiplier", "Mult"))
    if asset is AssetClass.OPTION:
        right_text = (row.get("putCall", "Put/Call") or "").upper()
        strike = to_decimal(row.get("strike", "Strike"))
        expiry = parse_day(row.get("expiry", "Expiry", "Expiration") or "")
        underlying = row.get("underlyingSymbol", "UnderlyingSymbol")
        if right_text[:1] in ("C", "P") and strike and expiry and underlying:
            return Instrument(
                asset_class=AssetClass.OPTION,
                symbol=underlying,
                right=OptionRight.CALL if right_text.startswith("C") else OptionRight.PUT,
                strike=strike,
                expiry=expiry,
                multiplier=multiplier or Decimal(100),
            )
        found = option_from_text(row.get("symbol", "Symbol") or "", multiplier)
        if found is None:
            raise ParseError("an option row without its strike, expiry and right")
        return found
    symbol = row.get("symbol", "Symbol") or ""
    if asset is AssetClass.STOCK:
        found = stock(symbol)
        if found is None:
            raise ParseError(f"cannot read the symbol {symbol[:30]!r}")
        return found
    found = stock(symbol.split(" ")[0], asset)
    if found is None:
        raise ParseError(f"cannot read the symbol {symbol[:30]!r}")
    if multiplier:
        found = found.model_copy(update={"multiplier": multiplier})
    return found


def _effect(code: str | None) -> Effect:
    parts = {p.strip().upper() for p in (code or "").replace(",", ";").split(";")}
    if "O" in parts and "C" not in parts:
        return Effect.OPEN
    if "C" in parts and "O" not in parts:
        return Effect.CLOSE
    return Effect.UNKNOWN


def _event(row: Row) -> FillEvent:
    codes = {
        p.strip().upper() for p in (row.get("notesCodes", "Notes/Codes", "Code") or "").split(";")
    }
    if "EP" in codes:
        return FillEvent.EXPIRATION
    if "A" in codes:
        return FillEvent.ASSIGNMENT
    if "EX" in codes:
        return FillEvent.EXERCISE
    return FillEvent.TRADE


_SLASH_DATE = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/\d{2,4}\b")
_TIME_FIELDS = ("dateTime", "Date/Time", "DateTime", "tradeDate", "TradeDate")


@dataclass(frozen=True)
class _Dates:
    day_first: bool = False


def _slash_order(values: Iterable[str | None]) -> _Dates:
    """Whether the file's slash dates are day/month. Raises when they could be either."""
    seen = day_first = month_first = False
    for value in values:
        m = _SLASH_DATE.match(value or "")
        if not m:
            continue
        seen = True
        a, b = int(m.group(1)), int(m.group(2))
        day_first |= a > 12
        month_first |= b > 12
    if day_first and month_first:
        raise ImportFormatError("the file mixes month/day and day/month dates")
    if seen and not (day_first or month_first):
        raise ImportFormatError(
            "its dates (like 02/03/2026) could be month/day or day/month; choose the date "
            "format yyyyMMdd or yyyy-MM-dd in the Flex Query and run it again"
        )
    return _Dates(day_first=day_first)


def _add_row(
    out: FillBuilder,
    row: Row,
    options: ImportOptions,
    *,
    statement: bool,
    dates: _Dates = _Dates(),
) -> None:
    level = (row.get("levelOfDetail", "LevelOfDetail", "DataDiscriminator") or "").upper()
    if level in _SUMMARY_LEVELS and not (statement and level == "ORDER"):
        out.ignore()
        return
    if statement and level and level not in ("ORDER", "EXECUTION", "TRADE"):
        out.ignore()  # SubTotal / Total rows
        return
    instrument = _instrument(row)
    qty = to_decimal(row.get("quantity", "Quantity"))
    if qty is None or qty == 0:
        raise ParseError("no quantity")
    buy_sell = (row.get("buySell", "Buy/Sell") or "").upper()
    if "(CA.)" in buy_sell or "CANCEL" in buy_sell:
        out.ignore()  # a cancelled trade is reported with its reversal
        return
    if buy_sell.startswith("BUY"):
        side = Side.BUY
    elif buy_sell.startswith("SELL"):
        side = Side.SELL
    else:
        side = Side.BUY if qty > 0 else Side.SELL
    when = row.get("dateTime", "Date/Time", "DateTime", "tradeDate", "TradeDate")
    if not when:
        raise ParseError("no trade time")
    executed_at, time_known = parse_datetime(when, options.tz, day_first=dates.day_first)
    fees = to_decimal(
        row.get("ibCommission", "IBCommission", "Comm/Fee", "Comm in USD", "commission")
    )
    out.add(
        row=row.number,
        instrument=instrument,
        side=side,
        quantity=abs(qty),
        price=to_decimal(row.get("tradePrice", "TradePrice", "T. Price", "Price")),
        executed_at=executed_at,
        time_known=time_known,
        effect=_effect(row.get("openCloseIndicator", "Open/CloseIndicator", "Code")),
        event=_event(row),
        fees=fees,
        account=row.get("accountId", "ClientAccountID", "Account"),
        order_id=row.get("ibOrderID", "IBOrderID", "OrderID"),
        broker_ref=row.get("ibExecID", "IBExecID", "tradeID", "TradeID"),
    )


class IbkrFlexXml(Importer):
    name = "ibkr_flex_xml"
    broker = "ibkr"
    title = N_("Interactive Brokers Activity Flex Query (XML)")
    how_to_export = N_(
        "Client Portal > Performance & Reports > Flex Queries: an Activity Flex Query with the "
        "Trades section at Execution level, format XML. Run it and save the file."
    )
    verified = N_("Flex Web Service and Flex Query documentation (interactivebrokers.com).")
    suffixes = (".xml",)

    def sniff(self, sample: Sample) -> int:
        head = sample.text[:4096]
        return 95 if "<FlexQueryResponse" in head or "<FlexStatements" in head else 0

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        text = decode(data)
        refuse_dtd(text)
        try:
            root = ET.fromstring(text)  # noqa: S314 - no DTD (checked above), local file
        except ET.ParseError as exc:
            raise ImportFormatError(f"not well-formed XML: {exc}") from None
        out = FillBuilder(self, name=name, data=data, options=options)
        trades = list(root.iter("Trade"))
        dates = _slash_order(el.attrib.get(k) for el in trades for k in _TIME_FIELDS)
        for n, el in enumerate(trades, start=1):
            row = Row(n, {norm_header(k): v for k, v in el.attrib.items()})
            try:
                _add_row(out, row, options, statement=False, dates=dates)
            except (ParseError, ValueError) as exc:
                out.skip(n, str(exc))
        result = out.done()
        if not result.fills and not result.skipped:
            result.warnings.append(
                "no Trade rows: the Flex Query needs the Trades section at Execution level"
            )
        return result


_FLEX_CSV_REQUIRED = ("Symbol", "Buy/Sell", "Quantity")
_FLEX_CSV_OPTIONAL = (
    "ClientAccountID",
    "AssetClass",
    "TradePrice",
    "IBCommission",
    "DateTime",
    "Open/CloseIndicator",
    "IBOrderID",
    "TradeID",
    "Put/Call",
    "Strike",
    "Expiry",
    "UnderlyingSymbol",
    "LevelOfDetail",
    "Notes/Codes",
)


class IbkrFlexCsv(Importer):
    name = "ibkr_flex_csv"
    broker = "ibkr"
    title = N_("Interactive Brokers Activity Flex Query (CSV)")
    how_to_export = N_(
        "As for the XML Flex Query, with the format set to CSV (include column headers)."
    )
    verified = N_("Flex Web Service and Flex Query documentation (interactivebrokers.com).")

    def sniff(self, sample: Sample) -> int:
        score = header_score(sample, _FLEX_CSV_REQUIRED, _FLEX_CSV_OPTIONAL)
        return score if score >= 72 else 0

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        out = FillBuilder(self, name=name, data=data, options=options)
        rows = [
            row
            for row in read_rows(decode(data), _FLEX_CSV_REQUIRED)
            if norm_header(row.get("Symbol") or "") != "symbol"  # one header per account
        ]
        dates = _slash_order(row.get(*_TIME_FIELDS) for row in rows)
        for row in rows:
            try:
                _add_row(out, row, options, statement=False, dates=dates)
            except (ParseError, ValueError) as exc:
                out.skip(row.number, str(exc))
        return out.done()


class IbkrStatementCsv(Importer):
    name = "ibkr_statement_csv"
    broker = "ibkr"
    title = N_("Interactive Brokers Activity Statement (CSV)")
    how_to_export = N_(
        "Client Portal > Performance & Reports > Statements > Activity > Download CSV."
    )
    verified = N_("The Activity Statement's section layout (Trades,Header / Trades,Data rows).")

    def sniff(self, sample: Sample) -> int:
        return (
            90
            if "\nTrades,Header," in sample.text or sample.text.startswith("Trades,Header,")
            else 0
        )

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        import csv
        import io

        out = FillBuilder(self, name=name, data=data, options=options)
        header: list[str] | None = None
        for n, cells in enumerate(csv.reader(io.StringIO(decode(data))), start=1):
            if len(cells) < 3 or cells[0] != "Trades":
                continue
            if cells[1] == "Header":
                header = [norm_header(c) for c in cells[2:]]
                continue
            if cells[1] != "Data" or header is None:
                continue
            row = Row(
                n, {k: (cells[2 + i] if 2 + i < len(cells) else "") for i, k in enumerate(header)}
            )
            try:
                _add_row(out, row, options, statement=True)
            except (ParseError, ValueError) as exc:
                out.skip(n, str(exc))
        if header is None:
            raise ImportFormatError("no Trades section in this statement")
        return out.done()
