"""Exam generators for the fixed income pack (FI-EX-01 to FI-EX-11)."""

from __future__ import annotations

import math

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.framework import ExamGenerationError
from questionme.exams.generators._common import require

TENORS = [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0]
# FI-EX-02: the rate tree's step count (shown in the prompt) and the report-error threshold.
_TREE_STEPS_PER_COUPON = 24
_REPORT_TOLERANCE_YEARS = 0.25


def _curve(ctx: GenContext) -> dict[str, list[float]]:
    """A smooth upward, flat or inverted zero curve (continuously compounded)."""
    level = ctx.rng.uniform(0.02, 0.05)
    slope = ctx.rng.uniform(-0.012, 0.02)
    hump = ctx.rng.uniform(-0.004, 0.004)
    rates = []
    for t in TENORS:
        x = 1 - math.exp(-t / 4)
        rates.append(round(level + slope * x + hump * x * math.exp(-t / 8), 5))
    return {"tenors": TENORS, "zero_rates": rates}


def _krd(ctx: GenContext, curve: dict, positions: list[dict]) -> dict:
    return ctx.calc("rates.key_rate_durations", {"curve": curve, "positions": positions})


@generator("FI-EX-01")
def barbell_vs_bullet(ctx: GenContext) -> ItemDraft:
    curve = _curve(ctx)
    # Zero-coupon bonds on the curve's own tenors: each is priced with one discount factor,
    # so key rate DV01s and the twist P&Ls (full repricing) are hand work, not a sum over
    # dozens of coupons. Maturities off the key tenors split their risk between two keys.
    # A barbell with a 20- or 30-year wing loses most in the butterfly when held long and in
    # the flattener when held short. A short-end barbell (10-year wing) held long loses most
    # in the steepener, so all three answers come up.
    short_end = ctx.rng.random() < 0.4
    if short_end:
        short_t, bullet_t, long_t = ctx.rng.choice(
            [(1.0, 5.0, 10.0), (1.0, 7.0, 10.0), (2.0, 7.0, 10.0)]
        )
    else:
        short_t = ctx.rng.choice([2.0, 3.0])
        bullet_t = ctx.rng.choice([7.0, 10.0])
        long_t = ctx.rng.choice([20.0, 30.0])
    bonds = {
        "short": {"coupon_rate": 0.0, "years_to_maturity": short_t},
        "bullet": {"coupon_rate": 0.0, "years_to_maturity": bullet_t},
        "long": {"coupon_rate": 0.0, "years_to_maturity": long_t},
    }
    unit = {k: _krd(ctx, curve, [{**b, "quantity": 1_000_000}]) for k, b in bonds.items()}
    d = {k: float(v["parallel_duration"]) for k, v in unit.items()}
    price = {k: float(v["value"]) / 1_000_000 for k, v in unit.items()}
    # Barbell weights that match the bullet's duration (value-weighted).
    w_short = (d["long"] - d["bullet"]) / (d["long"] - d["short"])
    notional = ctx.rng.choice([10_000_000, 25_000_000, 50_000_000])
    long_barbell = short_end or ctx.rng.random() < 0.5
    sign = 1 if long_barbell else -1
    twist = ctx.rng.choice([60, 100, 140])
    names = {"short": f"{short_t:g}y", "bullet": f"{bullet_t:g}y", "long": f"{long_t:g}y"}
    positions = [
        {
            **bonds["short"],
            "name": names["short"],
            "quantity": round(sign * w_short * notional / price["short"]),
        },
        {
            **bonds["long"],
            "name": names["long"],
            "quantity": round(sign * (1 - w_short) * notional / price["long"]),
        },
        {
            **bonds["bullet"],
            "name": names["bullet"],
            "quantity": round(-sign * notional / price["bullet"]),
        },
    ]
    out = ctx.calc(
        "rates.key_rate_durations", {"curve": curve, "positions": positions, "twist_bp": twist}
    )
    krd = {float(k["tenor"]): k for k in out["key_rates"]}
    scen_pnl = {s["name"]: s["pnl"] for s in out["scenarios"]}
    scen = {k: float(v) for k, v in scen_pnl.items()}
    scale = max(abs(float(k["key_rate_dv01"])) for k in out["key_rates"])
    tol = 0.02 * scale
    pnl_tol = 0.25 * scale  # a quarter of a basis point on the largest key rate
    twists = sorted(scen[k] for k in ("steepener", "flattener", "butterfly"))
    require(twists[0] < -4 * pnl_tol, "the worst twist loses clearly")
    require(twists[1] - twists[0] > max(0.1 * abs(twists[0]), 4 * pnl_tol), "a clear worst twist")
    require(
        min(abs(scen["steepener"]), abs(scen["flattener"])) > 4 * pnl_tol,
        "steepener and flattener P&Ls clear of zero",
    )
    side = (
        f"long the {names['short']}/{names['long']} barbell and short the {names['bullet']} bullet"
        if long_barbell
        else f"long the {names['bullet']} bullet and short the {names['short']}/"
        f"{names['long']} barbell"
    )
    h = twist / 2
    return ItemDraft(
        prompt=(
            f"A rates book is {side}, sized so the two legs have the same value and the same "
            "effective duration for a parallel shift of the zero curve. All three bonds are "
            "zero-coupon: each pays its face amount at maturity. Quantities are face amounts "
            "(negative = short), priced off the continuously compounded zero curve (linear "
            "interpolation, flat beyond the ends). Key rates are at 2, 5, 10 and 30 years; "
            "each key rate shift is a triangular 1bp bump at its tenor falling linearly to "
            "zero at the neighbouring keys (flat beyond the first and last). Twists are set at "
            "the keys and interpolated linearly between them, flat outside: the steepener is "
            f"-{h:g}, -{h:g}/3, +{h:g}/3 and +{h:g}bp at 2, 5, 10 and 30 years; the flattener "
            f"is its reverse; the butterfly is +{h:g}bp at 2 and 30 years and -{h:g}bp at 5 "
            "and 10 years. Value each twist by repricing every bond on the shifted curve."
        ),
        data={"zero_curve": curve, "positions": positions},
        answers=[
            *[
                number(
                    f"key_rate_dv01_{tenor:g}y",
                    krd[tenor]["key_rate_dv01"],
                    rel_tol=0.02,
                    abs_tol=tol,
                    abs_tol_note="2% of the largest key-rate DV01 in size",
                    describe=(
                        f"book value change for a 1bp fall in the {tenor:g}-year key rate, "
                        "in currency"
                    ),
                )
                for tenor in (2.0, 5.0, 10.0, 30.0)
            ],
            number(
                "pnl_steepener",
                scen_pnl["steepener"],
                rel_tol=0.03,
                abs_tol=pnl_tol,
                abs_tol_note="a quarter of the largest key-rate DV01 in size",
                describe="book P&L under the steepener (full repricing), in currency",
            ),
            number(
                "pnl_flattener",
                scen_pnl["flattener"],
                rel_tol=0.03,
                abs_tol=pnl_tol,
                abs_tol_note="a quarter of the largest key-rate DV01 in size",
                describe="book P&L under the flattener (full repricing), in currency",
            ),
            choice(
                "worst_twist",
                str(out["worst_twist_name"]),
                ["steepener", "flattener", "butterfly"],
                describe="the twist scenario with the largest loss",
            ),
        ],
    )


