"""Exam generators for the machine learning and data science pack (domain 28).

Every numeric key comes from a tested calculation: purged split checks, cross-validation,
calibration tables, conditional rates and availability timing.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np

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
                describe=(
                    f"true if no training row is within {horizon} rows of a test row and the "
                    "embargo holds"
                ),
            ),
            number(
                "label_leaks",
                out["label_leaks"],
                abs_tol=0.5,
                describe=(
                    f"training rows within {horizon} rows of a test row, on either side of the "
                    "test block"
                ),
            ),
            number(
                "embargo_violations",
                out["embargo_violations"],
                abs_tol=0.5,
                describe=(
                    f"training rows inside the embargo: more than {horizon} and at most "
                    f"{horizon + embargo} rows after the last test row"
                    if embargo
                    else "training rows inside the embargo (here 0 rows long)"
                ),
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


def _fold_table(y: list[float], x: list[float], cv: dict[str, Any], walk: bool) -> list[dict]:
    """Each scored fold's test size, SSE and SST (around the fold's own mean), refitted
    exactly as ``regression.cross_validation`` does (contiguous folds of the rows given)."""
    ya, xa = np.asarray(y), np.column_stack([np.ones(len(x)), np.asarray(x)])
    edges = np.linspace(0, len(y), 6).astype(int)
    rows = []
    # The walk-forward result lists folds 2 to 5 only (fold 1 is never scored).
    for f, fold in enumerate(cv["folds"], start=1 if walk else 0):
        if fold["score"] is None:
            continue
        lo, hi = int(edges[f]), int(edges[f + 1])
        train = np.arange(0, lo) if walk else np.r_[0:lo, hi : len(y)]
        b = np.linalg.lstsq(xa[train].T @ xa[train], xa[train].T @ ya[train], rcond=None)[0]
        yt = ya[lo:hi]
        sse = float(((yt - xa[lo:hi] @ b) ** 2).sum())
        sst = float(((yt - yt.mean()) ** 2).sum())
        if abs(1 - sse / sst - float(fold["score"])) > 1e-9:
            raise ExamGenerationError("fold table disagrees with the cross-validation")
        row: dict[str, Any] = {"test_rows": hi - lo, "sse": round(sse, 4), "sst": round(sst, 4)}
        if walk:
            row = {"train_days": f"0-{lo - 1}", "test_days": f"{lo}-{hi - 1}", **row}
        rows.append(row)
    return rows


def _shuffled_cv(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(200, 320)
    # A persistent target and a persistent feature. Shuffled folds score each test row with
    # a fit that saw its neighbours on both sides in time; walk-forward folds fit only on
    # the past and are scored on later stretches whose level has moved.
    level = 0.0
    y: list[float] = []
    x: list[float] = []
    for _ in range(n):
        level = 0.97 * level + rng.gauss(0, 1)
        y.append(round(level + rng.gauss(0, 0.5), 4))
        x.append(round(level + rng.gauss(0, 3.0), 4))
    # Shuffled 5-fold: the calculation's k-fold uses contiguous folds, so run it on the rows
    # in a random order; each fold is then a random fifth of the days.
    order = list(range(n))
    rng.shuffle(order)
    ys, xs = [y[i] for i in order], [x[i] for i in order]
    base = {"model": "linear", "folds": 5}
    kfold = ctx.calc(
        "regression.cross_validation", {**base, "y": ys, "x": {"signal": xs}, "scheme": "kfold"}
    )
    wf = ctx.calc(
        "regression.cross_validation",
        {**base, "y": y, "x": {"signal": x}, "scheme": "walk_forward"},
    )
    k_s, w_s = kfold["out_of_sample_score"], wf["out_of_sample_score"]
    if k_s is None or w_s is None or not (k_s > w_s + 0.05):
        raise ExamGenerationError("draw did not show the shuffled-fold optimism")
    return ItemDraft(
        prompt=(
            f"A linear model (intercept and one signal) predicts y on a daily series of {n} "
            "days, scored out of sample twice. Shuffled 5-fold: the days are put in random "
            "order and split into 5 folds; each fold is predicted by a fit on the other four. "
            "Walk-forward: the days, in time order, are cut into 5 consecutive blocks of "
            "(nearly) equal size; each of blocks 2 to 5 is predicted by a fit on all the days "
            "before it (block 1 is only trained on). For every scored fold the data gives its "
            "size, the sum of "
            "squared prediction errors (SSE) and the total sum of squares around that fold's "
            "own mean (SST). A fold's R-squared is 1 - SSE/SST; a scheme's score is the "
            "average of its folds' R-squared weighted by fold size."
        ),
        data={
            "shuffled_kfold": _fold_table(ys, xs, kfold, walk=False),
            "walk_forward": _fold_table(y, x, wf, walk=True),
        },
        answers=[
            number(
                "kfold_score",
                k_s,
                abs_tol=0.01,
                describe="out-of-sample R-squared with shuffled 5-fold",
            ),
            number(
                "walk_forward_score",
                w_s,
                abs_tol=0.01,
                describe="out-of-sample R-squared walk-forward",
            ),
            choice(
                "optimistic_scheme",
                "shuffled_kfold",
                ["shuffled_kfold", "walk_forward"],
                describe="the score that overstates how the model would do trading forward",
            ),
        ],
    )


def _off_edge(p: float) -> float:
    """Move a 3-place probability off a bin edge (a multiple of 0.1) by 0.001, so every
    score sits inside its bin however the edge is represented in floating point."""
    return round(p + 0.001, 3) if round(p * 1000) % 100 == 0 else p


def _calibration_bins(out: dict[str, Any]) -> list[dict[str, Any]]:
    """The calculation's own bins as a table: count, mean score and positives per bin."""
    rows = []
    for r in out["rows"]:
        lo, hi, c = float(r["lower"]), float(r["upper"]), int(r["count"])
        rows.append(
            {
                "bin": f"[{lo:.1f}, {hi:.1f}{']' if hi >= 1 else ')'}",
                "count": c,
                "mean_score": round(float(r["mean_forecast"]), 4) if c else None,
                "positives": round(float(r["observed_rate"]) * c) if c else 0,
            }
        )
    return rows


