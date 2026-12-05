"""Exam generators for the infrastructure, operations and cost pack (domain 24)."""

from __future__ import annotations

from datetime import date, timedelta

from questionme.exams.framework import GenContext, ItemDraft, choice, flag, generator, number
from questionme.exams.generators._common import defined, require

# New York Stock Exchange full-day holidays in 2026 (from the exchange's published calendar).
_NYSE_2026 = [
    "2026-01-01",
    "2026-01-19",
    "2026-02-16",
    "2026-04-03",
    "2026-05-25",
    "2026-06-19",
    "2026-07-03",
    "2026-09-07",
    "2026-11-26",
    "2026-12-25",
]


@generator("IO-EX-01")
def utc_schedule(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    delay = rng.choice([0, 15, 30, 45, 60])
    # Only times that fall before the data is ready in winter (UTC-5), so the claim is wrong.
    hours = ["20:00", "20:30", "21:00", "21:15", "21:30", "22:00"]
    early = [h for h in hours if int(h[:2]) * 60 + int(h[3:]) - 300 < 16 * 60 + delay]
    hour = rng.choice(early)
    # Each window spans a daylight-saving change, so part of it runs an hour later.
    if rng.random() < 0.5:
        start = date(2026, 1, 1) + timedelta(days=rng.randint(0, 50))
        end = date(2026, 3, 20) + timedelta(days=rng.randint(0, 90))
    else:
        start = date(2026, 8, 1) + timedelta(days=rng.randint(0, 75))
        end = date(2026, 11, 15) + timedelta(days=rng.randint(0, 46))
    inputs = {
        "run_time": hour,
        "run_timezone": "UTC",
        "market_timezone": "America/New_York",
        "market_close": "16:00",
        "data_ready_minutes": delay,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "market_holidays": _NYSE_2026,
    }
    out = ctx.calc("ops.schedule_audit", inputs)
    require(out["runs_before_data_ready"] > 0, "the planted claim is wrong")
    # Some trading-day runs are on time (the daylight-saving part of the range), so reading
    # every run at UTC-5 does not give the same count.
    require(
        out["runs_before_data_ready"] < out["runs"] - out["runs_on_closed_days"],
        "daylight saving changes the count",
    )
    return ItemDraft(
        prompt=(
            f"A job runs every weekday at {hour} UTC from {start.isoformat()} to "
            f"{end.isoformat()} (both dates included). It needs the New York close (4:00 p.m. "
            f"New York time) plus {delay} minutes for the data to settle; a run exactly at that "
            "time counts as on time, not before. New York daylight saving time in 2026 runs "
            "from 2026-03-08 to 2026-11-01. A note says it always runs after the data is "
            "ready. Using the exchange holidays below, and taking every weekday that is not "
            "one of them as a full trading day closing at 4:00 p.m. New York time (ignore "
            "early-close days), how many runs fire on a trading day before the data is ready, "
            "and how many fire on a day the market is shut?"
        ),
        data=inputs,
        answers=[
            # Exact counts: at 1% a count of 100 or more would pass one run off (an end date
            # left out, or a run at the ready time counted as early).
            number(
                "runs_before_data_ready",
                out["runs_before_data_ready"],
                rel_tol=0.0,
                abs_tol=0.4,
                describe="count of runs",
            ),
            number(
                "runs_on_closed_days",
                out["runs_on_closed_days"],
                rel_tol=0.0,
                abs_tol=0.4,
                describe="count of runs",
            ),
        ],
    )


@generator("IO-EX-02")
def retries(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    p = round(rng.uniform(0.05, 0.6), 2)
    r = rng.randint(1, 5)
    layers = rng.randint(1, 4)
    base = rng.randint(10, 500)
    inputs = {"failure_probability": p, "max_retries": r, "layers": layers, "base_rate": base}
    out = ctx.calc("ops.retry_amplification", inputs)
    return ItemDraft(
        prompt=(
            f"Requests pass through {layers} service layer(s); each layer calls the one below "
            "it, and the last layer calls the bottom service. Each call a layer makes fails with "
            f"probability {p}, independently of every other call and of what happens in the "
            f"layers below, and each failed call is retried up to {r} time(s). {base} requests "
            "a second arrive at the top. What is the expected number of attempts reaching the "
            "bottom service per top-level request (retries included), the worst case when every "
            "attempt fails, and the expected request rate at the bottom?"
        ),
        data=inputs,
        answers=[
            number(
                "expected_load_multiplier",
                out["expected_load_multiplier"],
                rel_tol=0.005,
                describe="attempts per top-level request",
            ),
            number(
                "worst_case_multiplier",
                out["worst_case_multiplier"],
                rel_tol=0.001,
                describe="attempts per top-level request",
            ),
            number(
                "bottom_rate",
                defined(out["bottom_rate"], "a base rate"),
                rel_tol=0.005,
                describe="requests per second",
            ),
        ],
    )


_PARTS = ["scheduler", "data vendor", "database", "broker API", "message queue", "model API"]


@generator("IO-EX-03")
def availability(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    names = rng.sample(_PARTS, rng.randint(3, 5))
    comps = [
        {
            "name": n,
            "availability": rng.choice([0.98, 0.99, 0.995, 0.999, 0.9995]),
            "replicas": rng.choice([1, 1, 1, 2, 3]),
        }
        for n in names
    ]
    target = rng.choice([0.99, 0.995, 0.999])
    out = ctx.calc("ops.service_availability", {"components": comps, "target": target})
    each = sorted(1 - (1 - c["availability"]) ** c["replicas"] for c in comps)
    require(each[1] - each[0] > 0.0004, "one clearly weakest component")
    require(abs(out["availability"] - target) > 0.0005, "clearly above or below target")
    return ItemDraft(
        prompt=(
            "Every run needs all the components below; a component with several copies is up "
            "if any copy is (copies fail independently). A note gives the system's availability "
            "as that of its weakest component. What is the system's availability, its expected "
            "downtime in minutes per 30-day month, its weakest component, and does it meet the "
            f"{target:.1%} target?"
        ),
        data={"components": comps, "target": target},
        answers=[
            number(
                "availability",
                out["availability"],
                rel_tol=0.0002,
                describe="decimal",
            ),
            number(
                "downtime_minutes_per_month",
                out["downtime_minutes_per_month"],
                rel_tol=0.02,
                abs_tol=1.0,
                describe="minutes",
            ),
            choice(
                "weakest_component",
                str(out["weakest_component"]),
                names,
                describe="component name",
            ),
            flag("meets_target", bool(out["meets_target"]), describe="true if at or above"),
        ],
    )


_ITEMS = ["compute", "storage", "data feed", "model calls", "monitoring", "bandwidth"]


@generator("IO-EX-04")
def cost_growth(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    names = rng.sample(_ITEMS, rng.randint(3, 5))
    items = [
        {
            "name": n,
            "monthly_cost": round(rng.uniform(50, 500), 0),
            "monthly_growth": round(rng.uniform(-0.02, 0.12), 3),
        }
        for n in names
    ]
    months = rng.randint(12, 24)
    start = sum(i["monthly_cost"] for i in items)
    budget = round(start * rng.uniform(1.1, 1.8), 0)
    inputs = {"items": items, "months": months, "monthly_budget": budget}
    out = ctx.calc("ops.cost_projection", inputs)
    first = out["first_month_over_budget"]
    require(first is not None, "the budget is passed")
    totals, k = out["month_totals"], int(first) - 1
    # Neither the crossing month nor the month before it sits within 1% of the budget.
    require(
        k >= 1 and totals[k] >= 1.01 * budget and totals[k - 1] <= 0.99 * budget,
        "a clear crossing month",
    )
    finals = sorted(i["monthly_cost"] * (1 + i["monthly_growth"]) ** (months - 1) for i in items)
    require(finals[-1] - finals[-2] > 0.05 * finals[-1], "a clear largest item")
    return ItemDraft(
        prompt=(
            f"Below are monthly running costs and each item's monthly growth rate. Month 1 is "
            f"the costs as given; each later month grows by its rate. The monthly budget is "
            f"{budget:,.0f}. Over {months} months, in which month does the total first exceed "
            "the budget, what is the final month's total, and which item is largest then?"
        ),
        data=inputs,
        answers=[
            number(
                "first_month_over_budget",
                defined(first, "over budget"),
                abs_tol=0.4,
                describe="month number, 1-based",
            ),
            number("final_month", out["final_month"], rel_tol=0.005, describe="currency units"),
            choice("largest_item", str(out["largest_item_final"]), names, describe="item name"),
        ],
    )


@generator("IO-EX-05")
def rate_limits(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    inputs = {
        "calls_per_item": rng.randint(1, 5),
        "items_per_run": rng.randint(100, 3000),
        "runs_per_day": rng.randint(1, 24),
        "run_minutes": rng.randint(5, 60),
        "retry_share": round(rng.uniform(0.0, 0.2), 2),
        "limit_per_minute": rng.choice([60, 120, 300, 600]),
        "limit_per_day": rng.choice([5_000, 25_000, 100_000]),
    }
    out = ctx.calc("ops.rate_limit_budget", inputs)
    util = defined(out["minute_utilization"], "a minute limit")
    require(abs(util - 1) > 0.03, "clearly over or under the minute limit")
    cap = defined(out["max_items_per_run"], "limits")
    require(cap >= 1, "at least one item fits")
    return ItemDraft(
        prompt=(
            f"A job makes {inputs['calls_per_item']} API calls per item for "
            f"{inputs['items_per_run']} items, plus {inputs['retry_share']:.0%} extra calls "
            f"from retries, spread evenly over a {inputs['run_minutes']}-minute run, "
            f"{inputs['runs_per_day']} times a day. The API allows "
            f"{inputs['limit_per_minute']} calls a minute and {inputs['limit_per_day']:,} a day. "
            "What is the peak rate in calls a minute, does it exceed the minute limit, and how "
            "many items per run fit under both limits at this pace?"
        ),
        data=inputs,
        answers=[
            number("peak_per_minute", out["peak_per_minute"], rel_tol=0.005, describe="calls"),
            flag("over_minute_limit", util > 1, describe="true if above the minute limit"),
            number("max_items_per_run", cap, rel_tol=0.005, abs_tol=1.0, describe="items"),
        ],
    )
