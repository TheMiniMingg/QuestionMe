"""Generated data for question-format tests. Nothing here is real market data."""

from __future__ import annotations

import math
from datetime import UTC, date, datetime, timedelta
from typing import Any

from questionme.connectors.base import FetchedItem
from questionme.present.data import DataSources
from questionme.sandbox.base import CalcResult, CodeOrigin
from questionme.schemas import (
    Evidence,
    EvidenceStatus,
    SourceKind,
    SourceRef,
    Verification,
    VerificationMethod,
)

TARGET_ID = "tgt_" + "ab" * 16


def _closes(n: int = 120) -> list[dict[str, Any]]:
    start = date(2026, 6, 1)
    rows = []
    price = 100.0
    for i in range(n):
        price = round(price * (1 + 0.012 * math.sin(i / 6) - 0.002), 2)
        rows.append({"date": (start + timedelta(days=i)).isoformat(), "close": price})
    return rows


CLOSES = _closes()
FILLS = [
    {
        "id": "f1",
        "symbol": "FAKE",
        "model_price": 2.10,
        "fill_price": 2.12,
        "filled_at": "2026-11-02",
    },
    {
        "id": "f2",
        "symbol": "FAKE",
        "model_price": 1.45,
        "fill_price": 1.71,
        "filled_at": "2026-11-05",
    },
    {
        "id": "f3",
        "symbol": "FAKQ",
        "model_price": 3.30,
        "fill_price": 3.31,
        "filled_at": "2026-11-09",
    },
]
EVENTS = [
    {"at": "2026-11-01", "what": "Vendor publishes close"},
    {"at": "2026-11-02", "what": "Tracker decides entry"},
    {"at": "2026-11-03", "what": "Earnings date published"},
    {"at": "2026-11-04", "what": "Fill"},
]
CODE = "\n".join(
    [
        "def signal(rows, today):",
        "    feats = [r for r in rows if r.date <= today]",
        "    earn = lookup_earnings(today)",
        "    if earn.date <= today + 1:",
        "        return None",
        "    return score(feats)",
    ]
)
DIFF = "\n".join(
    [
        "diff --git a/engine.py b/engine.py",
        "@@ -1,3 +1,3 @@",
        " LIMIT = 5",
        "-THRESHOLD = 0.8",
        "+THRESHOLD = 0.5",
    ]
)


def calc(function: str, inputs: dict[str, Any], outputs: dict[str, Any]) -> CalcResult:
    return CalcResult(
        function=function,
        function_version="0.0.1",
        origin=CodeOrigin.TESTED,
        inputs=inputs,
        outputs=outputs,
        ok=True,
        sandboxed=False,
    )


def fetched(locator: str, *, data: Any = None, text: str | None = None) -> FetchedItem:
    src = SourceRef(
        kind=SourceKind.MCP_TOOL, locator=locator, as_of=datetime(2026, 12, 1, tzinfo=UTC)
    )
    return FetchedItem(source=src, data=data, text=text)


def evidence_for(ref: str, method: VerificationMethod) -> Evidence:
    return Evidence(
        id=Evidence.make_id(),
        target_id=TARGET_ID,
        summary=f"fake evidence for {ref}",
        status=EvidenceStatus.UNCHECKED,
        verification=Verification(method=method, check_ref=ref, scope="fake"),
    )


