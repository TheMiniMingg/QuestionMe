"""Exam generators for the math and numerical methods pack (MN-EX-01 to MN-EX-13)."""

from __future__ import annotations

import math

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number, pick
from questionme.exams.generators._common import defined, require


def _names(n: int) -> list[str]:
    return [f"asset_{chr(ord('a') + k)}" for k in range(n)]


def _factor_corr(ctx: GenContext, n: int) -> list[list[float]]:
    """A valid correlation matrix from a random one-factor-plus-noise model."""
    load = [ctx.rng.uniform(-0.9, 0.9) for _ in range(n)]
    out = []
    for i in range(n):
        row = []
        for j in range(n):
            row.append(1.0 if i == j else round(load[i] * load[j], 3))
        out.append(row)
    return out


@generator("MN-EX-01")
def repair_correlation(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(4, 6)
    planted = rng.random() < 0.7
    if planted:
        m = [[1.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                m[i][j] = m[j][i] = round(rng.uniform(-0.9, 0.9), 2)
    else:
        m = _factor_corr(ctx, n)
    psd = ctx.calc("linalg.psd_check", {"matrix": m})
    lam = float(psd["min_eigenvalue"])
    require(lam < -0.02 if planted else lam > 0.02, "eigenvalue sign does not match the draw")
    near = ctx.calc("linalg.nearest_correlation", {"matrix": m})
    names = _names(n)
    return ItemDraft(
        prompt=(
            f"A correlation matrix for {n} assets was estimated pair by pair, each pair over "
            "the days both series have data, and gaps differ by asset. A risk model will "
            "invert it. Say whether it is a valid correlation matrix, and if not repair it with "
            "Higham's nearest correlation matrix (Frobenius norm, unit diagonal)."
        ),
        data={"assets": names, "correlation": m},
        answers=[
            number(
                "min_eigenvalue",
                psd["min_eigenvalue"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="smallest eigenvalue of the matrix as given",
            ),
            flag(
                "valid_as_given", lam >= 0, describe="true if the matrix is positive semi-definite"
            ),
            number(
                "max_entry_change",
                near["max_entry_change"],
                rel_tol=0.05,
                abs_tol=0.003,
                describe="largest absolute change to any entry in the repair",
            ),
        ],
    )


@generator("MN-EX-02")
def shrinkage(ctx: GenContext) -> ItemDraft:
    rng, nrng = ctx.rng, ctx.np_rng
    n = rng.randint(5, 25)
    t = rng.randint(max(n + 5, 30), 260)
    beta = nrng.uniform(0.5, 1.5, n)
    mkt = nrng.normal(0, 0.01, t)
    noise = nrng.normal(0, 1, (t, n)) * nrng.uniform(0.005, 0.02, n)
    rets = [[round(float(v), 6) for v in row] for row in (mkt[:, None] * beta + noise)]
    out = ctx.calc("linalg.covariance_shrinkage", {"returns": rets})
    return ItemDraft(
        prompt=(
            f"A minimum-variance optimiser inverts the sample covariance of {n} assets "
            f"estimated from {t} days (listed, rows are days). Report how badly conditioned "
            "it is, the Ledoit-Wolf shrinkage intensity toward a scaled identity, and how much "
            "the fully invested minimum-variance weights move after shrinking (sum of absolute "
            "weight changes; shorting allowed)."
        ),
        data={"returns": rets},
        answers=[
            number(
                "condition_number",
                defined(out["condition_number"], "singular"),
                rel_tol=0.05,
                describe="condition number of the sample covariance",
            ),
            number(
                "shrinkage_intensity",
                out["shrinkage_intensity"],
                rel_tol=0.05,
                abs_tol=0.01,
                describe="Ledoit-Wolf shrinkage intensity, 0 to 1",
            ),
            number(
                "weight_change",
                defined(out["weight_change"], "no weights"),
                rel_tol=0.05,
                abs_tol=0.01,
                describe="sum of absolute weight changes",
            ),
        ],
    )


@generator("MN-EX-03")
def constrained_portfolio(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(4, 5)
    names = _names(n)
    vols = [round(rng.uniform(0.1, 0.4), 2) for _ in range(n)]
    corr = _factor_corr(ctx, n)
    cov = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i, n):
            cov[i][j] = cov[j][i] = round(corr[i][j] * vols[i] * vols[j], 5)
    cap = rng.choice([0.3, 0.35, 0.4])
    out = ctx.calc(
        "optimize.qp_portfolio",
        {"covariance": cov, "objective": "min_variance", "max_weight": cap, "names": names},
    )
    binding = [
        s["constraint"]
        for s in out["shadow_prices"]
        if s["binding"] and s["constraint"] != "budget"
    ]
    require(any(b.startswith("cap:") for b in binding), "no cap binds")
    options = [f"cap:{nm}" for nm in names] + [f"floor:{nm}" for nm in names]
    budget = next(s for s in out["shadow_prices"] if s["constraint"] == "budget")
    lowest = min(names, key=lambda nm: float(out["weights"][nm]))
    return ItemDraft(
        prompt=(
            f"Find the minimum-variance portfolio of {n} assets: fully invested, long only, "
            f"no weight above {cap}. The covariance matrix is listed (annualised). Name the "
            "position limits that bind and give the budget constraint's Lagrange multiplier "
            "for the objective w'Sw."
        ),
        data={"assets": names, "covariance": cov},
        answers=[
            number(
                "volatility",
                out["volatility"],
                rel_tol=0.01,
                describe="volatility of the optimal portfolio, as a decimal",
            ),
            number(
                f"weight_{lowest}",
                out["weights"][lowest],
                rel_tol=0.02,
                abs_tol=0.005,
                describe=f"optimal weight of {lowest}",
            ),
            pick(
                "binding_limits",
                binding,
                options,
                describe="position limits that bind (cap:<asset> or floor:<asset>)",
            ),
            number(
                "budget_multiplier",
                budget["shadow_price"],
                rel_tol=0.03,
                abs_tol=0.0005,
                describe="Lagrange multiplier of the budget constraint",
            ),
        ],
    )


@generator("MN-EX-04")
def stationary_points(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    k, m = rng.choice([1, 2, 3]), rng.choice([1, 2, 3])
    c = rng.choice([-2, -1, -0.5, 0.5, 1, 2])
    a = rng.choice([0.5, 1, 2])
    # f(x, y) = a (x^3 - 3 k^2 x) + c (y^3 - 3 m^2 y): stationary at (+-k, +-m)
    terms = [
        {"coefficient": a, "powers": [3, 0]},
        {"coefficient": -3 * a * k * k, "powers": [1, 0]},
        {"coefficient": c, "powers": [0, 3]},
        {"coefficient": -3 * c * m * m, "powers": [0, 1]},
    ]
    pts = [[sx * k, sy * m] for sx in (1, -1) for sy in (1, -1)]
    rng.shuffle(pts)
    out = ctx.calc("numerics.hessian_analysis", {"objective": {"terms": terms}, "points": pts})
    labels = [f"P{j + 1}" for j in range(4)]
    classes = [p["classification"] for p in out["points"]]
    require(all(cl in ("minimum", "maximum", "saddle") for cl in classes), "degenerate point")
    poly = f"{a}(x^3 - {3 * k * k}x) + {c}(y^3 - {3 * m * m}y)"
    return ItemDraft(
        prompt=(
            f"An objective is f(x, y) = {poly}. A solver stopped at the four points listed, "
            "where the gradient is zero. Classify each by its Hessian."
        ),
        data={"points": dict(zip(labels, pts, strict=True))},
        answers=[
            pick(
                "minima",
                [lb for lb, cl in zip(labels, classes, strict=True) if cl == "minimum"],
                labels,
                describe="points that are local minima",
            ),
            pick(
                "saddles",
                [lb for lb, cl in zip(labels, classes, strict=True) if cl == "saddle"],
                labels,
                describe="points that are saddle points",
            ),
            number(
                "smallest_eigenvalue_p1",
                min(out["points"][0]["hessian_eigenvalues"], key=float),
                rel_tol=0.001,
                abs_tol=1e-6,
                describe="smallest Hessian eigenvalue at P1",
            ),
        ],
    )


@generator("MN-EX-05")
def mc_paths(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(50, 200), 2)
    strike = round(spot * rng.uniform(0.7, 1.3), 0)
    vol = round(rng.uniform(0.15, 0.5), 2)
    t = rng.choice([0.25, 0.5, 1.0])
    kind = rng.choice(["call", "put"])
    n_pilot = rng.choice([5_000, 10_000, 20_000])
    bs = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": t,
            "rate": 0.04,
            "vol": vol,
            "option_type": kind,
        },
    )
    se_pilot = round(float(bs["price"]) * rng.uniform(0.008, 0.02), 4)
    target = round(se_pilot / rng.uniform(3, 8), 4)
    out = ctx.calc(
        "numerics.monte_carlo_error",
        {
            "estimate": round(float(bs["price"]), 4),
            "standard_error": se_pilot,
            "n_paths": n_pilot,
            "target_standard_error": target,
            "option": {
                "spot": spot,
                "strike": strike,
                "time_to_expiry": t,
                "rate": 0.04,
                "vol": vol,
                "option_type": kind,
                "paths": 20_000,
            },
            "seed": 1,
        },
    )
    rows = {r["method"]: r for r in out["variance_reduction"]}
    best = max(
        ("antithetic", "control_variate"), key=lambda mth: float(rows[mth]["variance_ratio"])
    )
    ratios = sorted(float(rows[mth]["variance_ratio"]) for mth in ("antithetic", "control_variate"))
    require(ratios[1] > 1.25 * ratios[0], "the two methods are too close")
    return ItemDraft(
        prompt=(
            f"A pilot Monte Carlo run of {n_pilot} paths prices a {t}-year European {kind} "
            f"(spot {spot}, strike {strike:g}, vol {vol}, rate 4%) with a standard error of "
            f"{se_pilot}. The desk needs a standard error of {target}. How many plain paths does "
            "that take, and which single technique, antithetic variates or a control variate "
            "on the terminal price, cuts the variance more for this option?"
        ),
        answers=[
            number(
                "paths_needed",
                defined(out["paths_needed_for_target"], "no target"),
                rel_tol=0.01,
                describe="plain paths needed for the target standard error",
            ),
            choice(
                "better_technique",
                best,
                ["antithetic", "control_variate"],
                describe="technique with the larger variance reduction",
            ),
        ],
    )


@generator("MN-EX-06")
def tree_steps(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(40, 150), 2)
    strike = round(spot * rng.uniform(0.9, 1.15))
    vol = round(rng.uniform(0.15, 0.45), 2)
    t = rng.choice([0.25, 0.5, 1.0])
    tick = rng.choice([0.01, 0.05])
    divs = (
        [
            {
                "time": round(t * rng.uniform(0.2, 0.8), 3),
                "amount": round(spot * rng.uniform(0.005, 0.015), 2),
            }
        ]
        if rng.random() < 0.5
        else []
    )
    steps = [25, 50, 100, 200, 400]
    out = ctx.calc(
        "options.tree_convergence",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": t,
            "rate": 0.04,
            "vol": vol,
            "option_type": "put",
            "american": True,
            "dividends": divs,
            "step_counts": steps,
            "tick_size": tick,
            "steps_in_use": 50,
        },
    )
    best = out["smallest_steps_within_tolerance"]
    require(best is not None, "nothing converges in the table")
    div_line = (
        f" A cash dividend of {divs[0]['amount']} goes ex at {divs[0]['time']} years."
        if divs
        else ""
    )
    return ItemDraft(
        prompt=(
            f"An American put (spot {spot}, strike {strike}, vol {vol}, rate 4%, {t} years) is "
            f"priced on a Cox-Ross-Rubinstein tree with 50 steps.{div_line} The tick is {tick}. "
            f"Build the convergence table at {', '.join(map(str, steps))} steps (average of n and "
            "n+1 steps, escrowed dividends) and take the reference as a much finer tree. Give "
            "the reference price and the smallest step count in the table within half a tick."
        ),
        answers=[
            number(
                "reference_price",
                out["reference_price"],
                rel_tol=0.001,
                abs_tol=tick / 2,
                describe="converged price",
            ),
            choice(
                "smallest_steps",
                str(int(best)),
                [str(s) for s in steps],
                describe="smallest step count within half a tick of the reference",
            ),
            flag(
                "fifty_steps_enough",
                int(best) <= 50,
                describe="true if 50 steps is already within half a tick",
            ),
        ],
    )


@generator("MN-EX-07")
def fd_bumps(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = 100.0
    strike = round(rng.uniform(85, 115))
    vol = round(rng.uniform(0.15, 0.4), 2)
    t = rng.choice([0.25, 0.5, 1.0])
    greek = rng.choice(["delta", "gamma"])
    crn = rng.random() < 0.4
    bumps = [0.0001, 0.001, 0.01, 0.05]
    out = ctx.calc(
        "options.finite_difference_greeks",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": t,
            "rate": 0.03,
            "vol": vol,
            "option_type": "call",
            "greek": greek,
            "relative_bumps": bumps,
            "method": "monte_carlo",
            "paths": 20000,
            "common_random_numbers": crn,
            "seed": 3,
        },
    )
    rows = out["rows"]
    estimates = {f"{float(r['relative_bump']):g}": round(float(r["estimate"]), 5) for r in rows}
    best = f"{float(out['best_bump']):g}"
    errs = sorted(float(r["abs_error"]) for r in rows)
    small_err = float(rows[0]["abs_error"])
    noisy = small_err > 10 * errs[0]
    # The prompt shows estimates to 5 places, which moves each error by up to 5e-6: keep
    # only draws whose best bump and noise call that rounding cannot flip.
    require(errs[1] - errs[0] > 2e-5, "a clear best bump")
    require(abs(small_err - 10 * errs[0]) > 1e-4, "clearly on one side of ten times")
    return ItemDraft(
        prompt=(
            f"A Monte Carlo pricer estimates the {greek} of a {t}-year call (spot 100, strike "
            f"{strike}, vol {vol}, rate 3%) by central differences at several relative spot "
            "bumps. The estimates are listed. Compare each with the Black-Scholes value, pick "
            "the best bump, and say whether the smallest bump's error is noise-dominated."
        ),
        data={"estimates_by_bump": estimates},
        answers=[
            number("analytic", out["analytic"], rel_tol=0.002, describe=f"Black-Scholes {greek}"),
            choice(
                "best_bump",
                best,
                [f"{b:g}" for b in bumps],
                describe="bump with the smallest error",
            ),
            flag(
                "smallest_bump_noise_dominated",
                noisy,
                describe="true if the smallest bump's error is over ten times the best one's",
            ),
        ],
    )


@generator("MN-EX-08")
def implied_vols(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(50, 150), 2)
    rate = round(rng.uniform(0.03, 0.06), 3)
    t = rng.choice([0.5, 1.0, 2.0])
    quotes = []
    # a deep in-the-money European put, validly priced below intrinsic
    k_put = round(spot * rng.uniform(1.35, 1.6))
    bs = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": k_put,
            "time_to_expiry": t,
            "rate": rate,
            "vol": round(rng.uniform(0.15, 0.3), 2),
            "option_type": "put",
        },
    )
    put_price = round(float(bs["price"]), 2)
    require(put_price < k_put - spot - 0.05, "put not below intrinsic")
    quotes.append(("deep_put", "european", "put", k_put, put_price))
    bad_call, bad_american = rng.random() < 0.6, rng.random() < 0.6
    if not (bad_call or bad_american):
        bad_call = rng.random() < 0.5
        bad_american = not bad_call
    if bad_call:
        # a call priced above the spot, or below its lower bound
        if rng.random() < 0.5:
            k2 = round(spot * rng.uniform(0.8, 1.2))
            quotes.append(("bad", "european", "call", k2, round(spot * rng.uniform(1.01, 1.1), 2)))
        else:
            k2 = round(spot * rng.uniform(0.6, 0.85))
            lb = spot - k2 * math.exp(-rate * t)
            require(lb > 1, "no room under the bound")
            quotes.append(("bad", "european", "call", k2, round(lb * rng.uniform(0.5, 0.9), 2)))
    if bad_american:
        # an American put below intrinsic: exercising at once would be an arbitrage
        k3 = round(spot * rng.uniform(1.2, 1.4))
        price = round((k3 - spot) * rng.uniform(0.85, 0.97), 2)
        quotes.append(("bad", "american", "put", k3, price))
    for _ in range(6 - len(quotes)):
        k = round(spot * rng.uniform(0.9, 1.1))
        kind = rng.choice(["call", "put"])
        p = ctx.calc(
            "options.black_scholes",
            {
                "spot": spot,
                "strike": k,
                "time_to_expiry": t,
                "rate": rate,
                "vol": round(rng.uniform(0.15, 0.5), 2),
                "option_type": kind,
            },
        )
        quotes.append(("ok", "european", kind, k, round(float(p["price"]), 2)))
    rng.shuffle(quotes)
    ids = [f"Q{k + 1}" for k in range(len(quotes))]
    shown, ivs = [], {}
    for qid, (_, style, kind, k, price) in zip(ids, quotes, strict=True):
        shown.append({"id": qid, "style": style, "option_type": kind, "strike": k, "price": price})
        ivs[qid] = ctx.calc(
            "options.implied_volatility",
            {
                "price": price,
                "spot": spot,
                "strike": k,
                "time_to_expiry": t,
                "rate": rate,
                "option_type": kind,
                "model": "american" if style == "american" else "black_scholes",
                "steps": 200,
            },
        )
    failing = sorted(qid for qid, o in ivs.items() if o["implied_vol"] is None)
    planted = sorted(qid for qid, q in zip(ids, quotes, strict=True) if q[0] == "bad")
    require(failing == planted, "unexpected failures")
    deep = next(qid for qid, q in zip(ids, quotes, strict=True) if q[0] == "deep_put")
    below = sorted(
        qid
        for qid, (_, _, kind, k, price) in zip(ids, quotes, strict=True)
        if qid not in failing and price < max(k - spot if kind == "put" else spot - k, 0.0)
    )
    return ItemDraft(
        prompt=(
            f"An options feed lists six quotes on one stock (spot {spot}, rate {rate} "
            f"continuously compounded, no dividends, {t} years to expiry). A script dropped "
            "every put priced below intrinsic value as bad data. Back out implied volatilities "
            "(Black-Scholes for European, a 200-step tree for American), mark each quote "
            f"that sits outside its no-arbitrage bounds, and give the implied vol of {deep}."
        ),
        data={"quotes": shown},
        answers=[
            pick(
                "outside_bounds",
                failing,
                ids,
                describe="quotes with no valid implied volatility",
            ),
            pick(
                "valid_below_intrinsic",
                below,
                ids,
                describe="quotes below intrinsic value that are still valid prices",
            ),
            number(
                f"iv_{deep.lower()}",
                defined(ivs[deep]["implied_vol"], "no vol"),
                rel_tol=0.02,
                abs_tol=0.003,
                describe=f"implied volatility of {deep}, as a decimal",
            ),
        ],
    )


