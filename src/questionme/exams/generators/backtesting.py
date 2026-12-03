"""Exam generators for the backtesting pack (BT-EX-01 to BT-EX-05)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from questionme.exams import GenContext, ItemDraft, flag, generator, number, pick
from questionme.exams.generators._common import defined, require, returns_path, tickers


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


@generator("BT-EX-01")
def look_ahead(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    inputs = ["close", "quarterly_eps", "cpi_print", "short_interest"]
    leak = rng.choice(inputs[1:]) if rng.random() < 0.8 else None
    lags = {
        "quarterly_eps": rng.randint(20, 45),
        "cpi_print": rng.randint(10, 16),
        "short_interest": rng.randint(7, 11),
    }
    start = datetime(rng.randint(2015, 2022), rng.randint(1, 12), 1, tzinfo=UTC)
    uses, timeline = [], []
    for k in range(rng.randint(6, 10)):
        decision = start + timedelta(days=30 * k + rng.randint(0, 5), hours=15)
        close_at = decision.replace(hour=21)
        prev_close = close_at - timedelta(days=1)
        uses.append(
            {"input": "close", "decision_time": _iso(decision), "available_at": _iso(prev_close)}
        )
        timeline.append(
            {
                "input": "close",
                "decision_time": _iso(decision),
                "value_from": "previous session close",
                "published": _iso(prev_close),
            }
        )
        for name in inputs[1:]:
            period_end = decision - timedelta(
                days=rng.randint(1, 5) if name == leak else lags[name] + rng.randint(2, 20)
            )
            period_end = period_end.replace(hour=0)
            published = period_end + timedelta(days=lags[name])
            uses.append(
                {"input": name, "decision_time": _iso(decision), "available_at": _iso(published)}
            )
            timeline.append(
                {
                    "input": name,
                    "decision_time": _iso(decision),
                    "period_end": _iso(period_end),
                    "published": _iso(published),
                }
            )
    out = ctx.calc("backtest.availability_timing_test", {"uses": uses})
    require(list(out["leaking_inputs"]) == ([leak] if leak else []), "leak not isolated")
    answers = [
        pick(
            "leaking_inputs",
            [leak] if leak else [],
            inputs,
            describe="inputs used before they were published",
        ),
        number(
            "violations",
            out["total_violations"],
            abs_tol=0.5,
            describe="decisions that used an unpublished value",
        ),
    ]
    if leak:
        row = next(r for r in out["inputs"] if r["input"] == leak)
        answers.append(
            number(
                "max_lead_seconds",
                defined(row["max_lead_seconds"], "no lead"),
                rel_tol=0.001,
                abs_tol=60,
                describe="largest gap between the decision and publication, in seconds",
            )
        )
    return ItemDraft(
        prompt=(
            "A monthly backtest joins each input on its period end. The timeline lists, for "
            "every decision, which value each input supplied, its period end and when that value "
            "was actually published. Find any input used before it existed, count the decisions "
            "that used an unpublished value, and give that input's largest gap in seconds."
        ),
        data={"timeline": timeline},
        answers=answers,
    )


@generator("BT-EX-02")
def survivorship(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(15, 30)
    syms = tickers(rng, n)
    start, end = date(2018, 1, 1), date(2023, 12, 31)
    members, final = [], []
    for s in syms:
        r = rng.random()
        if r < 0.25:
            exit_day = start + timedelta(days=rng.randint(200, 1800))
            members.append(
                {
                    "symbol": s,
                    "start": start.isoformat(),
                    "end": exit_day.isoformat(),
                    "period_return": round(rng.uniform(-0.95, -0.3), 3),
                }
            )
        elif r < 0.35:
            join = start + timedelta(days=rng.randint(100, 1500))
            members.append(
                {
                    "symbol": s,
                    "start": join.isoformat(),
                    "period_return": round(rng.uniform(0.2, 1.5), 3),
                }
            )
            final.append(s)
        else:
            members.append(
                {
                    "symbol": s,
                    "start": start.isoformat(),
                    "period_return": round(rng.uniform(-0.3, 1.2), 3),
                }
            )
            final.append(s)
    out = ctx.calc(
        "backtest.universe_rebuild",
        {
            "membership": members,
            "study_universe": final,
            "study_start": start.isoformat(),
            "study_end": end.isoformat(),
        },
    )
    require(int(out["missing_that_exited"]) >= 2, "too few delistings")
    bias = defined(out["return_bias"], "no bias")
    return ItemDraft(
        prompt=(
            f"A study of 2018 to 2023 used today's index members ({len(final)} names). The "
            "membership history lists every name that was in the index during the window, with "
            "entry and exit dates and its return while a member (delisting returns included). "
            "Rebuild the point-in-time universe (every name that was a member at any time in "
            "the window, with the return it earned while a member) and compare it with the "
            "study's."
        ),
        data={"membership": members, "study_universe": final},
        answers=[
            pick(
                "missing_from_study",
                list(out["missing_from_study"]),
                syms,
                describe="start-date members the study left out",
            ),
            pick(
                "not_members_at_start",
                list(out["not_members_at_start"]),
                syms,
                describe="study names that were not members at the start",
            ),
            number(
                "return_bias",
                bias,
                rel_tol=0.02,
                abs_tol=0.002,
                describe=(
                    "study mean return minus the point-in-time universe's mean return, as a decimal"
                ),
            ),
        ],
    )


@generator("BT-EX-03")
def holdout(ctx: GenContext) -> ItemDraft:
    rng, nrng = ctx.rng, ctx.np_rng
    t = rng.choice([240, 320, 400])
    n_cfg = rng.randint(6, 16)
    edge = rng.random() < 0.5
    rets = nrng.normal(0.0, 0.01, (t, n_cfg))
    if edge:
        rets[:, 0] += 0.0012
    mat = [[round(float(v), 6) for v in row] for row in rets]
    pbo = ctx.calc(
        "backtest.probability_of_backtest_overfitting",
        {"returns": mat, "partitions": 10, "metric": "sharpe"},
    )
    p = float(pbo["probability_of_overfitting"])
    require(abs(p - 0.5) > 0.1, "PBO too close to a coin flip")
    horizon = rng.choice([5, 10, 20])
    split = rng.randint(t // 2, 3 * t // 4)
    test_len = rng.randint(40, 80)
    if rng.random() < 0.35:
        purge, embargo = horizon + 1, 2 * horizon + 1
    else:
        purge = rng.choice([0, horizon // 2, horizon + 1])
        embargo = rng.choice([0, horizon + 1])
    train = list(range(0, split - purge)) + list(range(split + test_len + embargo, t))
    test = list(range(split, split + test_len))
    chk = ctx.calc(
        "backtest.purged_split_check",
        {
            "train_indices": train,
            "test_indices": test,
            "label_horizon": horizon,
            "embargo": horizon,
        },
    )
    return ItemDraft(
        prompt=(
            f"A parameter grid of {n_cfg} settings was backtested over {t} days (daily returns, "
            f"one column per setting). Labels look {horizon} days ahead. The holdout is days "
            f"{split} to {split + test_len - 1}; training uses every other day except "
            f"{purge} days before the holdout and {embargo} days after it. Using "
            "combinatorially symmetric cross-validation with 10 blocks and the Sharpe ratio, "
            "estimate the probability of backtest overfitting, and check the split for label "
            f"leaks: day i's label spans days i to i+{horizon}, so a training day within "
            f"{horizon} days of a holdout day leaks, and a further {horizon}-day embargo applies "
            "after the holdout."
        ),
        data={"returns": mat},
        answers=[
            number(
                "probability_of_overfitting",
                pbo["probability_of_overfitting"],
                rel_tol=0.05,
                abs_tol=0.03,
                describe="PBO, 0 to 1",
            ),
            flag(
                "best_setting_holds_up",
                p < 0.5,
                describe="true if the in-sample best tends to stay above median out of sample",
            ),
            number(
                "label_leaks",
                chk["label_leaks"],
                abs_tol=0.5,
                describe="training days within the label horizon of a holdout day",
            ),
            flag(
                "split_clean",
                bool(chk["clean"]),
                describe="true if no training day leaks or breaks the embargo",
            ),
        ],
    )


@generator("BT-EX-04")
def alpha_vs_beta(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(250, 750)
    names = ["market", "size", "momentum"]
    f = {nm: returns_path(rng, n, rng.uniform(0.004, 0.012), places=5) for nm in names}
    loads = {
        "market": rng.uniform(0.6, 1.4),
        "size": rng.uniform(-0.5, 0.6),
        "momentum": rng.uniform(-0.3, 0.8),
    }
    alpha = rng.choice([0.0, rng.uniform(0.0004, 0.0012)])
    noise = rng.uniform(0.003, 0.008)
    r = [
        round(alpha + sum(loads[nm] * f[nm][t] for nm in names) + rng.gauss(0, noise), 5)
        for t in range(n)
    ]
    out = ctx.calc(
        "regression.factor_regression", {"returns": r, "factors": f, "errors": "newey_west"}
    )
    at = defined(out["alpha_t"], "no t")
    require(abs(abs(float(at)) - 1.96) > 0.3, "alpha t too close to the cut-off")
    mkt = next(c for c in out["loadings"] if c["name"] == "market")
    raw = sum(r) / n * 252
    return ItemDraft(
        prompt=(
            f"A strategy earned {raw * 100:.1f}% a year over {n} days and is sold as alpha. Its "
            "daily excess returns and three factor return series are listed. Regress with an "
            "intercept and Newey-West errors (default lags); annualise with 252 days."
        ),
        data={"strategy": r, **f},
        answers=[
            number(
                "market_loading",
                mkt["estimate"],
                rel_tol=0.02,
                abs_tol=0.01,
                describe="loading on the market factor",
            ),
            number(
                "alpha_annualised",
                out["alpha_annualised"],
                rel_tol=0.05,
                abs_tol=0.005,
                describe="intercept times 252, as a decimal",
            ),
            flag(
                "alpha_significant",
                abs(float(at)) > 1.96,
                describe="true if |alpha t| exceeds 1.96",
            ),
        ],
    )


@generator("BT-EX-05")
def calm_premium(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    spot = round(rng.uniform(50, 300), 2)
    vol = round(rng.uniform(0.15, 0.3), 2)
    t = 30 / 365
    k = round(spot * rng.uniform(0.88, 0.96))
    p = ctx.calc(
        "options.black_scholes",
        {
            "spot": spot,
            "strike": k,
            "time_to_expiry": t,
            "rate": 0.04,
            "vol": vol,
            "option_type": "put",
        },
    )
    qty = -rng.randint(2, 10)
    legs = [
        {
            "kind": "put",
            "quantity": qty,
            "strike": k,
            "time_to_expiry": t,
            "vol": vol,
            "entry_price": round(float(p["price"]), 2),
        }
    ]
    record = [
        round(-qty * 100 * float(p["price"]) * rng.uniform(0.6, 1.0), 2)
        for _ in range(rng.randint(18, 36))
    ]
    path = []
    for _ in range(rng.randint(3, 6)):
        path.append(
            {
                "underlying_return": round(rng.uniform(-0.08, -0.02), 4),
                "vol_change": round(rng.uniform(0.03, 0.12), 3),
                "days": 1,
            }
        )
    out = ctx.calc(
        "risk.stress_replay",
        {"spot": spot, "legs": legs, "path": path, "rate": 0.04, "premium_record": record},
    )
    worst = float(out["worst_pnl"])
    require(abs(-worst - sum(record)) > 0.04 * abs(worst), "stress loss too close to the record")
    return ItemDraft(
        prompt=(
            f"A strategy sells {-qty} one-month puts struck at {k} on a stock at {spot} (IV "
            f"{vol}) each month. Its record of {len(record)} trades has no losing month, and the "
            "pitch calls it steady income. Replay the stress path listed through today's "
            "position (Black-Scholes marks, rate 4%, 100 shares per contract)."
        ),
        data={"calm_trade_pnl": record, "stress_path": path, "legs": legs},
        answers=[
            number(
                "worst_pnl",
                out["worst_pnl"],
                rel_tol=0.02,
                abs_tol=5,
                describe="worst marked P/L along the path",
            ),
            flag(
                "stress_wipes_out_record",
                -worst > sum(record),
                describe="true if the stress loss exceeds the whole record's profit",
            ),
        ],
    )
