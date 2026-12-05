"""Exam generators for the math and numerical methods pack (MN-EX-01 to MN-EX-13)."""

from __future__ import annotations

import math

import numpy as np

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


_PAIRS3 = [(0, 1), (0, 2), (1, 2)]


def _shrink_guess_fails(m: np.ndarray) -> bool:
    """True when 'pull every correlation toward zero' misreads the repair's direction."""
    v = np.linalg.eigh(m)[1][:, 0]
    return any((v[i] * v[j] > 0) != (m[i, j] < 0) for i, j in _PAIRS3)


@generator("MN-EX-01")
def repair_correlation(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    # Three assets: the smallest eigenvalue is a cubic's root and its eigenvector a cross
    # product of two rows of (matrix - eigenvalue x I), both a few dozen steps by hand.
    n = 3
    names = _names(n)
    labels = [f"{names[i]}/{names[j]}" for i, j in _PAIRS3]
    planted = rng.random() < 0.7
    if planted:
        # Draw until the matrix is clearly invalid. Half the time also insist on a matrix
        # where "pull every correlation toward zero" misreads the repair (right on 88% of
        # random invalid matrices), so the answer needs the eigenvector.
        tricky = rng.random() < 0.5
        for _ in range(1000):
            m = [[1.0] * n for _ in range(n)]
            for i, j in _PAIRS3:
                m[i][j] = m[j][i] = round(rng.uniform(-0.9, 0.9), 2)
            arr = np.asarray(m)
            if np.linalg.eigvalsh(arr)[0] < -0.02 and (not tricky or _shrink_guess_fails(arr)):
                break
    else:
        m = _factor_corr(ctx, n)
    psd = ctx.calc("linalg.psd_check", {"matrix": m})
    lam = float(psd["min_eigenvalue"])
    require(lam < -0.02 if planted else lam > 0.02, "eigenvalue sign does not match the draw")
    near = ctx.calc("linalg.nearest_correlation", {"matrix": m})
    raised: list[str] = []
    if planted:
        # Higham's projection is iterative, so its entries cannot be keyed for a by-hand
        # answer; the direction of each change can. The repair moves the matrix along the
        # eigenvector v of the negative eigenvalue (the first projection adds |lambda| v v'),
        # so the correlation of i and j rises when v_i v_j > 0. Keep draws where the converged
        # repair moves every correlation clearly, in that direction.
        fixed = near["matrix"]
        change = [float(fixed[i][j]) - m[i][j] for i, j in _PAIRS3]
        v = np.linalg.eigh(np.asarray(m))[1][:, 0]
        lead = [float(v[i] * v[j]) for i, j in _PAIRS3]
        require(
            all(c * g > 0 and abs(c) > 0.005 for c, g in zip(change, lead, strict=True)),
            "the repair's direction is not clear",
        )
        raised = [lb for lb, c in zip(labels, change, strict=True) if c > 0]
    return ItemDraft(
        prompt=(
            f"A correlation matrix for {n} assets was estimated pair by pair, each pair over "
            "the days both series have data, and gaps differ by asset. A risk model will "
            "invert it. Say whether it is a valid correlation matrix. If it is not, it will be "
            "replaced by Higham's nearest correlation matrix (Frobenius norm, unit diagonal): "
            "say which correlations that repair raises."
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
            pick(
                "raised_by_repair",
                raised,
                labels,
                describe=(
                    "correlations the nearest correlation matrix raises (none if the matrix is "
                    "already valid)"
                ),
            ),
        ],
    )


@generator("MN-EX-02")
def shrinkage(ctx: GenContext) -> ItemDraft:
    rng, nrng = ctx.rng, ctx.np_rng
    # Three assets over a short window, in percent returns: the condition number is a cubic's
    # roots, the weights two 3x3 solves, and the Ledoit-Wolf sums are given in the data.
    n = 3
    t = rng.randint(8, 40)
    beta = nrng.uniform(0.5, 1.5, n)
    mkt = nrng.normal(0, 1.0, t)
    noise = nrng.normal(0, 1, (t, n)) * nrng.uniform(0.5, 2.0, n)
    rets = [[round(float(v), 4) for v in row] for row in (mkt[:, None] * beta + noise)]
    out = ctx.calc("linalg.covariance_shrinkage", {"returns": rets})
    delta = float(out["shrinkage_intensity"])
    require(0.05 < delta < 0.95, "shrinkage intensity at an extreme")
    x = np.asarray(rets, dtype=float)
    xc = x - x.mean(axis=0)
    s_mle = xc.T @ xc / t
    b2 = (float(np.sum(np.einsum("ti,ti->t", xc, xc) ** 2)) - t * float(np.sum(s_mle**2))) / t**2
    cov = [[round(float(v), 6) for v in row] for row in s_mle]
    return ItemDraft(
        prompt=(
            f"A minimum-variance optimiser inverts the sample covariance of {n} assets "
            f"estimated from {t} daily returns in percent. The data give that covariance S (sums "
            f"of products of demeaned returns divided by {t}) and the Ledoit-Wolf sampling-error "
            "term b2 = (1/T^2) x sum over days of ||x_t x_t' - S||^2 (x_t the demeaned return "
            "vector on day t, squared Frobenius norm). Shrink toward mu x I, mu the average "
            "variance, with intensity min(b2, d2) / d2, where d2 = ||S - mu x I||^2. Report how "
            "badly conditioned S is, the intensity, and how much the fully invested "
            "minimum-variance weights move after shrinking (shorting allowed)."
        ),
        data={"days": t, "covariance": cov, "b2": round(b2, 6)},
        answers=[
            number(
                "condition_number",
                defined(out["condition_number"], "singular"),
                rel_tol=0.01,
                describe="largest over smallest eigenvalue of the sample covariance",
            ),
            number(
                "shrinkage_intensity",
                out["shrinkage_intensity"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="Ledoit-Wolf shrinkage intensity, 0 to 1",
            ),
            number(
                "weight_change",
                defined(out["weight_change"], "no weights"),
                rel_tol=0.02,
                abs_tol=0.005,
                describe="sum over assets of |shrunk weight - sample weight|",
            ),
        ],
    )


@generator("MN-EX-03")
def constrained_portfolio(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    # Four assets: the unconstrained 4x4 solve, then a 3x3 (or smaller) solve with the capped
    # weights fixed, is about 90 steps by hand. Five assets (a 5x5 then a 4x4 solve) ran
    # past 150, more than the token budget holds.
    n = 4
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
    # Keep the binding set clear: every weight is either on a bound or well inside, and every
    # binding limit has a multiplier well away from zero (else it barely binds).
    for nm in names:
        w = float(out["weights"][nm])
        on_bound = min(abs(w), abs(cap - w)) <= 1e-7
        require(on_bound or min(w, cap - w) > 0.01, "a free weight sits next to a bound")
    lam = float(budget["shadow_price"])
    for sp in out["shadow_prices"]:
        if sp["binding"] and sp["constraint"] != "budget":
            require(float(sp["shadow_price"]) > max(1e-3, 0.05 * lam), "a limit barely binds")
    lowest = min(names, key=lambda nm: float(out["weights"][nm]))
    return ItemDraft(
        prompt=(
            f"Find the minimum-variance portfolio of {n} assets: fully invested, long only, "
            f"no weight above {cap}. The covariance matrix is listed (annualised). Name the "
            "position limits that bind and give the budget constraint's multiplier for the "
            "objective w'Sw, as a shadow price: how much the minimum of w'Sw rises per unit "
            "increase in the required total weight (limits held fixed)."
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
                describe=(
                    "budget multiplier: rise in the minimum of w'Sw per unit of extra budget "
                    "(positive)"
                ),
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
                # A million paths pin the variance ratios down: at 20,000 a near-tie (1.011
                # against 1.037 in truth) could pass the margin below on noise.
                "paths": 1_000_000,
            },
            "seed": 1,
        },
    )
    rows = {r["method"]: r for r in out["variance_reduction"]}
    best = max(
        ("antithetic", "control_variate"), key=lambda mth: float(rows[mth]["variance_ratio"])
    )
    # Variance ratios are per simulated path (an antithetic pair counts as two paths); the
    # better technique must cut the variance at least 1.3 times as much as the other.
    ratios = sorted(float(rows[mth]["variance_ratio"]) for mth in ("antithetic", "control_variate"))
    require(ratios[1] >= 1.3 * ratios[0], "the two methods are too close")
    # Which technique wins depends on the payoff's shape in ways no rule of thumb settles (a
    # call always went to the control variate, an in-the-money put mostly to antithetic), so
    # without numbers the choice was a guess. The pilot's spreads are shown instead: the
    # payoff's standard deviation (the pilot standard error times sqrt(paths)), the control
    # variate's residual standard deviation and the antithetic pair averages' standard
    # deviation, set from the calculation's variance ratios. Plain variance over the residual
    # variance is the control variate's ratio; over twice the pair-average variance (a pair
    # is two paths) the antithetic one. Comparing per pair instead doubles the antithetic
    # ratio, which the reduction factor's band rejects.
    sd_plain = se_pilot * math.sqrt(n_pilot)
    sd_cv = sd_plain / math.sqrt(float(rows["control_variate"]["variance_ratio"]))
    sd_pair = sd_plain / math.sqrt(2 * float(rows["antithetic"]["variance_ratio"]))

    def sig(x: float) -> float:
        return float(f"{x:.6g}")

    return ItemDraft(
        prompt=(
            f"A pilot Monte Carlo run of {n_pilot} paths prices a {t}-year European {kind} "
            f"(spot {spot}, strike {strike:g}, vol {vol}, rate 4%) with a standard error of "
            f"{se_pilot}. The desk needs a standard error of {target}. Two variance-reduction "
            "runs were also tried, and the data give the standard deviation of the plain "
            "discounted payoff per path, of the residual after a control variate on the "
            "terminal price (payoff minus the fitted multiple of the terminal price's "
            "deviation from its forward), and of the average of each antithetic pair (the "
            "payoffs of the paths driven by Z and -Z). How many plain paths does the target "
            "take, which single technique cuts the variance more when the techniques are "
            "compared at equal numbers of simulated paths (an antithetic pair counts as two), "
            "and by what factor?"
        ),
        data={
            "standard_deviation": {
                "plain_payoff": sig(sd_plain),
                "control_variate_residual": sig(sd_cv),
                "antithetic_pair_average": sig(sd_pair),
            }
        },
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
                describe=(
                    "technique with the larger variance reduction per simulated path (an "
                    "antithetic pair counts as two paths)"
                ),
            ),
            number(
                "variance_reduction_factor",
                rows[best]["variance_ratio"],
                rel_tol=0.02,
                describe=(
                    "that technique's variance reduction: plain variance per path over its "
                    "variance per simulated path"
                ),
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
    terms = {
        "spot": spot,
        "strike": strike,
        "time_to_expiry": t,
        "rate": 0.04,
        "vol": vol,
        "option_type": "put",
        "american": True,
        "dividends": divs,
        "tick_size": tick,
    }
    out = ctx.calc("options.tree_convergence", {**terms, "step_counts": steps, "steps_in_use": 50})
    best = out["smallest_steps_within_tolerance"]
    require(best is not None, "nothing converges in the table")
    # The reference averages the 400- and 401-step trees: price the 401-step tree too, so the
    # table shown holds every price the reference and the step count follow from.
    extra = ctx.calc("options.tree_convergence", {**terms, "step_counts": [400, 401]})
    p401 = next(r["price"] for r in extra["table"] if int(r["steps"]) == 401)
    tol = tick / 2
    require(
        min(abs(abs(float(r["error_vs_reference"])) - tol) for r in out["table"]) > 0.1 * tol,
        "a table price sits on the half-tick line",
    )
    table = {str(int(r["steps"])): round(float(r["price"]), 6) for r in out["table"]}
    table["401"] = round(float(p401), 6)
    div_line = (
        f" A cash dividend of {divs[0]['amount']} goes ex at {divs[0]['time']} years (escrowed: "
        "the tree runs on the spot less the dividend's present value)."
        if divs
        else ""
    )
    return ItemDraft(
        prompt=(
            f"An American put (spot {spot}, strike {strike}, vol {vol}, rate 4%, {t} years) is "
            f"priced on a Cox-Ross-Rubinstein tree with 50 steps.{div_line} The tick is {tick}. "
            "The data give the plain n-step tree price for each step count. Take as the "
            "reference the average of the 400- and 401-step prices (averaging an odd and an even "
            "tree damps the oscillation). Give the reference price and the smallest step count "
            "in the 25-400 table from which that count and every larger one in the table are "
            "within half a tick of the reference."
        ),
        data={"tree_price_by_steps": table},
        answers=[
            number(
                "reference_price",
                out["reference_price"],
                rel_tol=0.0001,
                abs_tol=0.0005,
                describe="the reference price",
            ),
            choice(
                "smallest_steps",
                str(int(best)),
                [str(s) for s in steps],
                describe=(
                    "smallest step count from which every count in the table stays within half "
                    "a tick of the reference"
                ),
            ),
            flag(
                "fifty_steps_enough",
                int(best) <= 50,
                describe="true if 50 steps (and every larger count) is already within half a tick",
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
    # Without common random numbers the largest bump wins almost every time; with them the
    # best bump varies, so most items use them and "the largest bump" is not a safe guess.
    crn = rng.random() < 0.8
    bumps = [0.0001, 0.001, 0.01, 0.05, 0.2]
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
    # The decisions must hold for any analytic value the key accepts (within 0.2%) and for
    # the 5-place rounding of the estimates shown. Moving the analytic value by d moves each
    # error by at most |d|: the best bump needs a lead over 2|d|, and the noise call (smallest
    # error against ten times the best) a gap over 11|d| (seed 9 flipped at 1.8e-4).
    slack = 0.002 * abs(float(out["analytic"]))
    require(errs[1] - errs[0] > 2 * slack + 2e-5, "a clear best bump")
    require(abs(small_err - 10 * errs[0]) > 11 * slack + 1e-4, "clearly on one side of ten times")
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
    put_vol = round(rng.uniform(0.15, 0.3), 2)
    bs = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": k_put,
            "time_to_expiry": t,
            "rate": rate,
            "vol": put_vol,
            "option_type": "put",
        },
    )
    put_price = round(float(bs["price"]), 2)
    require(put_price < k_put - spot - 0.05, "put not below intrinsic")
    # Its implied vol is only well defined when the price carries real time value above the
    # lower bound K e^(-rT) - S (the matching call's value): with almost none, a cent moves it.
    require(
        put_price - (k_put * math.exp(-rate * t) - spot) >= 0.25,
        "deep put has no time value to invert",
    )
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
    # The implied vol asked for is that of a valid quote drawn at random, so naming it does
    # not point at the deep put (the valid quote below intrinsic). Its price is rounded to the
    # cent: keep quotes whose vol a half-cent move shifts by under a third of the tolerance.
    valid = [qid for qid in ids if qid not in failing]
    asked = rng.choice(valid)
    k_a = next(q[3] for qid, q in zip(ids, quotes, strict=True) if qid == asked)
    iv_a = float(defined(ivs[asked]["implied_vol"], "no vol"))
    d1 = (math.log(spot / k_a) + (rate + iv_a**2 / 2) * t) / (iv_a * math.sqrt(t))
    vega = spot * math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi) * math.sqrt(t)
    require(0.005 / vega < max(0.003, 0.02 * iv_a) / 3, "asked vol too sensitive to rounding")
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
            f"that sits outside its no-arbitrage bounds, and give the implied vol of {asked}."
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
                f"iv_{asked.lower()}",
                defined(ivs[asked]["implied_vol"], "no vol"),
                rel_tol=0.02,
                abs_tol=0.003,
                describe=f"implied volatility of {asked}, as a decimal",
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
                # Four to five figures: the conversion is tested by value_gap_bps, not by
                # how many digits of a power can be worked out by hand.
                rel_tol=1e-4,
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
            "then fully reprice. Take convexity as C = (1/P) d2P/dy2 (y the yield as a decimal, "
            "so C is in years squared) and the estimates as dP = -D x P x dy and "
            "dP = -D x P x dy + 0.5 x C x P x dy^2, with D the modified duration and P the price "
            "per 100 face."
        ),
        answers=[
            number(
                "modified_duration",
                out["modified_duration"],
                rel_tol=0.005,
                describe="modified duration, years",
            ),
            number(
                "convexity",
                out["convexity"],
                rel_tol=0.01,
                describe="convexity (1/P) d2P/dy2, in years squared",
            ),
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
    # Every coupon date is a pillar, so each par bond gives its discount factor in closed form
    # (no root search through interpolated coupon dates); the schemes differ between pillars.
    tenors = [0.5, 1, 1.5, 2, 2.5, 3]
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
    fwds = [
        float(p["forward_rate"])
        for sch in out["schemes"]
        for p in sch["points"]
        if p["forward_rate"] is not None
    ]
    negs = sorted({float(t) for sch in out["schemes"] for t in sch["negative_forward_tenors"]})
    require(min(abs(f) for f in fwds) > 2e-4, "a forward sits on zero")
    require(float(out["max_scheme_gap_bp"]) > 1.0, "the schemes barely differ")
    last = out["pillar_zero_rates"]["linear_zero"][-1]
    return ItemDraft(
        prompt=(
            "Bootstrap a zero curve from a 6-month deposit (simple interest over 0.5 years) and "
            "par bonds paying semiannual coupons (every coupon date is one of the pillars). "
            "Interpolate between pillars two ways: linearly in continuously compounded zero "
            "rates, and log-linearly in discount factors; before the first pillar the zero rate "
            "is flat. Under each scheme compute the 3-month forwards f(t) = (z(t+0.25) x "
            "(t+0.25) - z(t) x t) / 0.25 at t = 0.25, 0.5, ..., 2.75."
        ),
        data={"tenor_years": tenors, "par_rate": rates},
        answers=[
            number(
                "zero_3y",
                last,
                rel_tol=0.001,
                describe="3-year continuously compounded zero rate, as a decimal",
            ),
            flag(
                "negative_forwards",
                bool(negs),
                describe="true if either scheme gives a negative forward on that grid",
            ),
            number(
                "max_scheme_gap_bp",
                out["max_scheme_gap_bp"],
                rel_tol=0.05,
                abs_tol=0.2,
                describe=(
                    "largest gap between the two schemes' forwards on that grid, in basis points"
                ),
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
                out["interior_mass"],
                # The shown prices give the mass exactly; leaving out e^(rT) (0.75% to 3%
                # low) must fail.
                rel_tol=0.003,
                abs_tol=0.001,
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
    # 20-50 amounts: the total to the cent is a sum a careful solver can do by hand.
    n = rng.randint(20, 50)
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
            f"A ledger of {n} amounts is summed in IEEE-754 double-precision floats (Python "
            "float), and four checks compare a float sum of two amounts with == against an "
            "expected total. Give the ledger total to the cent and name the checks that fail in "
            "float but hold in exact decimals."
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
