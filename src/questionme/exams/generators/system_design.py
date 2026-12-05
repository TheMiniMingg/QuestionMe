"""Exam generators for the system design and architecture pack (domain 21).

Each item is a small generated system. The answer keys come from code: graph searches,
signed-loop products and an idempotence test run through the calculation registry.
"""

from __future__ import annotations

from questionme.exams import (
    GenContext,
    ItemDraft,
    choice,
    generator,
    pick,
)
from questionme.exams.generators._common import require

_FEEDS = ["quotes_feed", "chain_feed", "news_feed", "filings_feed", "rates_feed", "fills_feed"]
_JOBS = ["fetch_job", "score_job", "rank_job", "publish_job", "notify_job"]
_HOSTS = ["host_a", "host_b", "host_c"]
_CREDS = ["data_key", "broker_token", "mail_token"]


def _stops_output(output: str, needs: dict[str, list[list[list[str]]]], removed: str) -> bool:
    """True if removing ``removed`` leaves some requirement of ``output`` with no provider."""
    return any(all(removed in alt for alt in alts) for alts in needs[output])


@generator("SD-EX-01")
def single_points(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    components = rng.sample(_FEEDS, 3) + rng.sample(_JOBS, 2) + rng.sample(_HOSTS, 2)
    components += [rng.choice(_CREDS)]
    outputs = ["picks_page", "morning_digest", "risk_alert"]
    critical = sorted(rng.sample(outputs, 2))
    needs: dict[str, list[list[list[str]]]] = {}
    for out in outputs:
        reqs: list[list[list[str]]] = []
        for _ in range(rng.randint(2, 3)):
            # A requirement is met by any one of its alternatives; an alternative may need
            # several components at once (a job on a host).
            n_alts = rng.choice([1, 1, 2])
            alts: list[list[str]] = []
            for _ in range(n_alts):
                size = rng.choice([1, 2])
                alt = sorted(rng.sample(components, size))
                if alt not in alts:  # no "host_a OR host_a"
                    alts.append(alt)
            alts.sort()
            if alts not in reqs:  # no requirement listed twice
                reqs.append(alts)
        needs[out] = reqs
    spof = sorted(c for c in components if any(_stops_output(o, needs, c) for o in critical))
    described = {
        out: [" OR ".join(" + ".join(alt) for alt in alts) for alts in reqs]
        for out, reqs in needs.items()
    }
    return ItemDraft(
        prompt=(
            "A system produces three outputs. Each output needs every one of its listed "
            "requirements; a requirement is met by any one of its alternatives "
            "(separated by OR), and an alternative needs all of its components "
            "(joined by +). The critical outputs are listed. A component is a single "
            "point of failure if its failure alone stops a critical output."
        ),
        data={"requirements": described, "critical_outputs": critical, "components": components},
        answers=[
            pick(
                "single_points_of_failure",
                spof,
                components,
                describe="every component whose failure alone stops at least one critical output",
            )
        ],
    )


@generator("SD-EX-02")
def shared_dependency(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    engines = ["momentum", "earnings", "options", "breakout", "macro"][: rng.randint(3, 5)]
    pool = [
        "price_cache",
        "iv_helper",
        "calendar_util",
        "universe_list",
        "fx_rates",
        "sector_map",
        "vol_surface",
        "news_index",
        "holiday_table",
        "score_weights",
    ]
    rng.shuffle(pool)
    hidden = pool.pop()
    declared_shared = pool.pop()
    deps: dict[str, list[str]] = {}
    for e in engines:
        deps[e] = sorted(rng.sample(pool, 2))  # items used by one engine, mostly
    users_hidden = sorted(rng.sample(engines, rng.randint(2, len(engines))))
    users_declared = sorted(rng.sample(engines, 2))
    for e in users_hidden:
        deps[e].append(hidden)
    for e in users_declared:
        if declared_shared not in deps[e]:
            deps[e].append(declared_shared)
    # Recompute the truth from the generated lists, so accidental overlaps count too.
    users: dict[str, set[str]] = {}
    for e, items in deps.items():
        for it in items:
            users.setdefault(it, set()).add(e)
    undeclared = sorted(it for it, us in users.items() if len(us) >= 2 and it != declared_shared)
    options = sorted(users)
    return ItemDraft(
        prompt=(
            "Several engines are meant to be independent. Each lists what it reads or "
            "imports. The architecture notes declare one shared item; every other item "
            "should belong to a single engine."
        ),
        data={
            "engine_dependencies": {e: sorted(v) for e, v in deps.items()},
            "declared_shared": [declared_shared],
        },
        answers=[
            pick(
                "undeclared_shared",
                undeclared,
                options,
                describe="every item used by two or more engines that is not declared as shared",
            ),
            pick(
                "engines_using_planted_item",
                sorted(users[hidden]),
                engines,
                describe=f"every engine that uses {hidden}",
            ),
        ],
    )


@generator("SD-EX-03")
def loop_polarity(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    loops: dict[str, list[dict[str, object]]] = {}
    polarity: dict[str, str] = {}
    settles: dict[str, bool] = {}
    names = ["L1", "L2", "L3"]
    for name in names:
        links = []
        sign = 1
        gain = 1.0
        for _ in range(rng.randint(2, 4)):
            s = rng.choice([1, -1])
            g = round(rng.uniform(0.4, 1.6), 2)
            links.append({"sign": "+" if s > 0 else "-", "strength": g})
            sign *= s
            gain *= g
        loops[name] = links
        polarity[name] = "reinforcing" if sign > 0 else "balancing"
        # A linear loop x_{t+1} = (sign * gain) x_t settles after a shock iff |gain| < 1.
        require(abs(gain - 1.0) > 0.03, "loop gain clearly above or below 1")
        settles[name] = gain < 1.0
    return ItemDraft(
        prompt=(
            "Each feedback loop is a cycle of links. A '+' link means more of the cause gives "
            "more of the effect; '-' means less. Strength multiplies the change passed on. "
            "Treat each loop as linear: after one trip round the loop a shock is multiplied "
            "by the product of the signed strengths."
        ),
        data={"loops": loops},
        answers=[
            *[
                choice(
                    f"polarity_{n.lower()}",
                    polarity[n],
                    ["reinforcing", "balancing"],
                    describe=f"polarity of loop {n}",
                )
                for n in names
            ],
            pick(
                "loops_that_settle",
                [n for n in names if settles[n]],
                names,
                describe="every loop where a one-off shock dies away",
            ),
        ],
    )


# Write behaviours for SD-EX-04: (description, table key or None to append, safe on rerun).
_WRITES: dict[str, tuple[str, tuple[str, ...] | None]] = {
    "upsert_ticker_period": (
        "upserts one row per ticker, keyed by (ticker, period)",
        (
            "ticker",
            "period",
        ),
    ),
    "insert_skip_existing": (
        "inserts one row per ticker unless a row for (ticker, period) already exists",
        ("ticker", "period"),
    ),
    "plain_insert": ("appends one row per ticker on every run, with no key", None),
    "upsert_run_ticker": (
        "upserts one row per ticker, keyed by (run_id, ticker); each run gets a new run_id",
        ("run_id", "ticker"),
    ),
}


def _write(table: list[dict[str, object]], rows: list[dict[str, object]], mode: str) -> None:
    """Apply one run's rows to the stored table the way ``mode`` writes them."""
    key = _WRITES[mode][1]
    for r in rows:
        if key is None:
            table.append(dict(r))
            continue
        hit = next((i for i, t in enumerate(table) if all(t[k] == r[k] for k in key)), None)
        if hit is None:
            table.append(dict(r))
        elif mode == "upsert_ticker_period" or mode == "upsert_run_ticker":
            table[hit] = dict(r)


@generator("SD-EX-04")
def repeat_unsafe(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    tickers = rng.sample(["AB1", "CD2", "EF3", "GH4", "JK5", "LM6", "NP7"], 4)
    actions = ["write_scores", "record_alerts", "store_snapshot", "log_orders"]
    period = f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
    modes = {a: rng.choice(list(_WRITES)) for a in actions}
    described = {a: _WRITES[m][0] for a, m in modes.items()}
    unsafe: list[str] = []
    for a in actions:
        rows = [
            {"ticker": t, "period": period, "value": round(rng.uniform(1, 100), 2)} for t in tickers
        ]
        table: list[dict[str, object]] = []
        _write(table, [{**r, "run_id": "run-1"} for r in rows], modes[a])
        after_first = [dict(r) for r in table]
        # The catch-up recomputes the same values for the same period under a new run id.
        _write(table, [{**r, "run_id": "run-2"} for r in rows], modes[a])
        strip = [{k: v for k, v in r.items() if k != "run_id"} for r in table]
        first = [{k: v for k, v in r.items() if k != "run_id"} for r in after_first]
        out = ctx.calc(
            "data.idempotence_test",
            {
                "first_run": first,
                "second_run": strip,
                "key_fields": ["ticker", "period"],
                "value_field": "value",
            },
        )
        if not out["idempotent"]:
            unsafe.append(a)
    return ItemDraft(
        prompt=(
            "A scheduled job runs four actions, each writing one row per ticker for the "
            "period. After the laptop wakes from sleep, the scheduler's catch-up re-runs the "
            "whole job for the same period, recomputing the same values. Each action's write "
            "behaviour is described."
        ),
        data={"actions": described, "tickers": tickers, "period": period},
        answers=[
            pick(
                "unsafe_actions",
                unsafe,
                actions,
                describe="every action whose second run changes the stored result",
            ),
        ],
    )


@generator("SD-EX-05")
def clock_skew(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    # Work in whole hundredths of a second so the boundary test is exact.
    skew_c = rng.randint(20, 250)
    pairs: dict[str, dict[str, float]] = {}
    uncertain: list[str] = []
    for i in range(6):
        name = f"P{i + 1}"
        quote_c = rng.randint(0, 6000)
        gap_c = rng.choice([-1, 1]) * rng.randint(0, 2 * skew_c + 100)
        if rng.random() < 0.15:
            gap_c = rng.choice([-1, 1]) * skew_c  # exactly at the bound: still uncertain
        signal_c = quote_c + gap_c
        pairs[name] = {"quote_time_s": quote_c / 100, "signal_time_s": signal_c / 100}
        if abs(signal_c - quote_c) <= skew_c:
            uncertain.append(name)
    skew = skew_c / 100
    names = list(pairs)
    return ItemDraft(
        prompt=(
            f"Quote times come from the data provider's clock and signal times from the "
            f"engine's clock. The two clocks can differ by up to {skew} seconds in either "
            f"direction. The rule only acts on a signal if its quote came first."
        ),
        data={"pairs": pairs, "max_clock_skew_seconds": skew},
        answers=[
            pick(
                "order_uncertain",
                uncertain,
                names,
                describe="every pair whose order cannot be known given the skew (bound included)",
            ),
        ],
    )
