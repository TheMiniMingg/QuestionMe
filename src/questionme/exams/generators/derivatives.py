"""Exam generators for the derivatives pack (DV-EX-01 to DV-EX-08)."""

from __future__ import annotations

import math

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number, pick
from questionme.exams.generators._common import defined, require, returns_path, tickers

_MODELS = ["black_scholes", "black76", "binomial_american"]


@generator("DV-EX-01")
def pick_model(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    sym = tickers(rng, 1)[0]
    kind = rng.choice(_MODELS)
    otype = rng.choice(["call", "put"])
    rate = round(rng.uniform(0.02, 0.06), 3)
    t = round(rng.choice([30, 60, 91, 182, 365]) / 365, 4)
    vol = round(rng.uniform(0.15, 0.5), 2)
    if kind == "black76":
        fut = round(rng.uniform(40, 120), 2)
        strike = round(fut * rng.uniform(0.85, 1.15), 1)
        out = ctx.calc(
            "options.black76",
            {
                "forward": fut,
                "strike": strike,
                "time_to_expiry": t,
                "rate": rate,
                "vol": vol,
                "option_type": otype,
            },
        )
        price, desc = (
            out["price"],
            f"a European {otype} on the {sym} futures contract, futures price {fut}",
        )
    elif kind == "black_scholes":
        spot = round(rng.uniform(40, 300), 2)
        strike = round(spot * rng.uniform(0.85, 1.15))
        q = round(rng.uniform(0.0, 0.04), 3)
        out = ctx.calc(
            "options.black_scholes",
            {
                "spot": spot,
                "strike": strike,
                "time_to_expiry": t,
                "rate": rate,
                "vol": vol,
                "dividend_yield": q,
                "option_type": otype,
            },
        )
        price, desc = (
            out["price"],
            f"a European {otype} on the index {sym} (spot {spot}, continuous dividend yield {q})",
        )
    else:
        otype = "put"
        spot = round(rng.uniform(40, 300), 2)
        strike = round(spot * rng.uniform(1.0, 1.2))
        div = {
            "time": round(t * rng.uniform(0.2, 0.8), 4),
            "amount": round(spot * rng.uniform(0.005, 0.02), 2),
        }
        out = ctx.calc(
            "options.binomial_american",
            {
                "spot": spot,
                "strike": strike,
                "time_to_expiry": t,
                "rate": rate,
                "vol": vol,
                "dividends": [div],
                "option_type": "put",
                "steps": 500,
            },
        )
        require(float(out["early_exercise_premium"]) > 0.01, "no early exercise value")
        price = out["american_price"]
        desc = (
            f"an American put on the stock {sym} (spot {spot}), with a {div['amount']} cash "
            f"dividend going ex in {round(div['time'] * 365)} days"
        )
    return ItemDraft(
        prompt=(
            f"Price {desc}: strike {strike}, {round(t * 365)} days to expiry (act/365), "
            f"volatility {vol}, risk-free rate {rate} continuously compounded. Pick the model "
            "that fits the contract (a 500-step tree for American exercise)."
        ),
        answers=[
            choice("model", kind, _MODELS, describe="pricing model that fits the contract"),
            number("price", price, rel_tol=0.01, abs_tol=0.01, describe="option price per unit"),
        ],
    )


@generator("DV-EX-02")
def dividend_exercise(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    strike = round(rng.uniform(40, 150))
    spot = round(strike * rng.uniform(1.05, 1.4), 2)
    days_ex = rng.randint(2, 20)
    t = round((days_ex + rng.randint(5, 40)) / 365, 4)
    vol = round(rng.uniform(0.15, 0.45), 2)
    rate = round(rng.uniform(0.02, 0.05), 3)
    div = round(spot * rng.uniform(0.002, 0.03), 2)
    divs = [{"time": round(days_ex / 365, 4), "amount": div}]
    chk = ctx.calc(
        "options.dividend_early_exercise",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": t,
            "rate": rate,
            "vol": vol,
            "dividends": divs,
        },
    )
    tree = ctx.calc(
        "options.binomial_american",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": t,
            "rate": rate,
            "vol": vol,
            "dividends": divs,
            "option_type": "call",
            "steps": 500,
        },
    )
    c = chk["checks"][0]
    require(abs(float(c["margin"])) > 0.05, "too close to call")
    return ItemDraft(
        prompt=(
            f"You are short an American call: strike {strike}, stock at {spot}, {round(t * 365)} "
            f"days to expiry, implied vol {vol}, rate {rate}. The stock goes ex-dividend for "
            f"{div} in {days_ex} days. Compare the dividend with the call's time value just "
            "before the ex-date (holder's view, stock price unchanged until then)."
        ),
        answers=[
            number(
                "american_price",
                tree["american_price"],
                rel_tol=0.01,
                abs_tol=0.01,
                describe="American call value now (500-step tree)",
            ),
            number(
                "call_value_after_ex",
                c["call_value_after_ex"],
                rel_tol=0.02,
                abs_tol=0.02,
                describe="call value just after the stock goes ex, at an unchanged pre-ex price",
            ),
            flag(
                "assignment_likely",
                bool(c["exercise_optimal"]),
                describe="true if a rational holder exercises just before the ex-date",
            ),
        ],
    )


