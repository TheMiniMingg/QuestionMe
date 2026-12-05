"""Round 4 (test-taker's side) fixes for the probability, math, portfolio risk and market
regime packs.

Each test reworks the answer from what the item shows with its own arithmetic, the way a
model without tools would, so a key the shown data no longer reaches fails here.
"""

from __future__ import annotations

import itertools
import math
import re
from typing import Any

import numpy as np
from scipy.stats import chi2, norm
from scipy.stats import t as tdist

from questionme.exams import ExamGenerationError, GenContext, ItemDraft
from questionme.exams.framework import registered_generators
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.sandbox import InProcessRunner

PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}


def _drafts(pack_id: str, family_id: str, seeds: range) -> list[ItemDraft]:
    fam = next(f for f in PACKS[pack_id].exam_spec.families if f.id == family_id)
    gen = registered_generators()[family_id]
    runner = InProcessRunner()
    out = []
    for seed in seeds:
        try:
            out.append(gen(GenContext(family=fam, seed=seed, runner=runner)))
        except ExamGenerationError:
            continue  # a rejected draw: the real build retries with a new seed
    assert out
    return out


def _key(draft: ItemDraft, name: str) -> Any:
    return next(a.value for a in draft.answers if a.name == name)


def _close(draft: ItemDraft, name: str, got: Any) -> bool:
    a = next(a for a in draft.answers if a.name == name)
    return math.isclose(float(got), float(a.value), rel_tol=a.rel_tol, abs_tol=a.abs_tol)


def _data(draft: ItemDraft) -> dict[str, Any]:
    assert draft.data is not None
    return dict(draft.data)


def test_variance_reduction_follows_from_the_pilot_spreads() -> None:
    """MN-EX-05 asked which technique wins with no numbers to decide it (calls always went to
    the control variate, in-the-money puts mostly to antithetic). The data now give the
    spreads; plain variance over the residual variance, and over twice the pair-average
    variance (a pair is two paths), settle the choice and the factor."""
    for draft in _drafts("math_numerical", "MN-EX-05", range(4)):
        sd = _data(draft)["standard_deviation"]
        n0 = int(re.search(r"run of (\d+) paths", draft.prompt)[1])  # type: ignore[index]
        se = float(re.search(r"standard error of ([\d.]+)\. The", draft.prompt)[1])  # type: ignore[index]
        assert math.isclose(sd["plain_payoff"], se * math.sqrt(n0), rel_tol=1e-5)
        cv = (sd["plain_payoff"] / sd["control_variate_residual"]) ** 2
        anti = sd["plain_payoff"] ** 2 / (2 * sd["antithetic_pair_average"] ** 2)
        assert _key(draft, "better_technique") == ("control_variate" if cv > anti else "antithetic")
        assert _close(draft, "variance_reduction_factor", max(cv, anti))
        if anti > cv:  # counting a pair as one path doubles the antithetic factor
            assert not _close(draft, "variance_reduction_factor", 2 * anti)


