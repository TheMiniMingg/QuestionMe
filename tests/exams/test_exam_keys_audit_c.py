"""Exam keys and prompts fixed by audit C (backtesting, data integrity, ML, model risk,
market regimes, AI engineering).

Each test recomputes the key from what the prompt shows, with code independent of the
calculation it came from, so a prompt that drifts from its key fails here.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, time, timedelta
from itertools import combinations, pairwise
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner


def _drafts(pack_id: str, family_id: str, seeds: range) -> list[tuple[ItemDraft, GenContext]]:
    (pack,) = [p for p in load_packs(builtin_pack_dirs()) if p.id == pack_id]
    fam = next(f for f in pack.exam_spec.families if f.id == family_id)
    gen = registered_generators()[family_id]
    runner = InProcessRunner()
    out = []
    for seed in seeds:
        ctx = GenContext(family=fam, seed=seed, runner=runner)
        try:
            out.append((gen(ctx), ctx))
        except ExamGenerationError:
            continue  # a rejected draw: the real build retries with a new seed
    assert out
    return out


def _key(draft: ItemDraft, name: str) -> Any:
    return next(a.value for a in draft.answers if a.name == name)


def _passes(draft: ItemDraft, name: str, got: float) -> bool:
    a = next(a for a in draft.answers if a.name == name)
    return math.isclose(got, float(a.value), rel_tol=a.rel_tol or 0.0, abs_tol=a.abs_tol or 0.0)


def _describe(draft: ItemDraft, name: str) -> str:
    return next(a.describe for a in draft.answers if a.name == name)


def _ncdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _bs(spot: float, strike: float, t: float, vol: float, kind: str) -> float:
    d1 = (math.log(spot / strike) + (0.04 + vol * vol / 2) * t) / (vol * math.sqrt(t))
    d2 = d1 - vol * math.sqrt(t)
    call = spot * _ncdf(d1) - strike * math.exp(-0.04 * t) * _ncdf(d2)
    return call if kind == "call" else call - spot + strike * math.exp(-0.04 * t)


def test_pbo_follows_from_the_sharpe_table_and_the_holdout_fits_the_data() -> None:
    """BT-EX-03 asked for CSCV over 252 splits of a 240-400 row matrix, left the median
    rule unstated, and could place the holdout past the last day."""
    for draft, _ in _drafts("backtesting", "BT-EX-03", range(8)):
        d: Any = draft.data
        pairs = d["sharpe_by_half"]
        n = len(pairs[0]["half_a"]["sharpe"])
        overfit = 0
        for pair in pairs:
            for ins, oos in (("half_a", "half_b"), ("half_b", "half_a")):
                s_in, s_out = pair[ins]["sharpe"], pair[oos]["sharpe"]
                best = max(range(n), key=s_in.__getitem__)
                rank = sorted(s_out).index(s_out[best]) + 1
                overfit += rank <= (n + 1) / 2
        assert len(pairs) * 2 == 20
        assert _passes(draft, "probability_of_overfitting", overfit / 20)
        assert "exactly at the median also counts as overfit" in draft.prompt
        m = re.search(r"over (\d+) days .* holdout is days (\d+) to (\d+);", draft.prompt)
        assert m is not None
        days, _, end = map(int, m.groups())
        assert end < days - 1


def test_factor_fit_follows_from_the_moments_shown() -> None:
    """BT-EX-04 asked for a 3-factor Newey-West regression on 250-750 raw rows."""
    for draft, _ in _drafts("backtesting", "BT-EX-04", range(6)):
        d: Any = draft.data
        fs = ["market", "size", "momentum"]
        cov = np.array([[d["covariance"][a][b] for b in fs] for a in fs])
        cy = np.array([d["covariance"][a]["strategy"] for a in fs])
        b = np.linalg.solve(cov, cy)
        alpha = d["means"]["strategy"] - float(b @ np.array([d["means"][k] for k in fs]))
        assert _passes(draft, "market_loading", float(b[0]))
        assert _passes(draft, "alpha_annualised", alpha * 252)
        t = alpha / d["intercept_newey_west_std_error"]
        assert _key(draft, "alpha_significant") is (abs(t) > 1.96)
        lags = math.floor(4 * (d["days"] / 100) ** (2 / 9))
        assert f"uses {lags} lags" in draft.prompt


def test_stress_replay_adds_vol_points() -> None:
    """BT-EX-05 never said vol changes were absolute points added to the implied vol."""
    for draft, _ in _drafts("backtesting", "BT-EX-05", range(6)):
        assert "absolute volatility points" in draft.prompt
        d: Any = draft.data
        leg = d["legs"][0]
        m = re.search(r"on a stock at ([\d.]+)", draft.prompt)
        assert m is not None
        spot, vol, left, worst = float(m.group(1)), leg["vol"], leg["time_to_expiry"], 0.0
        for step in d["stress_path"]:
            spot *= 1 + step["underlying_return"]
            vol += step["vol_change"]
            left -= step["days"] / 365
            mark = _bs(spot, leg["strike"], left, vol, "put")
            worst = min(worst, (mark - leg["entry_price"]) * leg["quantity"] * 100)
        assert _passes(draft, "worst_pnl", worst)


def test_session_close_is_exclusive() -> None:
    """DI-EX-05 counted a run at exactly 16:00 (13:00 on early closes) as missed without
    saying the session is closed at that instant."""
    ny = ZoneInfo("America/New_York")
    for draft, _ in _drafts("data_integrity", "DI-EX-05", range(12)):
        assert "a run at exactly the close misses it" in draft.prompt
        d: Any = draft.data
        bad = []
        for run in d["runs_utc"]:
            t = datetime.fromisoformat(run.replace("Z", "+00:00")).astimezone(ny)
            day = t.date().isoformat()
            close = time.fromisoformat(d["early_closes_new_york"].get(day, "16:00"))
            closed = t.weekday() >= 5 or day in d["holidays"]
            if closed or t.time() < time(9, 30) or t.time() >= close:
                bad.append(day)
        assert sorted(bad) == sorted(_key(draft, "bad_runs"))


def test_missing_metric_rows_always_keep_one_value() -> None:
    """DI-EX-02 could draw a stock with all four metrics missing (no corrected score)."""
    for draft, _ in _drafts("data_integrity", "DI-EX-02", range(30)):
        d: Any = draft.data
        assert all(any(v is not None for v in row.values()) for row in d["metrics"].values())


def test_label_leaks_count_both_sides_of_the_test_block() -> None:
    """ML-EX-01 described leaks as rows whose label overlaps the test block, but the key
    counts training rows within the horizon on either side."""
    for draft, _ in _drafts("ml_data_science", "ML-EX-01", range(10)):
        m = re.search(r"next (\d+) rows", draft.prompt)
        assert m is not None
        h = int(m.group(1))
        d: Any = draft.data
        t0, t1 = d["test_rows"]
        train = [i for a, b in d["train_row_ranges"] for i in range(a, b + 1)]
        leaks = sum(1 for i in train if 0 < t0 - i <= h or 0 < i - t1 <= h)
        assert _passes(draft, "label_leaks", leaks)
        assert "either side" in _describe(draft, "label_leaks")


def test_cross_validation_scores_follow_from_the_fold_tables() -> None:
    """ML-EX-02 never said how folds were laid out or how R-squared was averaged, and asked
    for ten regressions on 200-320 rows."""
    for draft, _ in _drafts("ml_data_science", "ML-EX-02", range(6)):
        d: Any = draft.data
        for scheme, key in (
            ("shuffled_kfold", "kfold_score"),
            ("walk_forward", "walk_forward_score"),
        ):
            rows = d[scheme]
            r2 = sum(r["test_rows"] * (1 - r["sse"] / r["sst"]) for r in rows)
            assert _passes(draft, key, r2 / sum(r["test_rows"] for r in rows))
        assert len(d["shuffled_kfold"]) == 5
        assert len(d["walk_forward"]) == 4
        for row in d["walk_forward"]:
            first_test = int(row["test_days"].split("-")[0])
            assert row["train_days"] == f"0-{first_test - 1}"
        assert _key(draft, "kfold_score") > _key(draft, "walk_forward_score")


def _table_ece(rows: list[dict[str, Any]], mean: str, hits: str) -> float:
    total = sum(r["count"] for r in rows)
    return sum(abs(r[mean] * r["count"] - r[hits]) for r in rows if r["count"]) / total


def _decimal_bin_counts(probs: list[float], width: int, bins: int) -> list[int]:
    out = [0] * bins
    for p in probs:
        out[min(round(p * 1000) // width, bins - 1)] += 1
    return out


def test_calibration_tables_give_the_ece() -> None:
    """ML-EX-03 and MO-EX-04 asked for ECE over 300-600 raw scores; the tables shown must
    give the key, and every score must sit inside the bin its label names."""
    for draft, ctx in _drafts("ml_data_science", "ML-EX-03", range(6)):
        d: Any = draft.data
        rows = d["calibration_table"]
        assert _passes(draft, "calibration_error", _table_ece(rows, "mean_score", "positives"))
        probs: Any = ctx.calls[-1].inputs["probabilities"]
        assert _decimal_bin_counts(probs, 100, 10) == [r["count"] for r in rows]
    for draft, ctx in _drafts("modeling_model_risk", "MO-EX-04", range(6)):
        d = draft.data
        for side, key, call in (
            ("model", "model_error", -2),
            ("challenger", "challenger_error", -1),
        ):
            assert _passes(draft, key, _table_ece(d[side], "mean_forecast", "events"))
            probs = ctx.calls[call].inputs["probabilities"]
            assert _decimal_bin_counts(probs, 100, 10) == [r["count"] for r in d[side]]


def test_stated_confidence_bins_follow_the_stated_edges() -> None:
    """AI-EX-03 did not name its bin edges; 0.60 fell into [0.4, 0.6) through a floating
    point edge. The confidences now avoid the edges and the bins are named."""
    for draft, _ in _drafts("ai_llm_engineering", "AI-EX-03", range(10)):
        assert "[0.6, 0.8)" in draft.prompt
        d: Any = draft.data
        bins: dict[int, list[float]] = {}
        for r in d["answers_by_stated_confidence"]:
            b = bins.setdefault(min(round(r["stated_confidence"] * 100) // 20, 4), [0, 0.0, 0])
            b[0] += r["answers"]
            b[1] += r["answers"] * r["stated_confidence"]
            b[2] += r["correct"]
        n = sum(b[0] for b in bins.values())
        assert _passes(draft, "calibration_error", sum(abs(b[1] - b[2]) for b in bins.values()) / n)
        gap = sum(b[1] - b[2] for b in bins.values())
        assert _key(draft, "direction") == ("overconfident" if gap > 0 else "underconfident")


def test_single_sample_rule_names_the_two_sided_interval_with_margin() -> None:
    """AI-EX-04 read as a one-sided bound and kept bounds on top of the tolerance."""
    z = 1.959963984540054
    for draft, _ in _drafts("ai_llm_engineering", "AI-EX-04", range(40)):
        assert "two-sided 95% Wilson score interval" in draft.prompt
        m = re.search(r"same (\d+) inputs.*?; (\d+) gave.*below (\d+)%", draft.prompt)
        assert m is not None
        n, k, tol = int(m.group(1)), int(m.group(2)), int(m.group(3)) / 100
        p = k / n
        den = 1 + z * z / n
        up = (p + z * z / (2 * n)) / den + z * math.sqrt(
            p * (1 - p) / n + z * z / (4 * n * n)
        ) / den
        assert _passes(draft, "upper_bound", up)
        assert abs(up - tol) > 0.005
        assert _key(draft, "single_sample_ok") is (up < tol)


def test_contamination_items_use_plausible_numbers() -> None:
    """AI-EX-02 produced questions such as '67 wins in 62 trades' and 'delta 260'."""
    for draft, _ in _drafts("ai_llm_engineering", "AI-EX-02", range(40)):
        d: Any = draft.data
        for q in [*d["evaluation_items"].values(), *d["few_shot_examples"]]:
            if m := re.search(r"With (\d+) wins in (\d+) trades", q):
                assert int(m.group(1)) <= int(m.group(2))
            if m := re.search(r"delta ([\d.]+) on", q):
                assert 0 < float(m.group(1)) < 1


def test_decisive_and_flip_flags_keep_a_margin() -> None:
    """MO-EX-01 kept range endpoints within cents of zero P/L, and MO-EX-02 kept thresholds
    whose flip flag changed within the spread key's own 2% tolerance. (Round 2: MO-EX-01
    now shows the premium paid, so P/L is marked against that.)"""
    for draft, _ in _drafts("modeling_model_risk", "MO-EX-01", range(10)):
        m = re.search(
            r"buys one ([\d.]+) call .* stock at ([\d.]+) with (\d+) days .* priced at "
            r"([\d.]+)% volatility .* premium of ([\d.]+) per share.* a ([+-][\d.]+)% move, "
            r"sold after (\d+) days",
            draft.prompt,
        )
        assert m is not None
        k, s, days = float(m.group(1)), float(m.group(2)), int(m.group(3))
        vol, move, held = float(m.group(4)) / 100, float(m.group(6)) / 100, int(m.group(7))
        t = days / 365
        entry = float(m.group(5))
        assert abs(entry - _bs(s, k, t, vol, "call")) <= 0.005 + 1e-9

        def pnl(mv: float, dd: int, dv: float) -> float:
            return 100 * (_bs(s * (1 + mv), k, t - dd / 365, vol + dv, "call") - entry)  # noqa: B023

        base = pnl(move, held, 0)
        d: Any = draft.data
        worst = [
            min(pnl(v, held, 0) for v in d["price_move_range"]),
            min(pnl(move, v, 0) for v in d["holding_days_range"]),
            min(pnl(move, held, v) for v in d["vol_change_range"]),
        ]
        assert all(abs(w) >= max(10, 0.05 * base) * 0.999 for w in worst)
    for draft, _ in _drafts("modeling_model_risk", "MO-EX-02", range(40)):
        d = draft.data
        sd = float(np.std(d["estimates_by_seed"], ddof=1))
        gap = abs(d["published_estimate"] - d["decision_threshold"])
        z = gap / max(d["published_standard_error"], sd)
        for f in (0.98, 1.02):
            assert (gap / max(d["published_standard_error"], sd * f) < 1.96) is (z < 1.96)


def test_regime_items_follow_from_the_summaries_shown() -> None:
    """MR-EX-02 asked for a 250-step filter, smoother and log-likelihood; MR-EX-03 for
    hundreds of rolling correlations; MR-EX-05 for three regressions on raw data, and its
    planted items named two indices while the keys said 'the given index'."""
    for draft, _ in _drafts("market_regimes", "MR-EX-02", range(6)):
        d: Any = draft.data
        f, s = d["filtered_p_state1"], d["smoothed_p_state1"]
        assert all(abs(v - 0.5) > 0.0095 for v in f + s)
        share = sum((a > 0.5) != (b > 0.5) for a, b in zip(f, s, strict=True)) / len(f)
        assert _passes(draft, "label_disagreement_share", share)
        assert not _passes(draft, "label_disagreement_share", share + 1 / len(f))
    for draft, _ in _drafts("market_regimes", "MR-EX-03", range(6)):
        d = draft.data
        sums = dict(d["periods"])
        sums["whole"] = {k: sums["before"][k] + sums["after"][k] for k in sums["before"]}
        corr = {}
        for name, g in sums.items():
            n, sx, sy = g["days"], g["sum_x"], g["sum_y"]
            num = n * g["sum_xy"] - sx * sy
            corr[name] = num / math.sqrt((n * g["sum_x2"] - sx * sx) * (n * g["sum_y2"] - sy * sy))
        assert _passes(draft, "correlation_before", corr["before"])
        assert _passes(draft, "correlation_after", corr["after"])
        assert _passes(draft, "correlation_whole_sample", corr["whole"])
    for draft, _ in _drafts("market_regimes", "MR-EX-05", range(6)):
        d = draft.data
        seg = d["segments"]

        def fit(g: dict[str, float]) -> tuple[float, float]:
            n = g["n"]
            sxx = g["sum_x2"] - g["sum_x"] ** 2 / n
            sxy = g["sum_xy"] - g["sum_x"] * g["sum_y"] / n
            syy = g["sum_y2"] - g["sum_y"] ** 2 / n
            return sxy / sxx, syy - sxy * sxy / sxx

        keys = ("n", "sum_x", "sum_y", "sum_x2", "sum_xy", "sum_y2")
        whole = {k: seg["before"][k] + seg["from_break"][k] for k in keys}
        b1, s1 = fit(seg["before"])
        b2, s2 = fit(seg["from_break"])
        _, sp = fit(whole)
        v = whole["n"] - 4
        f_stat = ((sp - s1 - s2) / 2) / ((s1 + s2) / v)
        assert _passes(draft, "f_stat", f_stat)
        assert _passes(draft, "break_p_value", (1 + 2 * f_stat / v) ** (-v / 2))
        assert _passes(draft, "slope_before", b1)
        assert _passes(draft, "slope_after", b2)
        brk = seg["from_break"]["first_index"]
        assert f"index {brk}" in _describe(draft, "f_stat")


def test_hand_sized_records() -> None:
    """MR-EX-01 listed 200+ returns and MO-EX-05 60-160 results to sum and square by hand."""
    for draft, _ in _drafts("market_regimes", "MR-EX-01", range(10)):
        d: Any = draft.data
        assert len(d["returns"]) <= 45
    for draft, _ in _drafts("modeling_model_risk", "MO-EX-05", range(10)):
        d = draft.data
        assert len(d["results"]) <= 32


def test_cscv_half_pairs_cover_every_split_once() -> None:
    """BT-EX-03 lists each 3-of-6 block half with its complement exactly once."""
    draft, _ = _drafts("backtesting", "BT-EX-03", range(3))[0]
    d: Any = draft.data
    halves = {tuple(p["half_a"]["blocks"]) for p in d["sharpe_by_half"]}
    halves |= {tuple(p["half_b"]["blocks"]) for p in d["sharpe_by_half"]}
    assert halves == set(combinations(range(6), 3))


# --------------------------------------------------------------------------------------
# Round 2
# --------------------------------------------------------------------------------------


def _utc(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def test_look_ahead_always_asks_the_lead() -> None:
    """BT-EX-01 dropped max_lead_seconds when nothing leaked, which told the model so; its
    40-row timeline also ran to 4-6k characters."""
    seen = set()
    for draft, _ in _drafts("backtesting", "BT-EX-01", range(12)):
        d: Any = draft.data
        leaks, decisions, lead = set(), set(), 0.0
        for when, row in d["timeline"].items():
            for name, (_, published) in row.items():
                gap = (_utc(published) - _utc(when)).total_seconds()
                if gap > 0:
                    leaks.add(name)
                    decisions.add(when)
                    lead = max(lead, gap)
        assert sorted(leaks) == sorted(_key(draft, "leaking_inputs"))
        assert _passes(draft, "violations", len(decisions))
        assert _passes(draft, "max_lead_seconds", lead)
        assert len(draft.prompt) + len(str(d)) < 4000
        seen.add(bool(leaks))
    assert seen == {True, False}


def test_capm_beta_misses_the_three_factor_loading() -> None:
    """BT-EX-04 drew independent factors, so a one-factor beta passed the market loading."""
    for draft, _ in _drafts("backtesting", "BT-EX-04", range(6)):
        cov: Any = draft.data["covariance"]  # type: ignore[index]
        assert not _passes(
            draft, "market_loading", cov["strategy"]["market"] / cov["market"]["market"]
        )


def test_stress_flag_is_balanced_and_loss_sign_stated() -> None:
    """BT-EX-05's flag was true in 84% of items and never said a loss is negative."""
    flags = []
    for draft, _ in _drafts("backtesting", "BT-EX-05", range(24)):
        assert "negative for a loss" in _describe(draft, "worst_pnl")
        assert 12 <= len(draft.data["calm_trade_pnl"]) <= 60  # type: ignore[index]
        flags.append(_key(draft, "stress_wipes_out_record"))
    assert 0.25 < sum(flags) / len(flags) < 0.75


