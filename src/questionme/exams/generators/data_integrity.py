"""Exam generators for the data integrity pack (DI-EX-01 to DI-EX-05)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from questionme.exams import GenContext, ItemDraft, choice, flag, generator, number, pick
from questionme.exams.generators._common import require, tickers


def _iso(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(value: object) -> datetime:
    return (
        value
        if isinstance(value, datetime)
        else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    )


@generator("DI-EX-01")
def silent_feed(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    interval = rng.choice([300, 900, 3600])
    gap_len = rng.randint(4, 20)
    # 30 to 40 data updates around one silent stretch of gap_len runs.
    n_runs = rng.randint(30, 40) + gap_len
    start = datetime(2026, rng.randint(1, 11), rng.randint(1, 28), 13, 0, tzinfo=UTC)
    gap_start = rng.randint(n_runs // 4, n_runs // 2)
    run_times, rows, updates = [], [], []
    for k in range(n_runs):
        t = start + timedelta(seconds=interval * k + rng.randint(0, 30))
        run_times.append(t)
        rows.append(rng.randint(800, 1200))
        if not gap_start <= k < gap_start + gap_len:
            updates.append(_iso(t + timedelta(seconds=rng.randint(1, 20))))
    out = ctx.calc(
        "data.freshness_history", {"update_times": updates, "expected_interval_seconds": interval}
    )
    after = _iso(_parse(out["worst_gaps"][0]["after"]))
    i = updates.index(after)
    # Five candidates for the last update before the stretch: the right one, its
    # neighbours (the first update after the stretch among them) and two others.
    near = {updates[i - 1], updates[i + 1]}
    others = [u for u in updates if u != after and u not in near]
    options = sorted({after, *near, *rng.sample(others, 2)})
    return ItemDraft(
        prompt=(
            f"A feed job runs every {interval // 60} minutes. Its log (summarised) shows every "
            "run succeeded. The data's own update timestamps are listed beside it. Alerts fire "
            "only on failed runs. Treat a gap above 1.5 times the schedule as missed."
        ),
        data={
            "job_log": {
                "runs": n_runs,
                "first_run": _iso(run_times[0]),
                "last_run": _iso(run_times[-1]),
                "succeeded": n_runs,
                "failed": 0,
                "rows_written_per_run": [min(rows), max(rows)],
            },
            "data_update_times": updates,
        },
        answers=[
            number(
                "longest_gap_seconds",
                out["longest_gap_seconds"],
                rel_tol=0.01,
                describe="longest gap between data updates, in seconds",
            ),
            number(
                "missed_updates",
                out["estimated_missed_updates"],
                abs_tol=1.5,
                describe="updates missed in that gap",
            ),
            choice(
                "stale_after",
                after,
                options,
                describe="the last update before the stale stretch",
            ),
        ],
    )


@generator("DI-EX-02")
def missing_as_zero(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    syms = tickers(rng, rng.randint(5, 8))
    metrics = ["growth", "quality", "momentum", "value"]
    table, scores_bad = {}, {}
    for s in syms:
        row = {}
        for m in metrics:
            row[m] = None if rng.random() < 0.25 else round(rng.uniform(-1, 3), 2)
        table[s] = row
    # A row with every metric missing has no corrected score at all.
    require(
        all(any(v is not None for v in row.values()) for row in table.values()),
        "a stock has every metric missing",
    )
    outs = {}
    for s in syms:
        vals = [table[s][m] for m in metrics]
        outs[s] = ctx.calc("data.rerun_with_missing_preserved", {"values": vals})
        scores_bad[s] = round(float(outs[s]["mean_missing_as_zero"]), 3)
    changed = [
        s
        for s in syms
        if outs[s]["mean_shift"] is not None and abs(float(outs[s]["mean_shift"])) > 1e-9
    ]
    require(len(changed) >= 2, "too few rows with gaps")
    worst = max(changed, key=lambda s: abs(float(outs[s]["mean_shift"])))
    rank_bad = sorted(syms, key=lambda s: -scores_bad[s])[0]
    return ItemDraft(
        prompt=(
            "A screen scores each stock as the plain average of four metrics, filling a missing "
            "metric with 0. The metric table is listed (null = missing). Rerun the scores with "
            "missing values left out of the average, and give the corrected score and the "
            f"shift for {worst}."
        ),
        data={"metrics": table, "reported_score": scores_bad, "reported_top": rank_bad},
        answers=[
            pick("scores_that_change", changed, syms, describe="stocks whose score changes"),
            number(
                "corrected_score",
                outs[worst]["mean_missing_dropped"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe=f"{worst}'s score with missing values left out",
            ),
            number(
                "score_shift",
                outs[worst]["mean_shift"],
                rel_tol=0.01,
                abs_tol=0.005,
                describe=f"{worst}'s reported score minus its corrected one",
            ),
        ],
    )


@generator("DI-EX-03")
def carried_values(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(30, 60)
    price = rng.uniform(20, 300)
    series = []
    k = 0
    carried_at = sorted(rng.sample(range(5, n - 6), rng.randint(1, 2)))
    lengths = {c: rng.randint(3, 6) for c in carried_at}
    while k < n:
        if k in lengths:
            for _ in range(lengths[k]):
                series.append(round(price, 2))
                k += 1
            continue
        price *= 1 + rng.gauss(0, 0.004)
        series.append(round(price, 2))
        k += 1
    series = series[:n]
    out = ctx.calc("data.carried_value_scan", {"values": series, "min_run": 3})
    require(len(out["runs"]) >= 1, "no carried run")
    starts = [str(int(r["start_index"])) for r in out["runs"]]
    return ItemDraft(
        prompt=(
            f"A dashboard shows a stock's last price every minute ({n} snapshots, listed by "
            "index). Each is labelled fresh at page-fetch time. Find stretches of three or more "
            "identical values, which mean the source stopped updating."
        ),
        data={"price_by_minute": series},
        answers=[
            pick(
                "carried_run_starts",
                starts,
                [str(i) for i in range(n)],
                describe="index where each carried stretch starts",
            ),
            number(
                "longest_run",
                out["longest_run"],
                abs_tol=0.5,
                describe="longest stretch of identical values, in snapshots",
            ),
            number(
                "share_in_runs",
                out["share_in_runs"],
                rel_tol=0.02,
                abs_tol=0.005,
                describe="share of snapshots inside such stretches, as a decimal",
            ),
        ],
    )


_FIELDS = {
    "dividend_yield": ((0.0, 0.12), 100, "percent instead of a decimal"),
    "market_cap": ((1e8, 5e12), 1e-6, "millions instead of dollars"),
    "implied_vol": ((0.05, 3.0), 100, "vol points instead of a decimal"),
    "spread_bps": ((0.1, 500.0), 1e-4, "a decimal instead of basis points"),
}


@generator("DI-EX-04")
def unit_mismatch(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    bad = rng.choice(sorted(_FIELDS))
    fields, ranges = {}, {}
    for name, ((lo, hi), factor, _) in _FIELDS.items():
        vals = [
            round(rng.uniform(lo * 2, hi / 3), 6 if hi < 10 else 2)
            for _ in range(rng.randint(12, 25))
        ]
        if name == bad:
            vals = [round(v * factor, 6) for v in vals]
        fields[name] = vals
        ranges[name] = (lo, hi)
    out = ctx.calc("data.unit_range_scan", {"fields": fields, "expected_ranges": ranges})
    flagged = [f["field"] for f in out["fields"] if f["out_of_expected_range"] > 0]
    require(flagged == [bad], "more than one field looks off")
    return ItemDraft(
        prompt=(
            "A producer publishes four fields and a consumer expects them in the units below. "
            "Sample values from the producer are listed. Find the field whose unit does not "
            "match, and say whether the producer's numbers are too large or too small."
        ),
        data={
            "consumer_ranges": {k: list(v) for k, v in ranges.items()},
            "producer_samples": fields,
        },
        answers=[
            pick(
                "mismatched_fields",
                flagged,
                sorted(_FIELDS),
                describe="fields outside the consumer's expected range",
            ),
            flag(
                "values_too_large",
                _FIELDS[bad][1] > 1,
                describe="true if the producer's numbers are larger than the consumer expects",
            ),
        ],
    )


@generator("DI-EX-05")
def calendar(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    ny = ZoneInfo("America/New_York")
    # US DST starts the second Sunday of March and ends the first Sunday of November
    year = rng.choice([2024, 2025, 2026])
    week = rng.choice(["thanksgiving", "july4", "dst_march"])
    if week == "thanksgiving":
        nov1 = date(year, 11, 1)
        thursday = nov1 + timedelta(days=(3 - nov1.weekday()) % 7 + 21)
        holidays, early = [thursday], {(thursday + timedelta(days=1)).isoformat(): "13:00"}
        days = [thursday + timedelta(days=d) for d in range(-2, 3)]
    elif week == "july4":
        jul4 = date(year, 7, 4)
        # observed on the Friday before a Saturday, the Monday after a Sunday
        observed = {5: jul4 - timedelta(days=1), 6: jul4 + timedelta(days=1)}
        holidays = [observed.get(jul4.weekday(), jul4)]
        early = (
            {(jul4 - timedelta(days=1)).isoformat(): "13:00"}
            if jul4.weekday() in (1, 2, 3, 4)
            else {}
        )
        days = [jul4 + timedelta(days=d) for d in range(-2, 3)]
    else:
        mar1 = date(year, 3, 1)
        second_sunday = mar1 + timedelta(days=(6 - mar1.weekday()) % 7 + 7)
        holidays, early = [], {}
        days = [second_sunday + timedelta(days=d) for d in range(-3, 3)]
    if week == "dst_march":
        # Times whose verdict differs between EST (UTC-5) and EDT (UTC-4), so one fixed
        # offset for the whole week gets a trading day wrong.
        run_hour_utc, minute = rng.choice(
            [(13, 30), (13, 45), (14, 0), (14, 15), (20, 0), (20, 15), (20, 30), (20, 45)]
        )
    else:
        run_hour_utc = rng.choice([14, 15, 17, 18, 20])
        minute = rng.choice([0, 15, 30, 45])
    events = []
    for d in days:
        t = datetime(d.year, d.month, d.day, run_hour_utc, minute, tzinfo=UTC)
        events.append({"time": _iso(t), "label": d.isoformat()})
    out = ctx.calc(
        "data.calendar_replay",
        {
            "events": events,
            "expect": "regular_session",
            "holidays": [h.isoformat() for h in holidays],
            "early_closes": early,
        },
    )
    bad = sorted({i["label"] for i in out["issues"]})
    require(bool(bad), "nothing to find")
    if week == "dst_march":
        # Every fixed offset (EST or EDT all week) must misjudge at least one run.
        for hours in (5, 4):
            fixed = []
            for d in days:
                t = datetime(d.year, d.month, d.day, run_hour_utc, minute) - timedelta(hours=hours)
                hm = t.strftime("%H:%M")
                if d.weekday() >= 5 or not "09:30" <= hm < "16:00":
                    fixed.append(d.isoformat())
            require(fixed != bad, "a fixed UTC offset gives the same verdicts")
    ny_times = {
        e["label"]: datetime.fromisoformat(e["time"].replace("Z", "+00:00"))
        .astimezone(ny)
        .strftime("%H:%M")
        for e in events
    }
    return ItemDraft(
        prompt=(
            "A job that must run during the regular New York session (open from 9:30:00; "
            "closed from 16:00:00, or from the listed early-close time, so a run at exactly "
            f"the close misses it) is scheduled daily at {run_hour_utc:02d}:{minute:02d} UTC. "
            "Its runs for one week are listed with the week's holidays and early closes. Convert "
            "each run to New York time (watch daylight saving) and name the runs that would not "
            "hit an open regular session."
        ),
        data={
            "runs_utc": [e["time"] for e in events],
            "holidays": [h.isoformat() for h in holidays],
            "early_closes_new_york": early,
        },
        answers=[
            pick(
                "bad_runs",
                bad,
                [e["label"] for e in events],
                describe="run dates (New York) that miss an open regular session",
            ),
            pick(
                "runs_before_open",
                [lb for lb, t in ny_times.items() if t < "09:30" and lb in bad],
                [e["label"] for e in events],
                describe=(
                    "run dates whose New York time is before 9:30 (any day, weekends and "
                    "holidays included)"
                ),
            ),
            number(
                "outside_session",
                out["outside_session"],
                abs_tol=0.5,
                describe=(
                    "runs on trading days (early-close days included) before 9:30 or at or "
                    "after 16:00 New York time"
                ),
            ),
        ],
    )
