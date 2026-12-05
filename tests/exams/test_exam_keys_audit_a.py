"""Exam keys fixed after the independent recompute of the probability and math packs.

Each test rebuilds the answer from what the prompt shows, with its own arithmetic, so a key
that drifts from the wording (or a prompt that hides what the key needs) fails here.
"""

from __future__ import annotations

import math
import re
from typing import Any

import numpy as np

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner

PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}


def _drafts(pack_id: str, family_id: str, seeds: range) -> list[tuple[ItemDraft, GenContext]]:
    fam = next(f for f in PACKS[pack_id].exam_spec.families if f.id == family_id)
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


def _close(draft: ItemDraft, name: str, got: float) -> bool:
    a = next(a for a in draft.answers if a.name == name)
    return math.isclose(got, float(a.value), rel_tol=a.rel_tol, abs_tol=a.abs_tol)


def _data(draft: ItemDraft) -> Any:
    return draft.data


def test_newey_west_t_follows_from_the_autocovariances_shown() -> None:
    """PS-EX-03 listed up to 260 returns for a 20-lag Newey-West sum; it now shows the
    autocovariances, and the key must follow from them with the stated lag rule."""
    for draft, _ in _drafts("probability", "PS-EX-03", range(12)):
        m = re.search(r"its (\d+)-day forward return .* every (\d+) trading day", draft.prompt)
        assert m is not None
        horizon, step = int(m.group(1)), int(m.group(2))
        d = _data(draft)
        n, g = d["n"], d["autocovariance"]
        lags = (
            math.ceil(horizon / step) - 1
            if step < horizon
            else math.floor(4 * (n / 100) ** (2 / 9))
        )
        var = (g[0] + 2 * sum((1 - k / (lags + 1)) * g[k] for k in range(1, lags + 1))) / n
        assert _close(draft, "newey_west_t", d["mean"] / math.sqrt(var))
        assert len(g) == 25  # more lags than any rule needs, so the list does not reveal L


def test_simpson_pooled_gap_is_outside_the_tolerance() -> None:
    """PS-EX-06 kept pooled differences of 0.0019 with abs_tol 0.003, so the wrong sign passed."""
    for draft, _ in _drafts("probability", "PS-EX-06", range(40)):
        if _key(draft, "distortion") != "simpson_reversal":
            continue
        pooled = float(_key(draft, "pooled_difference"))
        assert abs(pooled) > 0.01
        assert not _close(draft, "pooled_difference", -pooled)


def test_clt_item_gives_the_simulated_tail_and_keys_what_follows() -> None:
    """PS-EX-08 asked for an exact bootstrap probability (impossible without tools, and 0 in
    some draws); the bootstrap figure is now shown and the keys follow from it. Round 2: the
    tail point varies, so the normal tail is no longer the constant Phi(-2)."""
    points = set()
    for draft, _ in _drafts("probability", "PS-EX-08", range(10)):
        m = re.search(r"tail probability at ([\d.e-]+)\.", draft.prompt)
        zm = re.search(r"more than ([\d.]+) standard errors", draft.prompt)
        assert m is not None
        assert zm is not None
        boot, z = float(m.group(1)), float(zm.group(1))
        points.add(z)
        assert boot >= 0.008
        normal = 0.5 * math.erfc(z / math.sqrt(2))
        # a four-place normal table is close enough for both keys
        assert _close(draft, "normal_tail_probability", round(normal, 4))
        assert _close(draft, "relative_error", abs(round(normal, 4) - boot) / boot)
        rel = abs(normal - boot) / boot
        assert _close(draft, "normal_tail_probability", normal)
        assert _close(draft, "relative_error", rel)
        assert _key(draft, "normal_adequate") is (rel <= 0.2)
        mom = _data(draft)["central_moments"]
        assert _close(draft, "skewness", mom["m3"] / mom["m2"] ** 1.5)
    assert len(points) > 1