@generator("FI-EX-02")
def callable_duration(ctx: GenContext) -> ItemDraft:
    coupon = round(ctx.rng.uniform(0.04, 0.07), 3)
    # Mostly a curve near the coupon (call near the money: negative convexity); sometimes
    # rates well above it, where the call is far out of the money.
    if ctx.rng.random() < 0.5:
        flat = round(coupon + ctx.rng.uniform(-0.01, 0.006), 4)
    else:
        flat = round(coupon + ctx.rng.uniform(0.008, 0.022), 4)
    years = ctx.rng.choice([7, 10, 12, 15])
    first_call = ctx.rng.choice([1, 2, 3, 5])
    vol = round(ctx.rng.uniform(0.006, 0.015), 4)
    shift_bp = 25
    terms = {
        "coupon_rate": coupon,
        "years_to_maturity": years,
        "call_price": 100,
        "first_call_years": first_call,
        "rate_vol": vol,
        "steps_per_coupon": _TREE_STEPS_PER_COUPON,
        "shift_bp": shift_bp,
    }

    def flat_curve(rate: float) -> dict[str, list[float]]:
        return {"tenors": [1.0, 30.0], "zero_rates": [rate, rate]}

    out = ctx.calc("rates.callable_bond", {**terms, "curve": flat_curve(flat)})
    require(float(out["option_value"]) >= 0.05, "call option nearly worthless")
    # The tree prices at the shifted curves, from the same calculation: these are the prices
    # the effective measures above are built from, so the keys follow from what is shown.
    dy = shift_bp / 10_000
    down = ctx.calc("rates.callable_bond", {**terms, "curve": flat_curve(flat - dy)})
    up = ctx.calc("rates.callable_bond", {**terms, "curve": flat_curve(flat + dy)})
    p0, pd, pu = float(out["price"]), float(down["price"]), float(up["price"])
    shown = {
        "price_base": round(p0, 6),
        "price_down_25bp": round(pd, 6),
        "price_up_25bp": round(pu, 6),
    }
    ed = (shown["price_down_25bp"] - shown["price_up_25bp"]) / (2 * shown["price_base"] * dy)
    ec = (shown["price_down_25bp"] + shown["price_up_25bp"] - 2 * shown["price_base"]) / (
        shown["price_base"] * dy * dy
    )
    if not (
        math.isclose(ed, float(out["effective_duration"]), rel_tol=1e-4)
        and math.isclose(ec, float(out["effective_convexity"]), rel_tol=1e-3, abs_tol=0.05)
    ):
        raise ExamGenerationError("shifted-curve prices do not reproduce the tree's measures")
    conv = float(out["effective_convexity"])
    # Convexity from a 25bp bump on a tree is noisy; keep only draws whose sign a finer tree
    # confirms, so the sign is the bond's and not the grid's.
    fine = ctx.calc(
        "rates.callable_bond",
        {**terms, "steps_per_coupon": 2 * _TREE_STEPS_PER_COUPON, "curve": flat_curve(flat)},
    )
    fine_conv = float(fine["effective_convexity"])
    require(
        abs(conv) > 10 and abs(fine_conv) > 10 and (conv < 0) == (fine_conv < 0),
        "convexity sign not robust to the tree's step size",
    )
    planted = ctx.rng.random() < 0.6
    if planted:
        bond = ctx.calc(
            "rates.bond_analytics",
            {"coupon_rate": coupon, "years_to_maturity": years, "price": p0},
        )
        reported = round(float(bond["modified_duration"]), 2)
        basis = "modified duration from the bond's yield to maturity"
    else:
        # The report's own tree lands near, not on, these prices' effective duration: shown
        # to two decimals, the exact figure would echo that key inside its 0.2% tolerance.
        off = ctx.rng.uniform(0.004, 0.012) * ctx.rng.choice([-1, 1])
        reported = round(float(out["effective_duration"]) * (1 + off), 2)
        basis = "effective duration from its own rate tree with the call"
    gap = abs(reported - float(out["effective_duration"]))
    require(abs(gap - _REPORT_TOLERANCE_YEARS) > 0.1, "report error too close to the threshold")
    wrong = gap > _REPORT_TOLERANCE_YEARS
    steps_a_year = 2 * _TREE_STEPS_PER_COUPON
    return ItemDraft(
        prompt=(
            f"A {years}-year {coupon:.2%} semi-annual bond is callable at par on any coupon "
            f"date from year {first_call}. The zero curve is flat at {flat:.2%} (continuous). "
            f"A risk report gives its duration as {reported:.2f}, using {basis}. A Ho-Lee "
            f"short-rate tree with normal rate volatility {vol:.2%} a year and "
            f"{steps_a_year} steps a year ({_TREE_STEPS_PER_COUPON} per coupon period), "
            "calibrated to the curve, with the issuer calling after a coupon whenever the "
            "bond is worth more than par, gives the prices listed: on today's curve and with "
            f"the whole curve shifted down and up by {shift_bp}bp (recalibrated each time). "
            "Compute effective duration and convexity from these prices. Treat the report's "
            f"duration as wrong if it differs from the effective duration by more than "
            f"{_REPORT_TOLERANCE_YEARS} years."
        ),
        data={"tree_prices_per_100": shown},
        answers=[
            number(
                "effective_duration",
                out["effective_duration"],
                # The shown prices give it to about 1e-5. A one-sided difference (down or up
                # shift only) is off by |convexity| x 0.0025 / 2 relative to the duration,
                # which fails this tolerance unless |convexity| < 1.6 x duration.
                rel_tol=0.002,
                describe="effective duration in years",
            ),
            number(
                "effective_convexity",
                out["effective_convexity"],
                rel_tol=0.05,
                abs_tol=2,
                describe="effective convexity in years squared",
            ),
            choice(
                "convexity_sign",
                "negative" if conv < 0 else "positive",
                ["negative", "positive"],
                describe="sign of effective convexity",
            ),
            flag(
                "report_duration_wrong",
                wrong,
                describe=(
                    f"true if the report's duration is more than {_REPORT_TOLERANCE_YEARS} "
                    "years from the effective duration"
                ),
            ),
        ],
    )


