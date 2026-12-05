"""Exam generators for the earnings and events pack (domain 7)."""

from __future__ import annotations

from datetime import date, timedelta

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require, tickers

_KINDS = ("earnings", "ex_dividend", "index_rebalance", "lockup_expiry")


def _weekday(d: date) -> date:
    """``d``, or the Monday after when it falls on a weekend (events and exits are on
    trading days)."""
    return d + timedelta(days=7 - d.weekday()) if d.weekday() >= 5 else d


@generator("EE-EX-01")
def forgotten_event(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    as_of = _weekday(date(2026, 1, 5) + timedelta(days=rng.randint(0, 300)))
    names = tickers(rng, rng.randint(4, 6))
    held = names[: rng.randint(3, len(names) - 1)]
    planted = rng.choice(held)
    positions = []
    for name in held:
        style = rng.choice(["calls", "puts", "stock"])
        until = _weekday(as_of + timedelta(days=rng.randint(10, 60)))
        positions.append({"name": f"{name} {style}", "underlying": name, "until": until})
    events = []
    for p in positions:
        # Each stock gets each kind of event at most once (no two earnings dates in a month).
        kinds = rng.sample(_KINDS, len(_KINDS))
        hold_days = (p["until"] - as_of).days
        trading_days = [
            d for k in range(1, hold_days + 1) if (d := as_of + timedelta(days=k)).weekday() < 5
        ]
        # events inside the holding period
        inside = rng.randint(1, 2)
        for _ in range(inside):
            unplanned = p["underlying"] == planted and not any(
                not e["plan_mentions"] for e in events if e["underlying"] == planted
            )
            events.append(
                {
                    "underlying": p["underlying"],
                    "on": rng.choice(trading_days),
                    "kind": kinds.pop(),
                    "plan_mentions": not unplanned,
                }
            )
        # a decoy the plan also skips, but after the exit
        if rng.random() < 0.7:
            events.append(
                {
                    "underlying": p["underlying"],
                    "on": _weekday(p["until"] + timedelta(days=rng.randint(1, 30))),
                    "kind": kinds.pop(),
                    "plan_mentions": False,
                }
            )
    extra = rng.random() < 0.5
    if extra:
        events.append(
            {
                "underlying": planted,
                "on": _weekday(as_of + timedelta(days=1)),
                "kind": "other",
                "plan_mentions": False,
            }
        )
    for name in names:
        if name not in held:
            events.append(
                {
                    "underlying": name,
                    "on": _weekday(as_of + timedelta(days=rng.randint(1, 40))),
                    "kind": rng.choice(_KINDS),
                    "plan_mentions": False,
                }
            )
    rng.shuffle(events)
    out = ctx.calc(
        "events.event_overlap",
        {
            "as_of": as_of.isoformat(),
            "positions": [{**p, "until": p["until"].isoformat()} for p in positions],
            "events": [
                {
                    "underlying": e["underlying"],
                    "on": e["on"].isoformat(),
                    "kind": e["kind"],
                    "acknowledged": e["plan_mentions"],
                }
                for e in events
            ],
        },
    )
    unplanned_positions = {r["position"] for r in out["rows"] if not r["acknowledged"]}
    planted_position = next(p["name"] for p in positions if p["underlying"] == planted)
    require(unplanned_positions == {planted_position}, "one position with unplanned events")
    expected = 2 if extra else 1
    require(out["unacknowledged_events"] == expected, "planted count")
    data = {
        "as_of": as_of.isoformat(),
        "positions": [
            {"name": p["name"], "underlying": p["underlying"], "exit_or_expiry": str(p["until"])}
            for p in positions
        ],
        "events": [{**e, "on": e["on"].isoformat()} for e in events],
    }
    return ItemDraft(
        prompt=(
            "Below are open positions with their expiry or planned exit date, and a calendar of "
            "scheduled events. `plan_mentions` says whether the trading plan names the event. "
            "Count an event when it falls on or after today (`as_of`) and on or before the "
            "position's exit. Which position will be open through an event its plan does not "
            "mention, how many such unplanned events are there across the book, and how many "
            "events in total fall inside a holding period?"
        ),
        data=data,
        answers=[
            choice(
                "position_with_unplanned_event",
                planted_position,
                [p["name"] for p in positions],
                describe="the position's name",
            ),
            number(
                "unplanned_events",
                out["unacknowledged_events"],
                abs_tol=0.0,
                describe="events inside a holding period the plan does not mention",
            ),
            number(
                "events_before_exit",
                out["events_before_exit"],
                abs_tol=0.0,
                describe="all events inside any position's holding period",
            ),
        ],
    )


@generator("EE-EX-02")
def priced_vs_history(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(8, 20)
    typical = rng.uniform(0.03, 0.1)
    moves = [round(rng.gauss(0, typical), 4) for _ in range(n)]
    implied = round(typical * rng.uniform(0.5, 1.4), 4)
    out = ctx.calc("events.historical_event_moves", {"past_moves": moves, "implied_move": implied})
    ratio = out["implied_to_historical_ratio"]
    require(abs(ratio - 1) > 0.08, "clearly rich or cheap")
    # Moves and the implied move both have four decimals: keep every past move off the
    # implied move, so "larger in size" never turns on a tie.
    require(all(abs(abs(m) - implied) > 0.00005 for m in moves), "no past move ties the implied")
    return ItemDraft(
        prompt=(
            f"Options price an earnings-day move of {implied:.2%} (expected absolute move). "
            "Below are the stock's returns on its past earnings days. What is the implied move "
            "divided by the mean absolute past move, what share of past moves were larger than "
            "the implied move, and do the options price a bigger move than usual?"
        ),
        data={"implied_move": implied, "past_event_day_returns": moves},
        answers=[
            number(
                "implied_to_historical_ratio",
                ratio,
                rel_tol=0.01,
                describe="implied move / mean absolute past move",
            ),
            number(
                "share_above_implied",
                out["share_of_moves_above_implied"],
                abs_tol=0.001,
                describe="share of past moves larger in size than the implied move, decimal",
            ),
            flag("priced_above_history", ratio > 1, describe="true if the ratio is above 1"),
        ],
    )


@generator("EE-EX-03")
def event_move_from_term_structure(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    front_days = rng.randint(2, 10)
    back_days = front_days + rng.randint(21, 50)
    base = rng.uniform(0.25, 0.5)
    event_sd = rng.uniform(0.03, 0.1)
    ft, bt = front_days / 365, back_days / 365
    front_iv = round(((base**2 * ft + event_sd**2) / ft) ** 0.5, 3)
    back_iv = round(((base**2 * bt + event_sd**2) / bt) ** 0.5 * rng.uniform(0.97, 1.0), 3)
    spot = round(rng.uniform(20, 400), 2)
    inputs = {
        "front_iv": front_iv,
        "front_time": ft,
        "back_iv": back_iv,
        "back_time": bt,
        "spot": spot,
    }
    out = ctx.calc("options.implied_event_move", inputs)
    move = defined(out["event_move_expected_abs"], "an event premium")
    after = defined(out["front_iv_after_event"], "an ordinary volatility")
    require(move > 0.005, "an event premium")
    return ItemDraft(
        prompt=(
            f"Earnings come out before the front expiry ({front_days} calendar days away, "
            f"implied volatility {front_iv:.1%}). The next expiry is {back_days} days away at "
            f"{back_iv:.1%}. Treat time as days / 365, assume ordinary volatility is the same "
            "across both expiries and that the earnings day adds one extra normally distributed "
            "move. What absolute move does the market expect on earnings day, and roughly where "
            "should front implied volatility fall once the event passes?"
        ),
        data={**inputs, "front_days": front_days, "back_days": back_days},
        answers=[
            number(
                "expected_event_move",
                move,
                rel_tol=0.03,
                abs_tol=0.001,
                describe="expected absolute one-day move as a decimal (sd x sqrt(2/pi))",
            ),
            number(
                "front_iv_after_event",
                after,
                rel_tol=0.02,
                describe="the ordinary (ex-event) volatility, decimal annualized",
            ),
        ],
    )


@generator("EE-EX-04")
def index_change_size(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    weight = round(rng.uniform(0.0005, 0.006), 5)
    assets = rng.randint(50, 900) * 1_000_000_000
    price = round(rng.uniform(15, 300), 2)
    float_shares = rng.randint(80, 900) * 1_000_000
    adv = rng.randint(5, 80) * 100_000
    inputs = {
        "index_weight_change": weight,
        "indexed_assets": assets,
        "price": price,
        "float_shares": float_shares,
        "average_daily_volume": adv,
    }
    out = ctx.calc("events.supply_demand_shock", inputs)
    days = out["days_of_volume"]
    return ItemDraft(
        prompt=(
            f"A stock joins an index at a {weight:.3%} weight. Funds tracking the index hold "
            f"${assets / 1e9:,.0f} billion and must buy at the close of the effective day. The "
            f"stock trades at ${price}, has {float_shares:,} shares of float and trades "
            f"{adv:,} shares a day on average. How many days of average volume is the index "
            "buying, and what share of the float is it?"
        ),
        data=inputs,
        answers=[
            number("days_of_volume", days, rel_tol=0.01, describe="shares bought / daily volume"),
            number(
                "share_of_float",
                out["shock_share_of_float"],
                rel_tol=0.01,
                describe="shares bought / float, decimal",
            ),
        ],
    )


@generator("EE-EX-05")
def early_assignment(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    strike = float(rng.randrange(20, 200, 5))
    spot = round(strike * rng.uniform(1.02, 1.3), 2)
    expiry_days = rng.randint(5, 60)
    ex_days = rng.randint(1, expiry_days - 1)
    dividend = round(spot * rng.uniform(0.003, 0.025), 2)
    vol = round(rng.uniform(0.15, 0.6), 2)
    rate = round(rng.uniform(0.01, 0.05), 3)
    inputs = {
        "spot": spot,
        "strike": strike,
        "time_to_expiry": expiry_days / 365,
        "rate": rate,
        "vol": vol,
        "dividends": [{"time": ex_days / 365, "amount": dividend}],
    }
    out = ctx.calc("options.dividend_early_exercise", inputs)
    check = out["checks"][0]
    margin = check["margin"]
    # The margin is a difference of two Black-Scholes terms on a price of up to about 260, so a
    # hand calculation (N() to about four decimals) can be a few cents off: keep the answer
    # clear of zero by well over the 0.05 tolerance.
    require(abs(margin) > 0.10, "a clear answer")
    return ItemDraft(
        prompt=(
            f"A trader is short an American call, strike {strike:g}, expiring in {expiry_days} "
            f"days, on a stock at {spot}. The stock goes ex-dividend in {ex_days} days for "
            f"{dividend} a share. Volatility {vol:.0%}, risk-free rate {rate:.1%}, time in days "
            "/ 365. Assume the price stays where it is until the ex-date and value the call just "
            "after the drop with Black-Scholes. By how much does the call's intrinsic value "
            "before the ex-date exceed its value after (negative if it does not), and is early "
            "assignment likely?"
        ),
        data=inputs,
        answers=[
            number(
                "exercise_margin",
                margin,
                rel_tol=0.02,
                abs_tol=0.05,
                describe="intrinsic before ex minus call value after ex, per share",
            ),
            flag(
                "assignment_likely",
                bool(check["exercise_optimal"]),
                describe="true if exercising before the ex-date beats holding",
            ),
        ],
    )