def test_silent_feed_is_hand_sized() -> None:
    """DI-EX-01 listed 60-140 job runs and offered every update time as an option."""
    for draft, _ in _drafts("data_integrity", "DI-EX-01", range(8)):
        d: Any = draft.data
        times = [_utc(t) for t in d["data_update_times"]]
        gaps = [(b - a).total_seconds() for a, b in pairwise(times)]
        k = gaps.index(max(gaps))
        assert 30 <= len(times) <= 40
        assert _passes(draft, "longest_gap_seconds", gaps[k])
        assert _key(draft, "stale_after") == d["data_update_times"][k]
        a = next(a for a in draft.answers if a.name == "stale_after")
        assert len(a.options) == 5
        assert d["job_log"]["failed"] == 0


def test_dst_week_runs_flip_under_a_fixed_offset() -> None:
    """DI-EX-05: in the DST week one fixed UTC-5 conversion passed the whole item."""
    ny = ZoneInfo("America/New_York")
    checked = 0
    for draft, _ in _drafts("data_integrity", "DI-EX-05", range(30)):
        d: Any = draft.data
        if d["holidays"] or d["early_closes_new_york"]:
            continue
        checked += 1
        runs = [_utc(r) for r in d["runs_utc"]]

        def bad(local: list[datetime]) -> list[str]:
            return sorted(
                t.date().isoformat()
                for t in local
                if t.weekday() >= 5 or not time(9, 30) <= t.time() < time(16, 0)
            )

        assert bad([r.astimezone(ny) for r in runs]) == _key(draft, "bad_runs")
        for hours in (5, 4):
            assert bad([r - timedelta(hours=hours) for r in runs]) != _key(draft, "bad_runs")
    assert checked
    d = _drafts("data_integrity", "DI-EX-05", range(1))[0][0]
    assert "weekends and holidays included" in _describe(d, "runs_before_open")