@generator("FI-EX-03")
def spread_default(ctx: GenContext) -> ItemDraft:
    spread = round(ctx.rng.uniform(80, 700))
    recovery = ctx.rng.choice([0.25, 0.3, 0.4, 0.5])
    horizon = ctx.rng.choice([3, 5, 7])
    hist = round(ctx.rng.uniform(0.005, 0.12), 4)
    out = ctx.calc(
        "credit.spread_implied_default",
        {
            "spread_bp": spread,
            "recovery": recovery,
            "horizon_years": horizon,
            "historical_default_rate": hist,
        },
    )
    return ItemDraft(
        prompt=(
            f"A bond trades at a {spread}bp credit spread. Assume a recovery of {recovery:.0%} "
            f"and a constant default intensity. The historical cumulative default rate over "
            f"{horizon} years for its rating is {hist:.2%}. Use the credit triangle "
            "(hazard = spread / (1 - recovery))."
        ),
        answers=[
            number(
                "hazard_rate",
                out["hazard_rate"],
                rel_tol=0.01,
                describe="annual default intensity, as a decimal",
            ),
            number(
                "cumulative_default_probability",
                out["cumulative_default_probability"],
                rel_tol=0.01,
                describe=f"risk-neutral probability of default within {horizon} "
                "years, as a decimal",
            ),
            number(
                "implied_to_historical_ratio",
                out["implied_to_historical_ratio"],
                rel_tol=0.01,
                describe="implied cumulative probability over the historical",
            ),
        ],
    )


