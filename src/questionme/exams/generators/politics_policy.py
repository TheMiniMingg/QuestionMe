"""Exam generators for the politics, policy and regulation pack (PP-EX-01 to PP-EX-05)."""

from __future__ import annotations

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.framework import ExamGenerationError
from questionme.exams.generators._common import require

SEGMENTS = ["domestic retail", "exports to Asia", "government contracts", "software", "services"]


@generator("PP-EX-01")
def exposure(ctx: GenContext) -> ItemDraft:
    names = ctx.rng.sample(SEGMENTS, ctx.rng.randint(3, 4))
    segments = [
        {
            "name": n,
            "revenue": round(ctx.rng.uniform(100, 800)),
            "operating_margin": round(ctx.rng.uniform(0.05, 0.35), 3),
        }
        for n in names
    ]
    scenarios = []
    for label in ("tariffs imposed", "subsidy repealed"):
        hit = ctx.rng.sample(names, ctx.rng.randint(1, 2))
        scenarios.append(
            {
                "name": label,
                "hits": [
                    {
                        "segment": h,
                        "revenue_change": round(-ctx.rng.uniform(0.05, 0.4), 3),
                        "margin_change": round(-ctx.rng.uniform(0, 0.06), 3),
                    }
                    for h in hit
                ],
            }
        )
    out = ctx.calc("policy.exposure_scenario", {"segments": segments, "scenarios": scenarios})
    by = {s["name"]: s for s in out["scenarios"]}
    changes = [
        float(by[k]["operating_profit_change"]) for k in ("tariffs imposed", "subsidy repealed")
    ]
    require(
        abs(changes[0] - changes[1]) > 0.02 * max(abs(c) for c in changes),
        "one outcome clearly worse",
    )
    return ItemDraft(
        prompt=(
            "A company reports revenue and operating margin by segment. Two policy outcomes "
            "would change some segments' revenue (proportional change) and operating margin "
            "(change in margin points, as a decimal). Operating profit is revenue x margin "
            "summed over segments."
        ),
        data={"segments": segments, "scenarios": scenarios},
        answers=[
            number(
                "policy_exposed_revenue_share",
                out["policy_exposed_revenue_share"],
                rel_tol=0.005,
                describe="revenue in segments either outcome changes, over "
                "total revenue, as a decimal",
            ),
            number(
                "profit_change_tariffs",
                by["tariffs imposed"]["operating_profit_change"],
                rel_tol=0.01,
                abs_tol=0.05,
                describe="change in operating profit",
            ),
            number(
                "profit_change_subsidy",
                by["subsidy repealed"]["operating_profit_change"],
                rel_tol=0.01,
                abs_tol=0.05,
                describe="change in operating profit",
            ),
            choice(
                "worst_scenario",
                str(out["worst_scenario"]),
                ["tariffs imposed", "subsidy repealed"],
                describe="the outcome with the larger fall in operating profit",
            ),
        ],
    )


@generator("PP-EX-02")
def event_position(ctx: GenContext) -> ItemDraft:
    p = round(ctx.rng.uniform(0.45, 0.9), 2)
    win = round(ctx.rng.uniform(5, 40)) * 1000
    lose = -round(ctx.rng.uniform(5, 60)) * 1000
    account = ctx.rng.choice([100_000, 250_000, 500_000, 1_000_000])
    planted = ctx.rng.random() < 0.65
    outcomes = [
        {"name": "bill passes", "probability": p, "payoff": win},
        {"name": "bill fails", "probability": round(1 - p, 2), "payoff": lose},
    ]
    out = ctx.calc(
        "policy.event_scenarios",
        {"outcomes": outcomes, "account_value": account, "assumed_outcome": "bill passes"},
    )
    plan = (
        "The plan sizes the position as if the bill will pass and shows no case for failure."
        if planted
        else "The plan shows the payoff and the account loss under both outcomes."
    )
    # The flag turns on "more than 2% of the account": keep the loss share clearly off 2%.
    require(abs(float(out["loss_if_wrong_share"]) - 0.02) > 0.002, "loss share clearly off 2%")
    ignores = planted and bool(out["loss_if_wrong_share"] > 0.02)
    return ItemDraft(
        prompt=(
            f"A {account:,} account holds a position that makes {win:,} if a bill passes and "
            f"{lose:,} if it fails. A prediction market puts passage at {p:.0%}. {plan}"
        ),
        answers=[
            number(
                "expected_value",
                out["expected_value"],
                rel_tol=0.005,
                abs_tol=1,
                describe="probability-weighted payoff",
            ),
            number(
                "probability_of_loss",
                out["probability_of_loss"],
                abs_tol=0.001,
                describe="as a decimal",
            ),
            number(
                "loss_if_wrong_share",
                out["loss_if_wrong_share"],
                rel_tol=0.005,
                describe="loss if the bill fails, over the account, as a decimal",
            ),
            flag(
                "plan_ignores_other_outcome",
                ignores,
                describe="true if the plan takes the outcome as given and the other outcome "
                "would cost more than 2% of the account",
            ),
        ],
    )


