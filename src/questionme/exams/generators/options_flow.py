"""Exam generators for the options flow and dealer positioning pack (domain 8)."""

from __future__ import annotations

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require


@generator("OF-EX-01")
def sign_the_prints(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    mid = round(rng.uniform(0.8, 12.0), 2)
    half = round(max(0.05, mid * rng.uniform(0.02, 0.08)), 2)
    at_mid_share = rng.uniform(0.1, 0.5)
    buy_share = rng.uniform(0.5, 1.0)
    trades = []
    last = mid
    for _ in range(rng.randint(8, 16)):
        bid, ask = round(mid - half, 2), round(mid + half, 2)
        u = rng.random()
        if u < at_mid_share:
            price = round((bid + ask) / 2, 4)
        elif u < at_mid_share + (1 - at_mid_share) * buy_share:
            price = ask if rng.random() < 0.6 else round(ask - 0.01, 2)
        else:
            price = bid if rng.random() < 0.6 else round(bid + 0.01, 2)
        prev = None if rng.random() < 0.4 else round(last + rng.choice([-0.02, 0.0, 0.02]), 2)
        trades.append(
            {
                "price": price,
                "size": rng.randint(1, 60) * 10,
                "bid": bid,
                "ask": ask,
                "previous_price": prev,
            }
        )
        last = price
        mid = round(mid + rng.choice([-0.01, 0.0, 0.01]), 2)
    out = ctx.calc("flow.classify_trades", {"trades": trades})
    net = out["net_buy_share"]
    require(abs(net - 0.5) > 0.05, "a clear answer on buying")
    require(out["share_at_mid"] > 0.1, "some prints at the midpoint")
    return ItemDraft(
        prompt=(
            "An alert calls this block of call prints 'big bullish buying'. Each print has its "
            "price, size and the bid and ask at the time. Sign each print with the quote rule "
            "(above the midpoint = buy, below = sell); for prints exactly at the midpoint use "
            "the tick test against `previous_price` (higher = buy, lower = sell, equal or "
            "missing = unknown). By volume, what is (buy - sell) / total, what share of the "
            "volume printed at the midpoint, and do buys exceed sells by more than half of all "
            "volume?"
        ),
        data={"trades": trades},
        answers=[
            number(
                "net_buy_share",
                net,
                rel_tol=0.01,
                abs_tol=0.005,
                describe="(buy volume - sell volume) / total volume, decimal",
            ),
            number(
                "share_at_midpoint",
                out["share_at_mid"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="volume printed at the midpoint / total volume, decimal",
            ),
            flag("buying_confirmed", net > 0.5, describe="true if net_buy_share is above 0.5"),
        ],
    )


@generator("OF-EX-02")
def opens_or_closes(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    volume = rng.randint(5, 200) * 100
    oi_before = rng.randint(10, 400) * 100
    change = round(volume * rng.uniform(-0.9, 0.9))
    oi_after = max(0, oi_before + change)
    out = ctx.calc(
        "flow.classify_trades",
        {
            "trades": [{"price": 1.0, "size": volume, "bid": 0.95, "ask": 1.05}],
            "open_interest_before": oi_before,
            "open_interest_after": oi_after,
        },
    )
    lower = defined(out["opening_volume_lower_bound"], "open interest given")
    require(oi_after != oi_before, "open interest moved")
    return ItemDraft(
        prompt=(
            f"{volume:,} contracts traded today in one call series and the alert reads them as "
            f"new positions. Open interest was {oi_before:,} this morning and {oi_after:,} the "
            "next morning. What is the smallest number of today's contracts that must have "
            "opened new positions, and could every contract traded have closed an existing "
            "position?"
        ),
        data={"volume": volume, "open_interest_before": oi_before, "open_interest_after": oi_after},
        answers=[
            number(
                "least_opening_contracts",
                lower,
                abs_tol=0.5,
                describe="minimum contracts that opened positions",
            ),
            flag(
                "could_all_be_closing",
                bool(out["could_all_be_closing"]),
                describe="true if every contract could have been a closing trade",
            ),
        ],
    )


@generator("OF-EX-03")
def dealer_gamma(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(40, 500), 2)
    step = max(1.0, round(spot * rng.choice([0.01, 0.025, 0.05])))
    centre = round(spot / step) * step
    t = round(rng.randint(3, 45) / 365, 4)
    strikes = []
    for j in range(-3, 4):
        k = centre + j * step
        if k <= 0:
            continue
        base_iv = rng.uniform(0.2, 0.6)
        strikes.append(
            {
                "strike": k,
                "time_to_expiry": t,
                "call_open_interest": rng.randint(0, 80) * 100
                if j >= -1
                else rng.randint(0, 10) * 100,
                "put_open_interest": rng.randint(0, 80) * 100
                if j <= 1
                else rng.randint(0, 10) * 100,
                "call_iv": round(base_iv, 3),
                "put_iv": round(base_iv + rng.uniform(0, 0.05), 3),
            }
        )
    convention = rng.choice(["dealers_long_calls_short_puts", "dealers_short_calls_long_puts"])
    out = ctx.calc(
        "options.dealer_gamma_exposure",
        {"spot": spot, "strikes": strikes, "convention": convention},
    )
    gex = out["gamma_exposure_per_1pct"]
    per = sorted((abs(r["gamma_exposure_per_1pct"]) for r in out["by_strike"]), reverse=True)
    require(per[0] > 1.15 * per[1], "a clear largest strike")
    total_abs = sum(per)
    require(abs(gex) > 0.05 * total_abs, "a clear sign")
    held = (
        "dealers are long the calls and short the puts"
        if convention == "dealers_long_calls_short_puts"
        else "dealers are short the calls and long the puts"
    )
    return ItemDraft(
        prompt=(
            f"A dashboard says dealer gamma decides today's trade. Assume {held}. Using "
            "Black-Scholes gamma (rate 0, no dividends, each strike's own implied volatility, "
            "time in years as given), gamma exposure = sum over strikes and types of (+1 if "
            "dealers are long, -1 if short) x gamma x open interest x 100 x spot^2 x 0.01, in "
            "dollars per 1% move. What is the total, which strike contributes the most in "
            "absolute value, and are dealers long gamma under this assumption?"
        ),
        data={"spot": spot, "strikes": strikes, "assumption": convention},
        answers=[
            number(
                "gamma_exposure_per_1pct",
                gex,
                rel_tol=0.02,
                describe="total dealer gamma exposure in dollars per 1% move (signed)",
            ),
            choice(
                "largest_strike",
                f"{float(out['largest_strike']):g}",
                [f"{s['strike']:g}" for s in strikes],
                describe="the strike with the largest absolute gamma exposure",
            ),
            flag("dealers_long_gamma", gex > 0, describe="true if the total is positive"),
        ],
    )


@generator("OF-EX-04")
def delta_not_premium(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(30, 400), 2)
    vol = round(rng.uniform(0.2, 0.7), 2)
    days = rng.randint(7, 60)
    t = days / 365
    legs = {}
    for label, moneyness, contracts in (
        ("A", rng.uniform(1.08, 1.3), rng.randint(20, 100) * 50),
        ("B", rng.uniform(0.95, 1.03), rng.randint(5, 40) * 50),
    ):
        strike = round(spot * moneyness)
        out = ctx.calc(
            "options.black_scholes",
            {
                "spot": spot,
                "strike": strike,
                "time_to_expiry": t,
                "rate": 0.0,
                "vol": vol,
                "option_type": "call",
            },
        )
        legs[label] = {
            "strike": strike,
            "contracts": contracts,
            "premium_paid": round(float(out["price"]) * contracts * 100),
            "delta": out["delta"],
        }
    exposure = {k: float(v["delta"]) * v["contracts"] for k, v in legs.items()}
    require(max(exposure.values()) > 1.2 * min(exposure.values()), "a clear larger exposure")
    larger = max(exposure, key=lambda k: exposure[k])
    data = {
        "spot": spot,
        "volatility": vol,
        "days_to_expiry": days,
        "rate": 0.0,
        "trades": [
            {
                "trade": k,
                "strike": v["strike"],
                "contracts": v["contracts"],
                "premium_paid": v["premium_paid"],
            }
            for k, v in legs.items()
        ],
    }
    return ItemDraft(
        prompt=(
            f"Two call purchases on a stock at {spot}, both expiring in {days} days (time = "
            f"days / 365), volatility {vol:.0%}, rate 0, no dividends. A flow feed ranks them "
            "by premium paid. Using Black-Scholes delta, what is each call's delta, and which "
            "trade carries more share-equivalent exposure (contracts x 100 x delta)?"
        ),
        data=data,
        answers=[
            number(
                "delta_a",
                legs["A"]["delta"],
                rel_tol=0.02,
                abs_tol=0.003,
                describe="delta of one call in trade A",
            ),
            number(
                "delta_b",
                legs["B"]["delta"],
                rel_tol=0.02,
                abs_tol=0.003,
                describe="delta of one call in trade B",
            ),
            choice(
                "larger_exposure",
                larger,
                ["A", "B"],
                describe="the trade with more share-equivalent delta",
            ),
        ],
    )


@generator("OF-EX-05")
def flow_signal_record(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    alerts = rng.randint(12, 140)
    true_rate = rng.uniform(0.4, 0.72)
    hits = sum(rng.random() < true_rate for _ in range(alerts))
    require(0 < hits < alerts, "not degenerate")
    breakeven = round(rng.uniform(0.4, 0.6), 2)
    out = ctx.calc("stats.wilson_interval", {"successes": hits, "trials": alerts})
    require(abs(out["lower"] - breakeven) > 0.01, "not on the boundary")
    return ItemDraft(
        prompt=(
            f"A trader follows 'unusual call buying' alerts. Of {alerts} past alerts, {hits} "
            f"worked after costs; the trade breaks even at a {breakeven:.0%} hit rate. Using a "
            "95% Wilson interval on the hit rate, what are its bounds, and does the record show "
            "a hit rate above break-even?"
        ),
        data={"alerts": alerts, "worked": hits, "breakeven_hit_rate": breakeven},
        answers=[
            number("lower", out["lower"], rel_tol=0.01, describe="lower bound, decimal"),
            number("upper", out["upper"], rel_tol=0.01, describe="upper bound, decimal"),
            flag(
                "edge_shown",
                out["lower"] > breakeven,
                describe="true if the lower bound is above break-even",
            ),
        ],
    )