def _js_text(x: float) -> str:
    """How JavaScript prints a positive double: the shortest digits that read back to it,
    whole numbers below 1e21 written out in full."""
    if not x.is_integer():
        return repr(x)
    mantissa, _, exp = repr(x).partition("e")
    if not exp:
        return str(int(x))
    digits = mantissa.replace(".", "")
    return digits + "0" * (int(exp) - len(digits) + 1)


def test_json_round_trip_compares_shortest_text() -> None:
    """DE-EX-05 called a field changed unless the value read back was 'exactly' the one
    sent, which no two-decimal price is; the key treats such prices as unchanged."""
    import json

    for draft, _ in _drafts("data_engineering", "DE-EX-05", range(40)):
        d: Any = draft.data
        if d["format"] != "json":
            continue
        assert "shortest form" in draft.prompt
        changed = [
            name
            for name, value in d["record"].items()
            if not isinstance(value, str) and _js_text(float(value)) != json.dumps(value)
        ]
        assert sorted(changed) == sorted(_key(draft, "changed_fields"))


def _plain_mean_gap(rows: list[dict[str, Any]], mean: str, hits: str) -> float:
    used = [r for r in rows if r["count"]]
    return sum(abs(r[mean] - r[hits] / r["count"]) for r in used) / len(used)


