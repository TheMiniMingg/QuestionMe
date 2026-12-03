"""Exam generators for the market dynamics and regimes pack (MR-EX-01 to MR-EX-06)."""

from __future__ import annotations

import math

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.framework import ExamGenerationError


@generator("MR-EX-01")
def regime_split(ctx: GenContext) -> ItemDraft:
    regimes = ["calm", "volatile", "crisis"]
    params = {
        "calm": (ctx.rng.uniform(0.0003, 0.002), 0.006),
        "volatile": (ctx.rng.uniform(-0.001, 0.003), 0.015),
        "crisis": (ctx.rng.uniform(-0.002, 0.006), 0.03),
    }
    returns: list[float] = []
    labels: list[str] = []
    order = ctx.rng.sample(regimes, 3)  # every regime appears at least once
    while len(returns) < 200:
        lab = order.pop() if order else ctx.rng.choices(regimes, weights=[0.6, 0.3, 0.1])[0]
        mu, sd = params[lab]
        for _ in range(ctx.rng.randint(5, 25)):
            returns.append(round(ctx.rng.gauss(mu, sd), 5))
            labels.append(lab)
    if len(set(labels)) < 3:
        raise ExamGenerationError("a regime is missing; draw again")
    out = ctx.calc("regimes.regime_split", {"returns": returns, "labels": labels})
    if out["top_regime_pnl_share"] is None:
        raise ExamGenerationError("no total profit; draw again")
    by = {r["label"]: r for r in out["regimes"]}
    return ItemDraft(
        prompt=(
            "A strategy's daily returns (on a fixed stake, so they add) and each day's regime "
            "label are listed. Split the record by regime."
        ),
        data={"returns": returns, "labels": labels},
        answers=[
            number(
                "calm_mean",
                by["calm"]["mean"],
                rel_tol=0.01,
                abs_tol=0.00002,
                describe="mean daily return in calm days",
            ),
            number(
                "crisis_hit_rate",
                by["crisis"]["hit_rate"],
                abs_tol=0.001,
                describe="share of crisis days with a positive return",
            ),
            number("crisis_count", by["crisis"]["count"], abs_tol=0.5, describe="days"),
            number(
                "top_regime_pnl_share",
                out["top_regime_pnl_share"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="best regime's total over the overall total",
            ),
            choice(
                "best_regime",
                str(out["best_regime"]),
                regimes,
                describe="the regime with the largest total profit",
            ),
        ],
    )


@generator("MR-EX-02")
def switching_labels(ctx: GenContext) -> ItemDraft:
    mu = [round(ctx.rng.uniform(0.0, 0.0015), 4), round(ctx.rng.uniform(-0.004, -0.0005), 4)]
    sd = [round(ctx.rng.uniform(0.005, 0.01), 4), round(ctx.rng.uniform(0.018, 0.035), 4)]
    p00 = round(ctx.rng.uniform(0.95, 0.99), 3)
    p11 = round(ctx.rng.uniform(0.85, 0.96), 3)
    trans = [[p00, round(1 - p00, 3)], [round(1 - p11, 3), p11]]
    state = 0
    returns = []
    for _ in range(250):
        returns.append(round(ctx.rng.gauss(mu[state], sd[state]), 5))
        state = state if ctx.rng.random() < trans[state][state] else 1 - state
    out = ctx.calc(
        "regimes.markov_switching_filter",
        {"returns": returns, "means": mu, "vols": sd, "transition": trans},
    )
    planted = ctx.rng.random() < 0.65
    labels_used = "smoothed (full-sample)" if planted else "filtered (real-time)"
    return ItemDraft(
        prompt=(
            "Returns follow a two-state Gaussian switching model with the means, volatilities "
            "and transition matrix given (state 0 calm, state 1 stressed; row = from, column "
            "= to); start from the stationary distribution. A backtest switches to cash on "
            f"days its label says state 1, using {labels_used} probabilities. Label each day "
            "by its more likely state."
        ),
        data={"returns": returns, "means": mu, "vols": sd, "transition": trans},
        answers=[
            number(
                "final_filtered_p_stressed",
                out["current_state_probabilities"][1],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="filtered probability of state 1 on the last day",
            ),
            number(
                "label_disagreement_share",
                out["label_disagreement_share"],
                abs_tol=0.0021,
                describe="share of days where filtered and smoothed labels differ",
            ),
            number(
                "log_likelihood",
                out["log_likelihood"],
                rel_tol=0.001,
                describe="log-likelihood of the returns under the model",
            ),
            flag(
                "backtest_uses_future_data",
                planted,
                describe="true if the backtest's labels use data after each trading day",
            ),
        ],
    )


@generator("MR-EX-03")
def rolling_corr(ctx: GenContext) -> ItemDraft:
    n = ctx.rng.choice([180, 240, 300])
    split = ctx.rng.randint(n // 3, 2 * n // 3)
    rho1 = round(ctx.rng.uniform(-0.6, -0.1), 2)
    # The second regime is sometimes still a (weaker) hedge, so the flag is not always true.
    rho2 = round(ctx.rng.uniform(-0.6, 0.6), 2)
    vs, vb = ctx.rng.uniform(0.008, 0.015), ctx.rng.uniform(0.003, 0.007)
    stock, bond = [], []
    for k in range(n):
        rho = rho1 if k < split else rho2
        z1, z2 = ctx.rng.gauss(0, 1), ctx.rng.gauss(0, 1)
        stock.append(round(vs * z1, 5))
        bond.append(round(vb * (rho * z1 + math.sqrt(1 - rho * rho) * z2), 5))
    window = ctx.rng.choice([40, 60])
    out = ctx.calc("regimes.rolling_correlation", {"x": stock, "y": bond, "window": window})
    return ItemDraft(
        prompt=(
            f"A portfolio relies on bonds hedging stocks. Compute the {window}-day rolling "
            "Pearson correlation of the daily returns (one value per window ending on each "
            f"day from day {window - 1})."
        ),
        data={"stock_returns": stock, "bond_returns": bond},
        answers=[
            number(
                "min_rolling_correlation",
                out["min_rolling_correlation"],
                abs_tol=0.005,
                describe="lowest rolling correlation",
            ),
            number(
                "max_rolling_correlation",
                out["max_rolling_correlation"],
                abs_tol=0.005,
                describe="highest rolling correlation",
            ),
            number(
                "share_positive",
                out["share_positive"],
                abs_tol=0.006,
                describe="share of windows with positive correlation",
            ),
            flag(
                "hedge_failed_in_sample",
                bool(out["max_rolling_correlation"] > 0.2),
                describe="true if some window shows correlation above 0.2",
            ),
        ],
    )


@generator("MR-EX-04")
def liquidation(ctx: GenContext) -> ItemDraft:
    adv = round(ctx.rng.uniform(0.3, 5)) * 1_000_000 or 500_000
    inputs = {
        "position_shares": round(adv * ctx.rng.uniform(0.1, 2)),
        "price": round(ctx.rng.uniform(5, 200), 2),
        "normal_adv": adv,
        "stress_volume_factor": round(ctx.rng.uniform(0.2, 0.6), 2),
        "participation": ctx.rng.choice([0.05, 0.1, 0.15, 0.2]),
        "normal_spread_bps": round(ctx.rng.uniform(2, 20), 1),
        "stressed_spread_bps": round(ctx.rng.uniform(25, 150), 1),
    }
    out = ctx.calc("regimes.liquidation_horizon", inputs)
    return ItemDraft(
        prompt=(
            "Exit a stock position taking at most the participation share of each day's "
            "volume. In stress, volume falls to the stress factor times normal and the spread "
            "widens. Spread cost is half the quoted spread on every share."
        ),
        data=inputs,
        answers=[
            number(
                "days_to_exit_normal",
                out["days_to_exit_normal"],
                rel_tol=0.005,
                describe="days, fractional",
            ),
            number(
                "days_to_exit_stressed",
                out["days_to_exit_stressed"],
                rel_tol=0.005,
                describe="days, fractional",
            ),
            number(
                "spread_cost_normal", out["spread_cost_normal"], rel_tol=0.005, describe="currency"
            ),
            number(
                "spread_cost_stressed",
                out["spread_cost_stressed"],
                rel_tol=0.005,
                describe="currency",
            ),
        ],
    )


@generator("MR-EX-05")
def chow(ctx: GenContext) -> ItemDraft:
    n = ctx.rng.choice([80, 100, 120, 160])
    brk = ctx.rng.randint(int(0.3 * n), int(0.7 * n))
    b1 = round(ctx.rng.uniform(0.2, 1.2), 2)
    b2 = round(b1 + ctx.rng.choice([-1, 1]) * ctx.rng.uniform(0.0, 0.8), 2)
    noise = ctx.rng.uniform(0.5, 1.5)
    x = [round(ctx.rng.gauss(0, 1), 4) for _ in range(n)]
    y = [round(0.3 + (b1 if k < brk else b2) * x[k] + ctx.rng.gauss(0, noise), 4) for k in range(n)]
    planted = ctx.rng.random() < 0.6
    out = ctx.calc(
        "regimes.chow_test",
        {"y": y, "regressors": [x], "break_index": brk, "search": True, "simulations": 199},
    )
    claimed = int(out["sup_f_index"]) if planted else brk
    claim = (
        f"An analyst scanned every date and reports a break at index {claimed}, citing the "
        "ordinary F-test p-value there."
        if planted
        else f"A policy change took effect at index {brk}, fixed before looking at the data."
    )
    return ItemDraft(
        prompt=(
            "Regress y on x with an intercept. Test for a change in both coefficients at "
            f"index {brk} (the first observation of the second regime) with the Chow F test. "
            f"{claim}"
        ),
        data={"x": x, "y": y},
        answers=[
            number(
                "f_stat",
                out["f_stat"],
                rel_tol=0.01,
                abs_tol=0.01,
                describe="Chow F statistic at the given index",
            ),
            number(
                "break_p_value",
                out["break_p_value"],
                rel_tol=0.05,
                abs_tol=0.002,
                describe="p-value from F(k, n - 2k)",
            ),
            number(
                "slope_before",
                out["coefficients_before"][1],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="slope on x before the break",
            ),
            number(
                "slope_after",
                out["coefficients_after"][1],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="slope on x from the break on",
            ),
            flag(
                "needs_search_adjusted_critical_values",
                planted,
                describe="true if the reported break date was chosen by searching the data",
            ),
        ],
    )


@generator("MR-EX-06")
def stop_gaps(ctx: GenContext) -> ItemDraft:
    n = ctx.rng.choice([60, 80, 100])
    stop = ctx.rng.choice([0.03, 0.05, 0.08])
    o, h, lo, c = [], [], [], []
    prev = 100.0
    gaps = set(ctx.rng.sample(range(5, n), ctx.rng.randint(2, 4)))
    for t in range(n):
        g = -ctx.rng.uniform(0.04, 0.1) if t in gaps else ctx.rng.gauss(0, 0.004)
        op = round(prev * (1 + g), 2) if t else 100.0
        cl = round(op * (1 + ctx.rng.gauss(0.001, 0.012)), 2)
        hi = round(max(op, cl) * (1 + abs(ctx.rng.gauss(0, 0.004))), 2)
        lw = round(min(op, cl) * (1 - abs(ctx.rng.gauss(0, 0.004))), 2)
        o.append(op)
        c.append(cl)
        h.append(hi)
        lo.append(lw)
        prev = cl
    out = ctx.calc(
        "regimes.stop_gap_scan",
        {"open": o, "high": h, "low": lo, "close": c, "stop_pct": stop, "reenter": True},
    )
    if out["n_stops"] < 1:
        raise ExamGenerationError("no stop hit; draw again")
    return ItemDraft(
        prompt=(
            f"Buy at the first close. A trailing stop sits {stop:.0%} below the highest close "
            "since entry, reset after each close. If a day opens at or below the stop, the "
            "order fills at the open; if it trades down to the stop, it fills at the stop. "
            "After a stop, buy again at that day's close with a new trailing stop. Shortfall "
            "is (stop - fill) / stop."
        ),
        data={"open": o, "high": h, "low": lo, "close": c},
        answers=[
            number("n_stops", out["n_stops"], abs_tol=0.5, describe="stops triggered"),
            number(
                "n_gapped",
                out["n_gapped"],
                abs_tol=0.5,
                describe="stops filled at the open below the stop",
            ),
            number(
                "worst_gap_through_stop",
                out["worst_gap_through_stop"],
                rel_tol=0.01,
                abs_tol=0.0005,
                describe="largest shortfall, as a decimal",
            ),
        ],
    )