_COMP = ["simple", "annual", "semiannual", "quarterly", "monthly", "continuous"]
_DC = ["act/360", "act/365"]


@generator("MN-EX-09")
def rate_convert(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    rate = round(rng.uniform(0.01, 0.09), 4)
    q = {"compounding": rng.choice(_COMP), "day_count": rng.choice(_DC)}
    tgt = {
        "compounding": rng.choice([c for c in _COMP if c != q["compounding"]]),
        "day_count": rng.choice(_DC),
    }
    days = rng.choice([30, 91, 182, 365, 730, 1825])
    cf = rng.choice([100.0, 1_000_000.0])
    out = ctx.calc(
        "rates.rate_conversion",
        {"rate": rate, "quoted": q, "target": tgt, "days": days, "cash_flow": cf},
    )
    return ItemDraft(
        prompt=(
            f"A rate of {rate} is quoted {q['compounding']}, {q['day_count']}. A pricing formula "
            f"expects {tgt['compounding']} compounding on {tgt['day_count']}. A cash flow of "
            f"{cf:,.0f} is due in {days} days. Convert the rate, discount the cash flow, and say "
            "how far off the value is if the quote is plugged in unconverted."
        ),
        answers=[
            number(
                "equivalent_rate",
                out["equivalent_rate"],
                rel_tol=0.0005,
                abs_tol=2e-6,
                describe="the rate in the formula's convention, as a decimal",
            ),
            number(
                "discount_factor",
                out["discount_factor"],
                rel_tol=1e-5,
                describe="discount factor to the cash flow date",
            ),
            number(
                "value_gap_bps",
                out["value_gap_bps"],
                rel_tol=0.02,
                abs_tol=0.05,
                describe="unconverted minus correct value, in bps of the correct value",
            ),
        ],
    )


@generator("MN-EX-10")
def bond_shock(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    coupon = round(rng.uniform(0.0, 0.08), 3)
    years = rng.choice([2, 5, 10, 20, 30])
    ytm = round(rng.uniform(0.02, 0.08), 4)
    shock = rng.choice([-200, -100, 50, 100, 200, 300])
    out = ctx.calc(
        "rates.bond_analytics",
        {
            "coupon_rate": coupon,
            "years_to_maturity": years,
            "yield_to_maturity": ytm,
            "frequency": 2,
            "shocks_bp": [shock],
        },
    )
    row = out["shocks"][0]
    return ItemDraft(
        prompt=(
            f"A {years}-year bond pays a {coupon * 100:g}% coupon semiannually and yields "
            f"{ytm * 100:g}% (semiannual compounding), face 100. Estimate the price change for a "
            f"{shock:+d}bp parallel move with duration alone and with duration plus convexity, "
            "then fully reprice."
        ),
        answers=[
            number(
                "modified_duration",
                out["modified_duration"],
                rel_tol=0.005,
                describe="modified duration, years",
            ),
            number("convexity", out["convexity"], rel_tol=0.01, describe="convexity"),
            number(
                "duration_estimate",
                row["duration_estimate"],
                rel_tol=0.01,
                describe="price change from duration alone, per 100 face",
            ),
            number(
                "duration_convexity_estimate",
                row["duration_convexity_estimate"],
                rel_tol=0.01,
                describe="price change with the convexity term, per 100 face",
            ),
            number(
                "full_reprice",
                row["full_reprice"],
                rel_tol=0.005,
                describe="exact price change, per 100 face",
            ),
        ],
    )


@generator("MN-EX-11")
def bootstrap(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    tenors = [0.5, 1, 2, 3, 5, 7, 10]
    level = rng.uniform(0.02, 0.05)
    slope = rng.uniform(-0.003, 0.004)
    kinked = rng.random() < 0.5
    rates = [level + slope * math.log1p(t) for t in tenors]
    if kinked:
        j = rng.randrange(3, len(tenors))
        rates[j] -= rng.uniform(0.006, 0.012)
    rates = [round(r, 4) for r in rates]
    inst = [{"kind": "deposit", "tenor_years": 0.5, "rate": rates[0]}] + [
        {"kind": "par_bond", "tenor_years": t, "rate": r, "frequency": 2}
        for t, r in zip(tenors[1:], rates[1:], strict=True)
    ]
    out = ctx.calc(
        "rates.curve_bootstrap",
        {
            "instruments": inst,
            "schemes": ["linear_zero", "log_linear_discount"],
            "forward_tenor": 0.25,
        },
    )
    lin = next(s for s in out["schemes"] if s["scheme"] == "linear_zero")
    negs = sorted({float(t) for s in out["schemes"] for t in s["negative_forward_tenors"]})
    last = out["pillar_zero_rates"]["linear_zero"][-1]
    return ItemDraft(
        prompt=(
            "Bootstrap a zero curve from a 6-month deposit (simple, act/365) and semiannual par "
            "bonds. Use linear interpolation in continuously compounded zero rates and, "
            "separately, log-linear interpolation in discount factors; report 3-month forwards."
        ),
        data={"tenor_years": tenors, "par_rate": rates},
        answers=[
            number(
                "zero_10y",
                last,
                rel_tol=0.002,
                describe="10-year continuously compounded zero rate, as a decimal",
            ),
            flag(
                "negative_forwards",
                bool(negs),
                describe="true if either scheme gives a negative forward rate",
            ),
            flag(
                "linear_zero_kinks",
                bool(lin["kink_tenors"]),
                describe="true if linear-zero forwards have kinks at pillars",
            ),
            number(
                "max_scheme_gap_bp",
                out["max_scheme_gap_bp"],
                rel_tol=0.05,
                abs_tol=0.5,
                describe="largest gap between the two schemes' forwards, in basis points",
            ),
        ],
    )


@generator("MN-EX-12")
def density_check(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = 100.0
    vol = round(rng.uniform(0.15, 0.4), 2)
    t = rng.choice([0.25, 0.5, 1.0])
    step = rng.choice([2.5, 5.0])
    strikes = [round(spot + step * k, 2) for k in range(-6, 7)]
    prices = []
    for k in strikes:
        p = ctx.calc(
            "options.black_scholes",
            {
                "spot": spot,
                "strike": k,
                "time_to_expiry": t,
                "rate": 0.03,
                "vol": vol,
                "option_type": "call",
            },
        )
        prices.append(round(float(p["price"]), 3))
    planted = rng.random() < 0.65
    if planted:
        j = rng.randrange(3, len(strikes) - 3)
        prices[j] = round(prices[j] + rng.uniform(0.3, 0.8) * step * 0.2, 3)
    out = ctx.calc(
        "options.implied_density",
        {"strikes": strikes, "call_prices": prices, "time_to_expiry": t, "rate": 0.03},
    )
    negs = [f"{float(k):g}" for k in out["negative_density_strikes"]]
    require(bool(negs) == planted, "arbitrage does not match the draw")
    opts = [f"{k:g}" for k in strikes[1:-1]]
    return ItemDraft(
        prompt=(
            f"Call prices for one {t}-year expiry (rate 3%) are listed. Turn them into a "
            "risk-neutral density by Breeden-Litzenberger, e^(rT) times the second difference "
            "of price in strike at each interior strike, and integrate it between the first and "
            "last slope midpoints. Name any strikes where the density is negative."
        ),
        data={"strike": strikes, "call_price": prices},
        answers=[
            number(
                "density_integral",
                out["density_integral"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="probability mass between the outer slope midpoints",
            ),
            pick(
                "negative_density_strikes",
                negs,
                opts,
                describe="interior strikes with negative density",
            ),
            flag(
                "butterfly_arbitrage",
                bool(negs),
                describe="true if the quotes allow a butterfly arbitrage",
            ),
        ],
    )


@generator("MN-EX-13")
def money_floats(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(40, 120)
    amounts = [f"{rng.choice([-1, 1, 1, 1]) * rng.randint(1, 50000) / 100:.2f}" for _ in range(n)]
    tenths = ["0.10", "0.20", "0.30", "0.70", "1.10", "2.20", "3.30", "0.01", "0.02", "0.03"]
    comps = []
    for c in range(4):
        if rng.random() < 0.6:
            parts = rng.sample(tenths[:7], 2)
        else:
            parts = [f"{rng.randint(1, 999) / 4:.2f}", f"{rng.randint(1, 999) / 4:.2f}"]
        total = f"{sum(int(p.replace('.', '')) for p in parts) / 100:.2f}"
        comps.append({"name": f"check_{c + 1}", "amounts": parts, "expected": total})
    out = ctx.calc("numerics.decimal_reconciliation", {"amounts": amounts, "comparisons": comps})
    failing = [r["name"] for r in out["comparisons"] if r["fails_in_float"]]
    return ItemDraft(
        prompt=(
            f"A ledger of {n} amounts is summed with binary floats, and four checks compare a "
            "float sum of two amounts with == against an expected total. Give the ledger total "
            "to the cent and name the checks that fail in float but hold in exact decimals."
        ),
        data={"amounts": amounts, "checks": comps},
        answers=[
            pick(
                "checks_failing_in_float",
                failing,
                [c["name"] for c in comps],
                describe="checks where float == is false but the decimal sum matches",
            ),
            number(
                "ledger_total",
                out["float_total"],
                abs_tol=0.005,
                describe="sum of the ledger amounts, to the cent",
            ),
        ],
    )