@generator("FI-EX-04")
def merton(ctx: GenContext) -> ItemDraft:
    e = round(ctx.rng.uniform(2, 20), 1)
    debt = round(e * ctx.rng.uniform(0.8, 4), 1)
    vol = round(ctx.rng.uniform(0.3, 0.9), 2)
    r = round(ctx.rng.uniform(0.01, 0.05), 3)
    t = ctx.rng.choice([1, 2, 3])
    out = ctx.calc(
        "credit.merton_model",
        {
            "equity_value": e,
            "equity_vol": vol,
            "debt_face": debt,
            "risk_free_rate": r,
            "horizon_years": t,
        },
    )
    # Keep the default probability well above its 0.002 abs tolerance, so 0 is never right.
    require(float(out["risk_neutral_default_probability"]) > 0.01, "default probability too small")
    # Solving the two Merton equations together takes nested iterations, so the prompt gives
    # the asset value that solves them (4 decimals: rounding moves the asset vol by under
    # 0.1%). The asset vol still has to come from the model; keep the shortcut that sets
    # N(d1) = 1 (equity vol x equity / assets) three tolerances away.
    v = round(float(out["asset_value"]), 4)
    naive = vol * e / v
    require(abs(naive / float(out["asset_vol"]) - 1) > 0.06, "N(d1) too close to 1")
    return ItemDraft(
        prompt=(
            f"A company's equity is worth {e} (millions) with {vol:.0%} annual volatility. "
            f"It owes {debt} (face) in {t} years as zero-coupon debt. The continuously "
            f"compounded risk-free rate is {r:.1%}. Use the Merton model: equity is a "
            "European call on the firm's assets struck at the debt's face value, and equity "
            "volatility = N(d1) x asset value / equity value x asset volatility. Solving the "
            f"two equations together puts the asset value at {v} (millions). Find the asset "
            "volatility that goes with it, the distance to default and the default "
            "probability."
        ),
        answers=[
            number("asset_vol", out["asset_vol"], rel_tol=0.02, describe="as a decimal"),
            number(
                "distance_to_default",
                out["distance_to_default"],
                rel_tol=0.02,
                abs_tol=0.02,
                describe="d2",
            ),
            number(
                "default_probability",
                out["risk_neutral_default_probability"],
                rel_tol=0.03,
                abs_tol=0.002,
                describe="risk-neutral N(-d2), as a decimal",
            ),
        ],
    )