def test_broken_ols_choice_of_errors_comes_from_the_residual_tests() -> None:
    """PS-EX-09 named the robust error type (giving away the residual problem) and said
    'default lags'; the prompt now states the lags and the rule, and the data hold the test
    inputs and both sets of standard errors."""
    from scipy import stats as st

    for draft, _ in _drafts("probability", "PS-EX-09", range(8)):
        assert "default lags" not in draft.prompt
        assert re.search(r"Bartlett kernel, \d+ lags", draft.prompt)
        d = _data(draft)
        n, r = d["n"], d["residual_autocorrelation"]
        q = n * (n + 2) * sum(r[k - 1] ** 2 / (n - k) for k in range(1, 11))
        lm = n * d["squared_residual_regression_r_squared"]
        flagged = [
            name
            for name, p in (
                ("autocorrelation", st.chi2.sf(q, 10)),
                ("changing_variance", st.chi2.sf(lm, 2)),
            )
            if p < 0.05
        ]
        assert _key(draft, "residual_problems") == sorted(flagged)
        est = {
            m[1]: float(m[2]) for m in re.finditer(r"(\w+): estimate ([-\d.]+), t", draft.prompt)
        }
        se = d["standard_errors"]["newey_west" if "autocorrelation" in flagged else "hc3"]
        assert _close(draft, "robust_t_x1", est["x1"] / se["x1"])


def test_half_life_follows_the_stated_ar1_rule() -> None:
    """PS-EX-10 keyed -ln2 / ln(1 + b) without saying so, and -ln2 / b failed its 15% band."""
    for draft, _ in _drafts("probability", "PS-EX-10", range(6)):
        first = re.search(r"half-life of (pair_\d)", draft.prompt)
        assert first is not None
        pair = _data(draft)[first.group(1)]
        phi = pair["spread_ar1_coefficient"]
        assert _close(draft, "half_life", math.log(0.5) / math.log(phi))
        assert _close(draft, "hedge_ratio", pair["covariance_xy"] / pair["variance_x"])


def test_garch_forecast_follows_from_the_fitted_parameters() -> None:
    """PS-EX-11 asked for a GARCH MLE on 1,200+ returns; the fit is now given."""
    for draft, _ in _drafts("probability", "PS-EX-11", range(5)):
        g = _data(draft)["fitted_garch"]
        m = re.search(r"forecast volatility (\d+) days", draft.prompt)
        assert m is not None
        steps = int(m.group(1))
        pers = g["alpha"] + g["beta"]
        long_run = g["omega"] / (1 - pers)
        h1 = (
            g["omega"]
            + g["alpha"] * (g["last_day_return"] - g["mu"]) ** 2
            + g["beta"] * g["last_day_conditional_variance"]
        )
        h = long_run + pers ** (steps - 1) * (h1 - long_run)
        assert _close(draft, f"forecast_vol_{steps}d", math.sqrt(h * 252) / 100)
        assert _close(draft, "long_run_vol", math.sqrt(long_run * 252) / 100)


def test_copula_choice_follows_the_stated_rule() -> None:
    """PS-EX-14 described the key as 'copula with the higher likelihood' while it used a 1.92
    likelihood-ratio bar."""
    for draft, _ in _drafts("probability", "PS-EX-14", range(8)):
        d = _data(draft)
        rule = "student_t" if d["t_copula_log_likelihood_gain"] > 1.92 else "gaussian"
        assert _key(draft, "better_copula") == rule
        w = d["x_worst_days"]
        corr = w["sum_cross_dev"] / math.sqrt(w["sum_sq_dev_x"] * w["sum_sq_dev_y"])
        assert _close(draft, "worst_days_corr", corr)
        assert _close(draft, "lower_tail_dependence", d["days_both_in_own_lowest"] / w["count"])


