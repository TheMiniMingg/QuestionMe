"""Exam generators for the valuation pack (domain 13)."""

from __future__ import annotations

import math

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require, tickers


def _cash_flows(ctx: GenContext, years: int) -> list[float]:
    rng = ctx.rng
    cf = rng.uniform(50, 500)
    g = rng.uniform(0.0, 0.15)
    out = []
    for _ in range(years):
        cf *= 1 + g + rng.uniform(-0.03, 0.03)
        out.append(round(cf, 1))
    return out


@generator("VA-EX-01")
def terminal_share(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    # About half the items use a short forecast and a narrow gap between the discount rate
    # and terminal growth, so the terminal share lands above 85% often enough to test.
    if rng.random() < 0.5:
        years = rng.randint(3, 5)
        r = round(rng.uniform(0.065, 0.08), 3)
        g = round(min(0.04, r - rng.uniform(0.03, 0.035)), 3)
    else:
        years = rng.randint(5, 10)
        r = round(rng.uniform(0.08, 0.12), 3)
        g = round(rng.uniform(0.01, min(0.04, r - 0.03)), 3)
    cfs = _cash_flows(ctx, years)
    out = ctx.calc("valuation.dcf", {"cash_flows": cfs, "discount_rate": r, "terminal_growth": g})
    share = defined(out["terminal_share"], "positive value")
    require(abs(share - 0.85) > 0.02, "clearly on one side of 85%")
    # Leaving (1 + g) out of the terminal value moves the value by share x g / (1 + g); keep
    # that well outside the value's 0.3% tolerance (the shown numbers give it exactly).
    require(share * g / (1 + g) > 0.0045, "dropping (1 + g) visibly changes the value")
    return ItemDraft(
        prompt=(
            f"An analyst's note says the {years}-year forecast 'carries the value' of this "
            f"company. Discount the free cash flows below at {r:.1%} (end-of-year), with a "
            f"constant-growth terminal value at {g:.1%} a year after the last forecast year. "
            "What is the enterprise value, what share of it comes from the terminal value, and "
            "is that share above 85%?"
        ),
        data={"free_cash_flows": cfs, "discount_rate": r, "terminal_growth": g},
        answers=[
            number("enterprise_value", out["enterprise_value"], rel_tol=0.003, describe="value"),
            number(
                "terminal_share",
                share,
                rel_tol=0.01,
                describe="present value of terminal value / enterprise value, decimal",
            ),
            flag("terminal_above_85pct", share > 0.85, describe="true if above 0.85"),
        ],
    )


@generator("VA-EX-02")
def rate_sensitivity(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    years = rng.randint(5, 10)
    cfs = _cash_flows(ctx, years)
    r = round(rng.uniform(0.07, 0.12), 3)
    g = round(rng.uniform(0.0, min(0.035, r - 0.035)), 3)
    out = ctx.calc(
        "valuation.dcf_sensitivity",
        {"cash_flows": cfs, "discount_rate": r, "terminal_growth": g, "rate_bump": 0.01},
    )
    return ItemDraft(
        prompt=(
            f"A DCF discounts the free cash flows below at {r:.1%} (end-of-year) with "
            f"constant terminal growth of {g:.1%}. Keep growth fixed. By what share does the "
            "value change if the discount rate rises one point, and what is the effective "
            "duration, -(V(r+1pt) - V(r-1pt)) / (2 x 0.01 x V(r))?"
        ),
        data={"free_cash_flows": cfs, "discount_rate": r, "terminal_growth": g},
        answers=[
            number(
                "change_for_one_point_rise",
                out["change_rate_up"],
                rel_tol=0.01,
                describe="V(r + 0.01) / V(r) - 1, decimal (negative)",
            ),
            number(
                "effective_duration",
                out["effective_duration"],
                rel_tol=0.01,
                describe="in years-equivalent (percent change per point)",
            ),
        ],
    )


@generator("VA-EX-03")
def implied_growth(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    years = rng.randint(5, 10)
    cf0 = round(rng.uniform(50, 500), 1)
    r = round(rng.uniform(0.07, 0.11), 3)
    gt = round(rng.uniform(0.015, 0.03), 3)
    true_g = rng.uniform(-0.02, 0.25)
    multiple = (1 + true_g) ** years
    # Value at the drawn growth, rounded, is the price to read.
    approx = sum(cf0 * (1 + true_g) ** t / (1 + r) ** t for t in range(1, years + 1))
    approx += cf0 * multiple * (1 + gt) / (r - gt) / (1 + r) ** years
    target = round(approx, -1)
    hist = round(rng.uniform(0.0, 0.12), 3)
    out = ctx.calc(
        "valuation.reverse_dcf",
        {
            "target_value": target,
            "base_cash_flow": cf0,
            "years": years,
            "discount_rate": r,
            "terminal_growth": gt,
            "historical_growth": hist,
        },
    )
    gap = defined(out["gap_to_history"], "a history")
    # Solving for g takes trial values; a six-point bracket with g at least a point inside each
    # end cuts the search to a few evaluations (the tolerance is far narrower than the bracket).
    implied = float(out["implied_growth"])
    lo = math.floor((implied - rng.uniform(0.01, 0.04)) * 100) / 100
    hi = lo + 0.06
    return ItemDraft(
        prompt=(
            f"A company's enterprise value is {target:,.0f}. Its free cash flow this year is "
            f"{cf0}. Assume cash flow grows at a constant rate g for {years} years, then at "
            f"{gt:.1%} forever, discounted at {r:.1%} (end-of-year). What g does the value "
            f"imply (it lies between {lo:.0%} and {hi:.0%}), and how far is it above (or "
            f"below, negative) the company's historical growth of {hist:.1%}?"
        ),
        data={
            "enterprise_value": target,
            "base_cash_flow": cf0,
            "years": years,
            "discount_rate": r,
            "terminal_growth": gt,
            "historical_growth": hist,
        },
        answers=[
            number(
                "implied_growth",
                out["implied_growth"],
                rel_tol=0.02,
                abs_tol=0.002,
                describe="annual growth, decimal",
            ),
            number(
                "gap_to_history",
                gap,
                rel_tol=0.02,
                abs_tol=0.002,
                describe="implied minus historical growth, decimal",
            ),
        ],
    )


@generator("VA-EX-04")
def equity_bridge(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    ev = round(rng.uniform(2_000, 50_000), 0)
    debt = round(ev * rng.uniform(0.05, 0.3), 0)
    conv_face = round(debt * rng.uniform(0.1, 0.4), 0)
    cash = round(ev * rng.uniform(0.01, 0.12), 0)
    leases = round(ev * rng.uniform(0.02, 0.1), 0)
    minority = round(ev * rng.uniform(0.0, 0.05), 0)
    basic = round(rng.uniform(50, 800), 1)
    price = round((ev - debt + cash) / basic * rng.uniform(0.7, 1.2), 2)
    conv_price = round(price * rng.uniform(0.7, 1.3), 2)
    conv_shares = round(conv_face / conv_price, 2)
    # Keep the conversion test clear: the shares at the market price at least 3% above or
    # below the face value.
    require(abs(conv_shares * price / conv_face - 1) >= 0.03, "convertible clearly in or out")
    options = [
        {
            "count": round(basic * rng.uniform(0.01, 0.05), 2),
            "strike": round(price * rng.uniform(0.4, 0.95), 2),
        },
        {
            "count": round(basic * rng.uniform(0.01, 0.04), 2),
            "strike": round(price * rng.uniform(1.05, 1.6), 2),
        },
    ]
    rsus = round(basic * rng.uniform(0.005, 0.03), 2)
    inputs = {
        "enterprise_value": ev,
        "debt": debt,
        "cash": cash,
        "leases": leases,
        "minority_interest": minority,
        "basic_shares": basic,
        "share_price": price,
        "options": options,
        "rsus": rsus,
        "convertibles": [{"shares_if_converted": conv_shares, "face_value": conv_face}],
    }
    out = ctx.calc("valuation.ev_bridge", inputs)
    require(out["equity_value"] > 0, "positive equity")
    analyst = round((ev - debt + cash) / basic, 2)
    return ItemDraft(
        prompt=(
            f"An analyst values a company at {analyst} a share: enterprise value {ev:,.0f}, "
            f"minus debt of {debt:,.0f}, plus cash of {cash:,.0f}, over {basic} million basic "
            "shares. The balance sheet also shows lease liabilities and a minority interest. The "
            "enterprise value covers the whole consolidated business, including the part minority "
            "holders own, and treats leases as financing, like debt. There are also options, "
            "restricted stock units and a convertible bond (its face "
            f"value is part of the debt). The stock trades at {price}. Use the treasury stock "
            "method for options at the market price, count every RSU, and treat the convertible "
            "as converted (adding its shares and removing its face value from debt) only if its "
            "shares, at the market price, are worth more than its face value. What is the value "
            "per diluted share, and how many shares (millions) do options, RSUs and the "
            "convertible add?"
        ),
        data={**inputs, "analyst_value_per_share": analyst, "units": "millions"},
        answers=[
            number(
                "value_per_diluted_share",
                out["value_per_diluted_share"],
                rel_tol=0.01,
                describe="per share",
            ),
            number(
                "added_shares",
                out["added_shares"],
                rel_tol=0.01,
                describe="millions of shares added",
            ),
        ],
    )


@generator("VA-EX-05")
def justified_pe(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    names = tickers(rng, rng.randint(3, 5))
    k = round(rng.uniform(0.08, 0.11), 3)
    peers = []
    fair = []
    for n in names:
        roe = round(rng.uniform(0.08, 0.35), 3)
        g = round(rng.uniform(0.0, min(k - 0.02, roe * 0.6)), 3)
        fair.append((1 - g / roe) / (k - g))
        peers.append({"name": n, "roe": roe, "growth": g})
    # Left to chance, the lowest P/E is also the cheapest on observed / justified in about five
    # items in six, so naming the lowest P/E twice would pass. Draw the observed multiples
    # until the two answers agree or differ as chosen here (about half and half), each with
    # a clear margin. These local multiples only steer the draw; the keys come from the calc.
    differ = rng.random() < 0.5
    for _ in range(100):
        pes = [round(j * rng.uniform(0.6, 1.5), 1) for j in fair]
        ratios = [p / j for p, j in zip(pes, fair, strict=True)]
        low = min(range(len(pes)), key=pes.__getitem__)
        cheap = min(range(len(pes)), key=ratios.__getitem__)
        rs, ps = sorted(ratios), sorted(pes)
        if (low != cheap) == differ and rs[1] - rs[0] > 0.06 and ps[1] - ps[0] >= 0.6:
            break
    for peer, pe in zip(peers, pes, strict=True):
        peer["observed_pe"] = pe
    out = ctx.calc("valuation.justified_multiple", {"peers": peers, "cost_of_equity": k})
    cheap_j = out["cheapest_on_justified"]
    require(cheap_j is not None, "every peer has a justified multiple")
    ratios = sorted(r["observed_to_justified"] for r in out["rows"])
    require(ratios[1] - ratios[0] > 0.05, "a clear cheapest peer")
    pes = sorted(p["observed_pe"] for p in peers)
    require(pes[1] - pes[0] >= 0.5, "a clear lowest P/E")
    first = out["rows"][0]
    return ItemDraft(
        prompt=(
            f"Below are peers with return on equity, sustainable growth and forward P/E. The "
            f"cost of equity is {k:.1%}. Take each peer's justified forward P/E as payout / "
            "(cost of equity - growth), with payout = 1 - growth / ROE. Which peer has the "
            "lowest P/E, which is cheapest on observed / justified P/E, and what is "
            f"{names[0]}'s justified P/E?"
        ),
        data={"cost_of_equity": k, "peers": peers},
        answers=[
            choice("lowest_pe", str(out["cheapest_on_observed"]), names, describe="peer name"),
            choice("cheapest_justified", str(cheap_j), names, describe="peer name"),
            number(
                "justified_pe_first",
                defined(first["justified_pe"], "defined"),
                rel_tol=0.01,
                describe=f"{names[0]}'s justified forward P/E",
            ),
        ],
    )
