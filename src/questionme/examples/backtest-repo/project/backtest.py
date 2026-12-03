"""Quality momentum on the ZZ universe: monthly rebalance into the top names.

Score = price momentum over ``lookback`` months + the latest year-on-year EPS growth.
Hold the ``top_n`` best scores, equal weight, for the next month.

    python backtest.py
"""

from __future__ import annotations

import csv
import json
import math
import statistics
from pathlib import Path


def load_params(root: Path) -> dict[str, int]:
    return json.loads((root / "params.json").read_text())


def load_prices(root: Path) -> dict[str, dict[str, float]]:
    """month_end -> ticker -> close."""
    out: dict[str, dict[str, float]] = {}
    with (root / "data" / "prices.csv").open() as fh:
        for row in csv.DictReader(fh):
            out.setdefault(row["month_end"], {})[row["ticker"]] = float(row["close"])
    return out


def load_fundamentals(root: Path) -> dict[str, list[tuple[str, float]]]:
    """ticker -> [(period_end, eps_growth_yoy)], oldest first."""
    out: dict[str, list[tuple[str, float]]] = {}
    with (root / "data" / "fundamentals.csv").open() as fh:
        for row in csv.DictReader(fh):
            growth = float(row["eps_growth_yoy"] or 0)
            out.setdefault(row["ticker"], []).append((row["period_end"], growth))
    for rows in out.values():
        rows.sort()
    return out


def latest_growth(fundamentals: list[tuple[str, float]], month_end: str) -> float:
    """The most recent quarter's EPS growth as of ``month_end``."""
    latest = 0.0
    for period_end, growth in fundamentals:
        if period_end <= month_end:
            latest = growth
    return latest


def run(root: Path, params: dict[str, int]) -> dict[str, float]:
    prices = load_prices(root)
    fundamentals = load_fundamentals(root)
    months = sorted(prices)
    lookback, top_n = params["lookback"], params["top_n"]
    returns: list[float] = []
    for i in range(lookback, len(months) - 1):
        now, then, nxt = months[i], months[i - lookback], months[i + 1]
        scores = {
            t: math.log(prices[now][t] / prices[then][t])
            + latest_growth(fundamentals.get(t, []), now)
            for t in prices[now]
        }
        picks = sorted(scores, key=scores.__getitem__, reverse=True)[:top_n]
        returns.append(statistics.fmean(prices[nxt][t] / prices[now][t] - 1 for t in picks))
    return summarise(returns)


def summarise(returns: list[float]) -> dict[str, float]:
    growth, peak, worst = 1.0, 1.0, 0.0
    for r in returns:
        growth *= 1 + r
        peak = max(peak, growth)
        worst = min(worst, growth / peak - 1)
    years = len(returns) / 12
    return {
        "annual_return": growth ** (1 / years) - 1,
        "sharpe": statistics.fmean(returns) / statistics.stdev(returns) * math.sqrt(12),
        "max_drawdown": worst,
        "months": len(returns),
    }


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    stats = run(here, load_params(here))
    for key, value in stats.items():
        print(f"{key}: {value:.4f}")