@generator("DV-EX-03")
def pre_event(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    sym = tickers(rng, 1)[0]
    spot = round(rng.uniform(50, 300), 2)
    front_days, back_days = rng.randint(3, 10), rng.randint(25, 45)
    back_iv = round(rng.uniform(0.25, 0.5), 3)
    front_iv = round(back_iv * rng.uniform(1.4, 2.5), 3)
    ev = ctx.calc(
        "options.implied_event_move",
        {
            "front_iv": front_iv,
            "front_time": front_days / 365,
            "back_iv": back_iv,
            "back_time": back_days / 365,
            "spot": spot,
        },
    )
    after = defined(ev["front_iv_after_event"], "no ex-event vol")
    strike = round(spot)
    bs_c = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": front_days / 365,
            "rate": 0.04,
            "vol": front_iv,
            "option_type": "call",
        },
    )
    bs_p = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": front_days / 365,
            "rate": 0.04,
            "vol": front_iv,
            "option_type": "put",
        },
    )
    legs = [
        {
            "kind": "call",
            "quantity": 1,
            "strike": strike,
            "time_to_expiry": front_days / 365,
            "vol": front_iv,
            "entry_price": round(float(bs_c["price"]), 2),
        },
        {
            "kind": "put",
            "quantity": 1,
            "strike": strike,
            "time_to_expiry": front_days / 365,
            "vol": front_iv,
            "entry_price": round(float(bs_p["price"]), 2),
        },
    ]
    move = round(
        float(ev["event_move_expected_abs"]) * rng.uniform(0.6, 1.3) * rng.choice([-1, 1]), 3
    )
    grid = ctx.calc(
        "options.scenario_grid",
        {
            "spot": spot,
            "legs": legs,
            "rate": 0.04,
            "price_moves": [move],
            "days_forward": [1],
            "vol_shift": round(float(after) - front_iv, 4),
        },
    )
    pnl = grid["rows"][0]["pnl"][0]
    require(abs(float(pnl)) > 5, "P/L too close to zero")
    cost = round(legs[0]["entry_price"] + legs[1]["entry_price"], 2)
    return ItemDraft(
        prompt=(
            f"{sym} reports earnings tonight. A trader buys one at-the-money straddle (strike "
            f"{strike}, {front_days} days, IV {front_iv}) for {cost} a share, expecting a big move "
            f"to pay. A later expiry ({back_days} days) trades at IV {back_iv}. Split the front "
            "variance into a one-off event move and ordinary diffusion, assume the front IV falls "
            f"to its ex-event level tomorrow, and value the straddle after a {move * 100:+.1f}% "
            "move (one contract, 100 shares, rate 4%)."
        ),
        answers=[
            number(
                "expected_abs_move",
                ev["event_move_expected_abs"],
                rel_tol=0.02,
                describe="priced-in expected absolute event move, as a decimal",
            ),
            number(
                "iv_after_event",
                after,
                rel_tol=0.02,
                describe="front implied vol once the event has passed",
            ),
            number(
                "pnl_after_move",
                pnl,
                rel_tol=0.03,
                abs_tol=2,
                describe="straddle P/L per contract the day after",
            ),
            flag(
                "profitable",
                float(pnl) > 0,
                describe="true if the straddle makes money on that move",
            ),
        ],
    )


