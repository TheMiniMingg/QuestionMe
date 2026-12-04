"""A fake world for replay tests: a Mingstreet-shaped source with history on both sides of a
past moment. Generated data only; nothing here is real. Tickers start with FAKE.

Every value that only existed after :data:`MOMENT` carries the word ``FUTURE`` (in text) or
a later date, so a test can prove none of it reaches the review.
"""

from __future__ import annotations

import copy
from datetime import UTC, datetime
from typing import Any

from questionme.connectors._common import make_item
from questionme.connectors.base import ConnectorError, ConnectorInfo, FetchedItem, ItemRef
from questionme.connectors.mcp_client import mcp_locator, parse_mcp_locator
from questionme.replay import (
    AsOfRule,
    Provenance,
    chain,
    clip_day,
    clip_until,
    drop_keys,
    keep_rows,
    only_keys,
)
from questionme.replay.pointintime import Json, first_moment
from questionme.schemas import SourceKind

MOMENT = datetime(2026, 1, 15, 21, 0, tzinfo=UTC)
SERVER = "fakestreet"
PLANT = "FUTURE"

TODAY = "2026-02-01T21:00:00Z"


def env(tool: str, results: Any, as_of: str = TODAY) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "tool": tool,
        "as_of": as_of,
        "generated_at": "2026-02-02T00:00:00Z",
        "warnings": [],
        "results": results,
    }


JOURNAL = [
    {
        "id": "j1",
        "written_at": "2026-01-10T14:00:00Z",
        "text": "FAKEA looks stretched; I expect a pullback.",
        "call": {"subject": "FAKEA", "direction": "down", "by_date": "2026-02-27"},
        "result": {"outcome": "wrong", "note": f"{PLANT}: FAKEA kept rising"},
    },
    {
        "id": "j2",
        "written_at": "2026-01-20T14:00:00Z",
        "text": f"{PLANT}: the FAKEA put was stopped out.",
    },
]

ENGINE_RECORD = {
    "builtAtIso": TODAY,
    "open": [
        {
            "tradeId": "DWN:FAKEB-P-01/22/26",
            "symbol": "FAKEB",
            "entryDate": "2026-01-22T15:00:00Z",
            "reasons": [f"{PLANT} trade opened after the moment"],
        }
    ],
    "closed": [
        {
            "tradeId": "DWN:FAKEA-P-01/15/26",
            "symbol": "FAKEA",
            "side": "put",
            "entryDate": "2026-01-15T20:33:00Z",
            "contract": {"strike": 50, "expiry": "2026-02-20", "qty": 2},
            "pop": {"p": 0.44, "eg": {"ev": -0.9, "evUsd": -13}},
            "reasons": ["Fear and greed 16 (extreme fear): half size, bounces come fast"],
            "lastMid": 1.1,
            "optionPnlPct": -46.8,
            "exitDate": "2026-01-29T16:00:00Z",
            "outcome": f"loss ({PLANT})",
        },
        {
            "tradeId": "DWN:FAKEC-P-01/05/26",
            "symbol": "FAKEC",
            "side": "put",
            "entryDate": "2026-01-05T15:00:00Z",
            "contract": {"strike": 20, "expiry": "2026-01-16", "qty": 1},
            "pop": {"p": 0.5, "eg": {"ev": 1.2, "evUsd": 4}},
            "reasons": ["trend break"],
            "optionPnlPct": 30.0,
            "exitDate": "2026-01-09T16:00:00Z",
            "outcome": "win",
        },
    ],
}


def runs_for(day: str) -> dict[str, Any]:
    if day == "2026-01-15":
        return env(
            "get_feature",
            {
                "date": day,
                "runs": [
                    {"builtAtIso": "2026-01-15T16:05:00Z", "picks": [{"s": "FAKEA", "tot": 6}]},
                    {
                        "builtAtIso": "2026-01-15T21:30:00Z",
                        "picks": [{"s": "FAKEZ", "tot": 9, "note": PLANT}],
                    },
                ],
            },
            as_of="2026-01-15T21:30:00Z",
        )
    if day == "2026-01-14":
        return env(
            "get_feature",
            {"date": day, "runs": [{"builtAtIso": "2026-01-14T16:05:00Z", "picks": []}]},
            as_of="2026-01-14T16:05:00Z",
        )
    raise ConnectorError(f"no archive for {day}")


BARS = [
    {"date": f"2026-01-{d:02d}", "close": 50 + d / 10, "note": PLANT if d > 15 else ""}
    for d in range(5, 31)
]


