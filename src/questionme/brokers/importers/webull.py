"""Webull order history exports (stocks and options).

Webull's desktop app (Account > Orders > Order History > Export) and the email it sends from
the mobile app (Account > History > filter > download) give one row per order:
``Name, Symbol, Side, Status, Filled, Total Qty, Price, Avg Price, Time-in-Force, Placed Time,
Filled Time``. Options exports put the contract in ``Symbol`` as an OCC symbol. Webull does
not include commissions or fees, and does not say whether an order opened or closed a
position, so both are left unknown (the trade check works out opening and closing from the
order of fills). Only filled or partly filled orders become fills.
"""

from __future__ import annotations

from questionme.brokers.importers.base import (
    FillBuilder,
    Importer,
    ImportOptions,
    ImportResult,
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
from questionme.brokers.schema import Effect, Side
from questionme.i18n import N_

_REQUIRED = ("Symbol", "Side", "Status")
_OPTIONAL = (
    "Name",
    "Filled",
    "Total Qty",
    "Price",
    "Avg Price",
    "Time-in-Force",
    "Placed Time",
    "Filled Time",
)
_FILLED = {"filled", "partially filled", "partial filled", "partially_filled", "partial_filled"}


class WebullCsv(Importer):
    name = "webull_csv"
    broker = "webull"
    title = N_("Webull order history (CSV)")
    how_to_export = N_(
        "Desktop: Account > Orders > Order History > Export. Mobile: Account > History > "
        "filter Fully Filled > download (Webull emails the CSVs; use the Orders Records file)."
    )
    verified = N_(
        "Column names from Webull exports as third-party journal importers describe them "
        "(no official specification); check your first import with --dry-run."
    )

    def sniff(self, sample: Sample) -> int:
        score = header_score(sample, _REQUIRED, _OPTIONAL)
        if score and any(
            "filledtime" in cells or "avgprice" in cells for cells in sample.header_keys
        ):
            return min(100, score + 10)
        return score if score >= 70 else 0

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        out = FillBuilder(self, name=name, data=data, options=options)
        orders_seen: dict[tuple[object, ...], int] = {}
        for row in read_rows(decode(data), _REQUIRED):
            status = (row.get("Status") or "").lower()
            if status not in _FILLED:
                out.ignore()  # cancelled, rejected, working
                continue
            try:
                symbol = row.get("Symbol") or ""
                instrument = option_from_text(symbol) or option_from_text(row.get("Name") or "")
                if instrument is None:
                    instrument = stock(symbol)
                if instrument is None:
                    raise ParseError(f"cannot read the symbol {symbol[:30]!r}")
                side_text = (row.get("Side") or "").lower()
                if side_text.startswith("buy"):
                    side = Side.BUY
                elif side_text.startswith(("sell", "short")):
                    side = Side.SELL
                else:
                    raise ParseError(f"unknown side {side_text[:20]!r}")
                qty = to_decimal(row.get("Filled", "Filled Qty", "Qty", "Total Qty"))
                price = to_decimal(row.get("Avg Price", "Average Price", "Avg. Price", "Price"))
                when = row.get("Filled Time", "Time", "Placed Time")
                if qty is None or when is None:
                    raise ParseError("no filled quantity or fill time")
                executed_at, time_known = parse_datetime(when, options.tz)
                order_id = row.get("Order ID", "Order No", "OrderId")
                # One row per order, which a later export repeats with more filled: keyed by
                # the order (its id, or when and how it was placed), a re-import replaces
                # the row instead of adding the order again.
                placed = row.get("Placed Time")
                if order_id:
                    ref = f"order:{order_id}"
                elif placed:
                    order_key = (placed, instrument.key, side_text, row.get("Total Qty"))
                    seen = orders_seen.get(order_key, 0)
                    orders_seen[order_key] = seen + 1
                    ref = "placed:" + "|".join(str(k) for k in order_key) + f"|{seen}"
                else:
                    ref = None
                out.add(
                    row=row.number,
                    instrument=instrument,
                    side=side,
                    quantity=abs(qty),
                    price=price,
                    executed_at=executed_at,
                    time_known=time_known,
                    effect=Effect.OPEN if side_text.startswith("short") else Effect.UNKNOWN,
                    order_id=order_id,
                    broker_ref=ref,
                )
            except (ParseError, ValueError) as exc:
                out.skip(row.number, str(exc))
        result = out.done()
        if result.fills:
            result.warnings.append(
                "Webull exports carry no fees and do not say whether a fill opened or closed "
                "a position; the check works out opening and closing from the order of fills."
            )
        return result
