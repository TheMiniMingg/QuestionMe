"""Exam generators for the backtesting pack (BT-EX-01 to BT-EX-05)."""

from __future__ import annotations

import math
from datetime import UTC, date, datetime, timedelta
from itertools import combinations

import numpy as np

from questionme.exams import GenContext, ItemDraft, flag, generator, number, pick
from questionme.exams.generators._common import defined, require, returns_path, tickers

from ._shared import retry


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _hm(t: datetime) -> str:
    """ISO 8601 to the minute (every timeline time is on a whole minute)."""
    return t.strftime("%Y-%m-%dT%H:%MZ")


@generator("BT-EX-01")
def look_ahead(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    inputs = ["close", "quarterly_eps", "cpi_print", "short_interest"]
    leak = rng.choice(inputs[1:]) if rng.random() < 0.8 else None
    lags = {
        "quarterly_eps": rng.randint(20, 45),
        "cpi_print": rng.randint(10, 16),
        "short_interest": rng.randint(7, 11),
    }
    start = datetime(rng.randint(2015, 2022), rng.randint(1, 12), 1, tzinfo=UTC)
    uses: list[dict[str, str]] = []
    timeline: dict[str, dict[str, list[str]]] = {}
    for k in range(rng.randint(5, 8)):
        decision = start + timedelta(days=30 * k + rng.randint(0, 5), hours=15)
        # Decisions run on weekdays, and the close they use is the session before (a
        # Monday uses Friday's close).
        while decision.weekday() >= 5:
            decision += timedelta(days=1)
        close_at = decision.replace(hour=21) - timedelta(days=1)
        while close_at.weekday() >= 5:
            close_at -= timedelta(days=1)
        uses.append(
            {"input": "close", "decision_time": _iso(decision), "available_at": _iso(close_at)}
        )
        # One compact row per decision time: each input's [period end, publication time].
        row = {"close": [close_at.date().isoformat(), _hm(close_at)]}
        for name in inputs[1:]:
            period_end = decision - timedelta(
                days=rng.randint(1, 5) if name == leak else lags[name] + rng.randint(2, 20)
            )
            period_end = period_end.replace(hour=0)
            published = period_end + timedelta(days=lags[name])
            uses.append(
                {"input": name, "decision_time": _iso(decision), "available_at": _iso(published)}
            )
            row[name] = [period_end.date().isoformat(), _hm(published)]
        timeline[_hm(decision)] = row
    out = ctx.calc("backtest.availability_timing_test", {"uses": uses})
    require(list(out["leaking_inputs"]) == ([leak] if leak else []), "leak not isolated")
    if leak:
        row_out = next(r for r in out["inputs"] if r["input"] == leak)
        lead = defined(row_out["max_lead_seconds"], "no lead")
    else:
        # Nothing leaks, so no value runs ahead of its publication: the largest lead is 0,
        # which here is the calculation's violation count. The key is always asked, so its
        # presence says nothing about whether an input leaks.
        lead = out["total_violations"]
        require(float(lead) == 0, "violations without a leaking input")
    return ItemDraft(
        prompt=(
            "A monthly backtest joins each input on its period end. For every decision time "
            "the timeline gives, for each input, [the period end of the value it supplied, when "
            "that value was actually published] (all times UTC; the close is the previous "
            "session's). Find any input used before it was published, count the decisions "
            "that used an unpublished value, and give the largest gap, in seconds, by which a "
            "decision ran ahead of the publication of a value it used (0 if none did)."
        ),
        data={"timeline": timeline},
        answers=[
            pick(
                "leaking_inputs",
                [leak] if leak else [],
                inputs,
                describe="inputs used before they were published",
            ),
            number(
                "violations",
                out["total_violations"],
                abs_tol=0.5,
                describe="decisions that used an unpublished value",
            ),
            number(
                "max_lead_seconds",
                lead,
                rel_tol=0.001,
                abs_tol=60,
                describe=(
                    "largest gap between a decision and the later publication of a value it "
                    "used, in seconds (0 if nothing was used before publication)"
                ),
            ),
        ],
    )


@generator("BT-EX-02")
def survivorship(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(15, 30)
    syms = tickers(rng, n)
    start, end = date(2018, 1, 1), date(2023, 12, 31)
    members, final = [], []
    for s in syms:
        r = rng.random()
        if r < 0.25:
            exit_day = start + timedelta(days=rng.randint(200, 1800))
            members.append(
                {
                    "symbol": s,
                    "start": start.isoformat(),
                    "end": exit_day.isoformat(),
                    "period_return": round(rng.uniform(-0.95, -0.3), 3),
                }
            )
        elif r < 0.35:
            join = start + timedelta(days=rng.randint(100, 1500))
            members.append(
                {
                    "symbol": s,
                    "start": join.isoformat(),
                    "period_return": round(rng.uniform(0.2, 1.5), 3),
                }
            )
            final.append(s)
        else:
            members.append(
                {
                    "symbol": s,
                    "start": start.isoformat(),
                    "period_return": round(rng.uniform(-0.3, 1.2), 3),
                }
            )
            final.append(s)
    out = ctx.calc(
        "backtest.universe_rebuild",
        {
            "membership": members,
            "study_universe": final,
            "study_start": start.isoformat(),
            "study_end": end.isoformat(),
        },
    )
    require(int(out["missing_that_exited"]) >= 2, "too few delistings")
    bias = defined(out["return_bias"], "no bias")
    return ItemDraft(
        prompt=(
            f"A study of 2018 to 2023 used today's index members ({len(final)} names). The "
            "membership history lists every name that was in the index during the window, with "
            "entry and exit dates and its return while a member (delisting returns included). "
            "Rebuild the point-in-time universe (every name that was a member at any time in "
            "the window, with the return it earned while a member) and compare it with the "
            "study's."
        ),
        data={"membership": members, "study_universe": final},
        answers=[
            pick(
                "missing_from_study",
                list(out["missing_from_study"]),
                syms,
                describe="start-date members the study left out",
            ),
            pick(
                "not_members_at_start",
                list(out["not_members_at_start"]),
                syms,
                describe="study names that were not members at the start",
            ),
            number(
                "return_bias",
                bias,
                rel_tol=0.02,
                abs_tol=0.002,
                describe=(
                    "study mean return minus the point-in-time universe's mean return, as a decimal"
                ),
            ),
        ],
    )


@generator("BT-EX-03")
def holdout(ctx: GenContext) -> ItemDraft:
    rng, nrng = ctx.rng, ctx.np_rng
    blocks = 6
    t = rng.choice([240, 300, 360])  # six equal blocks of days
    n_cfg = rng.choice([4, 5])
    rets = nrng.normal(0.0, 0.01, (t, n_cfg))
    if rng.random() < 0.5:
        rets[:, rng.randrange(n_cfg)] += 0.0012  # one setting has a real edge
    mat = [[round(float(v), 6) for v in row] for row in rets]
    pbo = ctx.calc(
        "backtest.probability_of_backtest_overfitting",
        {"returns": mat, "partitions": blocks, "metric": "sharpe"},
    )
    p = float(pbo["probability_of_overfitting"])
    require(abs(p - 0.5) > 0.1, "PBO too close to a coin flip")
    # Each setting's daily Sharpe ratio on every 3-block half, cut exactly as the CSCV
    # calculation cuts it (consecutive equal blocks, sample sd with ddof 1). Listing the
    # halves as complementary pairs leaves the CSCV logic, not 1,000 rows of arithmetic.
    m = np.asarray(mat)
    cuts = np.array_split(np.arange(t), blocks)

    def sharpe(half: tuple[int, ...]) -> list[float]:
        x = m[np.concatenate([cuts[k] for k in half])]
        return [round(float(v), 4) for v in x.mean(axis=0) / x.std(axis=0, ddof=1)]

    pairs = []
    for half in combinations(range(blocks), blocks // 2):
        if 0 not in half:
            continue
        other = tuple(k for k in range(blocks) if k not in half)
        pairs.append(
            {
                "half_a": {"blocks": list(half), "sharpe": sharpe(half)},
                "half_b": {"blocks": list(other), "sharpe": sharpe(other)},
            }
        )
    overfit = 0
    for pair in pairs:
        for ins, oos in (("half_a", "half_b"), ("half_b", "half_a")):
            s_in, s_out = pair[ins]["sharpe"], pair[oos]["sharpe"]
            # Shown to 4 places: keep every half's values clearly apart so rounding
            # cannot reorder them.
            gaps = [abs(a - b) for a, b in combinations(s_in, 2)]
            require(min(gaps) >= 0.0005, "two Sharpe ratios too close to rank")
            best = s_in.index(max(s_in))
            rank = 1 + sum(v < s_out[best] for v in s_out)  # 1 = worst out of sample
            overfit += rank <= (n_cfg + 1) / 2
    require(abs(overfit / (2 * len(pairs)) - p) < 1e-9, "shown Sharpe ratios disagree with PBO")
    horizon = rng.choice([5, 10, 20])
    # The holdout ends at least 3 label horizons before the last day, so training days
    # follow it and the after-holdout checks always apply.
    split = rng.randint(t // 2, min(3 * t // 4, t - 40 - 3 * horizon))
    test_len = rng.randint(40, min(80, t - split - 3 * horizon))
    if rng.random() < 0.35:
        purge, embargo = horizon + 1, 2 * horizon + 1
    else:
        purge = rng.choice([0, horizon // 2, horizon + 1])
        embargo = rng.choice([0, horizon + 1])
    train = list(range(0, split - purge)) + list(range(split + test_len + embargo, t))
    test = list(range(split, split + test_len))
    chk = ctx.calc(
        "backtest.purged_split_check",
        {
            "train_indices": train,
            "test_indices": test,
            "label_horizon": horizon,
            "embargo": horizon,
        },
    )
    return ItemDraft(
        prompt=(
            f"A parameter grid of {n_cfg} settings was backtested over {t} days (days 0 to "
            f"{t - 1}). For combinatorially symmetric cross-validation the days are cut into "
            f"{blocks} equal consecutive blocks (0 to {blocks - 1}); every choice of 3 blocks as "
            "the in-sample half, with the other 3 out of sample, is one split (20 splits). The "
            "data lists each setting's daily Sharpe ratio (mean over sample sd, not annualised) "
            "on every 3-block half (settings in the same order in every list), as "
            "complementary pairs; each pair gives two splits. A "
            "split counts as overfit when the setting with the best in-sample Sharpe ranks in "
            "the bottom half out of sample; with an odd number of settings, ranking exactly "
            "at the median also counts as overfit. "
            f"Labels look {horizon} days ahead. The holdout is days "
            f"{split} to {split + test_len - 1}; training uses all the remaining days except the "
            f"{purge} days just before the holdout and the {embargo} days just after it. Check "
            f"the split for label leaks: day i's label spans days i to i+{horizon}, so a "
            f"training day within {horizon} days of a holdout day leaks, and an embargo also "
            f"bars the next {horizon} days after that zone (days {split + test_len + horizon} "
            f"to {split + test_len + 2 * horizon - 1})."
        ),
        data={"sharpe_by_half": pairs},
        answers=[
            number(
                "probability_of_overfitting",
                pbo["probability_of_overfitting"],
                rel_tol=0.05,
                abs_tol=0.03,
                describe="PBO: share of the 20 splits that are overfit, 0 to 1",
            ),
            flag(
                "best_setting_holds_up",
                p < 0.5,
                describe="true if the in-sample best tends to stay above median out of sample",
            ),
            number(
                "label_leaks",
                chk["label_leaks"],
                abs_tol=0.5,
                describe=f"training days within {horizon} days of a holdout day",
            ),
            flag(
                "split_clean",
                bool(chk["clean"]),
                describe="true if no training day leaks or breaks the embargo",
            ),
        ],
    )


@generator("BT-EX-04")
def alpha_vs_beta(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(250, 750)
    names = ["market", "size", "momentum"]
    vol_m = rng.uniform(0.006, 0.012)
    mkt_f = returns_path(rng, n, vol_m, places=5)
    # The size factor moves with the market (correlation 0.3 to 0.6), as it does in real
    # data, so leaving it out (a one-factor CAPM beta) biases the market loading.
    rho, vol_s = rng.uniform(0.3, 0.6), vol_m * rng.uniform(0.6, 1.0)
    size_f = [
        round(rho * vol_s / vol_m * m + math.sqrt(1 - rho * rho) * rng.gauss(0, vol_s), 5)
        for m in mkt_f
    ]
    f = {
        "market": mkt_f,
        "size": size_f,
        "momentum": returns_path(rng, n, rng.uniform(0.004, 0.012), places=5),
    }
    loads = {
        "market": rng.uniform(0.6, 1.4),
        "size": rng.choice([-1, 1]) * rng.uniform(0.25, 0.6),
        "momentum": rng.uniform(-0.3, 0.8),
    }
    alpha = rng.choice([0.0, rng.uniform(0.0004, 0.0012)])
    noise = rng.uniform(0.003, 0.008)
    r = [
        round(alpha + sum(loads[nm] * f[nm][t] for nm in names) + rng.gauss(0, noise), 5)
        for t in range(n)
    ]
    out = ctx.calc(
        "regression.factor_regression", {"returns": r, "factors": f, "errors": "newey_west"}
    )
    at = defined(out["alpha_t"], "no t")
    require(abs(abs(float(at)) - 1.96) > 0.3, "alpha t too close to the cut-off")
    mkt = next(c for c in out["loadings"] if c["name"] == "market")
    lags = math.floor(4 * (n / 100) ** (2 / 9))
    fit = ctx.calc(
        "regression.ols",
        {"y": r, "x": f, "errors": "newey_west", "newey_west_lags": lags},
    )
    se = defined(fit["coefficients"][0]["std_error"], "no standard error")
    # Means and the sample covariance matrix fix the OLS fit exactly, so they replace the
    # n x 4 raw series (several thousand numbers) in the prompt.
    series = {"strategy": r, **f}
    keys = list(series)
    mat = np.array([series[k] for k in keys])
    cov = np.cov(mat, ddof=1)

    def sig(v: float) -> float:
        return float(f"{v:.10g}")

    # A one-factor (market-only) beta must miss the key by well over its tolerance.
    beta_tol = max(0.02 * abs(float(mkt["estimate"])), 0.01)
    capm_beta = cov[0, 1] / cov[1, 1]
    require(abs(capm_beta - float(mkt["estimate"])) > 2.5 * beta_tol, "CAPM beta too close")
    raw = sum(r) / n * 252
    return ItemDraft(
        prompt=(
            f"A strategy earned {raw * 100:.1f}% a year over {n} days and is sold as alpha. "
            "Regress its daily excess returns on the three daily factor returns with an "
            "intercept (OLS). The raw series are summarised by their means and their sample "
            "covariance matrix (divisor n - 1), which fix the OLS fit. The Newey-West standard "
            f"error of the daily intercept is given; it uses {lags} lags, from the rule "
            f"floor(4 (T/100)^(2/9)) with T = {n}. Annualise with 252 days."
        ),
        data={
            "days": n,
            "means": {k: sig(float(v)) for k, v in zip(keys, mat.mean(axis=1), strict=True)},
            "covariance": {
                a: {b: sig(float(cov[i, j])) for j, b in enumerate(keys)}
                for i, a in enumerate(keys)
            },
            "intercept_newey_west_std_error": sig(float(se)),
        },
        answers=[
            number(
                "market_loading",
                mkt["estimate"],
                rel_tol=0.02,
                abs_tol=0.01,
                describe="loading on the market factor",
            ),
            number(
                "alpha_annualised",
                out["alpha_annualised"],
                rel_tol=0.05,
                abs_tol=0.005,
                describe="intercept times 252, as a decimal",
            ),
            flag(
                "alpha_significant",
                abs(float(at)) > 1.96,
                describe="true if |intercept / its Newey-West standard error| exceeds 1.96",
            ),
        ],
    )


@generator("BT-EX-05")
def calm_premium(ctx: GenContext) -> ItemDraft:
    # Half the items have a record that outlasts the stress, half one that it wipes out.
    wiped = ctx.rng.random() < 0.5
    return retry(lambda: _calm_premium(ctx, wiped))


def _calm_premium(ctx: GenContext, wiped: bool) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(50, 300), 2)
    vol = round(rng.uniform(0.15, 0.3), 2)
    t = 30 / 365
    k = round(spot * rng.uniform(0.88, 0.96))
    p = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": k,
            "time_to_expiry": t,
            "rate": 0.04,
            "vol": vol,
            "option_type": "put",
        },
    )
    qty = -rng.randint(2, 10)
    legs = [
        {
            "kind": "put",
            "quantity": qty,
            "strike": k,
            "time_to_expiry": t,
            "vol": vol,
            "entry_price": round(float(p["price"]), 2),
        }
    ]
    path = []
    for _ in range(rng.randint(3, 6)):
        path.append(
            {
                "underlying_return": round(rng.uniform(-0.08, -0.02), 4),
                "vol_change": round(rng.uniform(0.03, 0.12), 3),
                "days": 1,
            }
        )
    stress = {"spot": spot, "legs": legs, "path": path, "rate": 0.04}
    first = ctx.calc("risk.stress_replay", stress)
    # Size the record (one trade a month, 12 to 60 months) to land clearly on the chosen
    # side of the stress loss: each calm trade keeps 60% to 100% of the premium.
    per_trade = -qty * 100 * float(p["price"]) * 0.8
    months = -float(first["worst_pnl"]) / per_trade
    lo, hi = (12, min(60, math.floor(months / 1.15)))
    if not wiped:
        lo, hi = max(12, math.ceil(months * 1.15)), 60
    require(lo <= hi, "no record length lands on the chosen side")
    record = [
        round(-qty * 100 * float(p["price"]) * rng.uniform(0.6, 1.0), 2)
        for _ in range(rng.randint(lo, hi))
    ]
    out = ctx.calc("risk.stress_replay", {**stress, "premium_record": record})
    worst = float(out["worst_pnl"])
    require(abs(-worst - sum(record)) > 0.04 * abs(worst), "stress loss too close to the record")
    require((-worst > sum(record)) is wiped, "record landed on the wrong side")
    return ItemDraft(
        prompt=(
            f"A strategy sells {-qty} one-month puts struck at {k} on a stock at {spot} (IV "
            f"{vol}) each month. Its record of {len(record)} trades has no losing month, and the "
            "pitch calls it steady income. Replay the stress path listed through today's "
            "position (Black-Scholes marks, rate 4%, 100 shares per contract), marking the P/L "
            "after each step against the entry price. The steps build on each other: each "
            "return applies to the price after the step before (returns compound), each vol "
            "change is in absolute volatility points added to the vol after the step before "
            f"(+0.05 takes {vol} to {vol + 0.05:.2f}), and each step's days come off the time "
            "left to expiry (365-day year)."
        ),
        data={"calm_trade_pnl": record, "stress_path": path, "legs": legs},
        answers=[
            number(
                "worst_pnl",
                out["worst_pnl"],
                rel_tol=0.02,
                abs_tol=5,
                describe="worst marked P/L along the path, in dollars (negative for a loss)",
            ),
            flag(
                "stress_wipes_out_record",
                -worst > sum(record),
                describe="true if the stress loss exceeds the whole record's profit",
            ),
        ],
    )
