"""Exam generators for the other markets pack (domain 20)."""

from __future__ import annotations

from questionme.exams.framework import GenContext, ItemDraft, flag, generator, number
from questionme.exams.generators._common import defined, require


def _american(decimal_odds: float) -> int:
    if decimal_odds >= 2:
        return int(round(100 * (decimal_odds - 1) / 5) * 5)
    return -int(round(100 / (decimal_odds - 1) / 5) * 5)


@generator("OM-EX-01")
def remove_margin(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(2, 3)
    w = [rng.uniform(0.2, 1.0) for _ in range(n)]
    fair = [x / sum(w) for x in w]
    over = rng.uniform(0.02, 0.1)
    dec = [round(1 / (p * (1 + over)), 2) for p in fair]
    require(all(d > 1.01 for d in dec), "sensible prices")
    fmt = rng.choice(["american", "decimal"])
    odds = [_american(d) for d in dec] if fmt == "american" else dec
    require(fmt == "decimal" or all(abs(o) >= 100 for o in odds), "valid American odds")
    out = ctx.calc("betting.implied_probability", {"odds": odds, "format": fmt})
    require(out["overround"] > 0.005, "a margin to remove")
    raw = 1 / out["decimal_odds"][0]
    return ItemDraft(
        prompt=(
            f"A bookmaker prices every outcome of a market at the {fmt} odds below. A note says "
            f"the market gives the first outcome a {raw:.1%} chance. What is the overround (sum "
            "of implied probabilities minus one), and what is the first outcome's probability "
            "once the margin is removed by scaling the implied probabilities to sum to one?"
        ),
        data={"odds": odds, "format": fmt},
        answers=[
            number("overround", out["overround"], rel_tol=0.02, abs_tol=0.001, describe="decimal"),
            number("fair_probability_first", out["fair"][0], rel_tol=0.005, describe="decimal"),
        ],
    )


@generator("OM-EX-02")
def parlay(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    legs = []
    for _ in range(rng.randint(2, 5)):
        p = round(rng.uniform(0.3, 0.7), 3)
        legs.append(
            {
                "decimal_odds": round(1 / (p * (1 + rng.uniform(0.03, 0.06))), 2),
                "fair_probability": p,
            }
        )
    prod = 1.0
    for leg in legs:
        prod *= leg["decimal_odds"]
    offered = round(prod * rng.uniform(0.85, 1.0), 2)
    inputs = {"legs": legs, "offered_decimal_odds": offered}
    out = ctx.calc("betting.parlay_pricing", inputs)
    return ItemDraft(
        prompt=(
            f"A parlay combines the legs below (offered decimal odds, and each leg's probability "
            f"with the margin removed). The book offers {offered} for the parlay. Treating the "
            "legs as independent, what are the fair parlay odds, and what is the expected value "
            "per unit staked at the offered price?"
        ),
        data=inputs,
        answers=[
            number(
                "fair_odds",
                defined(out["fair_odds"], "fair probabilities"),
                rel_tol=0.005,
                describe="decimal odds",
            ),
            number(
                "expected_value",
                defined(out["expected_value"], "fair probabilities"),
                rel_tol=0.01,
                abs_tol=0.002,
                describe="per unit staked, decimal (negative = loss)",
            ),
        ],
    )


@generator("OM-EX-03")
def prediction_market(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    price = round(rng.uniform(0.08, 0.92), 2)
    prob = round(min(max(price + rng.uniform(-0.03, 0.12), 0.01), 0.99), 2)
    fee = rng.choice([0.0, 0.02, 0.05, 0.07])
    days = rng.randint(10, 400)
    cash = round(rng.uniform(0.03, 0.05), 3)
    inputs = {
        "price": price,
        "probability": prob,
        "fee_on_profit": fee,
        "days_to_resolution": days,
        "cash_rate": cash,
    }
    out = ctx.calc("betting.prediction_market_return", inputs)
    ann = defined(out["annualized_return"], "a finite return")
    require(abs(ann) < 20, "a sensible annualised figure")
    require(abs(ann - cash) > 0.01, "clearly above or below cash")
    return ItemDraft(
        prompt=(
            f"A contract that pays 1 if an event happens costs {price}. You put the chance at "
            f"{prob:.0%}. The venue keeps {fee:.0%} of any profit, and the event resolves in "
            f"{days} days. Cash earns {cash:.1%} a year. What probability breaks even after the "
            "fee, what is the expected return annualised over the days to resolution "
            "((1 + expected return) ^ (365 / days) - 1), and does it beat cash?"
        ),
        data=inputs,
        answers=[
            number(
                "breakeven_probability",
                out["breakeven_probability"],
                rel_tol=0.005,
                describe="decimal",
            ),
            number(
                "annualized_return",
                ann,
                rel_tol=0.02,
                abs_tol=0.002,
                describe="decimal",
            ),
            flag("beats_cash", bool(out["beats_cash"]), describe="true if above the cash rate"),
        ],
    )


@generator("OM-EX-04")
def liquidation(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    side = rng.choice(["long", "short"])
    entry = round(rng.uniform(0.5, 90_000), 2)
    lev = rng.choice([2, 3, 5, 10, 20, 25, 50])
    mmr = rng.choice([0.004, 0.005, 0.01])
    vol = round(rng.uniform(0.02, 0.06), 3)
    horizon = rng.randint(1, 30)
    inputs = {
        "side": side,
        "entry": entry,
        "leverage": lev,
        "maintenance_margin_rate": mmr,
        "daily_volatility": vol,
        "horizon_days": horizon,
    }
    out = ctx.calc("crypto.liquidation_price", inputs)
    touch = defined(out["touch_probability"], "volatility and horizon")
    return ItemDraft(
        prompt=(
            f"A {side} perpetual futures position opens at {entry} with {lev}x leverage on "
            f"isolated margin (initial margin = entry value / leverage). It is liquidated when "
            "its margin (initial margin plus unrealised profit or loss) falls to the maintenance "
            f"margin, {mmr:.1%} of the position's value at the liquidation price (fees and "
            f"funding aside). A note says it survives any move smaller than {1 / lev:.1%}. "
            f"Daily volatility is {vol:.1%}. What is the liquidation price, its distance from "
            f"entry (liquidation / entry - 1), and the chance of touching it within {horizon} "
            "days, using 2 x N(-|ln(liquidation / entry)| / (daily volatility x sqrt(days)))?"
        ),
        data=inputs,
        answers=[
            number("liquidation_price", out["liquidation_price"], rel_tol=0.002, describe="price"),
            number("distance", out["distance"], rel_tol=0.01, describe="decimal"),
            number(
                "touch_probability",
                touch,
                rel_tol=0.02,
                abs_tol=0.003,
                describe="decimal",
            ),
        ],
    )


@generator("OM-EX-05")
def funding(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    per_day = rng.choice([3, 24])
    n = rng.randint(6, 30)
    mean = rng.uniform(-0.0001, 0.0004) * (8 / 24 if per_day == 24 else 1)
    rates = [round(rng.gauss(mean, abs(mean) + 0.00005), 6) for _ in range(n)]
    side = rng.choice(["long", "short"])
    notional = round(rng.uniform(1_000, 500_000), 0)
    inputs = {
        "funding_rates": rates,
        "side": side,
        "notional": notional,
        "intervals_per_day": per_day,
    }
    out = ctx.calc("crypto.perp_funding", inputs)
    require(abs(out["funding_paid"]) > 0.5, "a visible amount")
    return ItemDraft(
        prompt=(
            f"A {side} perpetual position of {notional:,.0f} notional is held through the funding "
            f"rates below ({per_day} funding intervals a day; positive means longs pay shorts). "
            "How much funding did the position pay (positive) or receive (negative), and what "
            "is the mean rate annualised (mean x intervals a day x 365, as paid by longs)?"
        ),
        data=inputs,
        answers=[
            number(
                "funding_paid",
                out["funding_paid"],
                rel_tol=0.01,
                abs_tol=0.5,
                describe="currency units",
            ),
            number(
                "annualized_rate",
                out["annualized_rate"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="decimal",
            ),
        ],
    )
