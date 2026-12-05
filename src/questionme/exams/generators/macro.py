"""Exam generators for the macro pack (MA-EX-01 to MA-EX-09)."""

from __future__ import annotations

import math
from datetime import date, timedelta

from questionme.exams import GenContext, ItemDraft, flag, generator, number, pick
from questionme.exams.framework import ExamGenerationError
from questionme.exams.generators._common import require


def _month_label(start_year: int, k: int) -> str:
    return f"{start_year + k // 12}-{k % 12 + 1:02d}"


@generator("MA-EX-01")
def vintages(ctx: GenContext) -> ItemDraft:
    n = ctx.rng.randint(18, 30)
    start = ctx.rng.randint(2005, 2020)
    periods = [_month_label(start, k) for k in range(n)]
    # Three decimals ending in 5, so no two-decimal value can sit on the threshold.
    threshold = round(round(ctx.rng.uniform(-0.2, 0.3), 2) + 0.005, 3)
    bias = ctx.rng.uniform(-0.15, 0.15)
    first, latest = [], []
    for _ in range(n):
        f = round(threshold + ctx.rng.gauss(0.1, 0.35), 2)
        lt = round(f + ctx.rng.gauss(bias, 0.2), 2)
        first.append(f)
        latest.append(lt)
    if any(v == threshold for v in first + latest):
        raise ExamGenerationError("a value sits on the threshold; draw again")
    out = ctx.calc(
        "data.vintage_comparison",
        {
            "periods": periods,
            "first_release": [round(f - threshold, 6) for f in first],
            "latest": [round(lt - threshold, 6) for lt in latest],
        },
    )
    flips = [
        p
        for p, f, lt in zip(periods, first, latest, strict=True)
        if (f > threshold) != (lt > threshold)
    ]
    planted = ctx.rng.random() < 0.65
    if planted and not flips:
        raise ExamGenerationError("no flips to plant; draw again")
    vintage = "today's revised values" if planted else "the values as first released"
    return ItemDraft(
        prompt=(
            f"A rule goes long when a monthly indicator is above {threshold}. Its backtest "
            f"was run on {vintage}. The data give each month's first release and its latest "
            "revised value. Revisions are latest minus first release."
        ),
        data={"periods": periods, "first_release": first, "latest": latest},
        answers=[
            number(
                "mean_revision",
                out["mean_revision"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="average revision, in the indicator's units",
            ),
            number(
                "signal_flips",
                out["sign_changes"],
                abs_tol=0.5,
                describe="months where the rule's signal differs between the two vintages",
            ),
            pick(
                "flipped_periods",
                flips,
                periods,
                describe="the months whose signal differs between the two vintages",
            ),
            flag(
                "backtest_overstates_live_signal",
                planted and bool(flips),
                describe="true if the backtest used signals that were not known in real time",
            ),
        ],
    )


@generator("MA-EX-02")
def surprise(ctx: GenContext) -> ItemDraft:
    scale = ctx.rng.choice([1, 10, 50])
    # A short history (12 to 20 values) keeps the standard deviation a hand calculation, and
    # its sample and population versions apart by more than the 2% tolerance.
    hist = [round(ctx.rng.gauss(0, scale), 1) for _ in range(ctx.rng.randint(12, 20))]
    consensus = round(ctx.rng.uniform(1, 5) * scale * 10, 1)
    actual = round(consensus + ctx.rng.gauss(0, 1.3 * scale), 1)
    revisions = [round(ctx.rng.gauss(0, scale), 1) for _ in range(2)]
    out = ctx.calc(
        "macro.release_surprise",
        {
            "actual": actual,
            "consensus": consensus,
            "prior_revisions": revisions,
            "surprise_history": hist,
        },
    )
    # Every input has one decimal, so the two sizes differ by 0.1 or more unless they tie;
    # a tie ("larger in size" is false) can come out either way in floating point.
    require(
        abs(abs(float(out["net_prior_revision"])) - abs(float(out["headline_surprise"]))) > 0.05,
        "net revision and surprise the same size",
    )
    # Dividing by the population standard deviation moves the answer by 2.6% or more with at
    # most 20 values: outside the 1% tolerance, and outside the absolute one once the
    # standardised surprise is at least 0.1 in size.
    require(abs(float(out["standardized_surprise"])) > 0.1, "a surprise worth standardising")
    return ItemDraft(
        prompt=(
            f"A monthly release came in at {actual} against a consensus of {consensus}. The "
            f"two previous months were revised by {revisions[0]} and {revisions[1]}. The "
            "history lists past surprises (actual minus consensus); standardise with their "
            "sample standard deviation."
        ),
        data={"surprise_history": hist},
        answers=[
            number(
                "headline_surprise",
                out["headline_surprise"],
                rel_tol=0.001,
                abs_tol=0.01,
                describe="actual minus consensus",
            ),
            number(
                "standardized_surprise",
                out["standardized_surprise"],
                rel_tol=0.01,
                abs_tol=0.002,
                describe="surprise over the standard deviation of past ones",
            ),
            number(
                "net_prior_revision",
                out["net_prior_revision"],
                rel_tol=0.001,
                abs_tol=0.01,
                describe="sum of the revisions to earlier months",
            ),
            flag(
                "revisions_outweigh_headline",
                bool(out["revisions_outweigh_headline"]),
                describe="true if the net revision is larger in size than the surprise",
            ),
        ],
    )


@generator("MA-EX-03")
def net_liquidity(ctx: GenContext) -> ItemDraft:
    assets = round(ctx.rng.uniform(4000, 9000))
    inputs = {
        "total_assets": assets,
        "currency": round(assets * ctx.rng.uniform(0.25, 0.4)),
        "treasury_general_account": round(ctx.rng.uniform(200, 900)),
        "reverse_repo": round(ctx.rng.uniform(0, 1500)),
        "other_liabilities": round(ctx.rng.uniform(100, 400)),
        "asset_change": round(-ctx.rng.uniform(0, 600)),
        "tga_change": round(ctx.rng.uniform(-200, 300)),
    }
    # The reverse repo balance cannot go below zero: a larger planned drain would leave a
    # solver who floors it at zero with a different projection.
    rrp = inputs["reverse_repo"]
    inputs["reverse_repo_change"] = round(ctx.rng.uniform(-min(300, rrp), 100))
    inputs["currency_change"] = round(ctx.rng.uniform(0, 60))
    out = ctx.calc("macro.net_liquidity", inputs)
    if float(out["reserves_now"]) <= 0:
        raise ExamGenerationError("negative reserves; draw again")
    # Reserves cannot go negative either; keep the projection clearly above zero.
    require(float(out["reserves_projected"]) > 100, "reserves stay positive")
    return ItemDraft(
        prompt=(
            "Using the central bank balance sheet identity, reserves = total assets - "
            "currency - Treasury General Account - reverse repo - other liabilities and "
            "capital. The planned changes apply over the next quarter (billions)."
        ),
        data=inputs,
        answers=[
            number("reserves_now", out["reserves_now"], rel_tol=0.001, describe="billions"),
            number(
                "reserves_projected",
                out["reserves_projected"],
                rel_tol=0.001,
                describe="billions, after the planned changes",
            ),
            number(
                "reserve_change_share",
                out["reserve_change_share"],
                rel_tol=0.01,
                abs_tol=0.001,
                describe="change over current reserves, as a decimal",
            ),
        ],
    )


@generator("MA-EX-04")
def lead_times(ctx: GenContext) -> ItemDraft:
    year = ctx.rng.randint(1970, 1985)
    events: list[date] = []
    signals: list[date] = []
    for _ in range(ctx.rng.randint(3, 5)):
        year += ctx.rng.randint(6, 10)
        ev = date(year, ctx.rng.randint(1, 12), 1)
        events.append(ev)
        lead_days = round(ctx.rng.uniform(5, 24) * 30.4)
        signals.append(ev - timedelta(days=lead_days))
    # One or two false signals, so the answer is not always "the last date". One kind comes
    # well after the last event, with no event following it. The other comes 3 to 18 months
    # after an earlier event: events are at least 61 months apart, so the next event is 43 or
    # more months away, well past the 36-month window (and before that event's own signal).
    kinds = ctx.rng.choice([("late",), ("early",), ("late", "early")])
    if "late" in kinds:
        signals.append(date(year + ctx.rng.randint(4, 6), ctx.rng.randint(1, 12), 1))
    if "early" in kinds:
        after = events[ctx.rng.randrange(len(events) - 1)]
        signals.append(after + timedelta(days=round(ctx.rng.uniform(3, 18) * 30.4)))
    signals = sorted({date(s.year, s.month, 1) for s in signals})
    out = ctx.calc(
        "macro.signal_lead_times",
        {
            "signal_dates": [s.isoformat() for s in signals],
            "event_dates": [e.isoformat() for e in events],
            "max_lead_months": 36,
        },
    )
    if not out["leads"]:
        raise ExamGenerationError("no matched signals; draw again")
    # Every lead is well inside the window and every false signal well outside it.
    month = 365.25 / 12
    for s in signals:
        nxt = [e for e in events if e >= s]
        lead = (nxt[0] - s).days / month if nxt else math.inf
        require(lead <= 30 or lead >= 42, "a signal near the 36-month cut-off")
    opts = [s.isoformat() for s in signals]
    false = [str(d) for d in out["false_signals"]]
    return ItemDraft(
        prompt=(
            "A curve inversion signal fired on the dates below; recessions started on the "
            "event dates. Match each signal to the first event on or after it within 36 "
            "months; a signal with none is false. Measure lead times in months of 365.25/12 "
            "days."
        ),
        data={"signal_dates": opts, "event_dates": [e.isoformat() for e in events]},
        answers=[
            number("min_lead_months", out["min_lead_months"], rel_tol=0.01, describe="months"),
            number(
                "median_lead_months", out["median_lead_months"], rel_tol=0.01, describe="months"
            ),
            number("max_lead_months", out["max_lead_months"], rel_tol=0.01, describe="months"),
            pick("false_signals", false, opts, describe="signals with no event within 36 months"),
        ],
    )


@generator("MA-EX-05")
def futures_path(ctx: GenContext) -> ItemDraft:
    r0 = round(ctx.rng.uniform(0.5, 5.5) * 4) / 400  # on a 25bp grid
    # Mostly a priced hike or cut; a no-change meeting (every key trivial) only now and then.
    move = 0.0 if ctx.rng.random() < 0.1 else ctx.rng.choice([-0.0025, 0.0025])
    prob = ctx.rng.uniform(0.15, 0.95)
    days = ctx.rng.choice([28, 30, 31])
    day = ctx.rng.randint(5, days - 8)
    expected_after = r0 + prob * move
    avg = (day * r0 + (days - day) * expected_after) / days
    price = round(100 - 100 * avg, 3)
    prior_price = round(100 - 100 * r0, 3)
    out = ctx.calc(
        "macro.futures_implied_path",
        {
            "meeting_month_price": price,
            "prior_month_price": prior_price,
            "meeting_day": day,
            "days_in_month": days,
        },
    )
    return ItemDraft(
        prompt=(
            f"Fed funds futures: the month before the meeting settles at {prior_price}, the "
            f"meeting month at {price} (price = 100 - average rate in percent). The decision "
            f"is on day {day} of a {days}-day month and the old rate holds through that day. "
            "Take the rate before the meeting from the prior month's contract."
        ),
        answers=[
            number(
                "post_meeting_rate",
                out["post_meeting_rate"],
                rel_tol=0.002,
                abs_tol=0.00002,
                describe="implied rate after the meeting, as a decimal",
            ),
            number(
                "implied_change_bp",
                out["implied_change_bp"],
                rel_tol=0.02,
                abs_tol=0.3,
                describe="post-meeting minus pre-meeting rate, in bp",
            ),
            number(
                "implied_move_probability",
                out["implied_move_probability"],
                rel_tol=0.02,
                abs_tol=0.012,
                describe="implied change over 25bp (negative for a cut)",
            ),
        ],
    )


@generator("MA-EX-06")
def base_effect(ctx: GenContext) -> ItemDraft:
    monthly = ctx.rng.uniform(0.001, 0.004)
    levels = [100.0]
    planted = ctx.rng.random() < 0.65
    # levels[k] / levels[k - 1] is month k's change. The latest annual rate is
    # levels[24] / levels[12] and the one before it levels[23] / levels[11], so the month
    # dropping out of the window is month 12 (levels[12] / levels[11]).
    spike_at = 12
    for k in range(1, 25):
        step = monthly + ctx.rng.gauss(0, 0.001)
        if planted and k == spike_at:
            step += ctx.rng.uniform(0.008, 0.02)
        if not planted and k == 24:
            # No base effect: the annual rate falls because prices fell this month.
            step = -ctx.rng.uniform(0.002, 0.006)
        levels.append(round(levels[-1] * math.exp(step), 3))
    out = ctx.calc("macro.base_effects", {"index_levels": levels})
    share = float(out["base_effect_share"])
    # The note's premise: the annual rate did fall this month.
    require(
        float(out["previous_yoy"]) - float(out["latest_yoy"]) > 0.0005,
        "the annual rate fell",
    )
    require(abs(share - 0.5) > 0.03, "clearly mostly one month or the other")
    return ItemDraft(
        prompt=(
            "Below are 25 months of a price index, oldest first. A note says the drop in the "
            "annual inflation rate this month shows price pressure is easing. Year-over-year "
            "rates are simple; split the change in the annual rate in logs into the new "
            "month's change and the change of the month dropping out."
        ),
        data={"index_levels": levels},
        answers=[
            number(
                "latest_yoy",
                out["latest_yoy"],
                rel_tol=0.005,
                abs_tol=0.0001,
                describe="as a decimal",
            ),
            number(
                "previous_yoy",
                out["previous_yoy"],
                rel_tol=0.005,
                abs_tol=0.0001,
                describe="last month's annual rate, as a decimal",
            ),
            number(
                "base_effect_share",
                out["base_effect_share"],
                rel_tol=0.02,
                abs_tol=0.01,
                describe="|dropped| / (|new| + |dropped|), as a decimal",
            ),
            number(
                "annualized_3m",
                out["annualized_3m"],
                rel_tol=0.01,
                abs_tol=0.0005,
                describe="(I_t / I_t-3)^4 - 1",
            ),
            number(
                "annualized_6m",
                out["annualized_6m"],
                rel_tol=0.01,
                abs_tol=0.0005,
                describe="(I_t / I_t-6)^2 - 1",
            ),
            flag(
                "mostly_base_effect",
                share > 0.5,
                describe="true if base_effect_share is above 0.5 (most of the move comes "
                "from the month dropping out)",
            ),
        ],
    )


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


@generator("MA-EX-07")
def seasonal(ctx: GenContext) -> ItemDraft:
    years = ctx.rng.randint(4, 6)
    first_month = ctx.rng.randint(1, 12)
    n = 12 * years + 1
    amp = ctx.rng.uniform(0.02, 0.08)
    phase = ctx.rng.uniform(0, 2 * math.pi)
    trend = ctx.rng.uniform(-0.001, 0.004)
    planted = ctx.rng.random() < 0.65
    vals = []
    for k in range(n):
        m = (first_month - 1 + k) % 12
        noise = ctx.rng.gauss(0, 0.004)
        vals.append(math.exp(trend * k + amp * math.sin(2 * math.pi * m / 12 + phase) + noise))
    if not planted:
        vals[-1] = vals[-2] * math.exp(ctx.rng.choice([-1, 1]) * ctx.rng.uniform(0.03, 0.06))
    vals = [round(100 * v, 2) for v in vals]
    out = ctx.calc("macro.seasonal_check", {"values": vals, "first_month": first_month})
    latest = MONTHS[int(out["latest_month"]) - 1]
    seasonal_share = out["seasonal_share_of_change"]
    require(
        seasonal_share is not None and abs(float(seasonal_share) - 0.5) > 0.04,
        "clearly more or less than half the change",
    )
    # A negative share is a seasonal move against the change: it explains none of it.
    explained = bool((out["seasonal_share_of_change"] or 0) > 0.5)
    return ItemDraft(
        prompt=(
            f"An unadjusted monthly series is listed below, oldest first; the first value is "
            f"for {MONTHS[first_month - 1]}. A note reads the latest month's ({latest}) change "
            "as news. Work in log changes. The typical seasonal move is the average change in "
            "that calendar month in earlier years minus the average change across all months "
            "before the latest one."
        ),
        data={"values": vals},
        answers=[
            number(
                "typical_seasonal_change",
                out["typical_seasonal_change"],
                rel_tol=0.02,
                abs_tol=0.0005,
                describe="log change",
            ),
            number(
                "adjusted_change",
                out["adjusted_change"],
                rel_tol=0.02,
                abs_tol=0.0005,
                describe="latest log change minus the typical seasonal move",
            ),
            number(
                "seasonal_share_of_change",
                out["seasonal_share_of_change"],
                rel_tol=0.03,
                abs_tol=0.02,
                describe="typical seasonal move over the latest change",
            ),
            flag(
                "mostly_seasonal",
                explained,
                describe="true if the usual seasonal move explains more than half the change",
            ),
        ],
    )


@generator("MA-EX-08")
def fisher(ctx: GenContext) -> ItemDraft:
    g = round(ctx.rng.uniform(0.02, 0.12), 4)
    pi = round(ctx.rng.uniform(0.01, 0.09), 4)
    y = round(ctx.rng.uniform(0.02, 0.06), 4)
    ry = round(y - ctx.rng.uniform(0.01, 0.035), 4)
    growth = ctx.calc("macro.fisher", {"nominal_rate": g, "inflation": pi})
    yields = ctx.calc("macro.fisher", {"nominal_rate": y, "real_rate": ry})
    return ItemDraft(
        prompt=(
            f"Nominal GDP grew {g:.2%} over a year in which prices rose {pi:.2%}. Separately, "
            f"a nominal bond yields {y:.2%} and an inflation-linked bond of the same maturity "
            f"yields {ry:.2%} real. All rates are annually compounded."
        ),
        answers=[
            number(
                "real_growth",
                growth["real_rate"],
                rel_tol=0.002,
                abs_tol=0.00002,
                describe="exact real growth, as a decimal",
            ),
            number(
                "approximation_error",
                growth["approximation_error"],
                rel_tol=0.02,
                abs_tol=0.00002,
                describe="(nominal - inflation) minus the exact real growth",
            ),
            number(
                "breakeven_inflation",
                yields["breakeven_inflation"],
                rel_tol=0.005,
                abs_tol=0.00002,
                describe="exact breakeven inflation, as a decimal",
            ),
        ],
    )


@generator("MA-EX-09")
def taylor(ctx: GenContext) -> ItemDraft:
    infl = round(ctx.rng.uniform(0.0, 0.07), 4)
    gap = round(ctx.rng.uniform(-0.04, 0.03), 4)
    r_lo = round(ctx.rng.uniform(-0.005, 0.01), 4)
    # Ranges sized so the prescription's spread lands above 50bp in about half the items.
    r_hi = round(r_lo + ctx.rng.uniform(0.001, 0.005), 4)
    r_mid = round((r_lo + r_hi) / 2, 4)
    g_lo = round(gap - ctx.rng.uniform(0.0005, 0.0023), 4)
    g_hi = round(gap + ctx.rng.uniform(0.0005, 0.0023), 4)
    wg = ctx.rng.choice([0.5, 1.0])
    inputs = {
        "inflation": infl,
        "output_gap": gap,
        "neutral_real_rate": r_mid,
        "inflation_target": 0.02,
        "inflation_weight": 0.5,
        "gap_weight": wg,
        "neutral_rate_range": [r_lo, r_hi],
        "output_gap_range": [g_lo, g_hi],
    }
    out = ctx.calc("macro.taylor_rule", inputs)
    # Inputs have four decimals, so the range sits on a 0.5bp grid and can land exactly on
    # 50bp, where floating point decides "more than 50bp" either way. Keep 48.5bp or less, or
    # 51.5bp or more (1.25 sits between grid points, so rounding cannot move the cut).
    require(abs(float(out["prescription_range_bp"]) - 50) > 1.25, "range clearly off 50bp")
    rule = "Taylor (1993)" if wg == 0.5 else "balanced-approach"
    return ItemDraft(
        prompt=(
            f"Use the {rule} rule: rate = neutral real rate + inflation + 0.5 x (inflation - "
            f"target) + {wg} x output gap. Report the prescription at the central inputs and "
            "the lowest and highest across the ranges given (inflation held at its value)."
        ),
        data=inputs,
        answers=[
            number(
                "prescription",
                out["prescription"],
                rel_tol=0.002,
                abs_tol=0.00005,
                describe="as a decimal",
            ),
            number(
                "prescription_low",
                out["prescription_low"],
                rel_tol=0.002,
                abs_tol=0.00005,
                describe="as a decimal",
            ),
            number(
                "prescription_high",
                out["prescription_high"],
                rel_tol=0.002,
                abs_tol=0.00005,
                describe="as a decimal",
            ),
            flag(
                "range_over_50bp",
                bool(out["prescription_range_bp"] > 50),
                describe="true if the input ranges move the prescription by more than 50bp",
            ),
        ],
    )