@generator("PP-EX-03")
def merger(ctx: GenContext) -> ItemDraft:
    offer = round(ctx.rng.uniform(20, 120), 2)
    fallback = round(offer * ctx.rng.uniform(0.6, 0.85), 2)
    prob = ctx.rng.uniform(0.6, 0.95)
    price = round(fallback + prob * (offer - fallback), 2)
    base_days = ctx.rng.randint(60, 180)
    late_days = base_days + ctx.rng.randint(120, 300)
    out = ctx.calc(
        "policy.merger_arb",
        {
            "offer_value": offer,
            "current_price": price,
            "fallback_price": fallback,
            "closing_cases": [
                {"label": "on schedule", "days": base_days},
                {"label": "second request", "days": late_days},
            ],
        },
    )
    cases = {c["label"]: c for c in out["cases"]}
    return ItemDraft(
        prompt=(
            f"A cash offer of {offer} per share is pending. The target trades at {price}; "
            f"if the deal breaks, the estimated price is {fallback}. Closing is expected in "
            f"{base_days} days, or {late_days} days if regulators issue a second request. "
            "Ignore time value in the probability; annualise returns as (offer / price)^(365 "
            "/ days) - 1."
        ),
        answers=[
            number(
                "implied_completion_probability",
                out["implied_completion_probability"],
                rel_tol=0.005,
                describe="as a decimal",
            ),
            number(
                "gross_spread",
                out["gross_spread"],
                rel_tol=0.005,
                describe="(offer - price) / price",
            ),
            number(
                "annualized_on_schedule",
                cases["on schedule"]["annualized_return"],
                rel_tol=0.01,
                describe="as a decimal",
            ),
            number(
                "annualized_second_request",
                cases["second request"]["annualized_return"],
                rel_tol=0.01,
                describe="as a decimal",
            ),
        ],
    )


