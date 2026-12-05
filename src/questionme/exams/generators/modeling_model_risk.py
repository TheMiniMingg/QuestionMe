"""Exam generators for the modeling, model risk and computational methods pack (domain 29).

Prices and P/L come from the options calculations, simulation noise from the Monte Carlo
error calculation, range checks from the extrapolation scan, scores from calibration
tables and per-version results from the results-by-version calculation.
"""

from __future__ import annotations

import math
from typing import Any

from questionme.exams import (
    ExamGenerationError,
    GenContext,
    ItemDraft,
    choice,
    flag,
    generator,
    number,
    pick,
)

from ._shared import retry


def _bs_call(spot: float, strike: float, t: float, vol: float, rate: float = 0.04) -> float:
    """Black-Scholes call, used only to screen draws (the key comes from the grid)."""
    d1 = (math.log(spot / strike) + (rate + vol * vol / 2) * t) / (vol * math.sqrt(t))
    d2 = d1 - vol * math.sqrt(t)
    n = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))  # noqa: E731
    return spot * n(d1) - strike * math.exp(-rate * t) * n(d2)


def _bs_delta(spot: float, strike: float, t: float, vol: float, rate: float = 0.04) -> float:
    d1 = (math.log(spot / strike) + (rate + vol * vol / 2) * t) / (vol * math.sqrt(t))
    return 0.5 * (1 + math.erf(d1 / math.sqrt(2)))


@generator("MO-EX-01")
def decisive_assumption(ctx: GenContext) -> ItemDraft:
    return retry(lambda: _decisive_assumption(ctx))


