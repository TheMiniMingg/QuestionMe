"""Alpaca trade activities (JSON), from a saved file or the read-only API adapter.

Alpaca's ``GET /v2/account/activities/FILL`` answers with a list of fills: ``id``,
``transaction_time``, ``symbol``, ``side`` (``buy``, ``sell``, ``sell_short``), ``qty``,
``price``, ``order_id``, ``type`` (``fill`` or ``partial_fill``). Option fills carry the OCC
symbol. Option expirations, assignments and exercises come as ``OPEXP``, ``OPASN`` and
``OPEXC`` activities. ``brokers/adapters/alpaca.py`` fetches these; this importer also reads a
saved copy (a JSON list, or ``{"activities": [...]}``).
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

from questionme.brokers.importers.base import (
    FillBuilder,
    Importer,
    ImportFormatError,
    ImportOptions,
    ImportResult,
    Sample,
    decode,
)
from questionme.brokers.parsing import (
    ParseError,
    option_from_occ,
    parse_datetime,
    stock,
    to_decimal,
)
from questionme.brokers.schema import Effect, FillEvent, Side
from questionme.i18n import N_

_EVENTS = {
    "OPEXP": FillEvent.EXPIRATION,
    "OPASN": FillEvent.ASSIGNMENT,
    "OPEXC": FillEvent.EXERCISE,
}


def add_activities(out: FillBuilder, items: Iterable[Any], options: ImportOptions) -> None:
    for n, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            out.skip(n, "not an activity record")
            continue
        kind = str(item.get("activity_type") or "FILL").upper()
        if kind != "FILL" and kind not in _EVENTS:
            out.ignore()
            continue
        try:
            symbol = str(item.get("symbol") or "")
            instrument = option_from_occ(symbol) or stock(symbol)
            if instrument is None:
                raise ParseError(f"cannot read the symbol {symbol[:30]!r}")
            qty = to_decimal(item.get("qty"))
            if qty is None or qty == 0:
                raise ParseError("no quantity")
            side_text = str(item.get("side") or "").lower()
            event = _EVENTS.get(kind, FillEvent.TRADE)
            effect = Effect.CLOSE if event is not FillEvent.TRADE else Effect.UNKNOWN
            if side_text == "sell_short":
                side, effect = Side.SELL, Effect.OPEN
            elif side_text.startswith("buy"):
                side = Side.BUY
            elif side_text.startswith("sell"):
                side = Side.SELL
            elif event is not FillEvent.TRADE:
                side = Side.SELL if qty < 0 else Side.BUY
            else:
                raise ParseError(f"unknown side {side_text[:20]!r}")
            when = item.get("transaction_time") or item.get("date")
            executed_at, known = parse_datetime(str(when or ""), options.tz)
            out.add(
                row=n,
                instrument=instrument,
                side=side,
                quantity=abs(qty),
                price=to_decimal(item.get("price")) if event is FillEvent.TRADE else None,
                executed_at=executed_at,
                time_known=known,
                effect=effect,
                event=event,
                order_id=str(item["order_id"]) if item.get("order_id") else None,
                broker_ref=str(item["id"]) if item.get("id") else None,
            )
        except (ParseError, ValueError) as exc:
            out.skip(n, str(exc))


class AlpacaJson(Importer):
    name = "alpaca_json"
    broker = "alpaca"
    title = N_("Alpaca trade activities (JSON)")
    how_to_export = N_(
        "Use the read-only Alpaca source (questionme trades enable --kind alpaca_api), or save the "
        "answer of GET /v2/account/activities/FILL as a .json file."
    )
    verified = N_("Alpaca's Account Activities API reference (docs.alpaca.markets).")
    suffixes = (".json",)

    def sniff(self, sample: Sample) -> int:
        head = sample.text[:20000]
        return 85 if '"transaction_time"' in head and '"order_id"' in head else 0

    def parse(self, data: bytes, *, name: str | None, options: ImportOptions) -> ImportResult:
        try:
            doc = json.loads(decode(data))
        except ValueError as exc:
            raise ImportFormatError(f"not JSON: {exc}") from None
        items = doc.get("activities") if isinstance(doc, dict) else doc
        if not isinstance(items, list):
            raise ImportFormatError("expected a list of activities")
        out = FillBuilder(self, name=name, data=data, options=options)
        add_activities(out, items, options)
        return out.done()
