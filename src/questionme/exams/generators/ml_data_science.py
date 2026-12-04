"""Exam generators for the machine learning and data science pack (domain 28).

Every numeric key comes from a tested calculation: purged split checks, cross-validation,
calibration tables, conditional rates and availability timing.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

from questionme.exams import (
    ExamGenerationError,
    GenContext,
    ItemDraft,
    choice,
    flag,
    generator,
    number,
)

from ._shared import calibration_direction, retry


@generator("ML-EX-01")
def leaky_split(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(120, 300)
    horizon = rng.randint(2, 10)
    test_start = rng.randint(n // 4, n // 2)
    test_len = rng.randint(n // 8, n // 4)
    test = list(range(test_start, test_start + test_len))
    embargo = rng.choice([0, horizon])
    mode = rng.choice(["full", "none", "before_only"])
    test_end = test_start + test_len - 1
    if mode == "full":
        before = list(range(0, max(0, test_start - horizon)))
        after = list(range(test_end + horizon + 1 + embargo, n))
    elif mode == "before_only":
        before = list(range(0, max(0, test_start - horizon)))
        after = list(range(test_end + 1, n))
    else:
        before = list(range(0, test_start))
        after = list(range(test_end + 1, n))
    train = before + after
    out = ctx.calc(
        "backtest.purged_split_check",
        {
            "train_indices": train,
            "test_indices": test,
            "label_horizon": horizon,
            "embargo": embargo,
        },
    )
    return ItemDraft(
        prompt=(
            f"Rows are daily observations 0..{n - 1}. Each row's label covers that row and the "
            f"next {horizon} rows, so two rows' labels overlap when the rows are {horizon} or "
            f"fewer apart. After purging, the team also wants an embargo: no training row in the "
            f"{embargo} rows that follow the purged zone after the test block."
        ),
        data={"test_rows": [test[0], test[-1]], "train_row_ranges": _ranges(train)},
        answers=[
            flag(
                "clean",
                bool(out["clean"]),
                describe="true if no training label overlaps the test block and the embargo holds",
            ),
            number(
                "label_leaks",
                out["label_leaks"],
                abs_tol=0.5,
                describe="training rows whose label window overlaps the test block",
            ),
            number(
                "embargo_violations",
                out["embargo_violations"],
                abs_tol=0.5,
                describe="training rows inside the embargo after the test block",
            ),
        ],
    )


def _ranges(idx: list[int]) -> list[list[int]]:
    out: list[list[int]] = []
    for i in idx:
        if out and i == out[-1][1] + 1:
            out[-1][1] = i
        else:
            out.append([i, i])
    return out


@generator("ML-EX-02")
def shuffled_cv(ctx: GenContext) -> ItemDraft:
    return retry(lambda: _shuffled_cv(ctx))


def _shuffled_cv(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(200, 320)
    # A persistent target and a persistent feature that only tracks its own recent level:
    # shuffled folds see neighbours of each test row, walk-forward folds do not.
    level = 0.0
    y: list[float] = []
    x: list[float] = []
    for _ in range(n):
        level = 0.97 * level + rng.gauss(0, 1)
        y.append(round(level + rng.gauss(0, 0.5), 4))
        x.append(round(level + rng.gauss(0, 3.0), 4))
    common = {"y": y, "x": {"signal": x}, "model": "linear", "folds": 5}
    kfold = ctx.calc("regression.cross_validation", {**common, "scheme": "kfold"})
    wf = ctx.calc("regression.cross_validation", {**common, "scheme": "walk_forward"})
    k_s, w_s = kfold["out_of_sample_score"], wf["out_of_sample_score"]
    if k_s is None or w_s is None or not (k_s > w_s):
        raise ExamGenerationError("draw did not show the shuffled-fold optimism")
    return ItemDraft(
        prompt=(
            "A linear model predicts y from one signal on a daily series. Score it out of "
            "sample with 5-fold cross-validation twice: plain k-fold, and walk-forward."
        ),
        data={"y": y, "signal": x},
        answers=[
            number(
                "kfold_score",
                k_s,
                abs_tol=0.02,
                describe=f"out-of-sample {kfold['metric']} with k-fold",
            ),
            number(
                "walk_forward_score",
                w_s,
                abs_tol=0.02,
                describe=f"out-of-sample {wf['metric']} walk-forward",
            ),
        ],
    )


@generator("ML-EX-03")
def classifier_calibration(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(300, 600)
    k = rng.choice([rng.uniform(0.35, 0.7), rng.uniform(1.5, 2.5)])
    scores: list[float] = []
    outcomes: list[int] = []
    for _ in range(n):
        s = min(max(rng.betavariate(2, 2), 0.01), 0.99)
        true_p = 1 / (1 + math.exp(-k * math.log(s / (1 - s))))
        scores.append(round(s, 3))
        outcomes.append(1 if rng.random() < true_p else 0)
    out = ctx.calc(
        "stats.calibration_table", {"probabilities": scores, "outcomes": outcomes, "bins": 10}
    )
    return ItemDraft(
        prompt=(
            "A classifier's scores are about to be used as probabilities for sizing. Here are "
            "held-out scores and outcomes. Use 10 equal-width bins. Judge the direction on the "
            "high-score half (scores of 0.5 and above)."
        ),
        data={"scores": scores, "outcomes": outcomes},
        answers=[
            number(
                "calibration_error",
                out["expected_calibration_error"],
                abs_tol=0.01,
                describe="expected calibration error, as a decimal",
            ),
            choice(
                "direction",
                calibration_direction(out["rows"], above=0.5),
                ["overconfident", "underconfident"],
                describe="whether high scores overstate or understate the observed rate",
            ),
        ],
    )


@generator("ML-EX-04")
def rare_event(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(2000, 6000)
    rate = rng.uniform(0.01, 0.06)
    events = int(n * rate)
    recall = rng.uniform(0.2, 0.7)
    tp = max(2, int(events * recall))
    fn = events - tp
    # Lift of 1 means flags carry no information; higher lifts mean real skill.
    lift = rng.choice([1.0, 1.0, 2.0, 4.0, 8.0])
    precision = min(0.9, (events / n) * lift)
    fp = max(1, round(tp * (1 - precision) / precision))
    tn = n - tp - fn - fp
    out = ctx.calc(
        "stats.conditional_vs_base_rate",
        {"both": tp, "condition_only": fp, "outcome_only": fn, "neither": tn},
    )
    lo, diff = out["difference_lower"], out["difference"]
    if lo is not None and diff is not None and abs(lo) < 0.15 * (diff - lo):
        # Within about 0.3 standard errors of zero, the interval method chosen
        # (Wald, Newcombe, exact) decides the flag; keep draws where it does not.
        raise ExamGenerationError("interval bound too close to zero")
    return ItemDraft(
        prompt=(
            "A model flags days before a large move. Its confusion matrix on held-out days is "
            f"shown. The team reports {((tp + tn) / n):.1%} accuracy. 'Flagged' is the "
            "condition and 'large move' is the outcome."
        ),
        data={
            "flagged_and_moved": tp,
            "flagged_no_move": fp,
            "missed_moves": fn,
            "quiet_days_not_flagged": tn,
        },
        answers=[
            number(
                "base_rate",
                out["base_rate"],
                abs_tol=0.002,
                describe="share of days with a large move, as a decimal",
            ),
            number(
                "precision",
                out["conditional_rate"],
                abs_tol=0.005,
                describe="share of flagged days that had a large move, as a decimal",
            ),
            flag(
                "beats_base_rate",
                bool(out["difference_lower"] is not None and out["difference_lower"] > 0),
                describe=(
                    "true if flagged days move more often than unflagged days (lower end of "
                    "the 95% normal-approximation interval for the difference above 0)"
                ),
            ),
        ],
    )


@generator("ML-EX-05")
def leaking_feature(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    base = datetime(2026, rng.randint(1, 10), rng.randint(1, 28), 14, 30, tzinfo=UTC)
    features = {
        "close_price": rng.randint(0, 5),
        "options_volume": rng.randint(10, 60),
        "analyst_revisions": rng.randint(60, 600),
        "short_interest": rng.randint(600, 3000),
        "news_sentiment": rng.randint(1, 30),
    }
    leak = rng.choice([k for k, v in features.items() if v >= 10])
    days = 5
    uses = []
    shown = {}
    for name, lag_min in features.items():
        # Each input describes the period ending at decision time minus a buffer.
        buffer_min = rng.randint(lag_min + 5, lag_min + 120)
        if name == leak:
            buffer_min = rng.randint(0, max(0, lag_min - 5))
        shown[name] = {
            "publication_lag_minutes": lag_min,
            "period_ends_minutes_before_decision": buffer_min,
        }
        for d in range(days):
            decision = base + timedelta(days=d)
            period_end = decision - timedelta(minutes=buffer_min)
            uses.append(
                {
                    "input": name,
                    "decision_time": decision.isoformat(),
                    "period_end": period_end.isoformat(),
                }
            )
    lags = {k: v * 60.0 for k, v in features.items()}
    out = ctx.calc(
        "backtest.availability_timing_test", {"uses": uses, "publication_lag_seconds": lags}
    )
    leaking = list(out["leaking_inputs"])
    if len(leaking) != 1:
        raise ExamGenerationError("expected exactly one leaking input")
    row = next(r for r in out["inputs"] if r["input"] == leaking[0])
    return ItemDraft(
        prompt=(
            "A model decides at the same time each day. For each input, the data covers a "
            "period that ends some minutes before the decision and is published a fixed number "
            "of minutes after its period ends."
        ),
        data={"inputs": shown, "decision_days": days},
        answers=[
            choice(
                "leaking_input",
                str(leaking[0]),
                list(features),
                describe="the input that is not yet published when the decision is made",
            ),
            number(
                "max_lead_seconds",
                row["max_lead_seconds"],
                abs_tol=1.0,
                describe="how many seconds before its publication the input is used, at most",
            ),
        ],
    )
