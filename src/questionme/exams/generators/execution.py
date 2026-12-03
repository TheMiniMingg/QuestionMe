"""Exam generators for the execution pack (EX-EX-01 to EX-EX-05)."""

from __future__ import annotations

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
            "portfolio's traded value, into delay, execution, missed-trade and fee costs."
        ),
        data={"orders": shown},
        answers=[
            number(
                "total_bps",
                out["total_bps"],
                rel_tol=0.02,
                abs_tol=0.5,
                describe="total shortfall, bps",
            ),
            number(
                "delay_bps",
                out["delay_bps"],
                rel_tol=0.02,
                abs_tol=0.5,
                describe="decision-to-arrival cost, bps",
            ),
            number(
                "opportunity_bps",
                out["opportunity_bps"],
                rel_tol=0.02,
                abs_tol=0.5,
                describe="cost of the missed shares, bps",
            ),
            number(
                "fill_rate",
                out["fill_rate"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe="share of intended quantity filled",
            ),
        ],
    )


@generator("EX-EX-02")
def option_limit(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    mid = round(rng.uniform(0.3, 12.0), 2)
    width = round(max(0.01, mid * rng.uniform(0.02, 0.22)), 2)
    quotes = []
    for _ in range(rng.randint(8, 20)):
        w = round(max(0.01, width * rng.uniform(0.7, 1.4)), 2)
        m = round(mid * (1 + rng.gauss(0, 0.01)), 2)
        quotes.append({"bid": round(max(0.0, m - w / 2), 2), "ask": round(m + w / 2, 2)})
    out = ctx.calc("execution.spread_stats", {"quotes": quotes})
    spread = float(out["median_spread_pct"])
    require(abs(spread - 0.1) > 0.02, "spread too close to the cut-off")
    wide = spread > 0.1
    urgency = rng.choice(["low", "high"])
    best = "limit_near_mid" if urgency == "low" or wide else "limit_at_ask"
    return ItemDraft(
        prompt=(
            "You need to buy 5 contracts of an option. The last few minutes of quotes are "
            f"listed (top-of-book size 10 to 50 contracts). Urgency is {urgency}. Measure the "
            "spread (as a share of mid) and what a market buy pays against mid, then pick an "
            "order. House rule: never send a market order on an option; work a limit near mid "
            "unless urgency is high and the median spread is at most 10% of mid, in which case "
            "a limit at the ask is fine."
        ),
        data={"quotes": quotes},
        answers=[
            number(
                "median_spread_pct",
                out["median_spread_pct"],
                rel_tol=0.02,
                abs_tol=0.002,
                describe="median spread as a share of mid, as a decimal",
            ),
            number(
                "market_order_cost_pct",
                out["market_order_cost_pct"],
                rel_tol=0.02,
                abs_tol=0.002,
                describe="average cost of crossing to the ask, as a share of mid",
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
    for _ in range(rng.randint(40, 120)):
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
            "signed markouts (mid later minus fill, in the trader's favour, bps of the fill) and "
            "say whether the fills are adversely selected at 60 seconds (mean below 0 with t "
            "below -2)."
        ),
        data={"fills": fills},
        answers=[
            number(
                "markout_60s_bps",
                row["mean_bps"],
                rel_tol=0.02,
                abs_tol=0.3,
                describe="average 60-second markout, bps",
            ),
            flag("adversely_selected", flagged, describe="true if fills are adversely selected"),
        ],
    )


@generator("EX-EX-04")
def fill_on_touch(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    orders = []
    for _ in range(rng.randint(20, 60)):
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
    halts, shown = [], []
    for _ in range(rng.randint(1, 3)):
        start = open_utc + timedelta(minutes=rng.randint(20, 330))
        mins = rng.choice([5, 10, 15])
        halts.append({"start": _iso(start), "end": _iso(start + timedelta(minutes=mins))})
        shown.append({"halted_from": _iso(start), "minutes": mins})
    actions = []
    labels = []
    for k in range(rng.randint(5, 10)):
        t = open_utc + timedelta(minutes=rng.randint(5, 380), seconds=rng.choice([0, 30]))
        label = f"job_{k + 1}"
        actions.append({"time": _iso(t), "label": label})
        labels.append(label)
    if rng.random() < 0.8:
        h = halts[0]
        t = datetime.fromisoformat(h["start"].replace("Z", "+00:00")) + timedelta(minutes=2)
        actions.append({"time": _iso(t), "label": f"job_{len(actions) + 1}"})
        labels.append(actions[-1]["label"])
    out = ctx.calc("execution.halt_replay", {"actions": actions, "halts": halts})
    hit = sorted({c["label"] for c in out["conflicts"]})
    total_wait = None
    if out["conflicts"]:
        total_wait = out["conflicts"][0]["wait_seconds"]
    answers = [
        pick(
            "jobs_hitting_halts", hit, labels, describe="jobs scheduled while the stock is halted"
        ),
        number(
            "share_affected",
            out["share_affected"],
            rel_tol=0.01,
            abs_tol=0.005,
            describe="share of jobs that hit a halt",
        ),
    ]
    if total_wait is not None:
        answers.append(
            number(
                "first_conflict_wait_seconds",
                total_wait,
                rel_tol=0.01,
                abs_tol=1,
                describe=f"seconds {out['conflicts'][0]['label']} waits for trading to resume",
            )
        )
    return ItemDraft(
        prompt=(
            "A stock had trading pauses during the session (listed). An order job runs at the "
            "times listed. Which jobs would send orders into a halted market, and how long "
            "would the first such job wait for trading to resume?"
        ),
        data={"halts": shown, "jobs": actions},
        answers=answers,
    )
