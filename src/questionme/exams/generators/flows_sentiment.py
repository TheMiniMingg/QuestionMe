"""Exam generators for the flows, sentiment and positioning pack (domain 14)."""

from __future__ import annotations

from datetime import date, timedelta

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require, tickers


@generator("FS-EX-01")
def vol_target_selling(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    aum = rng.randint(100, 600) * 1e9
    target = round(rng.choice([0.08, 0.10, 0.12, 0.15]), 2)
    cap = rng.choice([1.0, 1.5, 2.0])
    # Below this realised volatility the leverage cap, not the target, sets exposure. In about
    # half the items the cap binds before the jump (by 7% or more, so ignoring it misses the
    # flow); the jump always lifts volatility clear of it, so the funds do sell.
    kink = target / cap
    if rng.random() < 0.6:
        before = round(kink * rng.uniform(0.6, 0.93), 3)
    else:
        before = round(kink * rng.uniform(1.07, 2.0), 3)
    require(0.05 <= before <= 0.25, "a realistic volatility before the jump")
    after = round(max(before, kink) * rng.uniform(1.3, 3.0), 3)
    adv = rng.randint(200, 700) * 1e9
    inputs = {
        "aum": aum,
        "target_vol": target,
        "realized_vol_before": before,
        "realized_vol_after": after,
        "max_leverage": cap,
        "adv_dollars": adv,
    }
    out = ctx.calc("flows.vol_target_rebalance", inputs)
    return ItemDraft(
        prompt=(
            f"Volatility-targeting funds manage ${aum / 1e9:,.0f} billion with a {target:.0%} "
            f"volatility target and a leverage cap of {cap}x; exposure = assets x min(target / "
            f"realised volatility, cap). Realised volatility on the index they hold rose from "
            f"{before:.1%} to {after:.1%}. The index trades ${adv / 1e9:,.0f} billion a day. "
            "How much exposure (dollars, negative for selling) must the funds change, and how "
            "many days of volume is that?"
        ),
        data=inputs,
        answers=[
            number("flow_dollars", out["flow"], rel_tol=0.01, describe="exposure after - before"),
            number(
                "days_of_volume",
                defined(out["days_of_volume"], "volume given"),
                rel_tol=0.01,
                describe="|flow| / daily dollar volume",
            ),
        ],
    )


@generator("FS-EX-02")
def balanced_rebalance(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    aum = rng.randint(1, 50) * 1e9
    w = rng.choice([0.4, 0.5, 0.6, 0.7])
    eq = round(rng.uniform(-0.15, 0.15), 4)
    bd = round(rng.uniform(-0.05, 0.05), 4)
    band = rng.choice([0.0, 0.01, 0.02, 0.03])
    out = ctx.calc(
        "flows.rebalance_flow",
        {
            "aum": aum,
            "target_equity_weight": w,
            "equity_return": eq,
            "bond_return": bd,
            "band": band,
        },
    )
    require(abs(abs(out["drift"]) - band) > 0.002, "clearly inside or outside the band")
    return ItemDraft(
        prompt=(
            f"A fund that held ${aum / 1e9:,.0f} billion when it rebalanced to {w:.0%} stocks "
            f"and {1 - w:.0%} bonds at the last quarter end has not traded since. Over that "
            f"time stocks returned {eq:.2%} and bonds {bd:.2%}. It rebalances back to target "
            f"only if the stock weight is more than {band * 100:.0f} percentage "
            f"point{'' if band == 0.01 else 's'} away from it (0 points means it always "
            "rebalances). What is the stock weight now, does it rebalance, and how many dollars "
            "of stock does it buy (positive) or sell (negative)? Answer 0 if it does not "
            "rebalance."
        ),
        data={
            "aum": aum,
            "target_equity_weight": w,
            "equity_return": eq,
            "bond_return": bd,
            "band": band,
        },
        answers=[
            number(
                "stock_weight_now",
                out["drifted_equity_weight"],
                rel_tol=0.001,
                describe="decimal",
            ),
            flag("rebalances", bool(out["rebalances"]), describe="true if it rebalances"),
            number(
                "stock_flow",
                out["equity_flow"],
                rel_tol=0.01,
                abs_tol=1.0,
                describe="dollars, positive buy / negative sell",
            ),
        ],
    )


@generator("FS-EX-03")
def trend_flip(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(70, 130)
    lookbacks = sorted(rng.sample([5, 10, 20, 40, 60], 3))
    p = [100.0]
    drift = rng.uniform(-0.002, 0.002)
    for _ in range(n - 1):
        p.append(round(p[-1] * (1 + rng.gauss(drift, 0.012)), 2))
    # Show only the last few closes before the longest lookback's start (the key uses none
    # older): the closes that matter then sit near the ends of a short list, not 40-60 places
    # into a list of 70-130.
    p = p[-(lookbacks[-1] + rng.randint(1, 10)) :]
    n = len(p)
    out = ctx.calc("flows.trend_signal", {"prices": p, "lookbacks": lookbacks})
    # Each lookback must need a real move to flip: its signal at an unchanged close tomorrow
    # (when the window starts one day later, at the flip price) is today's signal. Otherwise
    # "how far must tomorrow's close move to flip it" is zero, not the distance to the flip
    # price, and the nearest lookback is ambiguous.
    for r in out["rows"]:
        dist = float(r["distance_to_flip"])
        holds = dist < -0.001 if r["signal"] == 1 else dist > 0.001
        require(holds, "every lookback needs a move to flip")
    dists = sorted(abs(r["distance_to_flip"]) for r in out["rows"])
    require(dists[1] - dists[0] > 0.002, "one lookback clearly nearest")
    return ItemDraft(
        prompt=(
            f"A trend follower goes long when an asset's return over a lookback is positive "
            f"(zero counts as long) and short when it is negative, using lookbacks of "
            f"{', '.join(str(x) for x in lookbacks)} days and averaging the signals. Below are "
            f"{n} daily closes, oldest first; the last is today's. What is the average signal "
            "today, which lookback is closest to flipping tomorrow, and how far (as a decimal "
            "of today's close, absolute) would tomorrow's close have to move to flip it?"
        ),
        data={"closes": p, "lookbacks": lookbacks},
        answers=[
            number(
                "net_signal",
                out["net_signal"],
                rel_tol=0.001,
                abs_tol=0.001,
                describe="mean of +1/-1 signals",
            ),
            choice(
                "nearest_lookback",
                str(int(out["nearest_flip_lookback"])),
                [str(x) for x in lookbacks],
                describe="lookback in days",
            ),
            number(
                "distance_to_flip",
                out["nearest_flip_distance"],
                rel_tol=0.01,
                abs_tol=0.0005,
                describe="|flip price / today's close - 1|, where the flip price is the close "
                "tomorrow at which that lookback's return would be zero; decimal",
            ),
        ],
    )


@generator("FS-EX-04")
def buyback_window(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    q_end = date(2026, rng.choice([3, 6, 9, 12]), 1)
    q_end = (q_end.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    earnings = q_end + timedelta(days=rng.randint(18, 45))
    before = rng.choice([10, 14, 21, 30])
    after = rng.choice([1, 2, 3])
    # About two thirds of check dates fall inside the window (the claim is then wrong).
    if rng.random() < 2 / 3:
        check = q_end - timedelta(days=before) + timedelta(days=rng.randint(0, before + 15))
    else:
        check = earnings + timedelta(days=after + rng.randint(1, 30))
    plan = rng.random() < 0.3
    inputs = {
        "fiscal_quarter_end": q_end.isoformat(),
        "earnings_date": earnings.isoformat(),
        "check_date": check.isoformat(),
        "blackout_start_days_before_quarter_end": before,
        "blackout_end_days_after_earnings": after,
        "has_10b5_1_plan": plan,
    }
    out = ctx.calc("flows.buyback_blackout", inputs)
    inside = bool(out["in_blackout"])
    reopen = out["days_until_window_reopens"]
    answers = [
        flag("in_blackout", inside, describe="true if the date is inside the blackout"),
        flag(
            # The calculation's discretionary_buying_paused: in the blackout with no pre-set
            # plan. With a plan, discretionary buying still stops but the plan keeps buying.
            "buybacks_paused",
            bool(out["discretionary_buying_paused"]),
            describe="true if the company buys back no shares on that date (neither "
            "discretionary nor plan purchases)",
        ),
    ]
    if reopen is not None:
        answers.append(
            number(
                "days_until_reopen",
                reopen,
                abs_tol=0.4,
                describe="calendar days from the date until the first day outside the window",
            )
        )
    return ItemDraft(
        prompt=(
            f"A note says buybacks will support a stock in the week of {check.isoformat()}. The "
            f"company's quarter ends {q_end.isoformat()} and it reports on "
            f"{earnings.isoformat()}. Its policy stops discretionary buybacks from {before} days "
            f"before quarter end until {after} days after earnings, both ends included. "
            f"{'It has a' if plan else 'It has no'} pre-set 10b5-1 plan that keeps buying through "
            f"the window. Is {check.isoformat()} inside the blackout, do the company's buybacks "
            "stop altogether on that date"
            + (
                ", and how many days until the window reopens (the first day after it)?"
                if reopen is not None
                else "?"
            )
        ),
        data=inputs,
        answers=answers,
    )


@generator("FS-EX-05")
def leveraged_close_flow(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    names = tickers(rng, 3)
    levs = rng.sample([3.0, 2.0, -1.0, -2.0, -3.0], 3)
    r = round(rng.choice([-1, 1]) * rng.uniform(0.01, 0.05), 4)
    funds = [
        {"fund": n, "leverage": lev, "aum": rng.randint(5, 150) * 1e8}
        for n, lev in zip(names, levs, strict=True)
    ]
    outs = [
        ctx.calc(
            "flows.leveraged_etf_rebalance",
            {"aum": f["aum"], "leverage": f["leverage"], "index_return": r},
        )
        for f in funds
    ]
    sizes = sorted(abs(o["rebalance_dollars"]) for o in outs)
    require(sizes[-1] - sizes[-2] > 0.05 * sizes[-1], "one fund clearly largest")
    i = max(range(3), key=lambda k: abs(outs[k]["rebalance_dollars"]))
    return ItemDraft(
        prompt=(
            f"An index moved {r:.2%} today. Three daily-reset ETFs track it with the leverage "
            "below; their assets are as of yesterday's close, before today's move. Each "
            "rebalances its swaps at the close to restore its leverage. "
            "Which fund trades the most dollars, and how many dollars does it buy (positive) or "
            "sell (negative)?"
        ),
        data={"index_return": r, "funds": funds},
        answers=[
            choice("largest_fund", names[i], names, describe="fund name"),
            number(
                "rebalance_dollars",
                outs[i]["rebalance_dollars"],
                rel_tol=0.01,
                describe="dollars, positive buy / negative sell",
            ),
        ],
    )


@generator("FS-EX-06")
def report_dates(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    decision = date(2026, 1, 5) + timedelta(days=rng.randint(0, 300))
    kinds = [
        ("futures positioning", 3, 10),
        ("short interest", 9, 20),
        ("fund holdings", 45, 120),
        ("dealer survey", 7, 14),
    ]
    reports = []
    for name, lag, max_age in rng.sample(kinds, rng.randint(3, 4)):
        age = rng.randint(0, max_age + 25)
        # A report exactly at its oldest usable age is still usable, but "too old" could be
        # read either way there: skip that age.
        if age >= max_age:
            age += 1
        as_of = decision - timedelta(days=age)
        reports.append(
            {
                "name": name,
                "as_of": as_of.isoformat(),
                "published": (as_of + timedelta(days=lag + rng.randint(0, 2))).isoformat(),
                "max_age_days": max_age,
            }
        )
    # A report published on the decision date itself may or may not be known at decision time.
    require(all(r["published"] != decision.isoformat() for r in reports), "no same-day publication")
    out = ctx.calc("flows.report_lag", {"reports": reports, "decision_date": decision.isoformat()})
    require(out["used_before_published"] + out["stale"] > 0, "at least one problem planted")
    return ItemDraft(
        prompt=(
            f"A backtest makes a decision on {decision.isoformat()} using the positioning "
            "reports below, each stamped with the date its positions were measured (`as_of`), "
            "the date it was published, and the oldest age (days since `as_of`) at which it is "
            "still usable. How many of them could not have been known on the decision date, and "
            "how many were too old to use?"
        ),
        data={"decision_date": decision.isoformat(), "reports": reports},
        answers=[
            number(
                "used_before_published",
                out["used_before_published"],
                abs_tol=0.4,
                describe="count of reports published after the decision date",
            ),
            number(
                "stale_reports",
                out["stale"],
                abs_tol=0.4,
                describe="count of reports older than their usable age",
            ),
        ],
    )