def test_martingale_wording_matches_a_fixed_bankroll() -> None:
    """PS-EX-16 described a bankroll that grows with wins while the key fixed the fundable
    streak at the starting capital (seed 0: 0.988 keyed against 0.917 for the wording)."""
    for draft, _ in _drafts("probability", "PS-EX-16", range(6)):
        assert "withdrawn" in draft.prompt
        m = re.search(
            r"bets (\d+) on .* probability ([\d.]+),.*bankroll of (\d+) .* at most (\d+) bets",
            draft.prompt,
        )
        assert m is not None
        base, p, capital, rounds = int(m[1]), float(m[2]), int(m[3]), int(m[4])
        streak = round(math.log2(capital / base + 1))
        state = np.zeros(streak)
        state[0] = 1.0
        bust = 0.0
        for _ in range(rounds):
            new = np.zeros(streak)
            new[0] = p * state.sum()
            new[1:] = (1 - p) * state[:-1]
            bust += (1 - p) * state[-1]
            state = new
        assert _key(draft, "max_losing_streak") == streak
        assert _close(draft, "prob_bust", bust)


def test_scoring_choices_follow_the_count_table() -> None:
    """PS-EX-18 keyed 'sharper' on the Murphy resolution term while describing forecast
    spread, and needed 400-800 log terms; it now shows a count table and keys resolution."""
    for draft, _ in _drafts("probability", "PS-EX-18", range(10)):
        d = _data(draft)
        grid = d["forecast_values"]
        names = [k for k in d if k != "forecast_values"]
        n = sum(d[names[0]]["happened"]) + sum(d[names[0]]["did_not_happen"])
        base = sum(d[names[0]]["happened"]) / n
        rel, res = {}, {}
        for nm in names:
            rows = [
                (f, a, b)
                for f, a, b in zip(grid, d[nm]["happened"], d[nm]["did_not_happen"], strict=True)
                if a + b
            ]
            rel[nm] = sum((a + b) * (f - a / (a + b)) ** 2 for f, a, b in rows) / n
            res[nm] = sum((a + b) * (a / (a + b) - base) ** 2 for f, a, b in rows) / n
            ll = -sum(a * math.log(f) + b * math.log(1 - f) for f, a, b in rows) / n
            assert _close(draft, f"log_loss_{nm}", ll)
        assert _key(draft, "better_calibrated") == min(names, key=rel.__getitem__)
        assert _key(draft, "higher_resolution") == max(names, key=res.__getitem__)


def test_min_variance_multiplier_is_the_stated_shadow_price() -> None:
    """MN-EX-03 left the multiplier's sign unstated and kept draws with a free weight 0.004
    from its bound or a binding cap with a multiplier of 2e-5."""
    for draft, ctx in _drafts("math_numerical", "MN-EX-03", range(12)):
        assert "shadow price" in draft.prompt
        assert float(_key(draft, "budget_multiplier")) > 0
        out: Any = ctx.calls[-1].outputs
        cap = float(re.search(r"no weight above ([\d.]+)\.", draft.prompt)[1])  # type: ignore[index]
        for w in out["weights"].values():
            assert min(abs(w), abs(cap - w)) <= 1e-7 or min(w, cap - w) > 0.01


def test_tree_table_is_shown_and_keyed_as_described() -> None:
    """MN-EX-06 said the table averaged n and n+1 steps and the reference came from 'a much
    finer tree'; the calculation used plain n-step prices and the 400/401 average."""
    for draft, _ in _drafts("math_numerical", "MN-EX-06", range(8)):
        table = _data(draft)["tree_price_by_steps"]
        tick = float(re.search(r"The tick is ([\d.]+)\.", draft.prompt)[1])  # type: ignore[index]
        ref = (table["400"] + table["401"]) / 2
        steps = [25, 50, 100, 200, 400]
        best = next(
            k for k in steps if all(abs(table[str(j)] - ref) <= tick / 2 for j in steps if j >= k)
        )
        assert _close(draft, "reference_price", ref)
        assert _key(draft, "smallest_steps") == str(best)