@generator("FI-EX-05")
def maturity_wall(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng

    def tranche(lo: float, hi: float) -> dict:
        return {
            "years": round(rng.uniform(lo, hi), 1),
            "amount": round(rng.uniform(100, 600)),
            "coupon_rate": round(rng.uniform(0.02, 0.06), 4),
        }

    # One tranche due within 24 months and one maturing between 2 and 3 years, so both
    # windows (due in 2.0 years or less, refinanced in 3.0 years or less) matter.
    tranches = [tranche(0.3, 2.0), tranche(2.1, 3.0)]
    tranches += [tranche(0.3, 8) for _ in range(rng.randint(1, 3))]
    rng.shuffle(tranches)
    total = sum(t["amount"] for t in tranches)
    due = sum(t["amount"] for t in tranches if t["years"] <= 2.0)
    # Liquidity (sized against the debt due) short of it about two times in three, ample
    # otherwise, so a funding gap of 0 is the answer only about a third of the time.
    if rng.random() < 0.65:
        cash = round(due * rng.uniform(0.05, 0.3))
        undrawn = round(due * rng.uniform(0, 0.2))
        fcf = round(due * rng.uniform(-0.05, 0.12))
    else:
        cash = round(due * rng.uniform(0.6, 1.2))
        undrawn = round(due * rng.uniform(0.1, 0.4))
        fcf = round(due * rng.uniform(0.0, 0.15))
    inputs = {
        "tranches": tranches,
        "cash": cash,
        "undrawn_committed": undrawn,
        "annual_free_cash_flow": fcf,
        "ebit": round(total * rng.uniform(0.05, 0.2)),
        "market_yield": round(rng.uniform(0.05, 0.11), 4),
    }
    out = ctx.calc("credit.maturity_wall", inputs)
    sources = float(out["liquidity_sources_24m"])
    # A clear gap or a clear surplus: the floor at 0 never decides the answer by a hair.
    require(abs(due - sources) > max(10, 0.05 * due), "debt due too close to liquidity")
    # Refinancing the 2-3 year tranches must move interest by several tolerances, so the
    # reading that refinances only what is due within 24 months fails.
    late = sum(
        t["amount"] * (inputs["market_yield"] - t["coupon_rate"])
        for t in tranches
        if 2.0 < t["years"] <= 3.0
    )
    require(
        abs(late) > 0.04 * float(out["interest_after_refinancing"]), "2-3 year window immaterial"
    )
    return ItemDraft(
        prompt=(
            "A company's debt is listed below (years = years until the tranche matures). "
            "Liquidity sources over the next 24 months are cash, undrawn committed lines and "
            "two years of free cash flow (negative free cash flow reduces them). Debt due "
            "within 24 months is every tranche maturing in 2.0 years or less (on or before "
            "month 24). Assume every tranche maturing in 3.0 years or less (on or before year "
            "3) is refinanced at today's market yield."
        ),
        data=inputs,
        answers=[
            number(
                "funding_gap",
                out["funding_gap"],
                rel_tol=0.01,
                abs_tol=1,
                describe=("debt due in 2.0 years or less minus liquidity sources, floored at 0"),
            ),
            number(
                "interest_after_refinancing",
                out["interest_after_refinancing"],
                rel_tol=0.01,
                describe="annual interest after refinancing",
            ),
            number(
                "coverage_before",
                out["coverage_before"],
                rel_tol=0.01,
                describe="EBIT / current interest",
            ),
            number(
                "coverage_after_refinancing",
                out["coverage_after_refinancing"],
                rel_tol=0.01,
                describe="EBIT / interest after refinancing",
            ),
        ],
    )


@generator("FI-EX-06")
def covenants(ctx: GenContext) -> ItemDraft:
    ebitda = round(ctx.rng.uniform(100, 500))
    inputs = {
        "total_debt": round(ebitda * ctx.rng.uniform(1.5, 4.5)),
        "cash": round(ebitda * ctx.rng.uniform(0, 0.6)),
        "ebitda": ebitda,
        "interest_expense": round(ebitda * ctx.rng.uniform(0.08, 0.35)),
        "max_net_leverage": ctx.rng.choice([3.5, 4.0, 4.5, 5.0]),
        "min_interest_coverage": ctx.rng.choice([2.0, 2.5, 3.0]),
        "stress_ebitda_decline": ctx.rng.choice([0.15, 0.2, 0.25, 0.3]),
    }
    out = ctx.calc("credit.covenant_headroom", inputs)
    if float(out["ebitda_decline_to_breach"]) <= 0:
        raise ExamGenerationError("already in breach; draw again")
    # Both decisions compare declines graded with abs_tol 0.002: keep each gap at 0.01 or
    # more, so neither the binding covenant nor the stress breach flips within tolerance.
    lev, cov = float(out["decline_to_breach_leverage"]), float(out["decline_to_breach_coverage"])
    require(abs(lev - cov) > 0.01, "the two covenants breach at nearly the same decline")
    require(
        abs(inputs["stress_ebitda_decline"] - min(lev, cov)) > 0.01,
        "stress decline too close to the breach point",
    )
    return ItemDraft(
        prompt=(
            "A loan has a maximum net leverage (net debt / EBITDA) and a minimum interest "
            "coverage (EBITDA / interest) covenant. Interest stays fixed as EBITDA falls."
        ),
        data=inputs,
        answers=[
            number(
                "decline_to_breach_leverage",
                out["decline_to_breach_leverage"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="proportional EBITDA fall that breaches leverage, as a decimal",
            ),
            number(
                "decline_to_breach_coverage",
                out["decline_to_breach_coverage"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="proportional EBITDA fall that breaches coverage, as a decimal",
            ),
            choice(
                "binding_covenant",
                str(out["binding_covenant"]),
                ["leverage", "coverage"],
                describe="the covenant breached first",
            ),
            flag(
                "breached_under_stress",
                bool(out["breached_under_stress"]),
                describe="true if the stress decline breaches a covenant",
            ),
        ],
    )


@generator("FI-EX-07")
def carry(ctx: GenContext) -> ItemDraft:
    curve = _curve(ctx)
    # A zero-coupon bond: its price today and at the horizon are each one discount factor
    # off the curve, and the breakeven rise has a closed form, so the item is hand work
    # (a coupon bond needs two repricings of up to 20 cash flows and a root search).
    years = ctx.rng.choice([5, 7, 10])
    horizon = ctx.rng.choice([1.0, 2.0])
    vol = ctx.rng.uniform(50, 120) * math.sqrt(horizon)
    # Twelve past changes: few enough to work the sample standard deviation by hand, and
    # the ddof 1 / ddof 0 ratio (4.4%) is well outside breakeven_in_sd's tolerance.
    changes = [round(ctx.rng.gauss(0, vol), 1) for _ in range(12)]
    out = ctx.calc(
        "rates.carry_rolldown",
        {
            "curve": curve,
            "coupon_rate": 0.0,
            "years_to_maturity": years,
            "horizon_years": horizon,
            "yield_changes_bp": changes,
        },
    )
    # The exact breakeven is the log return over the life left; a duration estimate (simple
    # return / duration) is off by about half the log return. Keep that difference at three
    # times the breakeven's 0.5% tolerance, so full repricing and the estimate part.
    log_return = math.log(1 + float(out["carry_rolldown_return"]))
    require(log_return / 2 > 0.015, "duration estimate too close to the exact breakeven")
    return ItemDraft(
        prompt=(
            f"Hold a {years}-year zero-coupon bond (it pays 100 at maturity and nothing "
            f"before) for {horizon:g} year{'s' if horizon != 1 else ''}. Price it off the "
            "continuously compounded zero curve (linear interpolation between tenors). If the "
            "curve is unchanged, the bond rolls down it. The breakeven is the parallel rise in "
            "the whole zero curve at the horizon that makes the total return over the hold "
            "zero (reprice the bond on the shifted curve). The history lists 12 past changes in "
            "the bond's yield over "
            f"{horizon:g}-year periods, in bp; use their sample standard deviation (ddof 1)."
        ),
        data={"zero_curve": curve, "yield_changes_bp": changes},
        answers=[
            number(
                "carry_rolldown_return",
                out["carry_rolldown_return"],
                rel_tol=0.01,
                abs_tol=0.0002,
                describe="return over the hold if the curve is unchanged, as a decimal",
            ),
            number(
                "breakeven_yield_rise_bp",
                out["breakeven_yield_rise_bp"],
                rel_tol=0.005,
                abs_tol=0.2,
                describe="parallel rise in the zero curve at the horizon that wipes it out, bp",
            ),
            number(
                "breakeven_in_sd",
                out["breakeven_in_sd"],
                rel_tol=0.015,
                abs_tol=0.005,
                describe="breakeven rise over the sample standard deviation of the yield changes",
            ),
        ],
    )


@generator("FI-EX-08")
def fund_recovery(ctx: GenContext) -> ItemDraft:
    y0 = round(ctx.rng.uniform(0.02, 0.05), 4)
    dur = round(ctx.rng.uniform(3, 9), 1)
    shock = ctx.rng.choice([50, 75, 100, 150, 200])
    # Recovery takes D*dy / (y0 + dy) years; plant a date before it most of the time.
    true_years = dur * shock / 1e4 / (y0 + shock / 1e4)
    planted = ctx.rng.random() < 0.65
    claim = round(
        true_years * (ctx.rng.uniform(0.3, 0.8) if planted else ctx.rng.uniform(1.1, 1.8)), 1
    )
    out = ctx.calc(
        "rates.constant_duration_fund",
        {
            "starting_yield": y0,
            "duration": dur,
            "rate_shock_bp": shock,
            "claimed_recovery_years": claim,
        },
    )
    # The claim is rounded to 0.1 years: keep it clear of the recovery time (graded at 2%),
    # so the flag cannot flip within the months' tolerance.
    months = float(out["months_to_recover_value"])
    require(abs(12 * claim - months) > 0.05 * months, "claimed date too close to recovery")
    return ItemDraft(
        prompt=(
            f"A bond fund keeps its duration at {dur} years by rolling its holdings. Its yield "
            f"is {y0:.2%} (continuous) just before rates jump {shock}bp in parallel and stay "
            "there. "
            f"A plan says the fund will be back to its pre-shock value after {claim} years. "
            "Treat the fund's value as following exp(-D x dy) at the shock and then growing at "
            "the new yield."
        ),
        answers=[
            number(
                "value_after_shock",
                out["value_after_shock"],
                rel_tol=0.002,
                describe="value per 100 straight after the shock",
            ),
            number(
                "months_to_recover_value",
                out["months_to_recover_value"],
                rel_tol=0.02,
                describe="months until the value is back to 100",
            ),
            flag(
                "claim_unsupported",
                not bool(out["claim_supported"]),
                describe="true if the plan's date comes before the fund can recover",
            ),
        ],
    )


@generator("FI-EX-09")
def real_nominal(ctx: GenContext) -> ItemDraft:
    real = round(ctx.rng.uniform(0.005, 0.03), 4)
    infl = round(ctx.rng.uniform(0.015, 0.05), 4)
    years = ctx.rng.randint(5, 20)
    pay = round(ctx.rng.uniform(50, 500))
    planted = ctx.rng.random() < 0.65
    basis = "real" if planted else "nominal"
    out = ctx.calc(
        "macro.fisher",
        {
            "real_rate": real,
            "inflation": infl,
            "cash_flows": [{"years": t, "amount": pay} for t in range(1, years + 1)],
            "rate_basis": basis,
            "cash_flow_basis": "nominal",
        },
    )
    used = "the real yield" if planted else "the nominal yield from the Fisher relation"
    return ItemDraft(
        prompt=(
            f"A contract pays a fixed {pay} a year (not indexed to inflation) for {years} "
            f"years, first payment in one year. The real yield is {real:.2%} and expected "
            f"inflation is {infl:.2%}, both annually compounded. A valuation discounts the "
            f"payments at {used}."
        ),
        answers=[
            number(
                "nominal_rate",
                out["nominal_rate"],
                rel_tol=0.002,
                describe="nominal yield by the exact Fisher relation, as a decimal",
            ),
            number(
                "value_corrected",
                out["value_corrected"],
                rel_tol=0.002,
                describe="value discounting the fixed payments at the right rate",
            ),
            number(
                "value_error_share",
                out["value_error_share"],
                rel_tol=0.02,
                abs_tol=0.001,
                describe="(valuation's value - correct value) / correct value",
            ),
            flag(
                "basis_mismatch", planted, describe="true if the valuation mixes real and nominal"
            ),
        ],
    )


@generator("FI-EX-10")
def pledged_shares(ctx: GenContext) -> ItemDraft:
    price = round(ctx.rng.uniform(10, 120), 2)
    float_sh = round(ctx.rng.uniform(50, 500)) * 1_000_000
    pledged = round(float_sh * ctx.rng.uniform(0.005, 0.08))
    ltv = round(ctx.rng.uniform(0.2, 0.45), 2)
    inputs = {
        "pledged_shares": pledged,
        "share_price": price,
        "float_shares": float_sh,
        "average_daily_volume": round(float_sh * ctx.rng.uniform(0.002, 0.012)),
        "loan_amount": round(pledged * price * ltv),
        "maintenance_ltv": ctx.rng.choice([0.5, 0.6, 0.7]),
        "participation": 0.2,
    }
    out = ctx.calc("credit.pledged_share_risk", inputs)
    return ItemDraft(
        prompt=(
            "An insider has pledged shares as collateral for a loan. The lender calls margin "
            "when loan / collateral value reaches the maintenance loan-to-value. A forced "
            "sale can take at most 20% of average daily volume."
        ),
        data=inputs,
        answers=[
            number(
                "margin_call_drawdown",
                out["margin_call_drawdown"],
                rel_tol=0.01,
                describe="price fall from today that triggers the call, as a decimal",
            ),
            number(
                "pledged_share_of_float",
                out["pledged_share_of_float"],
                rel_tol=0.01,
                describe="as a decimal",
            ),
            number(
                "days_of_volume_to_sell",
                out["days_of_volume_to_sell"],
                rel_tol=0.01,
                describe="trading days to sell the pledged shares",
            ),
        ],
    )


RATINGS = ["AAA", "AA", "A", "BBB", "BB", "B", "CCC"]


@generator("FI-EX-11")
def rating_gap(ctx: GenContext) -> ItemDraft:
    s = ctx.rng.uniform(30, 50)
    table = []
    for r in RATINGS:
        table.append({"rating": r, "median_spread_bp": round(s)})
        s *= ctx.rng.uniform(1.4, 2.1)
    agency = ctx.rng.choice(RATINGS[1:5])
    k = RATINGS.index(agency) + ctx.rng.choice([-1, 0, 1, 2, 3])
    k = min(max(k, 0), len(RATINGS) - 1)
    spread = round(table[k]["median_spread_bp"] * ctx.rng.uniform(0.85, 1.15))
    out = ctx.calc(
        "credit.spread_rating_gap",
        {"spread_bp": spread, "agency_rating": agency, "rating_table": table},
    )
    return ItemDraft(
        prompt=(
            f"A bond rated {agency} trades at {spread}bp. The table gives median spreads by "
            "rating, best first. Map the spread to the rating whose median is closest on a "
            "log scale, then give the gap in notches on the agencies' scale (AAA, AA+, AA, "
            "AA-, A+, A, A-, BBB+, BBB, BBB-, BB+, ... CCC+, CCC, CCC-), not in rows of the "
            "table (positive = worse than the agency rating)."
        ),
        data={"rating_table": table},
        answers=[
            choice(
                "market_implied_rating",
                str(out["market_implied_rating"]),
                RATINGS,
                describe="rating implied by the spread",
            ),
            number(
                "implied_rating_gap_notches",
                out["implied_rating_gap_notches"],
                abs_tol=0.5,
                describe="implied minus agency, in notches",
            ),
        ],
    )