@generator("DV-EX-04")
def short_gamma(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(50, 300), 2)
    days = rng.randint(2, 10)
    iv = round(rng.uniform(0.2, 0.5), 2)
    width = rng.choice([0.0, 0.02, 0.04])
    kc, kp = round(spot * (1 + width)), round(spot * (1 - width))
    t = days / 365
    pc = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": kc,
            "time_to_expiry": t,
            "rate": 0.04,
            "vol": iv,
            "option_type": "call",
        },
    )
    pp = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": kp,
            "time_to_expiry": t,
            "rate": 0.04,
            "vol": iv,
            "option_type": "put",
        },
    )
    qty = -rng.randint(1, 10)
    legs = [
        {
            "kind": "call",
            "quantity": qty,
            "strike": kc,
            "time_to_expiry": t,
            "vol": iv,
            "entry_price": round(float(pc["price"]), 2),
        },
        {
            "kind": "put",
            "quantity": qty,
            "strike": kp,
            "time_to_expiry": t,
            "vol": iv,
            "entry_price": round(float(pp["price"]), 2),
        },
    ]
    moves = [-0.06, -0.03, -0.01, 0.0, 0.01, 0.03, 0.06]
    grid = ctx.calc(
        "options.scenario_grid",
        {"spot": spot, "legs": legs, "rate": 0.04, "price_moves": moves, "days_forward": [0, 1]},
    )
    j = rng.choice([0, 1, 5, 6])
    pnl = grid["rows"][1]["pnl"][j]
    g = grid["greeks_now"]
    return ItemDraft(
        prompt=(
            f"A book is short {-qty} {'straddles' if kc == kp else 'strangles'} (call strike {kc}, "
            f"put strike {kp}) on a stock at {spot}, {days} days to expiry, IV {iv}, sold at the "
            "model price. Mark with Black-Scholes (rate 4%, 100 shares per contract, IV "
            f"unchanged). Give the position's delta and gamma now in shares and the P/L after a "
            f"{moves[j] * 100:+.0f}% move one day from now."
        ),
        data={"legs": legs},
        answers=[
            number(
                "delta_shares",
                g["delta_shares"],
                rel_tol=0.03,
                abs_tol=0.5,
                describe="position delta in shares",
            ),
            number(
                "gamma_shares",
                g["gamma_shares"],
                rel_tol=0.03,
                describe="position gamma in shares per 1 of underlying",
            ),
            number(
                "pnl_move_day1",
                pnl,
                rel_tol=0.02,
                abs_tol=1,
                describe="position P/L after the move, one day forward",
            ),
        ],
    )