def test_deep_put_keeps_time_value_to_invert() -> None:
    """MN-EX-08 kept a deep put 0.005 above its lower bound, where the implied vol is
    ill-conditioned. Round 2: the vol asked for is a random valid quote's, not always the deep
    put's (naming the deep put gave away the below-intrinsic pick on 296 of 300 items)."""
    asked_deep = 0
    drafts = _drafts("math_numerical", "MN-EX-08", range(30))
    for draft, _ in drafts:
        m = re.search(
            r"spot ([\d.]+), rate ([\d.]+) continuously compounded.*?([\d.]+) years", draft.prompt
        )
        assert m is not None
        spot, rate, t = float(m[1]), float(m[2]), float(m[3])
        quotes = {q["id"]: q for q in _data(draft)["quotes"]}
        below = _key(draft, "valid_below_intrinsic")
        for qid in below:
            q = quotes[qid]
            assert (q["option_type"], q["style"]) == ("put", "european")
            assert q["price"] - (q["strike"] * math.exp(-rate * t) - spot) >= 0.25
        key = next(a.name for a in draft.answers if a.name.startswith("iv_"))
        asked = key[3:].upper()
        assert asked not in _key(draft, "outside_bounds")
        asked_deep += asked in below
    assert 0 < asked_deep < len(drafts) / 2


def _z_lin(t: float, tenors: list[float], zeros: list[float]) -> float:
    return zeros[0] if t <= tenors[0] else float(np.interp(t, tenors, zeros))


def _z_log(t: float, tenors: list[float], zeros: list[float]) -> float:
    if t <= tenors[0]:
        return zeros[0]
    return float(np.interp(t, tenors, np.array(zeros) * np.array(tenors))) / t


def _forward(z: Any, tenors: list[float], zeros: list[float], t: float) -> float:
    return (z(t + 0.25, tenors, zeros) * (t + 0.25) - z(t, tenors, zeros) * t) / 0.25


def test_bootstrap_keys_follow_closed_form_pillars() -> None:
    """MN-EX-11 keyed a kink flag on an unstated threshold and did not state the forward grid."""
    for draft, _ in _drafts("math_numerical", "MN-EX-11", range(8)):
        assert "linear_zero_kinks" not in {a.name for a in draft.answers}
        assert "t = 0.25, 0.5, ..., 2.75" in draft.prompt
        tenors, rates = _data(draft)["tenor_years"], _data(draft)["par_rate"]
        dfs = [1 / (1 + rates[0] * 0.5)]
        for r in rates[1:]:
            dfs.append((1 - r / 2 * sum(dfs)) / (1 + r / 2))
        zeros = [-math.log(df) / t for df, t in zip(dfs, tenors, strict=True)]
        grid = [0.25 * k for k in range(1, 12)]
        fl = [_forward(_z_lin, tenors, zeros, t) for t in grid]
        fg = [_forward(_z_log, tenors, zeros, t) for t in grid]
        assert _close(draft, "zero_3y", zeros[-1])
        assert _key(draft, "negative_forwards") is (min(fl + fg) < 0)
        gap = max(abs(a - b) for a, b in zip(fl, fg, strict=True)) * 1e4
        assert _close(draft, "max_scheme_gap_bp", gap)


def test_power_flag_and_detectable_effect_read_as_described() -> None:
    """PS-EX-19 described the flag loosely (it is power >= 80%), and the two-sided solver
    sometimes returned the mirror root, keying a negative 'smallest detectable d' (seed 1025)."""
    for draft, _ in _drafts("probability", "PS-EX-19", range(1020, 1030)):
        assert float(_key(draft, "minimum_detectable_effect")) > 0
        power = float(_key(draft, "power_at_effect_that_matters"))
        assert _key(draft, "can_rule_out_effect") is (power >= 0.8)


# --- round 2 ------------------------------------------------------------------------------