def sources() -> tuple[DataSources, dict[str, str]]:
    """Fake review data and a name -> ref map."""
    equity = calc(
        "backtest.equity_curve",
        {"trades": 14},
        {
            "dates": [r["date"] for r in CLOSES],
            "equity": [r["close"] * 1000 for r in CLOSES],
            "max_drawdown": -0.183,
            "sharpe_ratio": 2.71,
        },
    )
    bs = calc(
        "options.black_scholes",
        {"spot": 100.0, "strike": 105.0, "vol": 0.32, "rate": 0.04, "t_years": 0.25},
        {
            "price": 4.88,
            "delta": 0.41,
            "pl_grid": [[-120.0, -60.0, 15.0], [-80.0, 10.0, 95.0], [-20.0, 70.0, 180.0]],
            "grid_prices": [95, 100, 105],
            "grid_dates": ["2026-12-05", "2026-12-12", "2026-12-19"],
        },
    )
    calcs = {equity.ref: equity, bs.ref: bs}
    items = {
        "tool:0193aa01": fetched("mcp:fakestreet/history/FAKE", data={"history": CLOSES}),
        "tool:0193aa02": fetched("mcp:fakestreet/fills", data={"fills": FILLS}),
        "tool:0193aa03": fetched("mcp:fakestreet/events", data={"events": EVENTS}),
        "tool:0193aa04": fetched("git:fake/engine@abc:signal.py", text=CODE),
        "tool:0193aa05": fetched("github:fake/engine#7.diff", text=DIFF),
        "tool:0193aa06": fetched(
            "mcp:fakestreet/runs",
            data={
                "backtest": {"win_rate": 0.62, "avg_return": 0.08, "trades": 40},
                "live": {"win_rate": 0.33, "avg_return": -0.18, "trades": 12},
            },
        ),
    }
    evidence = [evidence_for(r, VerificationMethod.SANDBOX) for r in calcs] + [
        evidence_for(r, VerificationMethod.TOOL) for r in items
    ]
    refs = {
        "equity": equity.ref,
        "bs": bs.ref,
        "history": "tool:0193aa01",
        "fills": "tool:0193aa02",
        "events": "tool:0193aa03",
        "code": "tool:0193aa04",
        "diff": "tool:0193aa05",
        "runs": "tool:0193aa06",
        "evidence": evidence[0].id,
    }
    return DataSources(calcs=calcs, fetched=items, evidence=evidence), refs


def requests(refs: dict[str, str]) -> dict[str, dict[str, Any]]:
    """One valid request per built-in format."""
    return {
        "chart": {
            "chart": "line",
            "y_label": "close",
            "series": [
                {
                    "name": "FAKE close",
                    "ref": refs["history"],
                    "x": "data.history[*].date",
                    "y": "data.history[*].close",
                }
            ],
            "marks": [
                {"kind": "point", "label": "entry day", "x": "2026-08-15"},
                {
                    "kind": "range",
                    "label": "drawdown window",
                    "x": "2026-09-01",
                    "x_end": "2026-09-20",
                },
            ],
        },
        "table": {
            "ref": refs["fills"],
            "path": "data.fills",
            "highlight": [{"where": {"id": "f2"}, "column": "fill_price"}],
        },
        "comparison": {
            "left": {"label": "Backtest", "ref": refs["runs"], "path": "data.backtest"},
            "right": {"label": "Live", "ref": refs["runs"], "path": "data.live"},
        },
        "timeline": {
            "ref": refs["events"],
            "path": "data.events",
            "at": "at",
            "label": "what",
            "mark": ["2026-11-02", "2026-11-03"],
        },
        "diagram": {
            "nodes": [
                {"id": "vendor", "label": "Price vendor", "kind": "system"},
                {"id": "feats", "label": "Feature build", "kind": "step"},
                {"id": "earn", "label": "Earnings calendar", "kind": "data"},
                {"id": "signal", "label": "Entry signal", "kind": "decision"},
            ],
            "edges": [
                {"from": "vendor", "to": "feats", "label": "closes"},
                {"from": "earn", "to": "signal", "label": "dates"},
                {"from": "feats", "to": "signal"},
            ],
            "highlight": ["earn->signal"],
            "evidence_ids": [refs["evidence"]],
        },
        "worked_example": {
            "ref": refs["bs"],
            "outputs": ["price", "delta"],
            "mark": ["delta"],
            "grid": {
                "path": "outputs.pl_grid",
                "rows": "outputs.grid_prices",
                "columns": "outputs.grid_dates",
                "row_label": "price",
                "column_label": "date",
                "mark": [{"row": 1, "col": 1}],
            },
        },
        "code": {"ref": refs["code"], "start": 1, "end": 6, "mark": [4]},
    }
