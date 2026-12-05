"""Exam generators for the market dynamics and regimes pack (MR-EX-01 to MR-EX-06)."""

from __future__ import annotations

import math

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.framework import ExamGenerationError
from questionme.exams.generators._common import defined, require

from ._shared import retry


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
    # About 40 days: the split needs per-regime sums, which stay hand-sized (200 days
    # needed some 200 exact additions).
    while len(returns) < 36:
        lab = order.pop() if order else ctx.rng.choices(regimes, weights=[0.6, 0.3, 0.1])[0]
        mu, sd = params[lab]
        for _ in range(ctx.rng.randint(3, 8)):
            returns.append(round(ctx.rng.gauss(mu, sd), 5))
            labels.append(lab)
    if len(set(labels)) < 3:
        raise ExamGenerationError("a regime is missing; draw again")
    out = ctx.calc("regimes.regime_split", {"returns": returns, "labels": labels})
    if out["top_regime_pnl_share"] is None:
        raise ExamGenerationError("no total profit; draw again")
    by = {r["label"]: r for r in out["regimes"]}
    totals = sorted((float(r["total"]) for r in out["regimes"]), reverse=True)
    require(float(out["total_pnl"]) > 0.005, "total profit too small for a share")
    require(totals[0] - totals[1] > 0.005, "two regimes too close to call the best")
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
            number(
                "crisis_count",
                by["crisis"]["count"],
                abs_tol=0.5,
                describe="number of crisis days",
            ),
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
    # A short window holding one stressed episode, so the two label series can be compared
    # day by day without running the filter by hand.
    n = ctx.rng.randint(50, 70)
    start = ctx.rng.randint(n // 4, n // 2)
    stressed = range(start, start + ctx.rng.randint(6, 15))
    returns = [
        round(ctx.rng.gauss(mu[k in stressed], sd[k in stressed]), 5) + 0.0 for k in range(n)
    ]
    out = ctx.calc(
        "regimes.markov_switching_filter",
        {"returns": returns, "means": mu, "vols": sd, "transition": trans},
    )
    filt = [float(row[1]) for row in out["filtered"]]
    smooth = [float(row[1]) for row in out["smoothed"]]
    # Shown to 3 places: no probability may sit near 0.5, where rounding (or > against >=)
    # would change its label.
    require(all(abs(v - 0.5) > 0.01 for v in filt + smooth), "a probability sits near 0.5")
    require(any(out["filtered_labels"]), "the filter never labels a stressed day")
    require(float(out["label_disagreement_share"]) > 0, "the labels never differ")
    planted = ctx.rng.random() < 0.65
    labels_used = "smoothed" if planted else "filtered"
    return ItemDraft(
        prompt=(
            "Returns follow a two-state Gaussian switching model with the means, volatilities "
            "and transition matrix given (state 0 calm, state 1 stressed; row = from, column "
            f"= to). Over these {n} days, the Hamilton filter (started from the stationary "
            "distribution) gives each day's probability of state 1 from the returns up to and "
            "including that day; the Kim smoother gives it from all the returns. Both are "
            f"listed (3 decimals). A backtest switches to cash on days its label says state 1, "
            f"using {labels_used} probabilities. Label each day by its more likely state."
        ),
        data={
            "returns": returns,
            "means": mu,
            "vols": sd,
            "transition": trans,
            "filtered_p_state1": [round(v, 3) for v in filt],
            "smoothed_p_state1": [round(v, 3) for v in smooth],
        },
        answers=[
            number(
                "label_disagreement_share",
                out["label_disagreement_share"],
                abs_tol=0.4 / n,
                describe=f"share of the {n} days where filtered and smoothed labels differ",
            ),
            flag(
                "backtest_uses_future_data",
                planted,
                describe="true if the backtest's labels use data after each trading day",
            ),
        ],
    )


def _uncentred(g: dict[str, float]) -> float:
    """sum(xy) / sqrt(sum(x^2) sum(y^2)): the correlation with the means left in."""
    return g["sum_xy"] / math.sqrt(g["sum_x2"] * g["sum_y2"])


@generator("MR-EX-03")
def rolling_corr(ctx: GenContext) -> ItemDraft:
    return retry(lambda: _rolling_corr(ctx))


def _rolling_corr(ctx: GenContext) -> ItemDraft:
    n = ctx.rng.choice([180, 240, 300])
    split = ctx.rng.randint(n // 3, 2 * n // 3)
    rho1 = round(ctx.rng.uniform(-0.6, -0.1), 2)
    # The second regime is sometimes still a (weaker) hedge, so the flag is not always true.
    rho2 = round(ctx.rng.uniform(-0.6, 0.6), 2)

    # Each regime has its own volatilities and drifts (a drift of 0.12 to 0.3 daily sds), so
    # neither averaging the two periods' correlations by days nor dropping the means
    # (uncentred sums) reproduces the Pearson correlations.
    def scale() -> float:
        return ctx.rng.choice([ctx.rng.uniform(0.45, 0.7), ctx.rng.uniform(1.4, 2.2)])

    def drift(sd: float) -> float:
        return ctx.rng.choice([-1, 1]) * ctx.rng.uniform(0.12, 0.3) * sd

    vs1, vb1 = ctx.rng.uniform(0.008, 0.015), ctx.rng.uniform(0.003, 0.007)
    vs2, vb2 = vs1 * scale(), vb1 * scale()
    regime = [
        (rho1, vs1, vb1, drift(vs1), drift(vb1)),
        (rho2, vs2, vb2, drift(vs2), drift(vb2)),
    ]
    stock, bond = [], []
    for k in range(n):
        rho, vs, vb, ms, mb = regime[k >= split]
        z1, z2 = ctx.rng.gauss(0, 1), ctx.rng.gauss(0, 1)
        stock.append(round(ms + vs * z1, 5))
        bond.append(round(mb + vb * (rho * z1 + math.sqrt(1 - rho * rho) * z2), 5))
    # One window per period (and one over the whole sample) gives each period's correlation.
    periods = {"before": (0, split), "after": (split, n), "whole": (0, n)}
    corr = {}
    for name, (a, b) in periods.items():
        out = ctx.calc(
            "regimes.rolling_correlation",
            {"x": stock[a:b], "y": bond[a:b], "window": b - a},
        )
        corr[name] = defined(out["min_rolling_correlation"], "a flat period")
    for name in ("before", "after"):
        require(abs(float(corr[name]) - 0.2) > 0.03, "a correlation sits near the 0.2 line")
    # Sums in percent (correlation is scale-free), so the work is two short formulas.
    sums = {}
    for name in ("before", "after"):
        a, b = periods[name]
        xs = [round(v * 100, 3) for v in stock[a:b]]
        ys = [round(v * 100, 3) for v in bond[a:b]]
        sums[name] = {
            "days": b - a,
            "sum_x": round(sum(xs), 6),
            "sum_y": round(sum(ys), 6),
            "sum_x2": round(sum(v * v for v in xs), 6),
            "sum_y2": round(sum(v * v for v in ys), 6),
            "sum_xy": round(sum(u * v for u, v in zip(xs, ys, strict=True)), 6),
        }
    # Wrong readings must miss the keys (0.005) by at least 0.015: the two periods'
    # correlations averaged (by days or plainly) for the whole sample, and the uncentred
    # sum(xy) / sqrt(sum(x^2) sum(y^2)) for each period.
    wrong_whole = [
        (split * float(corr["before"]) + (n - split) * float(corr["after"])) / n,
        (float(corr["before"]) + float(corr["after"])) / 2,
    ]
    require(
        all(abs(w - float(corr["whole"])) > 0.015 for w in wrong_whole),
        "an averaged whole-sample correlation lands too close",
    )
    require(
        all(abs(_uncentred(sums[k]) - float(corr[k])) > 0.015 for k in ("before", "after")),
        "an uncentred period correlation lands too close",
    )
    return ItemDraft(
        prompt=(
            f"A portfolio relies on bonds hedging stocks. Over the last {n} days (days 0 to "
            f"{n - 1}) the rate regime changed at day {split}. For days 0 to {split - 1} "
            f"('before') and days {split} to {n - 1} ('after') the data gives the number of "
            "days and the sums of the daily stock returns x and bond returns y (both in "
            "percent), of their squares and of their products. Compute the Pearson correlation "
            "of daily returns in each period and over the whole sample."
        ),
        data={"periods": sums},
        answers=[
            number(
                "correlation_before",
                corr["before"],
                abs_tol=0.005,
                describe=f"stock-bond correlation over days 0 to {split - 1}",
            ),
            number(
                "correlation_after",
                corr["after"],
                abs_tol=0.005,
                describe=f"stock-bond correlation over days {split} to {n - 1}",
            ),
            number(
                "correlation_whole_sample",
                corr["whole"],
                abs_tol=0.005,
                describe=f"stock-bond correlation over all {n} days",
            ),
            flag(
                "hedge_failed_in_sample",
                max(float(corr["before"]), float(corr["after"])) > 0.2,
                describe="true if either period shows a correlation above 0.2",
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
                describe="days to exit at normal volume, fractional",
            ),
            number(
                "days_to_exit_stressed",
                out["days_to_exit_stressed"],
                rel_tol=0.005,
                describe="days to exit at stressed volume, fractional",
            ),
            number(
                "spread_cost_normal",
                out["spread_cost_normal"],
                rel_tol=0.005,
                describe="spread cost of the whole exit at the normal spread, in currency",
            ),
            number(
                "spread_cost_stressed",
                out["spread_cost_stressed"],
                rel_tol=0.005,
                describe="spread cost of the whole exit at the stressed spread, in currency",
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
    # Both claims cite the ordinary p-value; only where the date came from differs.
    source = (
        "the candidate index with the largest Chow F statistic in this sample"
        if planted
        else "the day a policy change took effect, set before the data were collected"
    )
    claim = (
        f"An analyst reports a break at index {claimed} ({source}) and cites the ordinary "
        "F-test p-value there."
    )
    # Each side's count and sums of x, y, x^2, xy and y^2 fix both fits and all three
    # residual sums of squares, so the F test needs no pass over the raw data.
    sums = {}
    for name, (a, b) in {"before": (0, brk), "from_break": (brk, n)}.items():
        xs, ys = x[a:b], y[a:b]
        sums[name] = {
            "first_index": a,
            "last_index": b - 1,
            "n": b - a,
            "sum_x": round(sum(xs), 4),
            "sum_y": round(sum(ys), 4),
            "sum_x2": round(sum(v * v for v in xs), 6),
            "sum_xy": round(sum(u * v for u, v in zip(xs, ys, strict=True)), 6),
            "sum_y2": round(sum(v * v for v in ys), 6),
        }
    v = n - 4
    return ItemDraft(
        prompt=(
            "Regress y on x with an intercept. Test for a change in both coefficients "
            f"(intercept and slope) at index {brk} (the first observation of the second "
            f"regime) with the Chow F test on all {n} observations. The data gives, for each "
            "side of that index, the count and the sums of x, y, x^2, xy and y^2. "
            f"{claim}"
        ),
        data={"segments": sums},
        answers=[
            number(
                "f_stat",
                out["f_stat"],
                rel_tol=0.01,
                abs_tol=0.01,
                describe=f"Chow F statistic for a break at index {brk}",
            ),
            number(
                "break_p_value",
                out["break_p_value"],
                rel_tol=0.05,
                abs_tol=0.002,
                describe=(
                    f"p-value of that F from F(2, {v}); for 2 numerator degrees of freedom the "
                    f"upper tail is (1 + 2F/{v})^(-{v}/2)"
                ),
            ),
            number(
                "slope_before",
                out["coefficients_before"][1],
                rel_tol=0.01,
                abs_tol=0.005,
                describe=f"slope on x for indices 0 to {brk - 1}",
            ),
            number(
                "slope_after",
                out["coefficients_after"][1],
                rel_tol=0.01,
                abs_tol=0.005,
                describe=f"slope on x for indices {brk} to {n - 1}",
            ),
            flag(
                "needs_search_adjusted_critical_values",
                planted,
                describe=(
                    "true if the ordinary F-test p-value overstates the evidence for the "
                    "analyst's reported break date, so it needs search-adjusted critical values"
                ),
            ),
        ],
    )


@generator("MR-EX-06")
def stop_gaps(ctx: GenContext) -> ItemDraft:
    # 30 to 40 days keeps the trailing-stop walk to about a hundred comparisons by hand.
    n = ctx.rng.randint(30, 40)
    stop = ctx.rng.choice([0.03, 0.05, 0.08])
    o, h, lo, c = [], [], [], []
    prev = 100.0
    gaps = set(ctx.rng.sample(range(5, n), ctx.rng.randint(2, 3)))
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