def test_multiple_testing_decisions_keep_a_gap_to_their_thresholds() -> None:
    """PS-EX-01 seed 23 kept a Holm step at p = 0.001852 against 0.05 / 27 = 0.00185185."""
    for draft, _ in _drafts("probability", "PS-EX-01", range(30)):
        d = _data(draft)
        p, alpha = sorted(d["p_value"]), d["target_error_rate"]
        n = len(p)
        for i, x in enumerate(p):  # Holm: every step to the first failure
            cut = alpha / (n - i)
            assert abs(x - cut) >= 0.02 * cut
            if x > cut:
                break
        k = max([i + 1 for i in range(n) if p[i] <= (i + 1) * alpha / n] or [0])
        assert _key(draft, "bh_count") == k
        for i in range(max(k, 1) - 1, n):  # BH: rank k and every rank above it
            assert abs(p[i] - (i + 1) * alpha / n) >= 0.02 * (i + 1) * alpha / n


def test_deflated_sharpe_flag_holds_across_the_number_tolerance() -> None:
    """PS-EX-04 needed only a 0.02 margin while the DSR's 3% band is +/-0.0285 near 0.95."""
    for draft, _ in _drafts("probability", "PS-EX-04", range(30)):
        a = next(a for a in draft.answers if a.name == "deflated_sharpe_ratio")
        band = max(a.rel_tol * a.value, a.abs_tol)
        assert (a.value - band > 0.95) == (a.value + band > 0.95) == _key(draft, "clears_95")


def test_averages_item_needs_the_numbers_not_the_data_shape() -> None:
    """PS-EX-06 always favoured rule a in the pooled table (share of groups 0 on 115/115) and
    each data shape gave its distortion away; now either arm can be favoured and every shape
    can also hide nothing, decided by the stated rule."""
    seen: set[tuple[str, str]] = set()
    favoured = set()
    for draft, _ in _drafts("probability", "PS-EX-06", range(80)):
        d = _data(draft)
        if "rows" in d:
            shape = "groups"
            rate = {(r["stratum"], r["arm"]): r["successes"] / r["trials"] for r in d["rows"]}
            groups = {r["stratum"] for r in d["rows"]}
            diffs = [rate[(g, "a")] - rate[(g, "b")] for g in groups]
            tot = {
                arm: sum(r["successes"] for r in d["rows"] if r["arm"] == arm)
                / sum(r["trials"] for r in d["rows"] if r["arm"] == arm)
                for arm in "ab"
            }
            pooled = tot["a"] - tot["b"]
            favoured.add(pooled > 0)
            want = "simpson_reversal" if all(x * pooled < 0 for x in diffs) else "none"
            assert want == "simpson_reversal" or all(x * pooled > 0 for x in diffs)
            assert _close(draft, "share_groups_a_better", sum(x > 0 for x in diffs) / len(diffs))
        elif "trade_pnl" in d:
            shape = "trades"
            pnl = d["trade_pnl"]
            assert 20 <= len(pnl) <= 30
            want = "dominant_contributor" if sum(pnl) - max(pnl) < 0 else "none"
            assert _close(draft, "total_without_top", sum(pnl) - max(pnl))
        else:
            shape = "two"
            sds = []
            for nm in ("strategy_a", "strategy_b"):
                t, n = d["totals"][nm], len(d[nm])
                sds.append(math.sqrt((t["sum_of_squares"] - t["sum"] ** 2 / n) / (n - 1)))
            want = "spread_hidden" if max(sds) > 2 * min(sds) else "none"
        assert _key(draft, "distortion") == want
        seen.add((shape, "none" if want == "none" else "hidden"))
    assert len(seen) == 6
    assert favoured == {True, False}


def test_spurious_pairs_can_show_a_high_levels_r_squared() -> None:
    """PS-EX-10's spurious pairs had R-squared above 0.8 in 1% of cases, so the note's rule
    (high R-squared = tradable) gave the right answer on 87% of items."""
    for draft, _ in _drafts("probability", "PS-EX-10", range(6)):
        d = _data(draft)
        coint = set(_key(draft, "cointegrated_pairs"))  # type: ignore[arg-type]
        for name, pair in d.items():
            t = pair["observations"]
            crit = -3.33613 - 6.1101 / t - 6.823 / t**2  # MacKinnon (2010), 5%, constant
            assert (pair["engle_granger_statistic"] < crit) == (name in coint)
        assert max(p["levels_r_squared"] for n, p in d.items() if n not in coint) > 0.85