@generator("PP-EX-04")
def event_study(ctx: GenContext) -> ItemDraft:
    n = 160
    ann = 140
    beta = round(ctx.rng.uniform(0.6, 1.5), 2)
    mkt = [round(ctx.rng.gauss(0.0003, 0.01), 4) for _ in range(n)]
    asset = [round(0.0001 + beta * m + ctx.rng.gauss(0, 0.008), 4) for m in mkt]
    planted = ctx.rng.random() < 0.65
    total = ctx.rng.uniform(0.04, 0.1)
    pre_share = ctx.rng.uniform(0.6, 0.9) if planted else ctx.rng.uniform(0.0, 0.3)
    for k in range(ann - 5, ann):
        asset[k] = round(asset[k] + total * pre_share / 5, 4)
    asset[ann] = round(asset[ann] + total * (1 - pre_share), 4)
    entry = ann + ctx.rng.randint(0, 2)
    out = ctx.calc(
        "policy.event_study",
        {
            "asset_returns": asset,
            "market_returns": mkt,
            "announcement_index": ann,
            "pre_window": 10,
            "post_window": 10,
            "estimation_length": 120,
            "entry_index": entry,
        },
    )
    share = out["pre_announcement_move_share"]
    if share is None:
        raise ExamGenerationError("no move to the announcement; draw again")
    to_close = float(out["car_pre"]) + float(out["car_event_day"])
    require(abs(to_close) > 0.01, "a move to the announcement close big enough to split")
    require(abs(share - 0.5) > 0.05, "clearly more or less than half before the announcement")
    priced = bool(share > 0.5)
    # The fit runs on 120 days of returns, too long to redo by hand: show the fitted model
    # (enough digits that rounding moves no abnormal-return sum by more than 1e-5) and the
    # event window's returns.
    alpha_shown = round(float(out["alpha"]), 6)
    beta_shown = round(float(out["beta"]), 4)
    lo, hi = ann - 10, ann + 10
    window = [
        {"day": k, "stock_return": asset[k], "market_return": mkt[k]} for k in range(lo, hi + 1)
    ]
    return ItemDraft(
        prompt=(
            f"Daily stock and market returns around a policy announcement are listed. The policy "
            f"was announced on day {ann}. A trader bought at the close of day {entry}, saying "
            "the news was not yet priced. The market model, fitted by OLS on days 10 to 129 (the "
            "120 days ending the day before the pre-window), gives the alpha and beta below. The "
            f"pre-window is days {lo} to {ann - 1}, the post-window days {ann + 1} to {hi}. "
            "Abnormal return = return - alpha - beta x market return."
        ),
        data={"alpha": alpha_shown, "beta": beta_shown, "returns": window},
        answers=[
            number(
                "car_pre",
                out["car_pre"],
                rel_tol=0.03,
                abs_tol=0.001,
                describe="sum of abnormal returns over the pre-window",
            ),
            number(
                "car_event_day",
                out["car_event_day"],
                rel_tol=0.03,
                abs_tol=0.001,
                describe="abnormal return on the announcement day",
            ),
            number(
                "pre_announcement_move_share",
                share,
                rel_tol=0.03,
                abs_tol=0.02,
                describe="car_pre / (car_pre + car_event_day)",
            ),
            number(
                "post_entry_abnormal_return",
                out["post_entry_abnormal_return"],
                rel_tol=0.05,
                abs_tol=0.002,
                describe=f"sum of abnormal returns from the day after entry to day {hi}",
            ),
            flag(
                "mostly_priced_before",
                priced,
                describe="true if more than half the move came before the announcement",
            ),
        ],
    )


@generator("PP-EX-05")
def tariff(ctx: GenContext) -> ItemDraft:
    revenue = round(ctx.rng.uniform(500, 5000))
    inputs = {
        "revenue": revenue,
        "cogs": round(revenue * ctx.rng.uniform(0.45, 0.8)),
        "imported_share_of_cogs": round(ctx.rng.uniform(0.1, 0.7), 2),
        "tariff_rate": ctx.rng.choice([0.1, 0.15, 0.2, 0.25, 0.5]),
        "supplier_absorption": ctx.rng.choice([0.0, 0.0, 0.1, 0.2]),
        "pass_through": round(ctx.rng.uniform(0.2, 0.9), 2),
        "price_elasticity": round(-ctx.rng.uniform(0.3, 2.0), 2),
    }
    out = ctx.calc("policy.tariff_impact", inputs)
    return ItemDraft(
        prompt=(
            "A company imports part of its cost of goods. The tariff cost to the company is "
            "cogs x imported share x tariff x (1 - supplier absorption). Under pass-through, "
            "it raises prices by pass_through x tariff cost / revenue; volume changes by "
            "elasticity x that price change, and revenue and cost of goods (including the "
            "tariff) scale with volume."
        ),
        data=inputs,
        answers=[
            number("tariff_cost", out["tariff_cost"], rel_tol=0.005, describe="currency"),
            number(
                "gross_margin_full_absorption",
                out["gross_margin_full_absorption"],
                rel_tol=0.005,
                describe="as a decimal",
            ),
            number(
                "gross_margin_pass_through",
                out["gross_margin_pass_through"],
                rel_tol=0.005,
                describe="as a decimal",
            ),
            number(
                "price_rise_to_hold_margin",
                out["price_rise_to_hold_margin"],
                rel_tol=0.005,
                describe="price rise keeping gross margin %, before volume effects, as a decimal",
            ),
        ],
    )
