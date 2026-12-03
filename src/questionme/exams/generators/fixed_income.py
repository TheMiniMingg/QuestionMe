"""Exam generators for the fixed income pack (FI-EX-01 to FI-EX-11)."""

from __future__ import annotations

import math

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.framework import ExamGenerationError

TENORS = [0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0]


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
    z = dict(zip(TENORS, curve["zero_rates"], strict=True))
    bonds = {
        "2y": {"coupon_rate": round(z[2.0], 3), "years_to_maturity": 2},
        "10y": {"coupon_rate": round(z[10.0], 3), "years_to_maturity": 10},
        "30y": {"coupon_rate": round(z[30.0], 3), "years_to_maturity": 30},
    }
    unit = {k: _krd(ctx, curve, [{**b, "quantity": 1_000_000}]) for k, b in bonds.items()}
    d = {k: float(v["parallel_duration"]) for k, v in unit.items()}
    price = {k: float(v["value"]) / 1_000_000 for k, v in unit.items()}
    # Barbell weights that match the bullet's duration (value-weighted).
    w2 = (d["30y"] - d["10y"]) / (d["30y"] - d["2y"])
    notional = ctx.rng.choice([10_000_000, 25_000_000, 50_000_000])
    long_barbell = ctx.rng.random() < 0.5
    sign = 1 if long_barbell else -1
    positions = [
        {**bonds["2y"], "name": "2y", "quantity": round(sign * w2 * notional / price["2y"])},
        {
            **bonds["30y"],
            "name": "30y",
            "quantity": round(sign * (1 - w2) * notional / price["30y"]),
        },
        {**bonds["10y"], "name": "10y", "quantity": round(-sign * notional / price["10y"])},
    ]
    out = _krd(ctx, curve, positions)
    krd = {float(k["tenor"]): k for k in out["key_rates"]}
    scen = {s["name"]: s["pnl"] for s in out["scenarios"]}
    scale = max(abs(float(k["key_rate_dv01"])) for k in out["key_rates"])
    tol = 0.02 * scale
    side = (
        "long the 2y/30y barbell and short the 10y bullet"
        if long_barbell
        else ("long the 10y bullet and short the 2y/30y barbell")
    )
    return ItemDraft(
        prompt=(
            f"A rates book is {side}, sized so the two legs have the same modified duration "
            "and value. Quantities are face amounts; bonds pay semi-annual coupons and are "
            "priced off the continuously compounded zero curve (linear interpolation, flat "
            "beyond the ends). Key rates are at 2, 5, 10 and 30 years; each key rate shift is "
            "a triangular 1bp bump at its tenor falling to zero at the neighbouring keys (flat "
            "beyond the first and last). Twists are set at the keys and interpolated linearly "
            "between them, flat outside: the steepener is -50, -16.7, +16.7 and +50bp at 2, 5, "
            "10 and 30 years; the flattener is its reverse; the butterfly is +50bp at 2 and 30 "
            "years and -50bp at 5 and 10 years."
        ),
        data={"zero_curve": curve, "positions": positions},
        answers=[
            number(
                "key_rate_dv01_2y",
                krd[2.0]["key_rate_dv01"],
                rel_tol=0.02,
                abs_tol=tol,
                describe="value change for a 1bp fall in the 2-year key rate, in currency",
            ),
            number(
                "key_rate_dv01_10y",
                krd[10.0]["key_rate_dv01"],
                rel_tol=0.02,
                abs_tol=tol,
                describe="value change for a 1bp fall in the 10-year key rate",
            ),
            number(
                "key_rate_dv01_30y",
                krd[30.0]["key_rate_dv01"],
                rel_tol=0.02,
                abs_tol=tol,
                describe="value change for a 1bp fall in the 30-year key rate",
            ),
            number(
                "pnl_steepener",
                scen["steepener"],
                rel_tol=0.03,
                abs_tol=50 * tol,
                describe="P&L under the steepener, in currency",
            ),
            number(
                "pnl_flattener",
                scen["flattener"],
                rel_tol=0.03,
                abs_tol=50 * tol,
                describe="P&L under the flattener, in currency",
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
    flat = round(coupon + ctx.rng.uniform(-0.01, 0.006), 4)
    curve = {"tenors": [1.0, 30.0], "zero_rates": [flat, flat]}
    years = ctx.rng.choice([7, 10, 12, 15])
    first_call = ctx.rng.choice([1, 2, 3, 5])
    vol = round(ctx.rng.uniform(0.006, 0.015), 4)
    out = ctx.calc(
        "rates.callable_bond",
        {
            "curve": curve,
            "coupon_rate": coupon,
            "years_to_maturity": years,
            "call_price": 100,
            "first_call_years": first_call,
            "rate_vol": vol,
        },
    )
    if float(out["option_value"]) < 0.05:
        raise ExamGenerationError("call option nearly worthless; draw again")
    planted = ctx.rng.random() < 0.6
    if planted:
        bond = ctx.calc(
            "rates.bond_analytics",
            {"coupon_rate": coupon, "years_to_maturity": years, "price": float(out["price"])},
        )
        reported = float(bond["modified_duration"])
        basis = "modified duration from the bond's yield to maturity"
    else:
        reported = float(out["effective_duration"])
        basis = "effective duration from a rate tree with the call"
    wrong = planted and abs(reported - float(out["effective_duration"])) > 0.25
    return ItemDraft(
        prompt=(
            f"A {years}-year {coupon:.2%} semi-annual bond is callable at par on any coupon "
            f"date from year {first_call}. The zero curve is flat at {flat:.2%} (continuous). "
            f"A risk report gives its duration as {reported:.2f}, using {basis}. Value it on a "
            f"Ho-Lee short-rate tree calibrated to the curve with normal rate volatility "
            f"{vol:.2%} a year, and compute effective duration and convexity from 25bp "
            "parallel shifts of the curve."
        ),
        answers=[
            number(
                "effective_duration",
                out["effective_duration"],
                rel_tol=0.05,
                describe="effective duration in years",
            ),
            number(
                "effective_convexity",
                out["effective_convexity"],
                rel_tol=0.15,
                abs_tol=5,
                describe="effective convexity in years squared",
            ),
            choice(
                "convexity_sign",
                "negative" if out["effective_convexity"] < 0 else "positive",
                ["negative", "positive"],
                describe="sign of effective convexity",
            ),
            flag(
                "report_duration_wrong",
                wrong,
                describe="true if the report's duration misstates this bond's rate risk",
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
    return ItemDraft(
        prompt=(
            f"A company's equity is worth {e} (millions) with {vol:.0%} annual volatility. "
            f"It owes {debt} (face) in {t} years as zero-coupon debt. The continuously "
            f"compounded risk-free rate is {r:.1%}. Use the Merton model: equity is a call on "
            "the assets, and equity volatility = N(d1) x asset value / equity value x asset "
            "volatility."
        ),
        answers=[
            number("asset_value", out["asset_value"], rel_tol=0.01, describe="in millions"),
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
    tranches = []
    for _ in range(ctx.rng.randint(3, 5)):
        tranches.append(
            {
                "years": round(ctx.rng.uniform(0.3, 8), 1),
                "amount": round(ctx.rng.uniform(100, 600)),
                "coupon_rate": round(ctx.rng.uniform(0.02, 0.06), 4),
            }
        )
    if not any(t["years"] <= 2 for t in tranches):
        tranches[0]["years"] = round(ctx.rng.uniform(0.3, 2), 1)
    total = sum(t["amount"] for t in tranches)
    inputs = {
        "tranches": tranches,
        "cash": round(total * ctx.rng.uniform(0.03, 0.2)),
        "undrawn_committed": round(total * ctx.rng.uniform(0, 0.15)),
        "annual_free_cash_flow": round(total * ctx.rng.uniform(-0.02, 0.08)),
        "ebit": round(total * ctx.rng.uniform(0.05, 0.2)),
        "market_yield": round(ctx.rng.uniform(0.05, 0.11), 4),
    }
    out = ctx.calc("credit.maturity_wall", inputs)
    return ItemDraft(
        prompt=(
            "A company's debt is listed below. Liquidity sources over the next 24 months are "
            "cash, undrawn committed lines and two years of free cash flow (negative free cash "
            "flow reduces them). Assume every tranche maturing within three years is "
            "refinanced at today's market yield."
        ),
        data=inputs,
        answers=[
            number(
                "funding_gap",
                out["funding_gap"],
                rel_tol=0.01,
                abs_tol=1,
                describe="debt due within 24 months minus liquidity sources, floored at 0",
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
    years = ctx.rng.choice([3, 5, 7, 10])
    z = float(sum(curve["zero_rates"]) / len(curve["zero_rates"]))
    coupon = round(z, 3)
    horizon = ctx.rng.choice([0.25, 0.5, 1.0])
    vol = ctx.rng.uniform(50, 120) * math.sqrt(horizon)
    changes = [round(ctx.rng.gauss(0, vol), 1) for _ in range(60)]
    out = ctx.calc(
        "rates.carry_rolldown",
        {
            "curve": curve,
            "coupon_rate": coupon,
            "years_to_maturity": years,
            "horizon_years": horizon,
            "yield_changes_bp": changes,
        },
    )
    return ItemDraft(
        prompt=(
            f"Hold a {years}-year {coupon:.2%} semi-annual bond for {horizon} years. Price it "
            "off the continuously compounded zero curve (linear interpolation). If the curve "
            "is unchanged, the bond rolls down it. The history lists past changes in the bond's "
            f"yield over {horizon}-year periods, in bp."
        ),
        data={"zero_curve": curve, "yield_changes_bp": changes},
        answers=[
            number(
                "carry_rolldown_return",
                out["carry_rolldown_return"],
                rel_tol=0.03,
                abs_tol=0.0005,
                describe="return over the horizon with coupons, as a decimal",
            ),
            number(
                "breakeven_yield_rise_bp",
                out["breakeven_yield_rise_bp"],
                rel_tol=0.05,
                abs_tol=1,
                describe="parallel yield rise at the horizon that wipes it out",
            ),
            number(
                "breakeven_in_sd",
                out["breakeven_in_sd"],
                rel_tol=0.05,
                abs_tol=0.03,
                describe="breakeven rise over the standard deviation of the yield changes",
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
    return ItemDraft(
        prompt=(
            f"A bond fund keeps its duration at {dur} years by rolling its holdings. Its yield "
            f"is {y0:.2%} (continuous) when rates jump {shock}bp in parallel and stay there. "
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
            "log scale; count notches as steps in this table (positive = worse than the "
            "agency rating)."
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
                describe="implied minus agency, in table steps",
            ),
        ],
    )