def test_expected_shortfall_forecast_is_used() -> None:
    """PS-EX-12 showed an ES forecast that no key used."""
    understated = set()
    for draft, _ in _drafts("probability", "PS-EX-12", range(16)):
        m = re.search(r"VaR is a normal-model ([\d,.]+) .*?model\) is ([\d,.]+),", draft.prompt)
        assert m is not None
        var, es = float(m[1].replace(",", "")), float(m[2].replace(",", ""))
        beyond = [r["loss"] for r in _data(draft)["largest_losses"] if r["loss"] > var]
        gap = sum(beyond) / len(beyond) - es
        assert _close(draft, "es_forecast_shortfall", gap)
        assert not _close(draft, "es_forecast_shortfall", -gap)
        assert _key(draft, "es_understates_tail") is (gap > 0)
        understated.add(gap > 0)
    assert understated == {True, False}


def test_tail_count_matches_the_stated_five_percent() -> None:
    """PS-EX-14 seed 109 had tied returns: the text said '101 lowest' and the share used 100."""
    for draft, _ in _drafts("probability", "PS-EX-14", range(110, 116)):
        d = _data(draft)
        assert d["x_worst_days"]["count"] * 20 == d["days"]
        assert f"its {d['days'] // 20} lowest returns" in draft.prompt


def test_regime_counts_come_from_one_path() -> None:
    """PS-EX-17's row and column sums differed by a median 5.7% of the total, impossible for
    counts from one history."""
    for draft, _ in _drafts("probability", "PS-EX-17", range(10)):
        c = np.array(_data(draft)["transition_counts"], float)
        assert np.all(np.abs(c.sum(axis=1) - c.sum(axis=0)) <= 1)
        p = c / c.sum(axis=1, keepdims=True)
        k = len(c)
        a = np.vstack([p.T - np.eye(k), np.ones(k)])
        pi = np.linalg.lstsq(a, np.r_[np.zeros(k), 1.0], rcond=None)[0]
        assert _close(draft, "stationary_share", pi[-1])
        assert _close(draft, "expected_duration", 1 / (1 - p[-1, -1]))


def test_power_item_shows_no_unused_returns() -> None:
    """PS-EX-19 listed up to 150 daily returns that no key needed."""
    for draft, _ in _drafts("probability", "PS-EX-19", range(4)):
        assert not draft.data


def test_correlation_repair_keys_follow_the_eigenvector() -> None:
    """MN-EX-01 keyed 'repaired min eigenvalue' (0 if invalid, else lambda_min: no work) and
    needed a 4x4 quartic; it now has 3 assets and asks which correlations the repair raises:
    those with v_i v_j > 0 for the eigenvector v of the negative eigenvalue."""
    tricky = 0
    for draft, _ in _drafts("math_numerical", "MN-EX-01", range(40)):
        c = np.array(_data(draft)["correlation"])
        names = _data(draft)["assets"]
        assert c.shape == (3, 3)
        w, vecs = np.linalg.eigh(c)
        assert _close(draft, "min_eigenvalue", w[0])
        pairs = [(0, 1), (0, 2), (1, 2)]
        if w[0] >= 0:
            assert _key(draft, "raised_by_repair") == []
            continue
        v = vecs[:, 0]
        raised = sorted(f"{names[i]}/{names[j]}" for i, j in pairs if v[i] * v[j] > 0)
        assert sorted(_key(draft, "raised_by_repair")) == raised  # type: ignore[arg-type]
        toward_zero = sorted(f"{names[i]}/{names[j]}" for i, j in pairs if c[i, j] < 0)
        tricky += raised != toward_zero
    assert tricky


