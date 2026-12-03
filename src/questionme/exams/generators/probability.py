"""Exam generators for the probability and statistics pack (PS-EX-01 to PS-EX-19)."""

from __future__ import annotations

import math

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number, pick
from questionme.exams.generators._common import defined, require, returns_path


def _pct(x: float, places: int = 1) -> str:
    return f"{100 * x:.{places}f}%"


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
    out = ctx.calc(
        "stats.newey_west_tstat",
        {"values": values, "overlap_horizon": horizon} if planted else {"values": values},
    )
    nw_t = defined(out["newey_west_t"], "no t-statistic")
    naive_t = defined(out["naive_t"], "no naive t")
    require(abs(abs(float(nw_t)) - 1.96) > 0.25, "robust t too close to the cut-off")
    return ItemDraft(
        prompt=(
            f"A backtest scores each signal by its {horizon}-day forward return and takes a new "
            f"observation every {step} trading day{'s' if step > 1 else ''}. It reports a mean of "
            f"{float(out['mean']):.5f} with a t-statistic of {float(naive_t):.2f} from the plain "
            "standard error. Use Newey-West errors with lags of at least the overlap (horizon "
            "minus one) when windows overlap, and the default lag rule otherwise."
        ),
        data={"forward_returns": values},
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
    sr_annual = round(rng.uniform(0.8, 2.6), 2)
    sr = round(sr_annual / math.sqrt(252), 5)
    skew = round(rng.uniform(-1.2, 0.3), 2)
    kurt = round(rng.uniform(0.0, 6.0), 2)
    var = round(rng.uniform(0.2, 1.0) / 252, 6)
    inputs = {"sharpe": sr, "n": n, "skewness": skew, "excess_kurtosis": kurt, "trials": trials}
    if trials > 1:
        inputs["trial_sharpe_variance"] = var
    out = ctx.calc("stats.deflated_sharpe_ratio", inputs)
    dsr = float(out["deflated_sharpe_ratio"])
    require(abs(dsr - 0.95) > 0.02, "too close to the cut-off")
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


_DISTORTIONS = ["spread_hidden", "dominant_contributor", "simpson_reversal"]


@generator("PS-EX-06")
def averages_hide(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    kind = rng.choice(_DISTORTIONS)
    if kind == "simpson_reversal":
        rows, groups = [], ["small_caps", "mid_caps", "large_caps"][: rng.choice([2, 3])]
        bases = sorted(rng.uniform(0.3, 0.8) for _ in groups)
        rng.shuffle(groups)
        for k, g in enumerate(groups):
            base = bases[k]
            edge = rng.uniform(0.03, 0.08)
            # rule a trades mostly where wins come easily, so it looks better pooled
            heavy_a = k == len(groups) - 1 or (k > 0 and rng.random() < 0.5)
            ta = rng.randint(250, 600) if heavy_a else rng.randint(30, 80)
            tb = rng.randint(30, 80) if heavy_a else rng.randint(250, 600)
            rows.append(
                {"stratum": g, "arm": "a", "successes": round(ta * (base - edge)), "trials": ta}
            )
            rows.append({"stratum": g, "arm": "b", "successes": round(tb * base), "trials": tb})
        out = ctx.calc("stats.stratified_comparison", {"rows": rows})
        require(bool(out["reversal"]), "no reversal in this draw")
        diffs = [s["difference"] for s in out["strata"]]
        summ = ctx.calc("stats.summary_statistics", {"values": diffs})
        return ItemDraft(
            prompt=(
                "Two entry rules, a and b, were compared on win rate. The pooled table says rule "
                f"{'a' if float(out['pooled_difference']) > 0 else 'b'} wins more often, so the "
                "note recommends it. The rows give wins and trades by market-cap group. Report "
                "the share of groups in which rule a has the higher win rate."
            ),
            data={"rows": rows},
            answers=[
                choice("distortion", kind, _DISTORTIONS, describe="what the pooled figure hides"),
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
    if kind == "dominant_contributor":
        n = rng.randint(20, 60)
        pnl = [round(rng.gauss(-40, 100), 2) for _ in range(n)]
        pnl[rng.randrange(n)] = round(rng.uniform(3000, 9000), 2)
        summ = ctx.calc("stats.summary_statistics", {"values": pnl})
        contrib = ctx.calc(
            "stats.contribution_breakdown",
            {
                "items": [{"label": f"T{k + 1:02d}", "value": v} for k, v in enumerate(pnl)],
                "top_k": 1,
            },
        )
        require(float(contrib["total_without_top1"]) < 0, "the rest should lose money")
        return ItemDraft(
            prompt=(
                f"A strategy's {n} trades averaged {float(summ['mean']):.2f} per trade, and the "
                "note calls the edge steady. The trade P/L is listed."
            ),
            data={"trade_pnl": pnl},
            answers=[
                choice("distortion", kind, _DISTORTIONS, describe="what the average hides"),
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
    n = rng.randint(120, 250)
    mean = rng.uniform(5, 20)
    calm = [round(rng.gauss(mean, 20), 2) for _ in range(n)]
    shocks = rng.randint(3, 8)
    hit = rng.uniform(15, 35) * mean
    wild = [
        round(mean * (1 + shocks * (1 + hit / mean) / n) + rng.gauss(0, 15), 2) for _ in range(n)
    ]
    for k in rng.sample(range(n), shocks):
        wild[k] = round(-hit * rng.uniform(0.8, 1.2), 2)
    s_calm = ctx.calc("stats.summary_statistics", {"values": calm})
    s_wild = ctx.calc("stats.summary_statistics", {"values": wild})
    require(
        abs(float(s_calm["mean"]) - float(s_wild["mean"])) < 0.3 * abs(float(s_calm["mean"])),
        "means too far apart",
    )
    return ItemDraft(
        prompt=(
            f"Two strategies made {float(s_calm['mean']):.2f} and {float(s_wild['mean']):.2f} a "
            "day on average, so the note treats them as interchangeable. Their daily P/L is "
            "listed. Use the sample standard deviation."
        ),
        data={"strategy_a": calm, "strategy_b": wild},
        answers=[
            choice("distortion", kind, _DISTORTIONS, describe="what the averages hide"),
            number(
                "std_a",
                defined(s_calm["std"], "undefined"),
                rel_tol=0.02,
                describe="standard deviation of strategy a's daily P/L",
            ),
            number(
                "std_b",
                defined(s_wild["std"], "undefined"),
                rel_tol=0.02,
                describe="standard deviation of strategy b's daily P/L",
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
    out = ctx.calc(
        "stats.clt_approximation_error",
        {"sample": sample, "n": n, "z": 2.0, "tail": tail, "replications": 20000, "seed": 1},
    )
    require(abs(float(out["relative_error"]) - 0.2) > 0.08, "too close to the adequacy line")
    return ItemDraft(
        prompt=(
            "A risk note uses a normal approximation for the "
            f"{'loss' if tail == 'lower' else 'gain'} "
            f"tail of the average of {n} draws from these {desc}: the chance the mean lands more "
            f"than 2 standard errors {'below' if tail == 'lower' else 'above'} the true mean. The "
            "sample is listed. Resample from it (with replacement) to get the exact tail "
            "probability, and call the normal approximation adequate when its relative error "
            "is under 20%."
        ),
        data={"sample": sample},
        answers=[
            number(
                "skewness", out["skewness"], rel_tol=0.03, abs_tol=0.03, describe="sample skewness"
            ),
            number(
                "exact_tail_probability",
                out["exact_tail_probability"],
                rel_tol=0.12,
                abs_tol=0.003,
                describe="tail probability of the mean, as a decimal",
            ),
            flag(
                "normal_adequate",
                bool(out["adequate"]),
                describe="true if the normal approximation is within 20% of the exact probability",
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
    robust = "newey_west" if pattern == "autocorrelated" else "robust"
    plain = ctx.calc("regression.ols", {"y": y, "x": xs})
    fixed = ctx.calc("regression.ols", {"y": y, "x": xs, "errors": robust})
    diag = ctx.calc(
        "regression.residual_diagnostics",
        {"y": y, "x": xs, "coefficient_of_interest": "x1" if pattern == "autocorrelated" else "x2"},
    )
    coefs = {c["name"]: c for c in fixed["coefficients"]}
    for name in ("x1", "x2"):
        t = defined(coefs[name]["t_stat"], "undefined t")
        require(abs(abs(float(t)) - 1.96) > 0.2, "a robust t is too close to the cut-off")
    survivors = [nm for nm in ("x1", "x2") if abs(float(coefs[nm]["t_stat"])) > 1.96]
    lb, bp = float(diag["ljung_box_pvalue"]), float(diag["breusch_pagan_pvalue"])
    require(
        min(abs(lb - 0.05), abs(bp - 0.05)) > 0.015 and (lb < 0.05 or bp < 0.05),
        "residual tests ambiguous",
    )
    plain_rows = "; ".join(
        f"{c['name']}: estimate {float(c['estimate']):.4f}, t {float(c['t_stat']):.2f}"
        for c in plain["coefficients"]
    )
    flagged = [nm for nm, p in (("autocorrelation", lb), ("changing_variance", bp)) if p < 0.05]
    return ItemDraft(
        prompt=(
            f"A plain OLS fit of y on x1 and x2 with an intercept reports {plain_rows}. Check "
            "the residuals (Ljung-Box with 10 lags, Breusch-Pagan) at 5%, then redo the "
            f"t-statistics with {'Newey-West' if robust == 'newey_west' else 'HC3 robust'} "
            "errors (default lags)."
        ),
        data={"y": y, **xs},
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
                rel_tol=0.05,
                abs_tol=0.05,
                describe="t-statistic of x1 with the robust errors",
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
        x = [100.0]
        for _ in range(n - 1):
            x.append(x[-1] + rng.gauss(0, 1))
        if coint:
            h = rng.uniform(0.5, 2.0)
            phi = rng.uniform(0.7, 0.92)
            s = [0.0]
            for _ in range(n - 1):
                s.append(phi * s[-1] + rng.gauss(0, 1))
            y = [10 + h * a + b for a, b in zip(x, s, strict=True)]
        else:
            y = [100.0]
            for _ in range(n - 1):
                y.append(y[-1] + rng.gauss(0, 1))
        xs, ys = [round(v, 3) for v in x], [round(v, 3) for v in y]
        out = ctx.calc("timeseries.cointegration", {"y": ys, "x": xs})
        require(
            bool(out["cointegrated_at_5pct"]) == coint and abs(float(out["p_value"]) - 0.05) > 0.02,
            "test disagrees with construction",
        )
        outs.append(out)
        data[name] = {"y": ys, "x": xs}
    first = next(k for k, c in enumerate(truth) if c)
    hl = defined(outs[first]["spread_half_life"], "no half-life")
    return ItemDraft(
        prompt=(
            "Three pairs of daily prices are listed. A note regressed y on x in levels for each "
            "and calls every pair with a high R-squared a tradable spread. Test each pair with "
            "Engle-Granger at 5%, then give the hedge ratio and spread half-life of "
            f"{names[first]}."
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
                rel_tol=0.02,
                describe=f"OLS hedge ratio of y on x for {names[first]}",
            ),
            number(
                "half_life",
                hl,
                rel_tol=0.15,
                describe=f"half-life of the {names[first]} spread, in days",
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
    return ItemDraft(
        prompt=(
            f"Daily returns are listed; the last day was a {_pct(abs(shock))} "
            f"{'drop' if shock < 0 else 'jump'}. Fit a GARCH(1,1) with normal errors and give "
            f"the persistence, the long-run volatility and the forecast volatility {steps} days "
            "ahead, both annualised with 252 days."
        ),
        data={"daily_returns": rets},
        answers=[
            number(
                "persistence",
                out["persistence"],
                rel_tol=0.02,
                abs_tol=0.01,
                describe="alpha plus beta",
            ),
            number(
                "long_run_vol",
                lr,
                rel_tol=0.1,
                describe="annualised long-run volatility, as a decimal",
            ),
            number(
                f"forecast_vol_{steps}d",
                out["forecast_vol_annualised"][steps - 1],
                rel_tol=0.1,
                describe=f"annualised volatility forecast for day {steps}, as a decimal",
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
    var = [round(sigma * z, 2)] * days
    es = [round(sigma * es_k, 2)] * days
    out = ctx.calc(
        "risk.var_backtest",
        {"pnl": pnl, "var_forecasts": var, "es_forecasts": es, "confidence": conf},
    )
    require(int(out["exceedances"]) >= 2, "too few exceedances")
    kp = float(out["kupiec_pvalue"])
    require(abs(kp - 0.05) > 0.015, "Kupiec p too close to 5%")
    return ItemDraft(
        prompt=(
            f"A desk's daily {int(conf * 100)}% VaR is a normal-model {var[0]:,.2f} and its "
            f"Expected Shortfall forecast is {es[0]:,.2f}, every day for {days} days. Realised "
            "P/L is listed. Backtest the VaR."
        ),
        data={"pnl": pnl},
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
    pot, emp = float(out["pot_quantile"]), float(out["empirical_quantile"])
    return ItemDraft(
        prompt=(
            f"A risk report needs the {target * 100:g}% loss quantile from {n} daily losses "
            "(positive numbers, listed), which is beyond what the sample can show directly. "
            "Fit a generalised Pareto distribution by maximum likelihood to the losses above "
            "the 90th percentile and estimate the quantile."
        ),
        data={"losses": losses},
        answers=[
            number(
                "shape_xi", out["shape_xi"], rel_tol=0.1, abs_tol=0.05, describe="fitted GPD shape"
            ),
            number(
                "pot_quantile",
                out["pot_quantile"],
                rel_tol=0.12,
                describe="peaks-over-threshold estimate of the target quantile",
            ),
            flag(
                "pot_above_empirical",
                pot > emp,
                describe="true if the estimate exceeds the empirical quantile",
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
    return ItemDraft(
        prompt=(
            "Two assets' daily returns are listed. Their correlation is "
            f"{float(out['pearson']):.2f}, "
            "and a hedge assumes that holds on bad days too. Using the worst 5% of days for x, "
            "give the correlation on those days and the empirical lower-tail dependence (from "
            "ranks), and say which copula fits better: Student-t only if its best log-likelihood "
            "gain over the Gaussian copula with the same Kendall-implied correlation exceeds 1.92."
        ),
        data={"x": x, "y": y},
        answers=[
            number(
                "worst_days_corr",
                out["worst_days_corr"],
                rel_tol=0.05,
                abs_tol=0.03,
                describe="correlation on x's worst 5% of days",
            ),
            number(
                "lower_tail_dependence",
                out["lower_tail_dependence"],
                rel_tol=0.05,
                abs_tol=0.03,
                describe="share of x's worst 5% days that are also y's worst 5%",
            ),
            choice(
                "better_copula",
                cop,
                ["gaussian", "student_t"],
                describe="copula with the higher likelihood",
            ),
        ],
    )


@generator("PS-EX-15")
def kelly_estimated_edge(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    p = round(rng.uniform(0.52, 0.62), 3)
    b = round(rng.uniform(0.8, 1.6), 2)
    se = round(rng.uniform(0.01, 0.04), 3)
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
    require(abs(float(growth)) > 1e-4, "growth too close to zero")
    return ItemDraft(
        prompt=(
            f"A bet wins {b} per 1 staked with an estimated win probability of {p} (standard "
            f"error {se}); it otherwise loses the stake. Take the low end of the edge as {lower} "
            "(a one-sided 95% bound)."
        ),
        answers=[
            number(
                "full_kelly",
                k["full_kelly"],
                rel_tol=0.01,
                abs_tol=0.001,
                describe="full Kelly fraction at the estimate",
            ),
            number(
                "kelly_at_lower",
                defined(k["kelly_at_lower_bound"], "undefined"),
                rel_tol=0.01,
                abs_tol=0.001,
                describe="Kelly fraction at the low end",
            ),
            number(
                "growth_full_kelly_at_lower",
                growth,
                rel_tol=0.03,
                abs_tol=0.0002,
                describe="log growth per bet at full Kelly if the true edge is the low end",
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
            f"doubles the stake after each loss and goes back to {stake} after a win. It starts "
            f"with {capital} and stops when it cannot cover the next stake. A note says it "
            f"wins {_pct(float(seq), 2)} of its sequences, so it is nearly risk-free over "
            f"{rounds} bets."
        ),
        answers=[
            number(
                "max_losing_streak",
                defined(out["max_losing_streak_affordable"], "undefined"),
                abs_tol=0.5,
                describe="longest losing streak the capital can fund",
            ),
            number(
                "prob_bust",
                out["prob_ruin"],
                rel_tol=0.03,
                abs_tol=0.002,
                describe=f"probability of a busting streak within {rounds} bets",
            ),
            number(
                "expected_value",
                out["expected_value"],
                rel_tol=0.03,
                abs_tol=0.5,
                describe=f"expected profit over the {rounds} bets",
            ),
        ],
    )


@generator("PS-EX-17")
def markov_regimes(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    states = rng.choice([["calm", "stress"], ["calm", "choppy", "stress"]])
    k = len(states)
    counts = []
    for i in range(k):
        stay = rng.uniform(0.75, 0.97)
        total = rng.randint(40, 400) if i else rng.randint(400, 1200)
        row = [0] * k
        row[i] = round(total * stay)
        rest = total - row[i]
        others = [j for j in range(k) if j != i]
        for j in others[:-1]:
            row[j] = rng.randint(0, rest)
            rest -= row[j]
        row[others[-1]] = rest
        counts.append(row)
    require(all(sum(r) - r[i] >= 3 for i, r in enumerate(counts)), "too few exits")
    out = ctx.calc("stats.markov_chain_stats", {"counts": counts, "state_names": states})
    last = len(states) - 1
    st = out["state_stats"][last]
    return ItemDraft(
        prompt=(
            "The table counts day-to-day moves between market regimes (row = today, column = "
            f"tomorrow). Give the chance of staying in '{states[last]}', its expected length "
            f"in days, and the long-run share of days in '{states[last]}'."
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
                describe="long-run share of days in that state",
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
    over = rng.uniform(2.5, 4.0)

    def logit(p: float) -> float:
        return math.log(p / (1 - p))

    timid = [round(0.5 + shrink * (p - 0.5), 3) for p in truth]
    bold = [round(min(0.995, max(0.005, 1 / (1 + math.exp(-over * logit(p))))), 3) for p in truth]
    names = rng.sample(["desk_a", "desk_b"], 2)
    out = ctx.calc(
        "stats.scoring_rules",
        {"forecasts": {names[0]: timid, names[1]: bold}, "outcomes": outcomes},
    )
    require(out["best_calibrated"] != out["sharpest"], "one forecaster is best at both")
    scores = {s["name"]: s for s in out["scores"]}
    return ItemDraft(
        prompt=(
            f"Two forecasters gave probabilities for the same {n} events; the outcomes are "
            "listed (1 = happened). Score them with log loss (natural log) and the Brier score, "
            "and use the Murphy decomposition with 10 equal-width bins to say which is better "
            "calibrated and which is sharper."
        ),
        data={"forecasts": {names[0]: timid, names[1]: bold}, "outcomes": outcomes},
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
                "sharper",
                str(out["sharpest"]),
                names,
                describe="forecaster whose forecasts spread further from the base rate",
            ),
        ],
    )


@generator("PS-EX-19")
def power_reading(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(20, 150)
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
    return ItemDraft(
        prompt=(
            f"A one-sample t-test of {n} daily returns against zero gave p = "
            f"{float(t['p_value']):.3f}, and the note concludes the strategy has no edge. The "
            f"smallest effect worth acting on is a Cohen's d of {matters}. Use a two-sided test at "
            "5% and 80% target power."
        ),
        data={"daily_returns": x},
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
                describe="true if the test was powerful enough to rule out the effect that matters",
            ),
        ],
    )