def test_min_variance_qp_has_four_assets_and_solves_by_active_set() -> None:
    """MN-EX-03 had five assets half the time: a 5x5 then a 4x4 solve, past the token budget.
    Four assets now; every active set is tried and the KKT-feasible one must give the keys."""
    for draft in _drafts("math_numerical", "MN-EX-03", range(6)):
        s = np.array(_data(draft)["covariance"])
        names = _data(draft)["assets"]
        assert len(names) == 4
        cap = float(re.search(r"no weight above ([\d.]+)\.", draft.prompt)[1])  # type: ignore[index]
        found = []
        for status in itertools.product((0, 1, 2), repeat=4):  # free, floor, cap
            bound = np.array([cap if st == 2 else 0.0 for st in status])
            free = [i for i in range(4) if not status[i]]
            if not free:
                continue
            sub = s[np.ix_(free, free)]
            x = np.linalg.solve(sub, np.ones(len(free)))
            y = np.linalg.solve(sub, s[free] @ bound)
            half_nu = (1 - bound.sum() + y.sum()) / x.sum()
            w = bound.copy()
            w[free] = half_nu * x - y
            grad = 2 * s @ w
            if w.min() < -1e-10 or w.max() > cap + 1e-10:
                continue
            if all(
                (grad[i] >= 2 * half_nu - 1e-10) if st == 1 else (grad[i] <= 2 * half_nu + 1e-10)
                for i, st in enumerate(status)
                if st
            ):
                found.append((float(w @ s @ w), w, 2 * half_nu, status))
        var, w, nu, status = min(found, key=lambda r: r[0])
        binding = sorted(
            f"{'cap' if st == 2 else 'floor'}:{names[i]}" for i, st in enumerate(status) if st
        )
        assert sorted(_key(draft, "binding_limits")) == binding
        assert _close(draft, "volatility", math.sqrt(var))
        assert _close(draft, "budget_multiplier", nu)
        (wkey,) = [a.name for a in draft.answers if a.name.startswith("weight_")]
        assert _close(draft, wkey, w[names.index(wkey[len("weight_") :])])


def test_power_is_reachable_without_the_noncentral_t() -> None:
    """PS-EX-19 drew n from 20, where Phi(d sqrt(n) - t crit) missed the exact power by up to
    15%. From n = 50 that hand route, and (t crit + t_0.80) / sqrt(n), stay in their bands."""
    for draft in _drafts("probability", "PS-EX-19", range(12)):
        m = re.search(r"test of (\d+) daily.*Cohen's d of ([\d.]*\d)", draft.prompt)
        assert m is not None
        n, d = int(m[1]), float(m[2])
        assert n >= 50
        crit = tdist.ppf(0.975, n - 1)
        assert _close(draft, "power_at_effect_that_matters", norm.cdf(d * math.sqrt(n) - crit))
        mde = (crit + tdist.ppf(0.8, n - 1)) / math.sqrt(n)
        assert _close(draft, "minimum_detectable_effect", mde)


def test_martingale_ruin_accepts_the_renewal_approximation() -> None:
    """PS-EX-16's exact ruin chance needs a pass over every bet; (1 - q^k)^(bets / mean
    sequence length) ran 3.1% high on seed 2009, outside the old 3% band."""
    for draft in _drafts("probability", "PS-EX-16", range(2005, 2015)):
        m = re.search(
            r"bets (\d+) on .* probability ([\d.]+),.*bankroll of (\d+) .* at most (\d+) bets",
            draft.prompt,
        )
        assert m is not None
        stake, p, capital, bets = int(m[1]), float(m[2]), int(m[3]), int(m[4])
        q = 1 - p
        k = round(math.log2(capital / stake + 1))
        seq_bust = q**k
        survive = (1 - seq_bust) ** (bets / ((1 - seq_bust) / (1 - q)))
        ev = stake * (1 - seq_bust) / seq_bust * (1 - survive) - capital * (1 - survive)
        assert _close(draft, "max_losing_streak", k)
        assert _close(draft, "prob_bust", 1 - survive)
        assert _close(draft, "expected_value", ev)
        if float(_key(draft, "prob_bust")) < 0.95:  # one sequence's bust chance is no answer
            assert not _close(draft, "prob_bust", seq_bust)


def test_var_backtest_keys_follow_the_listed_losses_and_both_verdicts_occur() -> None:
    """PS-EX-12's Kupiec test rejected in about 10% of items ("no" was a safe guess); the
    99% VaR now runs on a volatility estimate up to 25% low, and both verdicts occur."""
    verdicts = set()
    for draft in _drafts("probability", "PS-EX-12", range(16)):
        m = re.search(
            r"daily (\d+)% VaR is a normal-model ([\d,.]+) .*?model\) is ([\d,.]+), every day "
            r"for (\d+) days",
            draft.prompt,
        )
        assert m is not None
        p = 1 - int(m[1]) / 100
        var, days = float(m[2].replace(",", "")), int(m[4])
        beyond = [r["loss"] for r in _data(draft)["largest_losses"] if r["loss"] > var]
        x = len(beyond)
        assert len(_data(draft)["largest_losses"]) > x
        lr = -2 * (
            (days - x) * math.log(1 - p)
            + x * math.log(p)
            - (days - x) * math.log(1 - x / days)
            - x * math.log(x / days)
        )
        kupiec = float(chi2.sf(lr, 1))
        assert _close(draft, "exceedances", x)
        assert _close(draft, "kupiec_pvalue", kupiec)
        assert _key(draft, "rejects_coverage_5pct") is (kupiec < 0.05)
        assert _close(draft, "average_loss_beyond_var", sum(beyond) / x)
        verdicts.add(kupiec < 0.05)
    assert verdicts == {True, False}