def _decisive_assumption(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(50, 300), 2)
    strike = round(spot * rng.uniform(0.95, 1.08), 0)
    days = rng.randint(30, 90)
    tte = days / 365
    vol = round(rng.uniform(0.2, 0.6), 3)
    entry = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": tte,
            "rate": 0.04,
            "vol": vol,
            "option_type": "call",
        },
    )
    m0 = round(rng.uniform(0.03, 0.08), 3)
    move_range = [round(m0 - rng.uniform(0.02, 0.1), 3), round(m0 + rng.uniform(0.01, 0.05), 3)]
    d0 = rng.randint(5, 15)
    day_range = [max(1, d0 - rng.randint(2, 4)), min(d0 + rng.randint(3, 20), days - 1)]
    vol_range = [round(-rng.uniform(0.02, 0.15), 3), round(rng.uniform(0.01, 0.05), 3)]
    # The premium paid is shown (to the cent) and the P/L is marked against it, so the base
    # case needs one Black-Scholes price at the exit, not two.
    premium = round(float(entry["price"]), 2)
    leg = {
        "kind": "call",
        "quantity": 1,
        "strike": strike,
        "time_to_expiry": tte,
        "vol": vol,
        "entry_price": premium,
    }
    exit_s = spot * (1 + m0)

    def tolerance(base: float) -> float:
        # The base P/L is keyed to about 1% of the contract's exit value (a hand
        # Black-Scholes price is good to that), so each wrong reading must miss by more.
        return max(1.0, 0.01 * (100 * premium + base))

    def wrong_reading_close(base: float) -> bool:
        wrong = {
            "per share": base / 100,
            "no time passing": 100 * (_bs_call(exit_s, strike, tte, vol) - premium),
            "252-day year": 100 * (_bs_call(exit_s, strike, (days - d0) / 252, vol) - premium),
            "252-day year, premium repriced": 100
            * (
                _bs_call(exit_s, strike, (days - d0) / 252, vol)
                - _bs_call(spot, strike, days / 252, vol)
            ),
            "intrinsic value at exit": 100 * (max(exit_s - strike, 0.0) - premium),
            "delta times the move": 100 * _bs_delta(spot, strike, tte, vol) * spot * m0,
        }
        return any(
            abs(w - base) < 1.5 * max(tolerance(base), 0.02 * abs(w)) for w in wrong.values()
        )

    # Screen the draw before the scenario grids are run (the grids confirm it below).
    approx = 100 * (_bs_call(exit_s, strike, tte - d0 / 365, vol) - premium)
    if not approx > 0 or wrong_reading_close(approx):
        raise ExamGenerationError("base case loses, or a wrong reading lands too close")
    grid = ctx.calc(
        "options.scenario_grid",
        {
            "spot": spot,
            "legs": [leg],
            "rate": 0.04,
            "price_moves": [move_range[0], m0, move_range[1]],
            "days_forward": [day_range[0], d0, day_range[1]],
        },
    )
    by_day = {float(r["days_forward"]): r["pnl"] for r in grid["rows"]}
    base = by_day[float(d0)][1]
    vol_lo = ctx.calc(
        "options.scenario_grid",
        {
            "spot": spot,
            "legs": [leg],
            "rate": 0.04,
            "price_moves": [m0],
            "days_forward": [d0],
            "vol_shift": vol_range[0],
        },
    )
    vol_hi = ctx.calc(
        "options.scenario_grid",
        {
            "spot": spot,
            "legs": [leg],
            "rate": 0.04,
            "price_moves": [m0],
            "days_forward": [d0],
            "vol_shift": vol_range[1],
        },
    )
    ends = {
        "price_move": [by_day[float(d0)][0], by_day[float(d0)][2]],
        "holding_days": [by_day[float(day_range[0])][1], by_day[float(day_range[1])][1]],
        "vol_change": [vol_lo["rows"][0]["pnl"][0], vol_hi["rows"][0]["pnl"][0]],
    }
    if not base > 0:
        raise ExamGenerationError("base case must favour the trade")
    if abs(approx - float(base)) > 0.01:
        raise ExamGenerationError("local Black-Scholes disagrees with the scenario grid")
    if wrong_reading_close(float(base)):
        raise ExamGenerationError("a wrong reading lands too close to the base P/L")
    # Each assumption's worse endpoint decides the pick: keep it clearly away from zero P/L,
    # by more than a few percent of the premium, so hand precision cannot flip it.
    margin = max(10.0, 0.05 * float(base), 3 * premium)
    if any(abs(float(min(v))) < margin for v in ends.values()):
        raise ExamGenerationError("a range endpoint sits too close to zero P/L")
    decisive = sorted(k for k, v in ends.items() if min(v) <= 0)
    if not decisive:
        raise ExamGenerationError("no assumption flips the decision in this draw")
    return ItemDraft(
        prompt=(
            f"A plan buys one {strike:g} call (one contract of 100 shares) on a stock at {spot} "
            f"with {days} days to expiry (a 365-day year), priced at {vol:.1%} volatility and a "
            f"4% rate, for a premium of {premium:.2f} per share. P/L is the contract's "
            "Black-Scholes value at the sale minus the premium paid. The base case is a "
            f"{m0:+.1%} move, sold after {d0} days, with volatility unchanged. Each "
            "assumption has a plausible range; "
            "volatility changes are in absolute volatility points (-0.05 takes "
            f"{vol:.1%} to {vol - 0.05:.1%})."
        ),
        data={
            "price_move_range": move_range,
            "holding_days_range": day_range,
            "vol_change_range": vol_range,
        },
        answers=[
            number(
                "base_pnl",
                base,
                rel_tol=0.02,
                abs_tol=round(tolerance(float(base)), 2),
                abs_tol_note="1% of the contract's value at the sale, or 1 dollar if more",
                describe="P/L of the base case in dollars for the contract",
            ),
            pick(
                "decisive_assumptions",
                decisive,
                list(ends),
                describe=(
                    "every assumption whose range alone, others at base, "
                    "can make the P/L zero or negative"
                ),
            ),
        ],
    )


