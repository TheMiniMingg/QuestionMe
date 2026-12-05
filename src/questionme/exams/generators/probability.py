"""Exam generators for the probability and statistics pack (PS-EX-01 to PS-EX-19)."""

from __future__ import annotations

import math

import numpy as np

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number, pick
from questionme.exams.generators._common import defined, require, returns_path


def _pct(x: float, places: int = 1) -> str:
    return f"{100 * x:.{places}f}%"


def _sig(x: float, digits: int = 6) -> float:
    """``x`` rounded to ``digits`` significant figures, for intermediates shown in the data."""
    return float(f"{float(x):.{digits}g}")


def _signal_names(n: int) -> list[str]:
    return [f"S{k + 1:02d}" for k in range(n)]


@generator("PS-EX-01")
def multiple_testing(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(10, 60)
    names = _signal_names(n)
    real = rng.randint(2, max(3, n // 5))
    p_values = []
    for k in range(n):
        if k < real:
            p = 10 ** rng.uniform(-5, -3) if k % 2 else 10 ** rng.uniform(-3, -1.7)
        else:
            p = rng.uniform(0.0, 1.0)
        p_values.append(round(max(p, 1e-6), 6))
    order = list(range(n))
    rng.shuffle(order)
    p_values = [p_values[k] for k in order]
    alpha = rng.choice([0.05, 0.10])
    holm = ctx.calc(
        "stats.multiple_testing_correction",
        {"p_values": p_values, "method": "holm", "alpha": alpha},
    )
    bh = ctx.calc(
        "stats.multiple_testing_correction",
        {"p_values": p_values, "method": "fdr_bh", "alpha": alpha},
    )
    holm_set = [s for s, r in zip(names, holm["reject"], strict=True) if r]
    bh_set = [s for s, r in zip(names, bh["reject"], strict=True) if r]
    require(len(holm_set) >= 1, "nothing survives")
    # Every comparison that decides a set keeps a 2% (relative) gap to its threshold, so a
    # threshold computed to a few significant figures cannot flip it (seed 23 had 0.001852
    # against 0.05 / 27 = 0.00185185). Holm: each step up to and including the first failure.
    ranked = sorted(p_values)
    for i, p in enumerate(ranked):
        cut = alpha / (n - i)
        require(abs(p - cut) >= 0.02 * cut, "a Holm step sits on its threshold")
        if p > cut:
            break
    # Benjamini-Hochberg keeps ranks up to the largest k with p_(k) <= k x alpha / n: the
    # comparisons at rank k and above decide that k.
    k_bh = int(bh["significant_after"])
    for i in range(max(k_bh, 1) - 1, n):
        cut = (i + 1) * alpha / n
        require(abs(ranked[i] - cut) >= 0.02 * cut, "a Benjamini-Hochberg rank sits on its line")
    raw = sum(p < alpha for p in p_values)
    screening = rng.random() < 0.5
    fit = "fdr_bh" if screening else "holm"
    use_text = (
        "The signals are a screen whose survivors go on to a separate out-of-sample test."
        if screening
        else "Each survivor goes straight to live trading with its own capital, so any false "
        "one costs money."
    )
    return ItemDraft(
        prompt=(
            f"{n} signals were tested on the same data. {raw} have a raw p-value below "
            f"{alpha}. The research note wants to keep every one of those. {use_text}"
        ),
        data={"signal": names, "p_value": p_values, "target_error_rate": alpha},
        answers=[
            pick(
                "holm_survivors",
                holm_set,
                names,
                describe="signals that survive Holm (family-wise) at the target rate",
            ),
            pick(
                "bh_survivors",
                bh_set,
                names,
                describe="signals that survive Benjamini-Hochberg (false discovery rate)",
            ),
            number(
                "bh_count",
                bh["significant_after"],
                abs_tol=0.5,
                describe="how many survive Benjamini-Hochberg",
            ),
            choice(
                "fitting_control",
                fit,
                ["holm", "fdr_bh"],
                describe="which control fits how the survivors will be used",
            ),
        ],
    )


@generator("PS-EX-02")
def small_sample_win_rate(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    trials = rng.randint(5, 60)
    wins = rng.randint(max(1, trials // 4), trials - 1)
    avg_win = round(rng.uniform(80, 400), 2)
    avg_loss = round(avg_win * rng.uniform(0.5, 2.0), 2)
    w = ctx.calc("stats.wilson_interval", {"successes": wins, "trials": trials, "confidence": 0.95})
    be = ctx.calc("stats.breakeven_win_rate", {"average_win": avg_win, "average_loss": avg_loss})
    lower, upper, need = float(w["lower"]), float(w["upper"]), float(be["breakeven_win_rate"])
    require(min(abs(lower - need), abs(upper - need)) > 0.01, "breakeven sits on an interval edge")
    return ItemDraft(
        prompt=(
            f"A strategy won {wins} of its {trials} trades. The average winner made "
            f"{avg_win} and the average loser lost {avg_loss}. The author says the win rate of "
            f"{_pct(wins / trials)} shows a real edge. Use a 95% Wilson interval."
        ),
        answers=[
            number(
                "lower",
                w["lower"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="lower end of the 95% Wilson interval, as a decimal",
            ),
            number(
                "upper",
                w["upper"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="upper end of the 95% Wilson interval, as a decimal",
            ),
            number(
                "breakeven_rate",
                be["breakeven_win_rate"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="win rate needed to break even, as a decimal",
            ),
            flag(
                "interval_excludes_breakeven",
                not (lower <= need <= upper),
                describe="true if the whole interval is on one side of breakeven",
            ),
        ],
    )


@generator("PS-EX-03")
def overlapping_windows(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    horizon = rng.choice([5, 10, 20, 21])
    planted = rng.random() < 0.7
    step = rng.choice([1, 2]) if planted else horizon
    n_obs = rng.randint(120, 260)
    daily = returns_path(
        rng,
        n_obs * step + horizon,
        rng.uniform(0.008, 0.015),
        rng.uniform(0.0002, 0.0009),
        places=5,
    )
    values = [round(sum(daily[t : t + horizon]), 5) for t in range(0, n_obs * step, step)]
    # Observations share days with the next ceil(horizon / step) - 1 ones: that, not
    # horizon - 1, is the overlap in lags when a new window starts every other day.
    span = math.ceil(horizon / step)
    out = ctx.calc(
        "stats.newey_west_tstat",
        {"values": values, "overlap_horizon": span} if planted else {"values": values},
    )
    nw_t = defined(out["newey_west_t"], "no t-statistic")
    naive_t = defined(out["naive_t"], "no naive t")
    require(abs(abs(float(nw_t)) - 1.96) > 0.25, "robust t too close to the cut-off")
    # The series (up to 260 values) is summarised by its autocovariances, so the Newey-West
    # sum takes about 60 steps by hand; lags run past the largest overlap (20) so the list
    # does not reveal the lag count.
    x = np.asarray(values, dtype=float)
    e = x - x.mean()
    n = x.size
    gammas = [_sig(float(e[k:] @ e[: n - k]) / n) for k in range(25)]
    return ItemDraft(
        prompt=(
            f"A backtest scores each signal by its {horizon}-day forward return and takes a new "
            f"observation every {step} trading day{'s' if step > 1 else ''}. It reports a mean of "
            f"{float(out['mean']):.5f} over {n} observations with a t-statistic of "
            f"{float(naive_t):.2f} from the plain standard error. When windows overlap, use "
            "Newey-West errors with as many lags L as the number of later observations each one "
            "shares days with; otherwise use the default lag rule, L = floor(4 x (n / 100)^(2/9)). "
            "The data give the autocovariances gamma_k = (1/n) x sum over t of (x_t - mean) x "
            "(x_(t-k) - mean) for k = 0 to 24. The Newey-West variance of the mean is "
            "(gamma_0 + 2 x sum for k = 1..L of (1 - k/(L+1)) x gamma_k) / n."
        ),
        data={"n": n, "mean": _sig(float(out["mean"])), "autocovariance": gammas},
        answers=[
            flag(
                "windows_overlap", planted, describe="true if consecutive observations share days"
            ),
            number(
                "newey_west_t",
                nw_t,
                rel_tol=0.05,
                abs_tol=0.05,
                describe="t-statistic with Newey-West errors",
            ),
            flag(
                "significant_at_5pct",
                abs(float(nw_t)) > 1.96,
                describe="true if |Newey-West t| exceeds 1.96",
            ),
        ],
    )


@generator("PS-EX-04")
def deflated_sharpe(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    trials = rng.choice([1, 5, 20, 50, 100, 300])
    n = rng.randint(250, 1500)
    # Best backtests up to a Sharpe of 3.5: with 2.6 at most, only one item in five cleared
    # 0.95, so "does not clear" was a safe guess; now about two in five clear.
    sr_annual = round(rng.uniform(0.8, 3.5), 2)
    sr = round(sr_annual / math.sqrt(252), 5)
    skew = round(rng.uniform(-1.2, 0.3), 2)
    kurt = round(rng.uniform(0.0, 6.0), 2)
    var = round(rng.uniform(0.2, 1.0) / 252, 6)
    inputs = {"sharpe": sr, "n": n, "skewness": skew, "excess_kurtosis": kurt, "trials": trials}
    if trials > 1:
        inputs["trial_sharpe_variance"] = var
    out = ctx.calc("stats.deflated_sharpe_ratio", inputs)
    dsr = float(out["deflated_sharpe_ratio"])
    # The number is graded within 3% (0.0285 near 0.95): any value inside that band must sit
    # on the same side of 0.95 as the key.
    require(abs(dsr - 0.95) > 0.035, "too close to the cut-off")
    var_line = (
        f" The variance of the per-day Sharpe ratios across the variants was {var}."
        if trials > 1
        else " Only this one variant was ever run."
    )
    return ItemDraft(
        prompt=(
            f"A strategy's best backtest shows an annualised Sharpe ratio of {sr_annual} "
            f"({sr} per day) over {n} days, with skewness {skew} and excess kurtosis {kurt}. "
            f"{trials} variant{'s were' if trials > 1 else ' was'} tried.{var_line} The author "
            "calls it significant. Use the deflated Sharpe ratio at 95%."
        ),
        answers=[
            number(
                "deflated_sharpe_ratio",
                out["deflated_sharpe_ratio"],
                rel_tol=0.03,
                abs_tol=0.01,
                describe="deflated Sharpe ratio, a probability from 0 to 1",
            ),
            flag(
                "clears_95", dsr > 0.95, describe="true if the deflated Sharpe ratio exceeds 0.95"
            ),
        ],
    )


@generator("PS-EX-05")
def conditional_base_rate(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(300, 2000)
    base = rng.uniform(0.3, 0.6)
    sig_rate = rng.uniform(0.1, 0.4)
    lift = rng.uniform(0.85, 1.35)
    both = condition_only = outcome_only = neither = 0
    for _ in range(n):
        s = rng.random() < sig_rate
        o = rng.random() < min(0.95, base * (lift if s else 1.0))
        if s and o:
            both += 1
        elif s:
            condition_only += 1
        elif o:
            outcome_only += 1
        else:
            neither += 1
    require(min(both, condition_only, outcome_only, neither) >= 5, "a cell is too small")
    out = ctx.calc(
        "stats.conditional_vs_base_rate",
        {
            "both": both,
            "condition_only": condition_only,
            "outcome_only": outcome_only,
            "neither": neither,
        },
    )
    rev = ctx.calc(
        "stats.conditional_vs_base_rate",
        {
            "both": both,
            "condition_only": outcome_only,
            "outcome_only": condition_only,
            "neither": neither,
        },
    )
    swapped = rng.random() < 0.6
    quoted = float(rev["conditional_rate"]) if swapped else float(out["conditional_rate"])
    require(
        abs(float(rev["conditional_rate"]) - float(out["conditional_rate"])) > 0.03,
        "the two conditionals look alike",
    )
    return ItemDraft(
        prompt=(
            "The table counts days by whether a signal fired and whether the stock rose the "
            f"next day. A note says the signal is right {_pct(quoted)} of the time, so a day "
            "with the signal is a good day to buy."
        ),
        data={
            "signal_and_up": both,
            "signal_and_not_up": condition_only,
            "no_signal_and_up": outcome_only,
            "no_signal_and_not_up": neither,
        },
        answers=[
            number(
                "p_up_given_signal",
                defined(out["conditional_rate"], "undefined"),
                rel_tol=0.01,
                abs_tol=0.002,
                describe="P(up | signal), as a decimal",
            ),
            number(
                "p_up",
                out["base_rate"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="P(up) over all days, as a decimal",
            ),
            number(
                "lift",
                defined(out["lift"], "undefined"),
                rel_tol=0.01,
                abs_tol=0.005,
                describe="P(up | signal) divided by P(up)",
            ),
            flag(
                "claim_swaps_conditional",
                swapped,
                describe="true if the note's figure is P(signal | up) rather than P(up | signal)",
            ),
        ],
    )


_DISTORTIONS = ["spread_hidden", "dominant_contributor", "simpson_reversal", "none"]
_DISTORTION_RULE = (
    "simpson_reversal if the pooled comparison reverses inside every group, "
    "dominant_contributor if the other trades lose money without the largest one, "
    "spread_hidden if one strategy's standard deviation is over twice the other's, "
    "none if the figure hides none of these"
)


@generator("PS-EX-06")
def averages_hide(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    # Each data shape can carry its distortion or nothing at all, so the answer has to be
    # read from the numbers rather than from the shape of the data.
    shape = rng.choice(["groups", "trades", "two_strategies"])
    hidden = rng.random() < 0.6
    if shape == "groups":
        rows, groups = [], ["small_caps", "mid_caps", "large_caps"][: rng.choice([2, 3])]
        bases = sorted(rng.uniform(0.3, 0.8) for _ in groups)
        rng.shuffle(groups)
        # Which arm the pooled table favours is random. With a reversal, that arm trades
        # mostly where wins come easily and is worse in every group; without one, it is better
        # in every group and the group sizes are just uneven.
        fav, other = rng.sample(["a", "b"], 2)
        for k, g in enumerate(groups):
            base = bases[k]
            edge = rng.uniform(0.03, 0.08)
            heavy = (
                k == len(groups) - 1 or (k > 0 and rng.random() < 0.5)
                if hidden
                else rng.random() < 0.5
            )
            sizes = {
                fav: rng.randint(250, 600) if heavy else rng.randint(30, 80),
                other: rng.randint(30, 80) if heavy else rng.randint(250, 600),
            }
            rates = {fav: base - edge, other: base} if hidden else {fav: base + edge, other: base}
            for arm in ("a", "b"):
                rows.append(
                    {
                        "stratum": g,
                        "arm": arm,
                        "successes": round(sizes[arm] * rates[arm]),
                        "trials": sizes[arm],
                    }
                )
        out = ctx.calc("stats.stratified_comparison", {"rows": rows})
        pooled = float(out["pooled_difference"])
        diffs = [float(s["difference"]) for s in out["strata"]]
        # A pooled gap inside the key's tolerance would let the wrong sign pass.
        require(abs(pooled) > 0.01, "pooled difference too small")
        require(min(abs(d) for d in diffs) > 0.015, "a group's rates are too close")
        if hidden:
            require(
                bool(out["reversal"]) and all(d * pooled < 0 for d in diffs),
                "no clean reversal in this draw",
            )
        else:
            require(
                not out["reversal"] and all(d * pooled > 0 for d in diffs),
                "the groups do not agree with the pooled table",
            )
        summ = ctx.calc("stats.summary_statistics", {"values": diffs})
        return ItemDraft(
            prompt=(
                "Two entry rules, a and b, were compared on win rate. The pooled table says rule "
                f"{'a' if pooled > 0 else 'b'} wins more often, so the note recommends it. The "
                "rows give wins and trades by market-cap group. Report the share of groups in "
                "which rule a has the higher win rate."
            ),
            data={"rows": rows},
            answers=[
                choice(
                    "distortion",
                    "simpson_reversal" if hidden else "none",
                    _DISTORTIONS,
                    describe=f"what the pooled figure hides: {_DISTORTION_RULE}",
                ),
                number(
                    "pooled_difference",
                    out["pooled_difference"],
                    rel_tol=0.02,
                    abs_tol=0.003,
                    describe="pooled win rate of a minus that of b, as a decimal",
                ),
                number(
                    "share_groups_a_better",
                    summ["share_positive"],
                    abs_tol=0.01,
                    describe="share of groups where a's win rate is higher, 0 to 1",
                ),
            ],
        )
    if shape == "trades":
        # 20-30 trades: the median and the total take a sort and a short sum by hand.
        n = rng.randint(20, 30)
        if hidden:
            pnl = [round(rng.gauss(-40, 100), 2) for _ in range(n)]
            pnl[rng.randrange(n)] = round(rng.uniform(3000, 9000), 2)
        else:
            pnl = [round(rng.gauss(rng.uniform(40, 90), 100), 2) for _ in range(n)]
            pnl[rng.randrange(n)] = round(rng.uniform(250, 450), 2)
        summ = ctx.calc("stats.summary_statistics", {"values": pnl})
        contrib = ctx.calc(
            "stats.contribution_breakdown",
            {
                "items": [{"label": f"T{k + 1:02d}", "value": v} for k, v in enumerate(pnl)],
                "top_k": 1,
            },
        )
        rest = float(contrib["total_without_top1"])
        total = float(summ["sum"])
        require(total > 0, "the average should look like an edge")
        if hidden:
            require(rest < -150, "the rest should clearly lose money")
        else:
            require(rest > 0.6 * total, "the largest trade should be a modest part of the total")
        return ItemDraft(
            prompt=(
                f"A strategy's {n} trades averaged {float(summ['mean']):.2f} per trade, and the "
                "note calls the edge steady. The trade P/L is listed."
            ),
            data={"trade_pnl": pnl},
            answers=[
                choice(
                    "distortion",
                    "dominant_contributor" if hidden else "none",
                    _DISTORTIONS,
                    describe=f"what the average hides: {_DISTORTION_RULE}",
                ),
                number(
                    "median_pnl",
                    summ["median"],
                    rel_tol=0.01,
                    abs_tol=0.5,
                    describe="median trade P/L",
                ),
                number(
                    "top_trade_share",
                    defined(contrib["top1_share_of_total"], "undefined"),
                    rel_tol=0.02,
                    describe="largest trade's P/L as a share of the total",
                ),
                number(
                    "total_without_top",
                    contrib["total_without_top1"],
                    rel_tol=0.01,
                    abs_tol=0.5,
                    describe="total P/L of the other trades",
                ),
            ],
        )
    # 25-40 days per strategy, with each list's sum and sum of squares given, so the two
    # standard deviations take a few steps rather than hundreds of squares.
    n = rng.randint(25, 40)
    mean = rng.uniform(5, 20)
    calm = [round(rng.gauss(mean, 20), 2) for _ in range(n)]
    if hidden:
        shocks = rng.randint(2, 3)
        hit = rng.uniform(15, 35) * mean
        wild = [
            round(mean * (1 + shocks * (1 + hit / mean) / n) + rng.gauss(0, 15), 2)
            for _ in range(n)
        ]
        for k in rng.sample(range(n), shocks):
            wild[k] = round(-hit * rng.uniform(0.8, 1.2), 2)
    else:
        wild = [round(rng.gauss(mean, 20 * rng.uniform(0.8, 1.25)), 2) for _ in range(n)]
    s_calm = ctx.calc("stats.summary_statistics", {"values": calm})
    s_wild = ctx.calc("stats.summary_statistics", {"values": wild})
    require(
        abs(float(s_calm["mean"]) - float(s_wild["mean"])) < 0.3 * abs(float(s_calm["mean"])),
        "means too far apart",
    )
    sd_a = float(defined(s_calm["std"], "undefined"))
    sd_b = float(defined(s_wild["std"], "undefined"))
    ratio = max(sd_a, sd_b) / min(sd_a, sd_b)
    require(ratio > 3 if hidden else ratio < 1.5, "spread ratio not clearly on one side of 2")

    def sums(xs: list[float]) -> dict[str, float]:
        return {"sum": round(sum(xs), 2), "sum_of_squares": round(sum(v * v for v in xs), 4)}

    return ItemDraft(
        prompt=(
            f"Two strategies made {float(s_calm['mean']):.2f} and {float(s_wild['mean']):.2f} a "
            f"day on average over the same {n} days, so the note treats them as interchangeable. "
            "Their daily P/L is listed, with each list's sum and sum of squares. Use the sample "
            "standard deviation (divide by n - 1)."
        ),
        data={
            "strategy_a": calm,
            "strategy_b": wild,
            "totals": {"strategy_a": sums(calm), "strategy_b": sums(wild)},
        },
        answers=[
            choice(
                "distortion",
                "spread_hidden" if hidden else "none",
                _DISTORTIONS,
                describe=f"what the averages hide: {_DISTORTION_RULE}",
            ),
            number(
                "std_a",
                defined(s_calm["std"], "undefined"),
                rel_tol=0.005,
                describe="sample standard deviation of strategy a's daily P/L",
            ),
            number(
                "std_b",
                defined(s_wild["std"], "undefined"),
                rel_tol=0.005,
                describe="sample standard deviation of strategy b's daily P/L",
            ),
            number("worst_day_b", s_wild["min"], rel_tol=0.01, describe="strategy b's worst day"),
        ],
    )


@generator("PS-EX-07")
def bayes_signal(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    base = round(rng.uniform(0.01, 0.2), 3)
    tpr = round(rng.uniform(0.6, 0.95), 2)
    fpr = round(rng.uniform(0.03, 0.3), 2)
    out = ctx.calc(
        "stats.bayes_update",
        {
            "hypotheses": [
                {"name": "crash", "prior": base, "likelihood": tpr},
                {"name": "no_crash", "prior": round(1 - base, 3), "likelihood": fpr},
            ]
        },
    )
    post = next(p for p in out["posteriors"] if p["name"] == "crash")["posterior"]
    require(abs(float(post) - tpr) > 0.05, "posterior too close to the hit rate")
    swapped = rng.random() < 0.7
    quoted = tpr if swapped else round(float(post), 3)
    return ItemDraft(
        prompt=(
            f"A crash warning fires before {_pct(tpr, 0)} of crashes and on {_pct(fpr, 0)} of "
            f"ordinary weeks. Crashes start in {_pct(base)} of weeks. The warning fired this "
            f"week, and a note says there is now a {_pct(quoted)} chance of a crash."
        ),
        answers=[
            number(
                "p_crash_given_warning",
                post,
                rel_tol=0.01,
                abs_tol=0.002,
                describe="P(crash | warning), as a decimal",
            ),
            flag(
                "note_swaps_conditional",
                swapped,
                describe="true if the note quotes P(warning | crash) as P(crash | warning)",
            ),
        ],
    )


@generator("PS-EX-08")
def clt_adequacy(ctx: GenContext) -> ItemDraft:
    rng, nrng = ctx.rng, ctx.np_rng
    dist = rng.choice(["student_t", "lognormal"])
    size = rng.randint(300, 600)
    if dist == "student_t":
        df = rng.choice([2.5, 3.0, 4.0, 6.0])
        raw = nrng.standard_t(df, size) * 0.01
        desc = "fat-tailed daily returns"
    else:
        sigma = rng.choice([0.5, 0.8, 1.0, 1.3])
        raw = (nrng.lognormal(0.0, sigma, size) - math.exp(sigma**2 / 2)) * 0.01
        desc = "right-skewed trade returns"
    sample = [round(float(v), 6) for v in raw]
    n = rng.choice([5, 10, 20, 30, 60, 120, 250])
    tail = "upper" if dist == "lognormal" and rng.random() < 0.5 else "lower"
    # The tail point varies (two decimals), so the normal tail is a table look-up or a short
    # series rather than the one constant Phi(-2).
    z = round(rng.uniform(1.5, 2.3), 2)
    out = ctx.calc(
        "stats.clt_approximation_error",
        {"sample": sample, "n": n, "z": z, "tail": tail, "replications": 20000, "seed": 1},
    )
    require(abs(float(out["relative_error"]) - 0.2) > 0.08, "too close to the adequacy line")
    # A tail with few simulated hits has no usable relative error, and a small one magnifies
    # the rounding of a four-place normal table (0.00005 / 0.008 < 0.01, the key's tolerance).
    require(float(out["exact_tail_probability"]) >= 0.008, "too few simulated tail hits")
    # Resampling cannot be done by hand: the data give the sample's central moments and the
    # simulated tail probability, and the item asks what follows from them.
    x = np.asarray(sample, dtype=float)
    dev = x - x.mean()
    moments = {f"m{k}": _sig(float(np.mean(dev**k))) for k in (2, 3, 4)}
    side = "below" if tail == "lower" else "above"
    return ItemDraft(
        prompt=(
            "A risk note uses a normal approximation for the "
            f"{'loss' if tail == 'lower' else 'gain'} "
            f"tail of the average of {n} draws from a sample of {len(sample)} {desc}: the chance "
            f"the mean lands more than {z:.2f} standard errors {side} the true mean. The sample is "
            "summarised by its central moments m_k = mean of (x - sample mean)^k. A bootstrap "
            f"of 20,000 means of {n} draws (with replacement from the sample, standardised with "
            "the sample mean and standard deviation sqrt(m2)) puts that tail probability at "
            f"{float(out['exact_tail_probability'])}. Treat the bootstrap figure as the truth and "
            "call the normal approximation adequate when |normal - bootstrap| / bootstrap is at "
            "most 20%."
        ),
        data={"sample_size": len(sample), "central_moments": moments},
        answers=[
            number(
                "skewness",
                out["skewness"],
                rel_tol=0.01,
                abs_tol=0.01,
                describe="sample skewness m3 / m2^1.5",
            ),
            number(
                "excess_kurtosis",
                out["excess_kurtosis"],
                rel_tol=0.01,
                abs_tol=0.02,
                describe="sample excess kurtosis m4 / m2^2 - 3",
            ),
            number(
                "normal_tail_probability",
                out["normal_tail_probability"],
                rel_tol=0.01,
                abs_tol=0.0001,
                describe=f"normal approximation to the chance the mean lands that far {side}",
            ),
            number(
                "relative_error",
                out["relative_error"],
                rel_tol=0.02,
                abs_tol=0.01,
                describe="|normal - bootstrap| / bootstrap, as a decimal",
            ),
            flag(
                "normal_adequate",
                bool(out["adequate"]),
                describe="true if that relative error is at most 20%",
            ),
        ],
    )


@generator("PS-EX-09")
def broken_ols(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(150, 300)
    pattern = rng.choice(["autocorrelated", "heteroskedastic"])
    x1, x2, e = [0.0], [], []
    for _ in range(n - 1):
        x1.append(0.9 * x1[-1] + rng.gauss(0, 1))
    phi = rng.uniform(0.7, 0.9)
    for t in range(n):
        if pattern == "autocorrelated":
            x2.append(rng.gauss(0, 1))
            e.append(phi * e[-1] + rng.gauss(0, 1) if e else rng.gauss(0, 1))
        else:
            x2.append(rng.uniform(0, 3))
            e.append(rng.gauss(0, 0.2 + 0.9 * x2[t]))
    b1 = rng.choice([0.0, rng.uniform(0.15, 0.4)])
    b2 = rng.uniform(0.3, 0.8)
    y = [round(0.1 + b1 * a + b2 * b + c, 5) for a, b, c in zip(x1, x2, e, strict=True)]
    xs = {"x1": [round(v, 5) for v in x1], "x2": [round(v, 5) for v in x2]}
    plain = ctx.calc("regression.ols", {"y": y, "x": xs})
    hc3 = ctx.calc("regression.ols", {"y": y, "x": xs, "errors": "robust"})
    hac = ctx.calc("regression.ols", {"y": y, "x": xs, "errors": "newey_west"})
    diag = ctx.calc(
        "regression.residual_diagnostics",
        {"y": y, "x": xs, "coefficient_of_interest": "x1" if pattern == "autocorrelated" else "x2"},
    )
    lb, bp = float(diag["ljung_box_pvalue"]), float(diag["breusch_pagan_pvalue"])
    require(
        min(abs(lb - 0.05), abs(bp - 0.05)) > 0.015 and (lb < 0.05 or bp < 0.05),
        "residual tests ambiguous",
    )
    # The rule the prompt states: Newey-West when the residuals are autocorrelated (it also
    # covers changing variance), HC3 when only the variance changes.
    fixed = hac if lb < 0.05 else hc3
    coefs = {c["name"]: c for c in fixed["coefficients"]}
    for name in ("x1", "x2"):
        t = defined(coefs[name]["t_stat"], "undefined t")
        require(abs(abs(float(t)) - 1.96) > 0.2, "a robust t is too close to the cut-off")
    survivors = [nm for nm in ("x1", "x2") if abs(float(coefs[nm]["t_stat"])) > 1.96]
    plain_rows = "; ".join(
        f"{c['name']}: estimate {float(c['estimate']):.5f}, t {float(c['t_stat']):.2f}"
        for c in plain["coefficients"]
    )
    flagged = [nm for nm, p in (("autocorrelation", lb), ("changing_variance", bp)) if p < 0.05]
    # The residual tests and robust errors need the whole sample; the data give what they are
    # built from: residual autocorrelations, the auxiliary R-squared and the standard errors.
    ym = np.asarray(y, dtype=float)
    xm = np.column_stack([np.ones(n), xs["x1"], xs["x2"]])
    resid = ym - xm @ np.linalg.lstsq(xm, ym, rcond=None)[0]
    dev = resid - resid.mean()
    acf = [_sig(float(dev[k:] @ dev[:-k]) / float(dev @ dev), 5) for k in range(1, 11)]
    sq = resid**2
    fit_sq = xm @ np.linalg.lstsq(xm, sq, rcond=None)[0]
    aux_r2 = 1 - float(((sq - fit_sq) ** 2).sum()) / float(((sq - sq.mean()) ** 2).sum())
    lags = int(diag["newey_west_lags"])

    def ses(out: dict) -> dict[str, float]:
        return {c["name"]: _sig(float(c["std_error"]), 5) for c in out["coefficients"]}

    return ItemDraft(
        prompt=(
            f"A plain OLS fit of y on x1 and x2 with an intercept over {n} observations reports "
            f"{plain_rows}. The data give the residuals' autocorrelations at lags 1-10, the "
            "R-squared of a regression of the squared residuals on an intercept, x1 and x2, and "
            "each coefficient's standard error under HC3 and under Newey-West (Bartlett kernel, "
            f"{lags} lags, no small-sample correction). Test the residuals at 5% with Ljung-Box "
            "(10 lags) and Breusch-Pagan (Koenker's n x R-squared form). If the residuals are "
            "autocorrelated, redo the t-statistics with the Newey-West errors; if only their "
            "variance changes, use HC3."
        ),
        data={
            "n": n,
            "residual_autocorrelation": acf,
            "squared_residual_regression_r_squared": _sig(aux_r2, 5),
            "standard_errors": {"hc3": ses(hc3), "newey_west": ses(hac)},
        },
        answers=[
            pick(
                "residual_problems",
                flagged,
                ["autocorrelation", "changing_variance"],
                describe="residual problems at 5%",
            ),
            number(
                "robust_t_x1",
                coefs["x1"]["t_stat"],
                rel_tol=0.02,
                abs_tol=0.02,
                describe="t-statistic of x1 with the errors that fit the residual problems",
            ),
            pick(
                "significant_after_fix",
                survivors,
                ["x1", "x2"],
                describe="slopes with |robust t| above 1.96",
            ),
        ],
    )


@generator("PS-EX-10")
def cointegration(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(300, 500)
    names = ["pair_1", "pair_2", "pair_3"]
    truth = [rng.random() < 0.5 for _ in names]
    if not any(truth):
        truth[rng.randrange(3)] = True
    if all(truth):
        truth[rng.randrange(3)] = False
    data, outs = {}, []
    for name, coint in zip(names, truth, strict=True):
        # Prices often share a drift (a market trend). Two independent random walks that both
        # trend give a high levels R-squared without any cointegration: the note's trap.
        drift_x = rng.choice([-1, 1]) * rng.uniform(0.1, 0.3) if rng.random() < 0.7 else 0.0
        x = [100.0]
        for _ in range(n - 1):
            x.append(x[-1] + drift_x + rng.gauss(0, 1))
        if coint:
            h = rng.uniform(0.5, 2.0)
            phi = rng.uniform(0.7, 0.92)
            s = [0.0]
            for _ in range(n - 1):
                s.append(phi * s[-1] + rng.gauss(0, 1))
            y = [10 + h * a + b for a, b in zip(x, s, strict=True)]
        else:
            drift_y = rng.choice([-1, 1]) * rng.uniform(0.1, 0.3) if drift_x else 0.0
            y = [100.0]
            for _ in range(n - 1):
                y.append(y[-1] + drift_y + rng.gauss(0, 1))
        xs, ys = [round(v, 3) for v in x], [round(v, 3) for v in y]
        out = ctx.calc("timeseries.cointegration", {"y": ys, "x": xs})
        require(
            bool(out["cointegrated_at_5pct"]) == coint and abs(float(out["p_value"]) - 0.05) > 0.02,
            "test disagrees with construction",
        )
        outs.append(out)
        # Hundreds of prices per pair cannot be regressed by hand: the data give the levels
        # regression's ingredients, the Engle-Granger statistic and the spread's AR(1)
        # coefficient, all from the same series.
        xa, ya = np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)
        spread = ya - float(out["hedge_ratio"]) * xa - float(out["intercept"])
        lag = spread[:-1] - spread[:-1].mean()
        phi = float(lag @ (spread[1:] - spread[1:].mean())) / float(lag @ lag)
        data[name] = {
            "observations": n,
            "variance_x": _sig(float(np.var(xa, ddof=1))),
            "covariance_xy": _sig(float(np.cov(xa, ya, ddof=1)[0, 1])),
            "levels_r_squared": round(float(out["r_squared"]), 4),
            "engle_granger_statistic": round(float(out["statistic"]), 3),
            "spread_ar1_coefficient": _sig(phi),
        }
    # At least one pair that does not cointegrate has a high levels R-squared, so the note's
    # rule (high R-squared = tradable spread) picks a spurious pair.
    require(
        any(float(o["r_squared"]) > 0.85 for o, c in zip(outs, truth, strict=True) if not c),
        "no spurious pair with a high R-squared",
    )
    first = next(k for k, c in enumerate(truth) if c)
    hl = defined(outs[first]["spread_half_life"], "no half-life")
    return ItemDraft(
        prompt=(
            "Three pairs of daily prices were studied. A note regressed y on x in levels (with "
            "an intercept) for each and calls every pair with a high R-squared a tradable "
            "spread. For each pair the data give the sample variance of x and covariance of x "
            "and y, the levels R-squared, the Engle-Granger statistic (the ADF t-statistic on "
            "the levels-regression residuals, constant included, lags chosen by AIC) and the "
            "AR(1) coefficient phi of the spread s_t = y_t - hedge ratio x x_t - intercept (OLS "
            "of s_t on s_(t-1) with an intercept). Test each pair with Engle-Granger at 5%, then "
            f"give the hedge ratio and spread half-life of {names[first]}."
        ),
        data=data,
        answers=[
            pick(
                "cointegrated_pairs",
                [nm for nm, c in zip(names, truth, strict=True) if c],
                names,
                describe="pairs that cointegrate at 5%",
            ),
            number(
                "hedge_ratio",
                outs[first]["hedge_ratio"],
                rel_tol=0.01,
                describe=f"OLS slope of y on x for {names[first]}",
            ),
            number(
                "half_life",
                hl,
                rel_tol=0.02,
                describe=(
                    f"half-life of the {names[first]} spread in days: the h with phi^h = 0.5"
                ),
            ),
        ],
    )


@generator("PS-EX-11")
def garch_forecast(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    alpha = rng.uniform(0.05, 0.12)
    beta = rng.uniform(0.80, 0.92 - alpha)
    long_var = (rng.uniform(0.12, 0.35) / math.sqrt(252)) ** 2
    omega = long_var * (1 - alpha - beta)
    h, r, rets = long_var, 0.0, []
    for _ in range(rng.randint(1200, 1800)):
        h = omega + alpha * r * r + beta * h
        r = math.sqrt(h) * rng.gauss(0, 1)
        rets.append(round(r, 6))
    shock = rng.uniform(3.0, 5.0) * math.sqrt(long_var) * rng.choice([-1, 1])
    rets.append(round(shock, 6))
    steps = rng.choice([5, 10, 20])
    out = ctx.calc(
        "timeseries.garch", {"returns": rets, "distribution": "normal", "forecast_steps": steps}
    )
    require(float(out["persistence"]) < 0.985, "too close to a unit root")
    lr = defined(out["long_run_vol_annualised"], "no long-run vol")
    half = defined(out["volatility_half_life"], "no half-life")
    # A maximum-likelihood fit to 1,200+ returns cannot be done by hand: the data give the
    # fitted parameters (returns in percent, as the fit scales them) and the last day's state.
    prm = out["params"]
    sigma_last = float(out["current_vol_annualised"]) * 100 / math.sqrt(252)
    fitted = {
        "mu": _sig(float(prm["mu"])),
        "omega": _sig(float(prm["omega"])),
        "alpha": _sig(float(prm["alpha[1]"])),
        "beta": _sig(float(prm["beta[1]"])),
        "last_day_conditional_variance": _sig(sigma_last**2),
        "last_day_return": _sig(rets[-1] * 100),
    }
    return ItemDraft(
        prompt=(
            f"A GARCH(1,1) with normal errors was fitted by maximum likelihood to {len(rets)} "
            "daily returns measured in percent (1.0 = 1%): r_t = mu + e_t, h_t = omega + alpha "
            "x e_(t-1)^2 + beta x h_(t-1). The last day was a "
            f"{_pct(abs(shock))} {'drop' if shock < 0 else 'jump'}. The data give the fitted "
            "parameters, that day's return and its conditional variance h_T (set before its "
            "return was seen), in percent and percent squared. Give the persistence, the "
            f"volatility half-life, the long-run volatility and the forecast volatility {steps} "
            "days after the last day, annualised with 252 days."
        ),
        data={"fitted_garch": fitted},
        answers=[
            number(
                "persistence",
                out["persistence"],
                rel_tol=0.002,
                abs_tol=0.001,
                describe="alpha plus beta",
            ),
            number(
                "volatility_half_life",
                half,
                rel_tol=0.02,
                describe=(
                    "days for the variance forecast's excess over its long-run level to halve: "
                    "the h with (alpha + beta)^h = 0.5"
                ),
            ),
            number(
                "long_run_vol",
                lr,
                rel_tol=0.01,
                describe="annualised long-run volatility, as a decimal",
            ),
            number(
                f"forecast_vol_{steps}d",
                out["forecast_vol_annualised"][steps - 1],
                rel_tol=0.01,
                describe=(
                    f"annualised volatility forecast for day T+{steps} (T = the last day), "
                    "as a decimal"
                ),
            ),
        ],
    )


@generator("PS-EX-12")
def var_backtest(ctx: GenContext) -> ItemDraft:
    rng, nrng = ctx.rng, ctx.np_rng
    days = rng.choice([250, 500, 750])
    conf = rng.choice([0.95, 0.99])
    df = rng.choice([3.0, 4.0, 8.0])
    sigma = rng.uniform(5_000, 20_000)
    scale = math.sqrt((df - 2) / df)
    pnl = [round(float(v) * sigma * scale, 2) for v in nrng.standard_t(df, days)]
    z = {0.95: 1.6449, 0.99: 2.3263}[conf]
    es_k = {0.95: 2.0627, 0.99: 2.6652}[conf]
    # At 99% the desk's volatility estimate runs up to 25% below the true one. With it exact,
    # Kupiec rejected in about 10% of items, so "does not reject" was a safe guess. (At 95%
    # the fat tails already put too few losses past a normal VaR, and a low estimate would
    # only pull the count back towards 5% while listing 80+ losses.)
    vol_est = sigma * (rng.uniform(0.75, 1.0) if conf == 0.99 else 1.0)
    var = [round(vol_est * z, 2)] * days
    # The ES forecast comes from a separate model that adds up to 40% to the normal ES, so
    # the realised tail sometimes falls short of it and sometimes beyond (with the normal ES
    # alone the fat-tailed losses beat it in 96% of draws).
    es = [round(vol_est * es_k * rng.uniform(1.0, 1.4), 2)] * days
    out = ctx.calc(
        "risk.var_backtest",
        {"pnl": pnl, "var_forecasts": var, "es_forecasts": es, "confidence": conf},
    )
    require(int(out["exceedances"]) >= 2, "too few exceedances")
    kp = float(out["kupiec_pvalue"])
    require(abs(kp - 0.05) > 0.015, "Kupiec p too close to 5%")
    # The ES forecast is checked against what happened beyond VaR: the average loss on the
    # exceedance days less the forecast. Keep that gap clear of zero so its sign is plain.
    es_gap = defined(out["es_forecast_shortfall"], "no tail")
    require(abs(float(es_gap)) > 0.03 * es[0], "realised tail too close to the ES forecast")
    # Only the tail matters: list the largest losses (more of them than there are
    # exceedances) in date order instead of all 250-750 days.
    shown = int(out["exceedances"]) + rng.randint(5, 15)
    worst = sorted(sorted(range(days), key=lambda k: pnl[k])[:shown])
    return ItemDraft(
        prompt=(
            f"A desk's daily {int(conf * 100)}% VaR is a normal-model {var[0]:,.2f} and its "
            f"Expected Shortfall forecast (from a separate fat-tailed model) is {es[0]:,.2f}, "
            f"every day for {days} days. The data "
            f"list the {shown} largest daily losses (as positive amounts, by day number); on "
            "every other day the desk lost less or made money. Backtest the VaR, then check the "
            "Expected Shortfall forecast against the losses on the days VaR was exceeded."
        ),
        data={"largest_losses": [{"day": k + 1, "loss": round(-pnl[k], 2)} for k in worst]},
        answers=[
            number(
                "exceedances",
                out["exceedances"],
                abs_tol=0.5,
                describe="days the loss exceeded VaR",
            ),
            number(
                "kupiec_pvalue",
                out["kupiec_pvalue"],
                rel_tol=0.05,
                abs_tol=0.005,
                describe="Kupiec unconditional coverage p-value",
            ),
            flag("rejects_coverage_5pct", kp < 0.05, describe="true if Kupiec rejects at 5%"),
            number(
                "average_loss_beyond_var",
                defined(out["average_loss_beyond_var"], "no tail"),
                rel_tol=0.01,
                describe="average loss on exceedance days, as a positive number",
            ),
            number(
                "es_forecast_shortfall",
                es_gap,
                rel_tol=0.01,
                abs_tol=round(0.005 * es[0], 2),
                describe=(
                    "average loss on exceedance days minus the Expected Shortfall forecast "
                    "(positive if the forecast is too low)"
                ),
            ),
            flag(
                "es_understates_tail",
                float(es_gap) > 0,
                describe=(
                    "true if the losses beyond VaR averaged more than the Expected Shortfall "
                    "forecast"
                ),
            ),
        ],
    )


@generator("PS-EX-13")
def evt_tail(ctx: GenContext) -> ItemDraft:
    rng, nrng = ctx.rng, ctx.np_rng
    n = rng.choice([500, 750, 1000])
    xi = rng.choice([0.2, 0.3, 0.4])
    losses = [round(float(v) * 0.01, 6) for v in (nrng.pareto(1 / xi, n) + 0.05)]
    target = 0.9995 if n >= 1000 else rng.choice([0.999, 0.9995])
    out = ctx.calc(
        "risk.evt_pot_fit",
        {
            "losses": losses,
            "threshold_quantile": 0.9,
            "target_quantile": target,
            "n_boot": 50,
            "seed": 1,
        },
    )
    es = defined(out["pot_expected_shortfall"], "no expected shortfall")
    # A maximum-likelihood GPD fit to hundreds of losses cannot be done by hand: the data give
    # the threshold, the exceedance count and the fitted parameters.
    fit = {
        "losses": n,
        "threshold_u": _sig(float(out["threshold"])),
        "losses_above_u": int(out["exceedances_over_threshold"]),
        "shape_xi": _sig(float(out["shape_xi"])),
        "scale_beta": _sig(float(out["scale_beta"])),
    }
    return ItemDraft(
        prompt=(
            f"A risk report needs the {target * 100:g}% loss quantile from {n} daily losses "
            "(positive numbers), which is beyond what the sample can show directly. A "
            "generalised Pareto distribution was fitted by maximum likelihood to the excesses "
            "y = loss - u of the losses above u, the sample's 90th percentile: "
            "P(Y > y) = (1 + xi x y / beta)^(-1/xi). The data give u, the counts and the fitted "
            "xi and beta. Give the peaks-over-threshold estimates of the quantile and of the "
            "expected shortfall beyond it."
        ),
        data={"gpd_fit": fit},
        answers=[
            number(
                "pot_quantile",
                out["pot_quantile"],
                rel_tol=0.01,
                describe=f"peaks-over-threshold estimate of the {target * 100:g}% loss quantile",
            ),
            number(
                "pot_expected_shortfall",
                es,
                rel_tol=0.01,
                describe="mean loss given the loss exceeds that quantile, under the fitted tail",
            ),
        ],
    )


@generator("PS-EX-14")
def tail_dependence(ctx: GenContext) -> ItemDraft:
    rng, nrng = ctx.rng, ctx.np_rng
    cop = rng.choice(["gaussian", "student_t"])
    rho = rng.uniform(0.3, 0.7)
    n = rng.choice([1500, 2000])
    z = nrng.multivariate_normal([0, 0], [[1, rho], [rho, 1]], n)
    if cop == "student_t":
        df = rng.choice([3, 4])
        w = nrng.chisquare(df, n) / df
        z = z / w[:, None] ** 0.5
    x = [round(float(v) * 0.01, 6) for v in z[:, 0]]
    y = [round(float(v) * 0.012, 6) for v in z[:, 1]]
    out = ctx.calc("stats.tail_dependence", {"x": x, "y": y, "tail_quantile": 0.05})
    gain = float(out["log_likelihood_gain_t_over_gaussian"])
    require(
        out["best_copula"] == cop and (gain > 4 if cop == "student_t" else gain < 1),
        "copula fit not clear",
    )
    # Thousands of pairs (and a Kendall tau over all of them) cannot be handled by hand: the
    # data give the sums for x's worst days, the joint tail count and the copula fit.
    xa, ya = np.asarray(x), np.asarray(y)
    worst = xa <= np.quantile(xa, 0.05)
    wx, wy = xa[worst] - xa[worst].mean(), ya[worst] - ya[worst].mean()
    k = int(worst.sum())
    # Tied returns at the cut would put more than 5% of days in "x's worst days" (seed 109
    # said "101 lowest" while the share was taken over 100): keep draws with exactly 5%.
    require(k * 20 == n, "ties at the 5% cut")
    rx = np.argsort(np.argsort(xa)) + 1
    ry = np.argsort(np.argsort(ya)) + 1
    cut = 0.05 * (n + 1)
    joint = int(((rx <= cut) & (ry <= cut)).sum())
    # Tied returns would rank differently here than in the calculation: keep draws where the
    # count shown gives the keyed share exactly.
    require(
        abs(joint / (n * 0.05) - float(out["lower_tail_dependence"])) < 1e-9,
        "tail count disagrees with the calculation",
    )
    return ItemDraft(
        prompt=(
            f"Two assets' daily returns over {n} days have correlation "
            f"{float(out['pearson']):.2f}, and a hedge assumes that holds on bad days too. The "
            f"worst 5% of days for x are its {k} lowest returns. The data give, for those days, "
            "the mean of x and of y and the sums of squared and cross deviations from those "
            f"means; the number of days on which x and y are both among their own {k} lowest "
            "returns; and the log-likelihood gain of the best-fitting Student-t copula over the "
            "Gaussian copula with the same Kendall-implied correlation. Prefer the Student-t "
            "copula only if that gain exceeds 1.92 (a 5% likelihood-ratio test for one extra "
            "parameter)."
        ),
        data={
            "days": n,
            "x_worst_days": {
                "count": k,
                "mean_x": _sig(float(xa[worst].mean())),
                "mean_y": _sig(float(ya[worst].mean())),
                "sum_sq_dev_x": _sig(float(wx @ wx)),
                "sum_sq_dev_y": _sig(float(wy @ wy)),
                "sum_cross_dev": _sig(float(wx @ wy)),
            },
            "days_both_in_own_lowest": joint,
            "t_copula_log_likelihood_gain": round(gain, 2),
        },
        answers=[
            number(
                "worst_days_corr",
                out["worst_days_corr"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="correlation of x and y on x's worst 5% of days",
            ),
            number(
                "lower_tail_dependence",
                out["lower_tail_dependence"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe=f"share of x's {k} worst days that are also among y's {k} worst",
            ),
            choice(
                "better_copula",
                cop,
                ["gaussian", "student_t"],
                describe=(
                    "student_t if the Student-t copula's log-likelihood gain exceeds 1.92, "
                    "else gaussian"
                ),
            ),
        ],
    )


@generator("PS-EX-15")
def kelly_estimated_edge(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    p = round(rng.uniform(0.52, 0.62), 3)
    b = round(rng.uniform(0.8, 1.6), 2)
    # Standard errors from 0.02: with 0.01-0.04 full Kelly kept a positive growth at the low
    # end in five items of six, so "does not lose" was a safe guess; now about 40% lose.
    se = round(rng.uniform(0.02, 0.05), 3)
    lower = round(p - 1.645 * se, 4)
    require(lower * (1 + b) - 1 > 0, "no edge at the lower bound")
    k = ctx.calc(
        "optimize.kelly_fraction",
        {"mode": "binary", "win_probability": p, "payoff_ratio": b, "win_probability_lower": lower},
    )
    g = ctx.calc(
        "optimize.log_growth",
        {
            "outcomes": [
                {"ret": b, "probability": lower},
                {"ret": -1.0, "probability": round(1 - lower, 4)},
            ],
            "fraction": float(k["full_kelly"]),
        },
    )
    growth = defined(g["expected_log_growth"], "undefined growth")
    # The sign flag must not flip inside the growth key's 0.0002 tolerance.
    require(abs(float(growth)) > 5e-4, "growth too close to zero")
    return ItemDraft(
        prompt=(
            f"A bet wins {b} per 1 staked with an estimated win probability of {p} (standard "
            f"error {se}); it otherwise loses the stake. Take the low end of the win "
            f"probability as {lower} (a one-sided 95% bound)."
        ),
        answers=[
            number(
                "full_kelly",
                k["full_kelly"],
                rel_tol=0.01,
                abs_tol=0.001,
                describe="full Kelly fraction at the estimated win probability",
            ),
            number(
                "kelly_at_lower",
                defined(k["kelly_at_lower_bound"], "undefined"),
                rel_tol=0.01,
                abs_tol=0.001,
                describe="Kelly fraction at the low end of the win probability",
            ),
            number(
                "growth_full_kelly_at_lower",
                growth,
                rel_tol=0.03,
                abs_tol=0.0002,
                describe=(
                    "log growth per bet at that full Kelly fraction if the true win "
                    "probability is the low end"
                ),
            ),
            flag(
                "full_kelly_loses_at_lower",
                float(growth) < 0,
                describe="true if that growth is negative",
            ),
        ],
    )


@generator("PS-EX-16")
def martingale_ruin(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    p = round(rng.uniform(0.45, 0.5), 3)
    stake = rng.choice([5, 10, 20, 25])
    capital = stake * rng.choice([63, 127, 255, 511, 1023])
    rounds = rng.choice([200, 500, 1000])
    out = ctx.calc(
        "stats.gamblers_ruin",
        {
            "mode": "martingale",
            "win_probability": p,
            "base_stake": stake,
            "capital": capital,
            "rounds": rounds,
        },
    )
    seq = defined(out["prob_sequence_wins"], "undefined")
    return ItemDraft(
        prompt=(
            f"A rule bets {stake} on an even-money outcome that wins with probability {p}, "
            f"doubles the stake after each loss and goes back to {stake} after a win. It has a "
            f"bankroll of {capital} for this, and the profit of each won sequence is withdrawn at "
            f"once, so every sequence starts with the same {capital} available. If a losing "
            "streak leaves too little to cover the next doubled stake, the bankroll is lost and "
            f"the rule stops for good. It is run for at most {rounds} bets. A note says it wins "
            f"{_pct(float(seq), 2)} of its sequences, so it is nearly risk-free."
        ),
        answers=[
            number(
                "max_losing_streak",
                defined(out["max_losing_streak_affordable"], "undefined"),
                abs_tol=0.5,
                describe="longest run of consecutive losses the bankroll can fund",
            ),
            # The exact ruin chance needs a pass over every bet (200-1,000 of them); by hand it
            # is (1 - q^k)^(bets / mean sequence length), which runs up to 3.6% high when the
            # chance is small (k = 10, 200 bets). 5% passes that and still fails one-sequence
            # or one-sequence-per-bet readings, which are off by far more.
            number(
                "prob_bust",
                out["prob_ruin"],
                rel_tol=0.05,
                abs_tol=0.002,
                describe=f"probability the bankroll is lost within the {rounds} bets",
            ),
            number(
                "expected_value",
                out["expected_value"],
                rel_tol=0.03,
                abs_tol=0.5,
                describe=(
                    f"expected profit over the {rounds} bets (withdrawn wins minus losses; no "
                    "bets after a bust)"
                ),
            ),
        ],
    )


@generator("PS-EX-17")
def markov_regimes(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    states = rng.choice([["calm", "stress"], ["calm", "choppy", "stress"]])
    k = len(states)
    # The counts come from one simulated path of daily regimes, so every state is entered
    # about as often as it is left (row and column sums agree to within one), as real counts
    # from one history must.
    probs = []
    for i in range(k):
        stay = rng.uniform(0.9, 0.98) if i == 0 else rng.uniform(0.75, 0.95)
        split = [rng.random() + 0.2 for _ in range(k - 1)]
        moves = iter(w / sum(split) * (1 - stay) for w in split)
        probs.append([stay if j == i else next(moves) for j in range(k)])
    days = rng.randint(1000, 2500)
    counts = [[0] * k for _ in range(k)]
    state = 0
    for _ in range(days - 1):
        u, nxt = rng.random(), 0
        while nxt < k - 1 and u >= probs[state][nxt]:
            u -= probs[state][nxt]
            nxt += 1
        counts[state][nxt] += 1
        state = nxt
    require(all(sum(r) - r[i] >= 5 for i, r in enumerate(counts)), "too few exits")
    require(sum(counts[-1]) >= 30, "too few days in the last state")
    out = ctx.calc("stats.markov_chain_stats", {"counts": counts, "state_names": states})
    last = len(states) - 1
    st = out["state_stats"][last]
    return ItemDraft(
        prompt=(
            f"The table counts the {days - 1} day-to-day moves between market regimes in one "
            f"{days}-day history (row = today, column = tomorrow). Give the chance of staying "
            f"in '{states[last]}', its expected length in days, and the long-run share of days "
            f"in '{states[last]}'."
        ),
        data={"states": states, "transition_counts": counts},
        answers=[
            number(
                "stay_probability",
                st["stay_probability"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="probability of staying one more day",
            ),
            number(
                "expected_duration",
                defined(st["expected_duration"], "undefined"),
                rel_tol=0.02,
                describe="expected length of a spell, in days",
            ),
            number(
                "stationary_share",
                st["stationary_share"],
                rel_tol=0.02,
                abs_tol=0.002,
                describe=(
                    "long-run share of days in that state: its stationary probability under the "
                    "transition matrix estimated from the table (each count over its row total)"
                ),
            ),
        ],
    )


@generator("PS-EX-18")
def scoring_rules(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(200, 400)
    truth = [rng.betavariate(2, 2) for _ in range(n)]
    outcomes = [int(rng.random() < p) for p in truth]
    shrink = rng.uniform(0.3, 0.5)
    over = rng.uniform(0.9, 1.2) if rng.random() < 0.35 else rng.uniform(2.5, 4.0)

    def logit(p: float) -> float:
        return math.log(p / (1 - p))

    # Forecasts come in five values, one per 0.2-wide bin, so the scores and the Murphy
    # decomposition follow from a small table of counts instead of hundreds of log terms.
    grid = [0.1, 0.3, 0.5, 0.7, 0.9]

    def snap(p: float) -> float:
        return grid[min(4, max(0, int(p / 0.2)))]

    timid = [snap(0.5 + shrink * (p - 0.5)) for p in truth]
    bold = [snap(1 / (1 + math.exp(-over * logit(p)))) for p in truth]
    names = rng.sample(["desk_a", "desk_b"], 2)
    out = ctx.calc(
        "stats.scoring_rules",
        {"forecasts": {names[0]: timid, names[1]: bold}, "outcomes": outcomes, "bins": 5},
    )
    scores = {s["name"]: s for s in out["scores"]}
    rel = sorted(float(scores[nm]["reliability"]) for nm in names)
    res = sorted(float(scores[nm]["resolution"]) for nm in names)
    require(rel[1] - rel[0] > max(0.002, 0.2 * rel[1]), "reliability terms too close")
    require(res[1] - res[0] > max(0.002, 0.2 * res[1]), "resolution terms too close")
    table = {}
    for nm, fc in ((names[0], timid), (names[1], bold)):
        table[nm] = {
            "happened": [
                sum(1 for f, o in zip(fc, outcomes, strict=True) if f == g and o) for g in grid
            ],
            "did_not_happen": [
                sum(1 for f, o in zip(fc, outcomes, strict=True) if f == g and not o) for g in grid
            ],
        }
    return ItemDraft(
        prompt=(
            f"Two forecasters gave probabilities for the same {n} events, each forecast being "
            "0.1, 0.3, 0.5, 0.7 or 0.9. For each forecaster the data count, per forecast value, "
            "the events that happened and those that did not. Score them with log loss (natural "
            "log) and the Brier score, and use the Murphy decomposition of the Brier score with "
            "5 equal-width bins (0-0.2, 0.2-0.4, ..., each holding one forecast value) to say "
            "which is better calibrated and which has more resolution."
        ),
        data={"forecast_values": grid, **table},
        answers=[
            number(
                f"log_loss_{names[0]}",
                scores[names[0]]["log_loss"],
                rel_tol=0.01,
                describe=f"mean log loss of {names[0]}",
            ),
            number(
                f"log_loss_{names[1]}",
                scores[names[1]]["log_loss"],
                rel_tol=0.01,
                describe=f"mean log loss of {names[1]}",
            ),
            number(
                f"brier_{names[1]}",
                scores[names[1]]["brier_score"],
                rel_tol=0.01,
                describe=f"Brier score of {names[1]}",
            ),
            choice(
                "better_calibrated",
                str(out["best_calibrated"]),
                names,
                describe="forecaster with the lower reliability term",
            ),
            choice(
                "higher_resolution",
                str(out["sharpest"]),
                names,
                describe=(
                    "forecaster with the higher resolution term (bin-weighted squared gap "
                    "between each bin's event rate and the overall event rate)"
                ),
            ),
        ],
    )


@generator("PS-EX-19")
def power_reading(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    # At least 50 returns: the exact power needs the noncentral t, which cannot be done by
    # hand. From n = 50 the usual hand route, Phi(d sqrt(n) - t crit), stays within the
    # power key's band (at n = 20 it was up to 15% off); the detectable effect
    # (t crit + t_0.80) / sqrt(n) is within its band at any n.
    n = rng.randint(50, 150)
    true_d = rng.uniform(0.0, 0.08)
    sd = rng.uniform(0.005, 0.02)
    x = [round(rng.gauss(true_d * sd, sd), 6) for _ in range(n)]
    t = ctx.calc("stats.t_test", {"kind": "one_sample", "x": x})
    require(float(t["p_value"]) > 0.1, "result is significant")
    matters = round(rng.uniform(0.2, 0.5), 2)
    out = ctx.calc(
        "stats.power_analysis",
        {
            "test": "one_sample_t",
            "n": n,
            "effect_size": matters,
            "effect_that_matters": matters,
            "observed_p_value": round(float(t["p_value"]), 4),
        },
    )
    pw = defined(out["power_at_effect_that_matters"], "undefined power")
    require(abs(float(pw) - 0.8) > 0.05, "power too close to 80%")
    # The two-sided solver sometimes returns the mirror root (-d); the key is the positive d.
    require(float(out["minimum_detectable_effect"]) > 0, "negative detectable effect")
    return ItemDraft(
        prompt=(
            f"A one-sample t-test of {n} daily returns against zero gave p = "
            f"{float(t['p_value']):.3f}, and the note concludes the strategy has no edge. The "
            f"smallest effect worth acting on is a Cohen's d of {matters}. Use a two-sided test at "
            "5% and 80% target power."
        ),
        answers=[
            number(
                "power_at_effect_that_matters",
                pw,
                rel_tol=0.03,
                abs_tol=0.01,
                describe="power to detect that effect at this n",
            ),
            number(
                "minimum_detectable_effect",
                out["minimum_detectable_effect"],
                rel_tol=0.03,
                describe="smallest d detectable with 80% power",
            ),
            flag(
                "can_rule_out_effect",
                bool(out["can_rule_out_effect_that_matters"]),
                describe=(
                    "true if the test's power at the effect that matters is at least 80%, so the "
                    "non-significant result rules that effect out"
                ),
            ),
        ],
    )