@generator("DV-EX-05")
def risk_neutral(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    sym = tickers(rng, 1)[0]
    spot = round(rng.uniform(50, 300), 2)
    strike = round(spot * rng.uniform(1.03, 1.2))
    t = rng.choice([30, 60, 91]) / 365
    vol = round(rng.uniform(0.2, 0.6), 2)
    drift = round(rng.uniform(0.06, 0.25), 2)
    out = ctx.calc(
        "options.risk_neutral_probability",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": t,
            "rate": 0.04,
            "vol": vol,
            "real_world_drift": drift,
        },
    )
    rn = float(out["prob_above_risk_neutral"])
    planted = rng.random() < 0.65
    claim = (
        f"so the market expects only a {rn * 100:.0f}% chance that {sym} ends above {strike}, "
        "and our analyst's higher estimate means the market is too pessimistic"
        if planted
        else f"which is the price of a digital call per 1 paid at expiry, not a forecast of "
        f"how often {sym} will end above {strike}"
    )
    return ItemDraft(
        prompt=(
            f"An options tool shows a {rn * 100:.0f}% 'probability of finishing above' {strike} "
            f"for {sym} (spot {spot}, {round(t * 365)} days, IV {vol}, rate 4%). A note says this "
            f"is the chance of finishing above, {claim}. The analyst expects a {drift * 100:.0f}% "
            "annual return with the same volatility."
        ),
        answers=[
            number(
                "prob_above_risk_neutral",
                out["prob_above_risk_neutral"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="risk-neutral N(d2), as a decimal",
            ),
            number(
                "prob_above_real_world",
                defined(out["prob_above_real_world"], "undefined"),
                rel_tol=0.01,
                abs_tol=0.002,
                describe="probability under the analyst's drift, as a decimal",
            ),
            flag(
                "note_reads_it_as_forecast",
                planted,
                describe="true if the note treats the risk-neutral figure as a forecast",
            ),
        ],
    )


_PRODUCTS = {
    "covered_call": [("stock", 1, None), ("call", -1, "hi")],
    "collar": [("stock", 1, None), ("put", 1, "lo"), ("call", -1, "hi")],
    "protective_put": [("stock", 1, None), ("put", 1, "lo")],
    "risk_reversal": [("put", -1, "lo"), ("call", 1, "hi")],
    "put_spread": [("put", 1, "hi"), ("put", -1, "lo")],
}
_WORDS = {
    "covered_call": "pays the stock's gain up to a cap at {hi}, with full downside below",
    "collar": "keeps the stock's move between a floor at {lo} and a cap at {hi}",
    "protective_put": "keeps the stock's upside with a floor at {lo}",
    "risk_reversal": (
        "gains like the stock above {hi} and loses like it below {lo}, flat in between, for "
        "little upfront cost"
    ),
    "put_spread": "pays the stock's fall from {hi} down to {lo}, no more",
}


@generator("DV-EX-06")
def packaged_payoff(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    product = rng.choice(sorted(_PRODUCTS))
    spot = round(rng.uniform(50, 200), 2)
    lo, hi = round(spot * rng.uniform(0.85, 0.95)), round(spot * rng.uniform(1.05, 1.15))
    t, vol = 0.25, round(rng.uniform(0.2, 0.4), 2)
    # a price sheet of every plain option at both strikes, so the data does not give away
    # which ones the product holds
    sheet = {}
    for kind in ("call", "put"):
        for where, k in (("lo", lo), ("hi", hi)):
            p = ctx.calc(
                "options.black_scholes",
                {
                    "spot": spot,
                    "strike": k,
                    "time_to_expiry": t,
                    "rate": 0.04,
                    "vol": vol,
                    "option_type": kind,
                },
            )
            sheet[f"{kind}_{where}"] = round(float(p["price"]), 2)
    legs, components = [], []
    for kind, qty, where in _PRODUCTS[product]:
        if kind == "stock":
            legs.append({"kind": "stock", "quantity": 100 * qty, "entry_price": spot})
            components.append("long_stock")
            continue
        k = lo if where == "lo" else hi
        legs.append(
            {
                "kind": kind,
                "quantity": qty,
                "strike": k,
                "time_to_expiry": t,
                "vol": vol,
                "entry_price": sheet[f"{kind}_{where}"],
            }
        )
        components.append(f"{'long' if qty > 0 else 'short'}_{kind}_{where}")
    dec = ctx.calc("options.payoff_decomposition", {"spot": spot, "legs": legs, "rate": 0.04})
    # proxy hedge: an index whose returns drive the stock's
    n = rng.randint(120, 250)
    idx = returns_path(rng, n, rng.uniform(0.008, 0.015), places=5)
    beta, rho_noise = rng.uniform(0.6, 1.6), rng.uniform(0.004, 0.015)
    stock = [round(beta * r + rng.gauss(0, rho_noise), 5) for r in idx]
    hedge = ctx.calc(
        "regression.min_variance_hedge_ratio", {"exposure_returns": stock, "hedge_returns": idx}
    )
    options = ["long_stock", "short_stock"] + [
        f"{side}_{kind}_{where}"
        for side in ("long", "short")
        for kind in ("call", "put")
        for where in ("lo", "hi")
    ]
    short = [c for c in components if c.startswith("short_")]
    answers = [
        pick(
            "components",
            components,
            options,
            describe="plain parts of the payoff (lo/hi = lower/upper strike)",
        ),
        pick("short_parts", short, options, describe="parts the holder is short"),
        number(
            "hedge_ratio",
            hedge["hedge_ratio"],
            rel_tol=0.02,
            describe="index units per unit of stock exposure",
        ),
        number(
            "variance_removed",
            hedge["hedge_effectiveness"],
            rel_tol=0.02,
            abs_tol=0.01,
            describe="share of variance the hedge removes, 0 to 1",
        ),
    ]
    if dec["max_loss"] is not None:
        answers.append(
            number(
                "max_loss",
                dec["max_loss"],
                rel_tol=0.01,
                abs_tol=1,
                describe="worst P/L at expiry, paying or receiving the listed option prices",
            )
        )
    return ItemDraft(
        prompt=(
            f"A three-month product on a stock at {spot} "
            + _WORDS[product].format(lo=lo, hi=hi)
            + f". Split it into stock and plain options at the two strikes ({lo} = lo, {hi} = "
            "hi), sized at 100 shares and one contract, and give its worst P/L at expiry using "
            "the option prices listed. The desk hedges the stock with an index; daily returns "
            "of both are listed."
        ),
        data={"option_prices": sheet, "stock_returns": stock, "index_returns": idx},
        answers=answers,
    )


@generator("DV-EX-07")
def smile_pricing(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(50, 300), 2)
    t = rng.choice([30, 60, 91]) / 365
    atm = rng.uniform(0.18, 0.4)
    skew = rng.uniform(-0.8, -0.2) if rng.random() < 0.7 else rng.uniform(0.3, 0.8)
    curv = rng.uniform(0.0, 0.6)
    quotes = []
    for m in (0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1):
        k = round(spot * m)
        x = math.log(k / spot)
        vol = round(atm + skew * x + curv * x * x, 4)
        otype = "put" if m < 1 else "call"
        p = ctx.calc(
            "options.black_scholes",
            {
                "spot": spot,
                "strike": k,
                "time_to_expiry": t,
                "rate": 0.04,
                "vol": vol,
                "option_type": otype,
            },
        )
        quotes.append({"strike": k, "option_type": otype, "price": round(float(p["price"]), 3)})
    out = ctx.calc(
        "options.iv_by_strike", {"spot": spot, "time_to_expiry": t, "rate": 0.04, "quotes": quotes}
    )
    far_put = out["smile"][0]
    return ItemDraft(
        prompt=(
            f"Out-of-the-money option mids for one expiry ({round(t * 365)} days, spot {spot}, "
            "rate 4%, no dividends) are listed. A risk system marks every strike at the "
            "at-the-money vol. Back out each strike's implied vol and say what the flat vol does "
            f"to the {far_put['strike']:g} put."
        ),
        data={"quotes": quotes},
        answers=[
            number(
                "atm_vol",
                defined(out["atm_vol"], "no atm"),
                rel_tol=0.01,
                describe="at-the-money implied vol",
            ),
            number(
                "iv_far_put",
                defined(far_put["implied_vol"], "no iv"),
                rel_tol=0.01,
                describe=f"implied vol of the {far_put['strike']:g} put",
            ),
            number(
                "flat_vol_error_far_put",
                defined(far_put["flat_vol_error"], "no error"),
                rel_tol=0.03,
                abs_tol=0.005,
                describe="flat-vol price minus market price for that put",
            ),
            flag(
                "flat_vol_underprices_downside",
                float(far_put["flat_vol_error"]) < 0,
                describe="true if the flat vol prices that put below the market",
            ),
        ],
    )


@generator("DV-EX-08")
def jumps(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    sym = tickers(rng, 1)[0]
    spot = round(rng.uniform(50, 300), 2)
    otype = rng.choice(["call", "put"])
    where = rng.choice(["atm", "otm"])
    if where == "atm":
        strike = round(spot)
    elif otype == "put":
        strike = round(spot * rng.uniform(0.75, 0.88))
    else:
        strike = round(spot * rng.uniform(1.12, 1.25))
    t = rng.choice([30, 60, 91]) / 365
    vol = round(rng.uniform(0.2, 0.4), 2)
    lam = round(rng.uniform(0.5, 4.0), 1)
    jm = round(rng.uniform(-0.12, 0.12), 3)
    jv = round(rng.uniform(0.03, 0.1), 3)
    # the desk's single vol carries the same total variance as the jump process
    total_vol = round(math.sqrt(vol**2 + lam * (jm**2 + jv**2)), 4)
    out = ctx.calc(
        "options.jump_diffusion_price",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": t,
            "rate": 0.04,
            "vol": vol,
            "jump_intensity": lam,
            "jump_mean": jm,
            "jump_vol": jv,
            "option_type": otype,
        },
    )
    desk = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": strike,
            "time_to_expiry": t,
            "rate": 0.04,
            "vol": total_vol,
            "option_type": otype,
        },
    )
    gap = float(out["price"]) - float(desk["price"])
    require(abs(gap) > max(0.004 * float(desk["price"]), 0.005), "prices too close to call")
    eq = defined(out["black_scholes_equivalent_vol"], "no equivalent vol")
    return ItemDraft(
        prompt=(
            f"{sym} gaps on news: history shows about {lam:g} jumps a year with a mean log size "
            f"of {jm} and a standard deviation of {jv}, on top of {vol} diffusive vol. A desk "
            f"prices a {round(t * 365)}-day {otype} struck at {strike} (spot {spot}, rate 4%) "
            f"with Black-Scholes at {total_vol}, the vol with the same total variance. Reprice "
            "with Merton's jump-diffusion and say which way the desk's price is off."
        ),
        answers=[
            number(
                "jump_price",
                out["price"],
                rel_tol=0.01,
                abs_tol=0.01,
                describe="Merton jump-diffusion price",
            ),
            number(
                "equivalent_vol",
                eq,
                rel_tol=0.01,
                describe="Black-Scholes vol that matches the jump price",
            ),
            flag(
                "desk_underprices",
                gap > 0,
                describe="true if the desk's single-vol price is below the jump price",
            ),
        ],
    )