def test_ece_keys_reject_the_unweighted_mean() -> None:
    """ML-EX-03, MO-EX-04 and AI-EX-03 keyed ECE to 0.01, which let the plain mean over
    bins pass; AI-EX-03 also rarely had bins on both sides of the diagonal."""
    for draft, _ in _drafts("ml_data_science", "ML-EX-03", range(4)):
        rows: Any = draft.data["calibration_table"]  # type: ignore[index]
        assert next(a.abs_tol for a in draft.answers if a.name == "calibration_error") == 0.003
        assert not _passes(
            draft, "calibration_error", _plain_mean_gap(rows, "mean_score", "positives")
        )
    for draft, _ in _drafts("modeling_model_risk", "MO-EX-04", range(4)):
        for side, key in (("model", "model_error"), ("challenger", "challenger_error")):
            rows = draft.data[side]  # type: ignore[index]
            assert not _passes(draft, key, _plain_mean_gap(rows, "mean_forecast", "events"))
    for draft, _ in _drafts("ai_llm_engineering", "AI-EX-03", range(6)):
        table: Any = draft.data["answers_by_stated_confidence"]  # type: ignore[index]
        bins: dict[int, list[float]] = {}
        for r in table:
            b = bins.setdefault(min(round(r["stated_confidence"] * 100) // 20, 4), [0, 0.0, 0])
            b[0] += r["answers"]
            b[1] += r["answers"] * r["stated_confidence"]
            b[2] += r["correct"]
        n = sum(b[0] for b in bins.values())
        assert {b[1] > b[2] for b in bins.values()} == {True, False}
        pooled = abs(sum(b[1] - b[2] for b in bins.values())) / n
        midpoints = sum(abs((0.1 + 0.2 * i) * b[0] - b[2]) for i, b in bins.items()) / n
        per_level = (
            sum(abs(r["stated_confidence"] * r["answers"] - r["correct"]) for r in table) / n
        )
        for wrong in (pooled, midpoints, per_level):
            assert not _passes(draft, "calibration_error", wrong)


def test_regime_wording_and_sizes() -> None:
    """MR-EX-02 and MR-EX-05 spelled out their flags; MR-EX-03's same-vol regimes let the
    day-weighted average of the two correlations pass; MR-EX-06 ran 60-100 days."""
    for draft, _ in _drafts("market_regimes", "MR-EX-02", range(6)):
        assert "full-sample" not in draft.prompt
        assert "real-time" not in draft.prompt
        assert _key(draft, "backtest_uses_future_data") is ("using smoothed" in draft.prompt)
    for draft, _ in _drafts("market_regimes", "MR-EX-03", range(6)):
        g: Any = draft.data["periods"]  # type: ignore[index]
        n1, n2 = g["before"]["days"], g["after"]["days"]
        mixed = n1 * _key(draft, "correlation_before") + n2 * _key(draft, "correlation_after")
        assert not _passes(draft, "correlation_whole_sample", mixed / (n1 + n2))
        for side in ("before", "after"):
            q = g[side]
            uncentred = q["sum_xy"] / math.sqrt(q["sum_x2"] * q["sum_y2"])
            assert not _passes(draft, f"correlation_{side}", uncentred)
    for draft, _ in _drafts("market_regimes", "MR-EX-05", range(8)):
        assert "scanned" not in draft.prompt
        searched = "largest Chow F statistic" in draft.prompt
        assert searched != ("set before the data were collected" in draft.prompt)
        assert _key(draft, "needs_search_adjusted_critical_values") is searched
    for draft, _ in _drafts("market_regimes", "MR-EX-06", range(6)):
        assert 30 <= len(draft.data["close"]) <= 40  # type: ignore[index]


def test_seed_list_and_premium_are_stated() -> None:
    """MO-EX-02 called the listed values 'other seeds' though the first is the published
    run; MO-EX-01 keyed P/L to 0.2-0.5% of the option value with no premium shown."""
    for draft, _ in _drafts("modeling_model_risk", "MO-EX-02", range(4)):
        d: Any = draft.data
        assert d["estimates_by_seed"][0] == d["published_estimate"]
        assert "the first being the published run" in draft.prompt
    for draft, _ in _drafts("modeling_model_risk", "MO-EX-01", range(6)):
        m = re.search(r"premium of ([\d.]+) per share", draft.prompt)
        assert m is not None
        base = next(a for a in draft.answers if a.name == "base_pnl")
        exit_value = 100 * float(m.group(1)) + float(base.value)  # type: ignore[arg-type]
        assert base.abs_tol >= 0.0099 * exit_value