@generator("MO-EX-02")
def reproducible_simulation(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    centre = rng.uniform(0.45, 0.65)
    spread = rng.uniform(0.003, 0.03)
    seeds = [round(rng.gauss(centre, spread), 4) for _ in range(rng.randint(6, 12))]
    threshold = round(centre + rng.uniform(-2.5, 2.5) * spread, 3)
    est = seeds[0]
    paths = rng.choice([2_000, 5_000, 10_000, 50_000])
    # The run's own standard error for a simulated probability over independent paths.
    published_se = round((est * (1 - est) / paths) ** 0.5, 4)
    out = ctx.calc(
        "numerics.monte_carlo_error",
        {
            "estimate": est,
            "standard_error": published_se,
            "seed_estimates": seeds,
            "decision_threshold": threshold,
        },
    )
    if out["seed_spread_std"] is None or out["decision_could_flip"] is None:
        raise ExamGenerationError("seed spread or flip flag not computed")
    # The spread key allows 2%; keep the threshold's distance well clear of 1.96 noise
    # units so that tolerance (or a population sd) cannot flip the flag.
    z = out["distance_to_threshold_in_se"]
    if z is None or abs(float(z) - 1.96) <= 0.1:
        raise ExamGenerationError("threshold too close to the 1.96 cut-off")
    return ItemDraft(
        prompt=(
            f"A simulated probability of profit is {est} on the published run of {paths:,} "
            f"paths, which reports a standard error of {published_se}. The same simulation "
            f"was run with {len(seeds)} seeds; estimates_by_seed lists all {len(seeds)} "
            "estimates, the first being the published run. The engine trades if the "
            f"probability is above {threshold}. Treat the decision as able to flip if the "
            f"threshold lies within 1.96 times the larger of the reported standard error and "
            f"the seed spread of the published estimate."
        ),
        data={
            "published_estimate": est,
            "published_standard_error": published_se,
            "paths": paths,
            "estimates_by_seed": seeds,
            "decision_threshold": threshold,
        },
        answers=[
            number(
                "seed_spread",
                out["seed_spread_std"],
                rel_tol=0.02,
                describe=(
                    f"sample standard deviation (n - 1) of the {len(seeds)} estimates across "
                    "seeds, the published one included"
                ),
            ),
            flag(
                "decision_could_flip",
                bool(out["decision_could_flip"]),
                describe="true if simulation noise alone could cross the threshold",
            ),
        ],
    )


@generator("MO-EX-03")
def out_of_range_use(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    dte_lo, dte_hi = rng.randint(10, 30), rng.randint(45, 90)
    m_lo, m_hi = round(rng.uniform(0.85, 0.95), 2), round(rng.uniform(1.05, 1.15), 2)
    fit_dte = [rng.randint(dte_lo, dte_hi) for _ in range(40)]
    fit_m = [round(rng.uniform(m_lo, m_hi), 3) for _ in range(40)]
    uses: dict[str, dict[str, float]] = {}
    outside: list[str] = []
    for i in range(5):
        name = f"U{i + 1}"
        dte = (
            rng.randint(min(fit_dte), max(fit_dte))
            if rng.random() < 0.7
            else rng.choice([rng.randint(0, 7), rng.randint(100, 200)])
        )
        mny = (
            round(rng.uniform(min(fit_m), max(fit_m)), 3)
            if rng.random() < 0.75
            else round(rng.uniform(0.6, 0.8), 3)
        )
        uses[name] = {"days_to_expiry": dte, "moneyness": mny}
        out = ctx.calc(
            "numerics.extrapolation_scan",
            {"data_x": fit_dte, "eval_x": [dte], "data_y": fit_m, "eval_y": [mny]},
        )
        if out["points_outside_range"] > 0:
            outside.append(name)
    return ItemDraft(
        prompt=(
            "A volatility model was fitted on the option points listed (days to expiry and "
            "moneyness = strike / spot). It is now used for the cases listed. A use is outside "
            "the model's range if either input falls outside the fitted data's range."
        ),
        data={"fitted_days_to_expiry": fit_dte, "fitted_moneyness": fit_m, "uses": uses},
        answers=[
            pick(
                "outside_range",
                outside,
                list(uses),
                describe="every use with an input outside the fitted range",
            )
        ],
    )


def _calibration_bins(out: dict[str, Any]) -> list[dict[str, Any]]:
    """The calculation's own bins as a table: count, mean forecast and events per bin."""
    rows = []
    for r in out["rows"]:
        lo, hi, c = float(r["lower"]), float(r["upper"]), int(r["count"])
        rows.append(
            {
                "bin": f"[{lo:.1f}, {hi:.1f}{']' if hi >= 1 else ')'}",
                "count": c,
                "mean_forecast": round(float(r["mean_forecast"]), 4) if c else None,
                "events": round(float(r["observed_rate"]) * c) if c else 0,
            }
        )
    return rows


def _unweighted_ece(out: dict[str, Any]) -> float:
    """The common wrong ECE: the plain mean of |mean forecast - observed rate| over the
    non-empty bins, ignoring how many forecasts each bin holds."""
    gaps = [
        abs(float(r["mean_forecast"]) - float(r["observed_rate"]))
        for r in out["rows"]
        if r["count"]
    ]
    return sum(gaps) / len(gaps)


@generator("MO-EX-04")
def challenger_scores(ctx: GenContext) -> ItemDraft:
    return retry(lambda: _challenger_scores(ctx))


def _challenger_scores(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(300, 500)
    # Mid-range events are common and extreme ones rare, so the bins hold very different
    # counts and a count-weighted ECE differs from a plain mean over the bins.
    truth = [0.05 + 0.9 * rng.betavariate(3, 3) for _ in range(n)]
    outcomes = [1 if rng.random() < p else 0 for p in truth]
    noise_a, noise_b = rng.sample([0.03, 0.12, 0.25], 2)
    bias_b = rng.choice([-0.1, 0.0, 0.1])

    def clip(p: float) -> float:
        q = round(min(max(p, 0.01), 0.99), 3)
        # Keep forecasts off the bin edges (multiples of 0.1) so each sits inside its bin.
        return round(q + 0.001, 3) if round(q * 1000) % 100 == 0 else q

    model = [clip(p + rng.gauss(0, noise_a)) for p in truth]
    challenger = [clip(p + bias_b + rng.gauss(0, noise_b)) for p in truth]
    out_m = ctx.calc(
        "stats.calibration_table", {"probabilities": model, "outcomes": outcomes, "bins": 10}
    )
    out_c = ctx.calc(
        "stats.calibration_table", {"probabilities": challenger, "outcomes": outcomes, "bins": 10}
    )
    em, ec = out_m["expected_calibration_error"], out_c["expected_calibration_error"]
    if abs(em - ec) < 0.02:
        raise ExamGenerationError("models too close to call")
    # The keys allow 0.003 and the tables give the right ECEs to about 1e-4: the plain mean
    # over the bins must miss each by more than twice that.
    for out in (out_m, out_c):
        if abs(_unweighted_ece(out) - float(out["expected_calibration_error"])) <= 0.006:
            raise ExamGenerationError("the unweighted ECE lands too close to the right one")
    return ItemDraft(
        prompt=(
            f"A model and a challenger forecast the same {n} events. Each one's forecasts are "
            "grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), ..., [0.8, 0.9) and "
            "[0.9, 1.0]: each bin includes its lower edge, and the last also includes 1.0. "
            "The tables give each bin's count, mean forecast and number of events that "
            "happened. Score each by expected calibration error."
        ),
        data={"model": _calibration_bins(out_m), "challenger": _calibration_bins(out_c)},
        answers=[
            number(
                "model_error",
                em,
                abs_tol=0.003,
                describe=(
                    "the model's expected calibration error (count-weighted mean of |mean "
                    "forecast - observed rate| over the bins), as a decimal"
                ),
            ),
            number(
                "challenger_error", ec, abs_tol=0.003, describe="the challenger's, as a decimal"
            ),
            choice(
                "better_calibrated",
                "model" if em < ec else "challenger",
                ["model", "challenger"],
                describe="which is better calibrated",
            ),
        ],
    )


@generator("MO-EX-05")
def change_at_switch(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    # Small enough to average and take variances by hand (a Welch test on 60 to 160
    # three-place values needed hundreds of multiply-adds).
    n1, n2 = rng.randint(10, 16), rng.randint(10, 16)
    mu1 = rng.uniform(-0.5, 1.5)
    effect = rng.choice([0.0, rng.uniform(-2.0, -0.8), rng.uniform(0.8, 2.0)])
    sd = rng.uniform(1.0, 3.0)
    results = [{"version": "v1", "value": round(rng.gauss(mu1, sd), 2)} for _ in range(n1)]
    results += [
        {"version": "v2", "value": round(rng.gauss(mu1 + effect, sd), 2)} for _ in range(n2)
    ]
    out = ctx.calc("backtest.results_by_version", {"results": results, "order": ["v1", "v2"]})
    rows = {r["version"]: r for r in out["rows"]}
    p = out["difference_p_value"]
    if p is None:
        raise ExamGenerationError("no p-value for this draw")
    if abs(p - 0.05) < 0.01:
        raise ExamGenerationError("p-value too close to the 5% cut-off")
    return ItemDraft(
        prompt=(
            "A track record mixes trades from two model versions; v2 replaced v1 part-way "
            "through. Each trade's result is shown with its version, in percent. Test the "
            "difference in means with Welch's t-test (unequal variances, two-sided)."
        ),
        data={"results": results},
        answers=[
            number(
                "mean_v1",
                rows["v1"]["mean"],
                abs_tol=0.01,
                describe="mean result under v1, in percent",
            ),
            number(
                "mean_v2",
                rows["v2"]["mean"],
                abs_tol=0.01,
                describe="mean result under v2, in percent",
            ),
            flag(
                "changed_at_switch",
                bool(p < 0.05),
                describe="true if the means differ at the 5% level",
            ),
        ],
    )