def test_variance_reduction_is_compared_at_equal_paths_with_a_margin() -> None:
    """MN-EX-05 did not say how antithetic pairs are counted (per pair, the key flipped on
    29%) and kept near-ties such as 1.011 against 1.037."""
    for draft, ctx in _drafts("math_numerical", "MN-EX-05", range(5)):
        assert "an antithetic pair counts as two" in draft.prompt
        out: Any = ctx.calls[-1].outputs
        assert out["variance_reduction"][0]["method"] == "plain"
        ratios = {r["method"]: r["variance_ratio"] for r in out["variance_reduction"]}
        hi, lo = sorted((ratios["antithetic"], ratios["control_variate"]), reverse=True)
        assert hi >= 1.3 * lo


def test_bump_decisions_hold_inside_the_analytic_tolerance() -> None:
    """MN-EX-07 seed 9 flipped its best-bump / noise call when the analytic Greek moved by
    1.8e-4, inside its own 0.2% tolerance."""
    from scipy.stats import norm

    for draft, _ in _drafts("math_numerical", "MN-EX-07", range(20)):
        m = re.search(
            r"the (delta|gamma) of a ([\d.]+)-year call \(spot 100, strike (\d+), vol ([\d.]+)",
            draft.prompt,
        )
        assert m is not None
        t, k, vol = float(m[2]), float(m[3]), float(m[4])
        d1 = (math.log(100 / k) + (0.03 + vol * vol / 2) * t) / (vol * math.sqrt(t))
        exact = norm.cdf(d1) if m[1] == "delta" else norm.pdf(d1) / (100 * vol * math.sqrt(t))
        est = _data(draft)["estimates_by_bump"]
        for f in np.linspace(-0.002, 0.002, 21):
            err = {b: abs(x - exact * (1 + f)) for b, x in est.items()}
            best = min(err, key=err.__getitem__)
            assert best == _key(draft, "best_bump")
            noisy = bool(err["0.0001"] > 10 * err[best])
            assert noisy is _key(draft, "smallest_bump_noise_dominated")


def test_bond_convexity_convention_is_stated_and_keyed() -> None:
    """MN-EX-10 left the convexity convention unstated (0.5 x (1/P) d2P/dy2 failed 100%)."""
    for draft, _ in _drafts("math_numerical", "MN-EX-10", range(6)):
        assert "C = (1/P) d2P/dy2" in draft.prompt
        m = re.search(
            r"A (\d+)-year bond pays a ([\d.]+)% coupon .*? yields ([\d.]+)%", draft.prompt
        )
        assert m is not None
        years, cpn, y = int(m[1]), float(m[2]) / 100, float(m[3]) / 100

        def price(yy: float, years: int = years, cpn: float = cpn) -> float:
            k = np.arange(1, 2 * years + 1)
            cf = np.full(k.size, 50 * cpn)
            cf[-1] += 100
            return float((cf * (1 + yy / 2) ** -k).sum())

        h = 1e-4
        conv = (price(y + h) - 2 * price(y) + price(y - h)) / h**2 / price(y)
        assert _close(draft, "convexity", conv)
        assert not _close(draft, "convexity", conv / 2)


def test_density_integral_needs_the_discount_factor() -> None:
    """MN-EX-12's 1% tolerance let a density without e^(rT) pass on 34% of items."""
    for draft, _ in _drafts("math_numerical", "MN-EX-12", range(10)):
        t = float(re.search(r"one ([\d.]+)-year expiry", draft.prompt)[1])  # type: ignore[index]
        k, c = _data(draft)["strike"], _data(draft)["call_price"]
        h = k[1] - k[0]
        mass = ((c[-1] - c[-2]) - (c[1] - c[0])) / h
        assert _close(draft, "density_integral", math.exp(0.03 * t) * mass)
        assert not _close(draft, "density_integral", mass)


def test_ledger_is_short_enough_to_sum_by_hand() -> None:
    """MN-EX-13 listed over 100 amounts on 27% of items."""
    for draft, _ in _drafts("math_numerical", "MN-EX-13", range(20)):
        assert 20 <= len(_data(draft)["amounts"]) <= 50
