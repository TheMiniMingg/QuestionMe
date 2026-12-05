"""Exam generators for the execution pack (EX-EX-01 to EX-EX-05)."""

from __future__ import annotations

import itertools
from datetime import UTC, datetime, timedelta

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number, pick
from questionme.exams.generators._common import defined, require, tickers


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


@generator("EX-EX-01")
def paper_vs_real(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    syms = tickers(rng, rng.randint(4, 8))
    orders, shown = [], []
    for s in syms:
        side = rng.choice(["buy", "sell"])
        sgn = 1 if side == "buy" else -1
        px = round(rng.uniform(20, 300), 2)
        arrival = round(px * (1 + sgn * rng.uniform(-0.001, 0.004)), 2)
        qty = rng.choice([100, 200, 500, 1000])
        missed = rng.random() < 0.25
        fill_px = round(arrival * (1 + sgn * rng.uniform(0.0, 0.003)), 2)
        close = round(px * (1 + sgn * rng.uniform(-0.01, 0.03)), 2)
        fills = [] if missed else [{"price": fill_px, "quantity": qty}]
        fees = round(qty * 0.005, 2)
        orders.append(
            {
                "side": side,
                "decision_price": px,
                "arrival_price": arrival,
                "intended_quantity": qty,
                "fills": fills,
                "close_price": close,
                "fees": 0.0 if missed else fees,
            }
        )
        shown.append({"symbol": s, **orders[-1]})
    require(
        any(not o["fills"] for o in orders) and any(o["fills"] for o in orders),
        "need both filled and missed orders",
    )
    out = ctx.calc("execution.implementation_shortfall", {"orders": orders})
    return ItemDraft(
        prompt=(
            "A paper portfolio assumed every order filled at the decision price. The real "
            "orders are listed with arrival prices, fills, fees and the close used to value "
            "unfilled shares. Split the implementation shortfall, in basis points of the paper "
            "portfolio's traded value (sum of decision price x intended quantity over all "
            "orders), into delay, execution, missed-trade and fee costs. Costs are positive "
            "when they hurt the trader (for a sell, a lower price is a cost). Delay is charged "
            "on filled shares only (arrival minus decision price); execution is fill minus "
            "arrival price on filled shares; missed shares are charged from the decision price "
            "to the close; fees are in dollars."
        ),
        data={"orders": shown},
        answers=[
            number(
                "total_bps",
                out["total_bps"],
                rel_tol=0.02,
                abs_tol=0.5,
                describe="total shortfall (delay + execution + missed + fees), bps",
            ),
            number(
                "delay_bps",
                out["delay_bps"],
                rel_tol=0.02,
                abs_tol=0.5,
                describe="delay cost: arrival minus decision price on filled shares, bps",
            ),
            number(
                "opportunity_bps",
                out["opportunity_bps"],
                rel_tol=0.02,
                abs_tol=0.5,
                describe="missed-trade cost: close minus decision price on unfilled shares, bps",
            ),
            number(
                "fill_rate",
                out["fill_rate"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="filled shares over intended shares, all orders, as a decimal",
            ),
        ],
    )


@generator("EX-EX-02")
def option_limit(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    mid = round(rng.uniform(0.3, 12.0), 2)
    # Urgency first: with a high-urgency order the quotes are mostly narrow, so a limit at the
    # ask is the answer in nearly half the items; drawn independently it was one in six, and
    # always answering "limit_near_mid" passed the choice.
    urgency = "high" if rng.random() < 0.6 else "low"
    narrow = urgency == "high" and rng.random() < 0.65
    width = round(max(0.01, mid * rng.uniform(0.02, 0.075 if narrow else 0.22)), 2)
    quotes = []
    for _ in range(rng.randint(8, 20)):
        w = round(max(0.01, width * rng.uniform(0.7, 1.4)), 2)
        m = round(mid * (1 + rng.gauss(0, 0.01)), 2)
        quotes.append({"bid": round(max(0.0, m - w / 2), 2), "ask": round(m + w / 2, 2)})
    out = ctx.calc("execution.spread_stats", {"quotes": quotes})
    spread = float(out["median_spread_pct"])
    require(abs(spread - 0.1) > 0.02, "spread too close to the cut-off")
    wide = spread > 0.1
    best = "limit_near_mid" if urgency == "low" or wide else "limit_at_ask"
    return ItemDraft(
        prompt=(
            "You need to buy 5 contracts of an option. The last few minutes of quotes are "
            f"listed (top-of-book size 10 to 50 contracts). Urgency is {urgency}. Measure the "
            "spread (as a share of mid) and what a market buy pays against mid, then pick an "
            "order. House rule: never send a market order on an option. If urgency is high "
            "and the median spread is at most 10% of mid, send a limit at the ask; otherwise "
            "work a limit near mid."
        ),
        data={"quotes": quotes},
        answers=[
            number(
                "median_spread_pct",
                out["median_spread_pct"],
                rel_tol=0.02,
                abs_tol=0.002,
                describe=(
                    "median over the quotes of (ask - bid) / mid, with mid = (bid + ask) / 2, "
                    "as a decimal"
                ),
            ),
            number(
                "market_order_cost_pct",
                out["market_order_cost_pct"],
                rel_tol=0.02,
                abs_tol=0.002,
                describe=(
                    "cost of a market buy against mid: median over the quotes of "
                    "(ask - mid) / mid, as a decimal"
                ),
            ),
            choice(
                "order",
                best,
                ["market", "limit_near_mid", "limit_at_ask"],
                describe="order type under the house rule",
            ),
        ],
    )


@generator("EX-EX-03")
def markout_read(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    adverse = rng.random() < 0.6
    fills = []
    # 10-14 fills: a markout, the mean and a ddof-1 standard deviation for each fill take
    # about seven steps a fill by hand, so 24 fills ran to some 170 steps, past the exam's
    # token budget; the t-statistic still clears 2 by the margin required below.
    for _ in range(rng.randint(10, 14)):
        side = rng.choice(["buy", "sell"])
        sgn = 1 if side == "buy" else -1
        px = round(rng.uniform(20, 200), 2)
        drift = -sgn * rng.uniform(0.0005, 0.002) if adverse else sgn * rng.uniform(-0.0005, 0.0007)
        mids = {}
        for h, scale in (("1s", 0.3), ("10s", 0.7), ("60s", 1.0)):
            mids[h] = round(px * (1 + drift * scale + rng.gauss(0, 0.0007)), 4)
        fills.append({"side": side, "price": px, "mids_after": mids})
    out = ctx.calc("execution.markouts", {"fills": fills})
    row = next(r for r in out["rows"] if r["horizon"] == "60s")
    t = float(defined(row["t_stat"], "no t-statistic"))
    require(abs(abs(t) - 2) > 0.4, "t too close to 2")
    flagged = float(row["mean_bps"]) < 0 and t < -2
    return ItemDraft(
        prompt=(
            "A market-making bot's passive fills are listed with the mid 1, 10 and 60 seconds "
            "later. A note says the fills are fine because each earns half the spread. Compute "
            "each fill's signed 60-second markout (mid 60 seconds later minus fill, in the "
            "trader's favour, bps of the fill) and say whether the fills are adversely "
            "selected at 60 seconds (mean below 0 with t "
            "below -2, where t = mean / (sample standard deviation with ddof 1 / sqrt(number "
            "of fills)))."
        ),
        data={"fills": fills},
        answers=[
            number(
                "markout_60s_bps",
                row["mean_bps"],
                rel_tol=0.02,
                abs_tol=0.3,
                describe="average 60-second markout over all fills, bps of the fill price",
            ),
            flag("adversely_selected", flagged, describe="true if fills are adversely selected"),
        ],
    )


@generator("EX-EX-04")
def fill_on_touch(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    orders = []
    # 12-25 orders: enough touch-only fills to matter, short enough to work by hand.
    for _ in range(rng.randint(12, 25)):
        side = rng.choice(["buy", "sell"])
        sgn = 1 if side == "buy" else -1
        limit = round(rng.uniform(20, 200), 2)
        r = rng.random()
        # touched exactly (no trade through), traded through, or never reached
        reach = (
            limit
            if r < 0.45
            else round(limit - sgn * rng.randint(1, 20) * 0.01, 2)
            if r < 0.8
            else round(limit + sgn * rng.randint(1, 20) * 0.01, 2)
        )
        # touch-only orders tend to be the ones price then runs through (queue never filled)
        move = -rng.uniform(0.002, 0.01) if reach == limit else rng.uniform(-0.004, 0.006)
        exit_price = round(limit * (1 + sgn * move), 2)
        orders.append(
            {
                "side": side,
                "limit_price": limit,
                "best_price_reached": reach,
                "exit_price": exit_price,
                "quantity": 100,
            }
        )
    out = ctx.calc("execution.fill_rule_sensitivity", {"orders": orders, "tick": 0.01})
    rows = {r["rule"]: r for r in out["rows"]}
    require(int(out["fills_lost"]) >= 3, "too few touch-only fills")
    through = next(k for k in rows if k != "fill_on_touch")
    return ItemDraft(
        prompt=(
            "A backtest log lists resting limit orders, the best price reached while each rested "
            "and the price the position was marked at. The simulator fills an order whenever the "
            "price touches its limit. Rerun with fills only when the price trades through the "
            "limit by at least one tick (0.01)."
        ),
        data={"orders": orders},
        answers=[
            number(
                "fills_lost",
                out["fills_lost"],
                abs_tol=0.5,
                describe="fills that disappear under the stricter rule",
            ),
            number(
                "pnl_trade_through",
                rows[through]["total_pnl"],
                rel_tol=0.01,
                abs_tol=1,
                describe="total P/L with trade-through fills",
            ),
            number(
                "pnl_difference",
                out["pnl_difference"],
                rel_tol=0.01,
                abs_tol=1,
                describe="fill-on-touch P/L minus trade-through P/L",
            ),
        ],
    )


@generator("EX-EX-05")
def halts(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    day = datetime(2026, rng.randint(1, 11), rng.randint(2, 27), tzinfo=UTC)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    open_utc = day.replace(hour=14, minute=30)
    windows = []
    for _ in range(rng.randint(1, 3)):
        start = open_utc + timedelta(minutes=rng.randint(20, 330))
        windows.append((start, rng.choice([5, 10, 15])))
    windows.sort()
    require(
        all(a + timedelta(minutes=m) < b for (a, m), (b, _) in itertools.pairwise(windows)),
        "halts overlap",
    )
    halts = [{"start": _iso(a), "end": _iso(a + timedelta(minutes=m))} for a, m in windows]
    shown = [{"halted_from": _iso(a), "minutes": m} for a, m in windows]
    times = [
        open_utc + timedelta(minutes=rng.randint(5, 380), seconds=rng.choice([0, 30]))
        for _ in range(rng.randint(5, 10))
    ]
    # One job always lands inside a halt, so whether the wait key appears says nothing.
    times.append(rng.choice(windows)[0] + timedelta(minutes=2))
    # Jobs are listed and numbered in time order, so "earliest" and list order agree.
    times.sort()
    actions = [{"time": _iso(t), "label": f"job_{k + 1}"} for k, t in enumerate(times)]
    labels = [a["label"] for a in actions]
    out = ctx.calc("execution.halt_replay", {"actions": actions, "halts": halts})
    hit = sorted({c["label"] for c in out["conflicts"]})
    require(bool(out["conflicts"]), "a job hits a halt")
    first_wait = out["conflicts"][0]["wait_seconds"]
    return ItemDraft(
        prompt=(
            "A stock had trading pauses during the session (listed: start time and length). "
            "An order job runs at each of the times listed (UTC, in time order). A job hits a "
            "pause if it runs at or after the pause starts and before trading resumes; a job "
            "exactly at the resume time does not. Which jobs would send orders into a halted "
            "market, and how long would the earliest such job wait for trading to resume?"
        ),
        data={"halts": shown, "jobs": actions},
        answers=[
            pick(
                "jobs_hitting_halts",
                hit,
                labels,
                describe="jobs scheduled while the stock is halted",
            ),
            number(
                "share_affected",
                out["share_affected"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="share of jobs that hit a halt, as a decimal",
            ),
            number(
                "first_conflict_wait_seconds",
                first_wait,
                rel_tol=0.01,
                abs_tol=1,
                describe="seconds the earliest job that hits a halt waits for trading to resume",
            ),
        ],
    )
