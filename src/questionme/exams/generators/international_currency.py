"""Exam generators for the international and currency pack (domain 18)."""

from __future__ import annotations

from questionme.exams.framework import GenContext, ItemDraft, flag, generator, number
from questionme.exams.generators._common import require


@generator("IC-EX-01")
def fx_return(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    p0 = round(rng.uniform(10, 500), 2)
    p1 = round(p0 * (1 + rng.uniform(-0.2, 0.3)), 2)
    # Quoted as foreign currency per home unit (e.g. yen per dollar).
    r0 = round(rng.uniform(0.7, 160), 4)
    r1 = round(r0 * (1 + rng.uniform(-0.15, 0.15)), 4)
    inputs = {
        "price_start_local": p0,
        "price_end_local": p1,
        "fx_start": r0,
        "fx_end": r1,
        "fx_quote": "foreign_per_home",
    }
    out = ctx.calc("fx.return_decomposition", inputs)
    require(abs(out["currency_return"]) > 0.01, "a currency move worth noticing")
    wrong = r1 / r0 - 1
    return ItemDraft(
        prompt=(
            f"A home-currency investor bought a foreign stock at {p0} (local currency) and it "
            f"is now {p1}. The exchange rate, quoted as local currency per one unit of home "
            f"currency, went from {r0} to {r1}. An analyst wrote that the currency "
            f"{'added' if wrong > 0 else 'cost'} {abs(wrong):.1%}. What is the investor's return "
            "in home currency, and how much did the currency add to (or take from, negative) "
            "the local return?"
        ),
        data=inputs,
        answers=[
            number(
                "home_return", out["home_return"], rel_tol=0.01, abs_tol=0.0005, describe="decimal"
            ),
            number(
                "currency_contribution",
                out["currency_contribution"],
                rel_tol=0.01,
                abs_tol=0.0005,
                describe="home return minus local return, decimal",
            ),
        ],
    )


@generator("IC-EX-02")
def hedge_cost(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(0.005, 2.0), 5)
    home = round(rng.uniform(0.0, 0.06), 4)
    foreign = round(rng.uniform(0.0, 0.08), 4)
    tenor = rng.choice([0.25, 0.5, 1.0])
    require(abs(home - foreign) > 0.003, "a rate gap")
    inputs = {"spot": spot, "home_rate": home, "foreign_rate": foreign, "tenor_years": tenor}
    out = ctx.calc("fx.hedge_cost", inputs)
    return ItemDraft(
        prompt=(
            f"Spot is {spot} home-currency units per foreign unit. Simple annual money-market "
            f"rates are {home:.2%} at home and {foreign:.2%} abroad. Using covered interest "
            f"parity, what is the {tenor:g}-year forward, and what annualised return does a "
            "holder earn (positive) or pay (negative) by selling the foreign currency forward "
            "to hedge?"
        ),
        data=inputs,
        answers=[
            # Tight enough that compounding the rates, or the linear shortcut spot x (1 +
            # (home - foreign) x tenor), usually misses below a year: the prompt says simple
            # rates. A forward quoted to a few decimals of a small spot would miss too, so
            # the key asks for six significant figures.
            number(
                "forward",
                out["forward"],
                rel_tol=0.0001,
                describe="home per foreign, to 6 significant figures",
            ),
            number(
                "hedge_return_annualized",
                out["hedge_return_annualized"],
                rel_tol=0.02,
                abs_tol=0.0003,
                describe="(forward / spot - 1) / tenor, decimal",
            ),
        ],
    )


@generator("IC-EX-03")
def receipt_parity(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    ratio = rng.choice([0.5, 2, 3, 4, 5, 10])
    fx = round(rng.uniform(0.005, 1.5), 5)
    ordinary = round(rng.uniform(5, 3000), 2)
    parity = ordinary * ratio * fx
    adr = round(parity * (1 + rng.uniform(-0.06, 0.06)), 2)
    require(adr > 0.5, "a sensible price")
    inputs = {"adr_price": adr, "ordinary_price": ordinary, "ordinary_per_adr": ratio, "fx": fx}
    out = ctx.calc("fx.adr_parity", inputs)
    require(abs(abs(out["premium"]) - 0.03) > 0.003, "clearly inside or outside 3%")
    wrong = adr / (ordinary / ratio * fx) - 1
    return ItemDraft(
        prompt=(
            f"Each depositary receipt represents {ratio:g} ordinary shares. The ordinary shares "
            f"trade at {ordinary} local currency and one local unit is worth {fx} home "
            f"currency. The receipt trades at {adr}. A note divides by the ratio instead of "
            f"multiplying and reports a {wrong:+.0%} premium. What is the receipt's parity "
            "price, its premium (negative for a discount), and is it more than 3% from parity?"
        ),
        data=inputs,
        answers=[
            number("parity_price", out["parity_price"], rel_tol=0.005, describe="home currency"),
            number(
                "premium",
                out["premium"],
                rel_tol=0.02,
                abs_tol=0.001,
                describe="receipt / parity - 1, decimal",
            ),
            flag("beyond_3pct", abs(out["premium"]) > 0.03, describe="true if |premium| > 0.03"),
        ],
    )


@generator("IC-EX-04")
def translation_hit(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    currencies = rng.sample(["EUR", "JPY", "GBP", "CNY", "MXN", "INR"], rng.randint(2, 3))
    lines = [
        {
            "currency": "USD",
            "revenue": round(rng.uniform(100, 800), 0),
            "costs": round(rng.uniform(200, 900), 0),
        }
    ]
    for c in currencies:
        lines.append(
            {
                "currency": c,
                "revenue": round(rng.uniform(100, 600), 0),
                "costs": round(rng.uniform(20, 400), 0),
            }
        )
    move = round(rng.choice([-1, 1]) * rng.uniform(0.05, 0.2), 3)
    inputs = {"reporting_currency": "USD", "lines": lines, "reporting_currency_move": move}
    out = ctx.calc("fx.currency_exposure", inputs)
    require(out["operating_income_before"] > 20, "a profitable business")
    hedge = out["natural_hedge_share"]
    require(hedge is not None, "foreign revenue")
    return ItemDraft(
        prompt=(
            "A company reports in USD. Below are its revenue and costs by currency, converted "
            f"at today's rates. If the dollar moves {move:+.1%} against every other currency "
            "(foreign amounts become amount / (1 + move) in dollars), what is operating income "
            "after the move, and what share of foreign revenue is offset by foreign costs "
            "(1 - |foreign revenue - foreign costs| / foreign revenue)?"
        ),
        data=inputs,
        answers=[
            number(
                "operating_income_after",
                out["operating_income_after"],
                rel_tol=0.005,
                abs_tol=0.5,
                describe="dollars",
            ),
            number("natural_hedge_share", hedge, rel_tol=0.01, abs_tol=0.005, describe="decimal"),
        ],
    )


@generator("IC-EX-05")
def control_wedge(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    a = rng.randint(200, 2000)
    b = rng.randint(20, 400)
    votes_b = rng.choice([5, 10, 20])
    ins_a = rng.randint(0, a // 10)
    ins_b = rng.randint(b // 2, b)
    classes = [
        {"name": "A", "shares": a, "votes_per_share": 1, "insider_shares": ins_a},
        {"name": "B", "shares": b, "votes_per_share": votes_b, "insider_shares": ins_b},
    ]
    out = ctx.calc("fx.ownership_structure", {"classes": classes})
    require(abs(out["insider_voting_share"] - 0.5) > 0.01, "control is clear")
    return ItemDraft(
        prompt=(
            "Below are a company's share classes (millions of shares), the votes each share "
            "carries and how many shares insiders hold. What share of the votes do insiders "
            "hold, how many points above their economic ownership is that, and do they control "
            "the vote (more than half)?"
        ),
        data={"classes": classes},
        answers=[
            number(
                "insider_voting_share",
                out["insider_voting_share"],
                rel_tol=0.01,
                describe="decimal",
            ),
            number(
                "control_wedge",
                out["control_wedge"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="voting share - economic share, decimal",
            ),
            flag("insiders_control", bool(out["insiders_control"]), describe="true if > 0.5"),
        ],
    )