def _unweighted_ece(out: dict[str, Any]) -> float:
    """The common wrong ECE: the plain mean of |mean score - observed rate| over the
    non-empty bins, ignoring how many scores each bin holds."""
    gaps = [
        abs(float(r["mean_forecast"]) - float(r["observed_rate"]))
        for r in out["rows"]
        if r["count"]
    ]
    return sum(gaps) / len(gaps)


def _high_half_gap(out: dict[str, Any]) -> float:
    """Count-weighted mean of (mean score - observed rate) over the bins from 0.5 up."""
    num = den = 0.0
    for r in out["rows"]:
        if r["count"] and float(r["lower"]) >= 0.5:
            num += float(r["count"]) * (float(r["mean_forecast"]) - float(r["observed_rate"]))
            den += float(r["count"])
    return num / den if den else 0.0


@generator("ML-EX-03")
def classifier_calibration(ctx: GenContext) -> ItemDraft:
    return retry(lambda: _classifier_calibration(ctx))


def _classifier_calibration(ctx: GenContext) -> ItemDraft:
    rng = ctx.rng
    n = rng.randint(300, 600)
    k = rng.choice([rng.uniform(0.35, 0.7), rng.uniform(1.5, 2.5)])
    scores: list[float] = []
    outcomes: list[int] = []
    for _ in range(n):
        s = min(max(rng.betavariate(2, 2), 0.01), 0.99)
        true_p = 1 / (1 + math.exp(-k * math.log(s / (1 - s))))
        scores.append(_off_edge(round(s, 3)))
        outcomes.append(1 if rng.random() < true_p else 0)
    out = ctx.calc(
        "stats.calibration_table", {"probabilities": scores, "outcomes": outcomes, "bins": 10}
    )
    gap = _high_half_gap(out)
    if abs(gap) < 0.02:
        raise ExamGenerationError("high-score bins too close to calibrated to call")
    # The direction is keyed on the count-weighted gap; most of the high-score bins must
    # miss the same way, so reading it bin by bin cannot give the other answer.
    signs = [
        float(r["mean_forecast"]) > float(r["observed_rate"])
        for r in out["rows"]
        if r["count"] and float(r["lower"]) >= 0.5
    ]
    if 2 * sum(s == (gap > 0) for s in signs) <= len(signs):
        raise ExamGenerationError("the high-score bins split on the direction")
    # The key allows 0.003 and the table gives the right ECE to about 1e-4: the plain mean
    # over the bins must miss it by more than twice that.
    if abs(_unweighted_ece(out) - float(out["expected_calibration_error"])) <= 0.006:
        raise ExamGenerationError("the unweighted ECE lands too close to the right one")
    return ItemDraft(
        prompt=(
            "A classifier's scores are about to be used as probabilities for sizing. Its "
            f"{n} held-out scores are grouped into 10 equal-width bins, [0.0, 0.1), [0.1, 0.2), "
            "..., [0.8, 0.9) and [0.9, 1.0]: each bin includes its lower edge, and the last "
            "also includes 1.0. The table gives each bin's count, mean score and number of "
            "positive outcomes. Judge the direction on the high-score half (the bins from 0.5 "
            "up)."
        ),
        data={"calibration_table": _calibration_bins(out)},
        answers=[
            number(
                "calibration_error",
                out["expected_calibration_error"],
                abs_tol=0.003,
                describe=(
                    "expected calibration error (count-weighted mean of |mean score - observed "
                    "rate| over the bins), as a decimal"
                ),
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