def test_yes_no_flags_are_not_safe_guesses() -> None:
    """PS-EX-04 (clears 95%), PS-EX-15 (full Kelly loses at the low end) and PR-EX-05 (edge
    at the lower bound) took one value in four to five items of six. Over 30 draws each value
    now occurs at least five times, and the keys follow from the shown numbers."""
    euler = 0.5772156649
    seen: dict[str, list[bool]] = {"PS-EX-04": [], "PS-EX-15": [], "PR-EX-05": []}
    for draft in _drafts("probability", "PS-EX-04", range(30)):
        m = re.search(
            r"\(([\d.]+) per day\) over (\d+) days, with skewness ([-\d.]+) and excess "
            r"kurtosis ([\d.]+)\. (\d+) variant",
            draft.prompt,
        )
        assert m is not None
        sr, n, skew, kurt, trials = float(m[1]), int(m[2]), float(m[3]), float(m[4]), int(m[5])
        sr0 = 0.0
        if trials > 1:
            v = float(re.search(r"variants was ([\d.e-]+)\.", draft.prompt)[1])  # type: ignore[index]
            sr0 = math.sqrt(v) * (
                (1 - euler) * norm.ppf(1 - 1 / trials) + euler * norm.ppf(1 - 1 / (trials * math.e))
            )
        z = (sr - sr0) * math.sqrt(n - 1) / math.sqrt(1 - skew * sr + (kurt + 2) / 4 * sr**2)
        assert _close(draft, "deflated_sharpe_ratio", norm.cdf(z))
        seen["PS-EX-04"].append(_key(draft, "clears_95"))
    for draft in _drafts("probability", "PS-EX-15", range(30)):
        m = re.search(
            r"wins ([\d.]+) per 1 staked with an estimated win probability of ([\d.]+) .*"
            r"probability as ([\d.]+) \(",
            draft.prompt,
        )
        assert m is not None
        b, p, low = float(m[1]), float(m[2]), float(m[3])
        f = p - (1 - p) / b
        growth = low * math.log(1 + b * f) + (1 - low) * math.log(1 - f)
        assert _close(draft, "growth_full_kelly_at_lower", growth)
        assert _key(draft, "full_kelly_loses_at_lower") is (growth < 0)
        seen["PS-EX-15"].append(growth < 0)
    for draft in _drafts("portfolio_risk", "PR-EX-05", range(30)):
        d = _data(draft)
        low, b = d["win_probability_lower"], d["payoff_ratio"]
        kelly_low = low - (1 - low) / b
        assert _close(draft, "kelly_lower", kelly_low)
        seen["PR-EX-05"].append(kelly_low > 0)
    for fid, flags in seen.items():
        assert min(flags.count(True), flags.count(False)) >= 5, fid


def test_regime_keys_say_what_they_count() -> None:
    """MR-EX-01's crisis_count was described only as 'days', and MR-EX-04's four keys as
    'days, fractional' or 'currency'."""
    (draft,) = _drafts("market_regimes", "MR-EX-01", range(1))[:1]
    assert "crisis days" in next(a.describe for a in draft.answers if a.name == "crisis_count")
    (draft,) = _drafts("market_regimes", "MR-EX-04", range(1))[:1]
    for a in draft.answers:
        assert "normal" in a.describe or "stressed" in a.describe
