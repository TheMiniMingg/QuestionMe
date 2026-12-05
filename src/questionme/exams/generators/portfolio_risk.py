"""Exam generators for the portfolio construction and risk management pack (domain 5)."""

from __future__ import annotations

import numpy as np

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import (
    ENGINES,
    defined,
    equity_curve,
    require,
    returns_path,
    tickers,
)


@generator("PR-EX-01")
def same_bet_across_engines(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    names = tickers(rng, rng.randint(5, 7))
    planted = rng.choice(names)
    engines = rng.sample(ENGINES, 4)
    sign = rng.choice([1, -1])
    positions = []
    for i, name in enumerate(names):
        if name == planted:
            for eng in rng.sample(engines, rng.randint(2, 3)):
                positions.append(
                    {
                        "name": f"{name} {eng}",
                        "engine": eng,
                        "underlying": name,
                        "delta_dollars": sign * rng.randint(20, 80) * 100,
                    }
                )
        else:
            positions.append(
                {
                    "name": f"{name} {engines[i % 4]}",
                    "engine": engines[i % 4],
                    "underlying": name,
                    "delta_dollars": rng.choice([1, -1]) * rng.randint(10, 90) * 100,
                }
            )
    rng.shuffle(positions)
    equity = rng.randint(50, 200) * 1000
    out = ctx.calc("portfolio.book_exposure", {"positions": positions, "equity": equity})
    require(out["same_bet_underlyings"] == 1, "exactly one doubled-up name")
    row = next(r for r in out["by_underlying"] if r["underlying"] == planted)
    return ItemDraft(
        prompt=(
            "Each engine in this book stays inside its own per-name limit. Review the book as "
            "a whole: which underlying is held in the same direction by more than one engine, "
            "and what share of the book's absolute dollar delta (summing each underlying's "
            "net delta, in absolute value) does that underlying make up?"
        ),
        data={"equity": equity, "positions": positions},
        answers=[
            choice(
                "same_bet_underlying",
                planted,
                names,
                describe="the ticker held the same way by two or more engines",
            ),
            number(
                "share_of_book",
                row["share_of_abs_delta"],
                rel_tol=0.02,
                describe="its share of the book's absolute net delta, as a decimal",
            ),
        ],
    )


@generator("PR-EX-02")
def leveraged_etf_hold(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    lev = rng.choice([2, 3, -1, -2, -3])
    # 10-20 days: a product of that many daily factors is hand work.
    n = rng.randint(10, 20)
    r = returns_path(rng, n, rng.uniform(0.012, 0.03), rng.uniform(-0.002, 0.002), places=4)
    out = ctx.calc("portfolio.leveraged_etf_decay", {"underlying_returns": r, "leverage": lev})
    fund = float(out["fund_return"])
    require(fund > -1, "fund not wiped out")
    # The fund must miss or beat leverage x the index by twice fund_return's tolerance
    # (2% relative, 0.002 absolute): then leverage x the index fails that key, and a fund
    # return inside its tolerance cannot flip the below-expectation call.
    require(
        abs(float(out["decay_vs_target"])) > max(0.04 * abs(fund), 0.004),
        "fund too close to leverage x index",
    )
    return ItemDraft(
        prompt=(
            f"A trader holds a daily-reset {lev}x exchange-traded fund for {n} trading days, "
            f"expecting it to return {lev} times the index over the hold. Ignore fees. Given "
            "the index's daily returns, what does the fund actually return over the hold, and "
            "did it come in below the trader's expectation?"
        ),
        data={"leverage": lev, "index_daily_returns": r},
        answers=[
            number(
                "fund_return",
                out["fund_return"],
                rel_tol=0.02,
                abs_tol=0.002,
                describe="the fund's total return over the hold, as a decimal",
            ),
            flag(
                "below_expectation",
                out["decay_vs_target"] < 0,
                describe=f"true if the fund returned less than {lev} x the index's total return",
            ),
        ],
    )


@generator("PR-EX-03")
def risk_not_capital(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(3, 4)
    names = tickers(rng, n)
    weights = [1.0]
    while max(weights) > 0.5:  # the prompt says no position exceeds half the capital
        raw = [rng.uniform(0.1, 1.0) for _ in range(n)]
        weights = [round(x / sum(raw), 3) for x in raw]
    vols = [round(rng.uniform(0.1, 0.7), 2) for _ in range(n)]
    loadings = np.array([rng.uniform(0.0, 0.9) for _ in range(n)])
    corr = np.outer(loadings, loadings)
    np.fill_diagonal(corr, 1.0)
    corr = np.round(corr, 2)
    cov = (np.outer(vols, vols) * corr).round(6).tolist()
    out = ctx.calc(
        "portfolio.risk_contribution", {"weights": weights, "covariance": cov, "names": names}
    )
    shares = sorted((r["risk_share"] for r in out["rows"]), reverse=True)
    require(shares[0] - shares[1] > 0.03, "a clear largest contributor")
    return ItemDraft(
        prompt=(
            "A portfolio is reported as well spread because no position exceeds half the "
            "capital. Using the weights, annual volatilities and correlations below, which "
            "position contributes most to the portfolio's volatility, and what share of the "
            "portfolio's volatility does it contribute?"
        ),
        data={
            "names": names,
            "weights": weights,
            "annual_volatility": vols,
            "correlation": corr.tolist(),
        },
        answers=[
            choice("largest_risk", out["max_risk_name"], names, describe="the position"),
            number(
                "risk_share",
                out["max_risk_share"],
                rel_tol=0.02,
                describe="its share of portfolio volatility (Euler contribution), as a decimal",
            ),
        ],
    )


@generator("PR-EX-04")
def drawdown_limit(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(60, 120)
    r = returns_path(rng, n, rng.uniform(0.006, 0.015), 0.0006)
    start = rng.randint(10, n // 2 - 5)
    end = start + rng.randint(8, 25)
    for i in range(start, end):
        r[i] = round(r[i] - rng.uniform(0.002, 0.012), 5)
    # Mostly the account recovers to new highs after the slump, so the overall high comes
    # after the low and (highest - lowest) / highest is not the drawdown: the order of the
    # peak and the trough matters.
    recovers = rng.random() < 0.75
    if recovers:
        for i in range(end, n):
            r[i] = round(r[i] + rng.uniform(0.002, 0.006), 5)
    equity = equity_curve(r)
    out = ctx.calc("risk.drawdown", {"values": equity, "kind": "equity"})
    dd = out["max_drawdown"]
    # A limit below the drawdown about half the time, so the stop triggers in about half
    # the items.
    hit = rng.random() < 0.5
    limit = round(float(dd) * (rng.uniform(0.55, 0.9) if hit else rng.uniform(1.1, 1.8)), 2)
    require(0.04 <= limit <= 0.4, "limit out of range")
    require(abs(dd - limit) > 0.01, "not on the boundary")
    if recovers:
        hi, lo = max(equity), min(equity)
        require(abs((hi - lo) / hi - float(dd)) > 0.1 * float(dd), "order-blind range matches")
    return ItemDraft(
        prompt=(
            f"A strategy will stop trading if it ever falls {limit:.0%} below its peak. Replay "
            "the account's history at today's sizing (the equity curve below): what was the "
            "largest peak-to-trough fall, and would the stop have triggered?"
        ),
        data={"drawdown_limit": limit, "equity": equity},
        answers=[
            number(
                "max_drawdown",
                dd,
                rel_tol=0.01,
                describe="largest peak-to-trough fall as a positive decimal (0.2 = 20%)",
            ),
            flag("limit_hit", dd >= limit, describe="true if the stop would have triggered"),
        ],
    )


@generator("PR-EX-05")
def kelly_uncertain_edge(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    b = round(rng.uniform(0.8, 2.5), 2)
    p = round(rng.uniform(0.42, 0.66), 3)
    require(p * b - (1 - p) > 0.03, "has an edge at the point estimate")
    # Bounds 0.05-0.22 below the estimate (a test of roughly 15-300 trades): with 0.03-0.15
    # the edge survived at the bound in four items of five, so "yes" was a safe guess; now
    # about three in five.
    lower = round(p - rng.uniform(0.05, 0.22), 3)
    out = ctx.calc(
        "optimize.kelly_fraction",
        {
            "mode": "binary",
            "win_probability": p,
            "payoff_ratio": b,
            "win_probability_lower": lower,
            "fraction_of_kelly": 1.0,
        },
    )
    low = defined(out["kelly_at_lower_bound"], "a Kelly fraction at the lower bound")
    require(abs(low) > 0.005, "lower bound not on the edge")
    return ItemDraft(
        prompt=(
            f"A setup wins {p:.1%} of the time in testing (lower 95% bound {lower:.1%}) and "
            f"pays {b} per 1 risked when it wins, losing the stake otherwise. What fraction of "
            "capital does full Kelly bet at the point estimate and at the lower bound, and is "
            "there still an edge at the lower bound?"
        ),
        data={"win_probability": p, "win_probability_lower": lower, "payoff_ratio": b},
        answers=[
            number(
                "kelly_point",
                out["full_kelly"],
                rel_tol=0.02,
                abs_tol=0.003,
                describe="full Kelly fraction at the point estimate, as a decimal",
            ),
            number(
                "kelly_lower",
                low,
                rel_tol=0.02,
                abs_tol=0.003,
                describe="full Kelly fraction at the lower bound (negative if no edge)",
            ),
            flag("edge_at_lower_bound", low > 0, describe="true if Kelly is positive there"),
        ],
    )


@generator("PR-EX-06")
def book_decay(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    names = tickers(rng, rng.randint(4, 7))
    positions = []
    for name in names:
        long = rng.random() < 0.75
        positions.append(
            {
                "name": f"{name} {'long' if long else 'short'} options",
                "engine": rng.choice(ENGINES),
                "underlying": name,
                "delta_dollars": rng.randint(-50, 50) * 100,
                "theta_per_day": (-1 if long else 1) * rng.randint(5, 120),
            }
        )
    equity = rng.randint(20, 150) * 1000
    limit = round(rng.uniform(0.0008, 0.004), 4)
    out = ctx.calc("portfolio.book_exposure", {"positions": positions, "equity": equity})
    decay = out["book_decay_share_per_day"]
    require(decay > 0, "the book pays decay")
    require(abs(decay - limit) > 0.0001, "not on the boundary")
    return ItemDraft(
        prompt=(
            "Each option position below looks cheap to hold on its own. Theta is in dollars "
            "per day (negative = the position loses value each day). How much does the whole "
            f"book pay in time decay per day as a share of equity, and is that above the "
            f"{limit:.2%} a day the trader set as the most the book should pay?"
        ),
        data={"equity": equity, "positions": positions},
        answers=[
            number(
                "decay_per_day",
                decay,
                rel_tol=0.01,
                abs_tol=0.00001,
                describe="net daily decay paid as a share of equity, decimal (0 if it collects)",
            ),
            flag("over_limit", decay > limit, describe="true if above the limit"),
        ],
    )
