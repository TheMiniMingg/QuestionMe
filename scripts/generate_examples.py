"""Regenerate the fake data in the three example projects.

    uv run python scripts/generate_examples.py          # rewrite the data files
    uv run python scripts/generate_examples.py --check  # fail if they are out of date

Everything is made up: the tickers (DEMO and ZZ...), prices, fundamentals, trades and the
company in the thesis. Each example has issues planted on purpose; they are listed in the
example's ``example.toml`` (outside ``project/``, so a review never reads the answer key).
The data is seeded, so this script always writes the same bytes.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import math
import random
import runpy
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "src" / "questionme" / "examples"


def _csv(header: list[str], rows: list[list[object]]) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return out.getvalue()


def _business_days(start: date, n: int) -> list[date]:
    days: list[date] = []
    d = start
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return days


# --- trade journal ----------------------------------------------------------------------

JOURNAL_TICKERS = ["DEMO", "ZZQM", "ZZAB", "ZZCD"]
EXIT_PLANS = [
    "stop 4% {against} entry; target 8% {toward}; out after 10 trading days",
    "stop past the 20-day {extreme}; target the prior {target}",
    "stop 5% {against} entry; out if no follow-through in 5 days",
    "stop 3% {against} entry; trail at 3% once 5% in profit",
]


def _exit_plan(rng: random.Random, side: str) -> str:
    plan = EXIT_PLANS[rng.randrange(len(EXIT_PLANS))]
    if side == "long":
        return plan.format(against="below", toward="higher", extreme="low", target="high")
    return plan.format(against="above", toward="lower", extreme="high", target="low")


OVERRIDE_NOTES_AFTER_LOSS = [
    "rule said skip but the setup looked too good to pass up",
    "wanted to win back the last one; signal was close enough",
    "skipped signal felt wrong, took it anyway",
    "rule said skip; I had a feeling about this one",
]
NOTES = [
    "clean breakout on volume",
    "pullback to the 20-day average",
    "signal fired at the open",
    "earnings drift setup",
    "relative strength vs sector",
]


def trade_journal() -> dict[str, str]:
    rng = random.Random(1401)  # noqa: S311 - seeded fake data, not security
    n = 48
    days = _business_days(date(2025, 1, 6), 5 * n + 5)
    # Planted: overrides cluster after losses (FIN-OP-001), overrides lose (FIN-OP-003),
    # stated odds run hot (FIN-OP-011), some entries have no exit plan (FIN-OP-007) and a
    # few were edited after the trade closed (FIN-OP-006).
    no_exit_plan = {5, 13, 22, 30, 37, 44}
    edited_after = {9, 26, 41}
    rows: list[list[object]] = []
    prev_won: bool | None = None
    after_loss_seen = 0
    for i in range(n):
        ticker = JOURNAL_TICKERS[rng.randrange(len(JOURNAL_TICKERS))]
        side = "long" if rng.random() < 0.8 else "short"
        after_loss = prev_won is False
        override = False
        if after_loss:
            after_loss_seen += 1
            override = after_loss_seen % 2 == 1
        elif prev_won is True:
            override = i in {17, 35}
        # Overrides win a quarter of the time; rule trades a little under half.
        won = rng.random() < (0.25 if override else 0.52)
        stated = rng.choice([0.6, 0.65, 0.7, 0.75, 0.8])
        entry = round(rng.uniform(20, 120), 2)
        qty = rng.choice([50, 100, 150, 200])
        move = rng.uniform(0.015, 0.06) if won else -rng.uniform(0.01, 0.05)
        exit_price = round(entry * (1 + move) if side == "long" else entry * (1 - move), 2)
        pnl = round((exit_price - entry) * qty * (1 if side == "long" else -1), 2)
        open_day, close_day = days[5 * i], days[5 * i + rng.randint(1, 4)]
        open_dt = datetime.combine(open_day, datetime.min.time()) + timedelta(hours=9, minutes=41)
        close_dt = datetime.combine(close_day, datetime.min.time()) + timedelta(
            hours=15, minutes=31
        )
        written = open_dt + timedelta(minutes=rng.randint(3, 40))
        edited = ""
        if i in edited_after:
            edited = (close_dt + timedelta(days=1, hours=2)).isoformat(timespec="minutes")
        note = (
            OVERRIDE_NOTES_AFTER_LOSS[after_loss_seen % len(OVERRIDE_NOTES_AFTER_LOSS)]
            if override and after_loss
            else ("rule said skip; strong tape" if override else rng.choice(NOTES))
        )
        if i in edited_after:
            note += "; updated reasoning after the move"
        rows.append(
            [
                f"T{i + 1:03d}",
                ticker,
                side,
                open_dt.isoformat(timespec="minutes"),
                close_dt.isoformat(timespec="minutes"),
                written.isoformat(timespec="minutes"),
                edited,
                "skip" if override else f"enter_{side}",
                "no" if override else "yes",
                stated,
                "" if i in no_exit_plan else _exit_plan(rng, side),
                entry,
                exit_price,
                qty,
                pnl,
                note,
            ]
        )
        prev_won = pnl > 0
    header = [
        "trade_id",
        "ticker",
        "side",
        "opened_at",
        "closed_at",
        "written_at",
        "edited_at",
        "rule_signal",
        "followed_rule",
        "stated_probability",
        "exit_plan",
        "entry_price",
        "exit_price",
        "quantity",
        "pnl_usd",
        "note",
    ]
    return {"project/journal.csv": _csv(header, rows)}


# --- backtest repo ----------------------------------------------------------------------

BT_TICKERS = ["ZZAA", "ZZBB", "ZZCC", "ZZDD", "ZZEE", "ZZFF", "ZZGG", "ZZHH"]


def _month_ends(first: date, n: int) -> list[date]:
    out: list[date] = []
    y, m = first.year, first.month
    for _ in range(n):
        nxt = date(y + (m == 12), m % 12 + 1, 1)
        out.append(nxt - timedelta(days=1))
        y, m = nxt.year, nxt.month
    return out


def backtest_repo() -> dict[str, str]:
    rng = random.Random(1402)  # noqa: S311 - seeded fake data, not security
    months = _month_ends(date(2019, 1, 1), 72)
    quarter_ends = [d for d in months if d.month in (3, 6, 9, 12)]
    fundamentals: list[list[object]] = []
    # Earnings surprise moves the price in the month the results are filed, so a backtest
    # that joins on period end (not filing time) trades on news before it was public.
    filing_bump: dict[tuple[str, date], float] = {}
    missing = {
        ("ZZCC", date(2023, 6, 30)),
        ("ZZFF", date(2024, 3, 31)),
        ("ZZHH", date(2024, 9, 30)),
    }
    for t in BT_TICKERS:
        for q in quarter_ends:
            growth = rng.gauss(0.04, 0.10)
            filed = q + timedelta(days=rng.randint(26, 48))
            filed_month = _month_ends(date(filed.year, filed.month, 1), 1)[0]
            filing_bump[(t, filed_month)] = filing_bump.get((t, filed_month), 0.0) + 0.9 * growth
            value = "" if (t, q) in missing else f"{growth:.4f}"
            fundamentals.append([t, q.isoformat(), filed.isoformat(), value])
    prices: list[list[object]] = []
    for t in BT_TICKERS:
        px = rng.uniform(25, 90)
        drift = rng.uniform(-0.002, 0.006)
        for m in months:
            r = drift + rng.gauss(0, 0.075) + filing_bump.get((t, m), 0.0)
            px = max(1.0, px * math.exp(r))
            prices.append([m.isoformat(), t, f"{px:.2f}"])
    return {
        "project/data/prices.csv": _csv(["month_end", "ticker", "close"], prices),
        "project/data/fundamentals.csv": _csv(
            ["ticker", "period_end", "filed_at", "eps_growth_yoy"], fundamentals
        ),
    }


# --- thesis -------------------------------------------------------------------------------


def thesis() -> dict[str, str]:
    rng = random.Random(1403)  # noqa: S311 - seeded fake data, not security
    quarters = [
        "2023Q3",
        "2023Q4",
        "2024Q1",
        "2024Q2",
        "2024Q3",
        "2024Q4",
        "2025Q1",
        "2025Q2",
        "2025Q3",
    ]
    # Planted (FIN-CR-003): the thesis says margins expanded every quarter; 2025Q2 fell.
    margins = [0.412, 0.418, 0.426, 0.431, 0.437, 0.444, 0.452, 0.433, 0.447]
    revenue = 118.0
    fin_rows: list[list[object]] = []
    for q, gm in zip(quarters, margins, strict=True):
        revenue *= 1 + rng.uniform(0.04, 0.09)
        fin_rows.append([q, f"{revenue:.1f}", f"{gm:.3f}", f"{revenue * gm:.1f}"])
    days = _business_days(date(2025, 1, 2), 252)
    sector, zzqm, zzqs = 100.0, 42.0, 50.0
    px_rows: list[list[object]] = []
    for d in days:
        r = rng.gauss(0.0003, 0.022)  # a volatile sector: about 35% a year
        sector *= 1 + r
        zzqm *= 1 + 1.3 * r + rng.gauss(0.0004, 0.015)
        zzqs *= 1 - 3 * r - 0.0095 / 252  # daily-reset 3x inverse, 0.95% a year in fees
        px_rows.append([d.isoformat(), f"{sector:.2f}", f"{zzqm:.2f}", f"{zzqs:.2f}"])
    return {
        "project/financials.csv": _csv(
            ["quarter", "revenue_musd", "gross_margin", "gross_profit_musd"], fin_rows
        ),
        "project/market/daily_closes.csv": _csv(
            ["date", "zz_sector_index", "ZZQM", "ZZQS"], px_rows
        ),
    }


def backtest_outputs(root: Path) -> dict[Path, str]:
    """params.json and results.md as the repo's author made them: by running its own
    ``tune.py`` and ``backtest.py`` (look-ahead and all) on the data files."""
    project = root / "backtest-repo" / "project"
    sys.path.insert(0, str(project))
    try:
        tune = runpy.run_path(str(project / "tune.py"))
        with contextlib.redirect_stdout(io.StringIO()):
            params = tune["tune"](project)
        stats = tune["run"](project, params)
    finally:
        sys.path.remove(str(project))
        sys.modules.pop("backtest", None)
    results = (
        "# Results\n\n"
        "Quality momentum on the ZZ universe, monthly rebalance, January 2019 to December "
        "2024, parameters from `params.json` (picked by `tune.py`).\n\n"
        "| Measure | Value |\n| --- | --- |\n"
        f"| Annual return | {stats['annual_return']:.1%} |\n"
        f"| Sharpe ratio | {stats['sharpe']:.2f} |\n"
        f"| Max drawdown | {stats['max_drawdown']:.1%} |\n"
        f"| Months | {stats['months']} |\n\n"
        "Trading costs are left out: we rebalance once a month, so they are too small to "
        "matter.\n\n"
        "Next step: go live with the same parameters.\n"
    )
    return {
        project / "params.json": json.dumps(params, indent=2) + "\n",
        project / "results.md": results,
    }


def generate() -> dict[Path, str]:
    files: dict[Path, str] = {}
    for name, make in (
        ("trade-journal", trade_journal),
        ("backtest-repo", backtest_repo),
        ("thesis", thesis),
    ):
        for rel, text in make().items():
            files[ROOT / name / rel] = text
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if files are out of date")
    args = parser.parse_args()
    files = generate()
    stale = [p for p, text in files.items() if not p.exists() or p.read_text() != text]
    if args.check:
        # params.json and results.md come from the data files, so they are checked after.
        if not stale:
            outputs = backtest_outputs(ROOT)
            stale = [p for p, text in outputs.items() if not p.exists() or p.read_text() != text]
        for p in stale:
            print(f"out of date: {p.relative_to(ROOT)}")
        return 1 if stale else 0
    for p, text in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    outputs = backtest_outputs(ROOT)
    for p, text in outputs.items():
        p.write_text(text)
    print(f"wrote {len(files) + len(outputs)} files under {ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