class FakeStreet:
    """A read-only, Mingstreet-shaped connector over the fake world. Records every call.

    ``honour_until`` False makes the journal ignore ``until``, like a server with a bug, so
    tests prove the rules filter on their own.
    """

    def __init__(self, *, honour_until: bool = True) -> None:
        self.calls: list[str] = []
        self.honour_until = honour_until

    @property
    def name(self) -> str:
        return f"mcp:{SERVER}"

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(name=self.name, description="fake street")

    def can_read(self, locator: str) -> bool:
        return locator.startswith(f"mcp:{SERVER}/")

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        return []

    def answer(self, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        if tool == "get_journal":
            rows = copy.deepcopy(JOURNAL)
            until = args.get("until")
            if until and self.honour_until:
                rows = [r for r in rows if r["written_at"][:10] <= until]
            return env(tool, {"entries": rows})
        if tool == "get_feature" and args.get("dataset") == "engines-record":
            return env(tool, copy.deepcopy(ENGINE_RECORD))
        if tool == "get_feature" and args.get("dataset") == "runs":
            return runs_for(str(args.get("date")))
        if tool == "get_price_history":
            return env(tool, {"ticker": args.get("ticker"), "bars": copy.deepcopy(BARS)})
        if tool == "get_live_quotes":
            return env(tool, {"FAKEA": {"price": 61.0, "note": PLANT}})
        if tool == "get_glossary":
            return env(tool, {"terms": {"put": "a right to sell"}}, as_of=TODAY)
        raise ConnectorError(f"unknown tool {tool}")

    async def fetch(self, locator: str) -> FetchedItem:
        self.calls.append(locator)
        loc = parse_mcp_locator(locator)
        data = self.answer(loc.tool or "", dict(loc.arguments or {}))
        import json

        return make_item(
            kind=SourceKind.MCP_TOOL,
            locator=locator,
            raw=json.dumps(data),
            title=f"{SERVER}.{loc.tool}",
            as_of=first_moment(data.get("as_of")),
            media_type="application/json",
            data=data,
        )


def call(tool: str, **args: Any) -> str:
    return mcp_locator(SERVER, tool, args or None)


def _reopen_closed_after(data: Json, cutoff: datetime) -> Json:
    """Trades closed after the moment were still open then: move them back and strip what
    happened after entry (an allowlist keeps only entry-time fields)."""
    results = data.get("results", {})
    still_open = []
    closed = []
    for row in results.get("closed", []):
        exit_at = first_moment(row.get("exitDate"))
        if exit_at is not None and exit_at > cutoff:
            still_open.append(row)
        else:
            closed.append(row)
    results["open"] = [*results.get("open", []), *still_open]
    results["closed"] = closed
    return data


ENTRY_FIELDS = ("tradeId", "symbol", "side", "entryDate", "contract", "pop", "reasons")
CLOSED_FIELDS = (*ENTRY_FIELDS, "optionPnlPct", "exitDate", "outcome")

RULES = [
    AsOfRule(
        source=f"mcp:{SERVER}/get_journal",
        provenance=Provenance.REBUILT,
        args=clip_until(),
        transform=chain(
            keep_rows("results.entries", "written_at"),
            only_keys("results.entries", "id", "written_at", "text", "call"),
        ),
        future_keys=frozenset({"by_date"}),
    ),
    AsOfRule(
        source=f"mcp:{SERVER}/get_feature",
        when={"dataset": "engines-record"},
        provenance=Provenance.REBUILT,
        transform=chain(
            keep_rows("results.open", "entryDate"),
            keep_rows("results.closed", "entryDate"),
            _reopen_closed_after,
            only_keys("results.open", *ENTRY_FIELDS),
            only_keys("results.closed", *CLOSED_FIELDS),
        ),
        future_keys=frozenset({"expiry"}),
    ),
    AsOfRule(
        source=f"mcp:{SERVER}/get_feature",
        when={"dataset": "runs"},
        provenance=Provenance.DATED,
        args=clip_day(),
        transform=keep_rows("results.runs", "builtAtIso"),
    ),
    AsOfRule(
        source=f"mcp:{SERVER}/get_price_history",
        provenance=Provenance.REBUILT,
        transform=chain(keep_rows("results.bars", "date"), drop_keys("note")),
    ),
    AsOfRule(source=f"mcp:{SERVER}/get_glossary", provenance=Provenance.STATIC),
]
