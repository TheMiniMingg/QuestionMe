# pyright: reportArgumentType=false, reportAttributeAccessIssue=false, reportCallIssue=false
"""Probability checks: the CLT approximation, effect sizes and power, prior sensitivity,
proper scoring rules, Markov regimes, tail dependence and ruin in betting systems.

References: Berry (1941) and Esseen (1942); Cohen, *Statistical Power Analysis* (1988);
Gneiting and Raftery (2007) on scoring rules; Murphy (1973) for the Brier decomposition;
Joe, *Dependence Modeling with Copulas* (2014); Feller, volume 1, on gambler's ruin.
"""

from __future__ import annotations

import itertools
import math
import warnings as _warnings
from typing import Literal

import numpy as np
from pydantic import Field, model_validator
from scipy import stats as st

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import arr, rng, small_sample_warning

# --- CLT approximation -------------------------------------------------------------------


class CLTInput(CalcInput):
    sample: list[float] | None = Field(default=None, min_length=20, max_length=1_000_000)
    distribution: Literal["student_t", "lognormal"] | None = None
    df: float | None = Field(default=None, gt=2, le=1000, description="student_t only")
    sigma: float | None = Field(default=None, gt=0, le=5, description="lognormal only")
    n: int = Field(ge=1, le=100_000, description="Observations in the mean or sum")
    z: float = Field(default=2.0, gt=0, le=6, description="Tail point in standard errors")
    tail: Literal["lower", "upper"] = "lower"
    replications: int = Field(default=100_000, ge=1000, le=2_000_000)
    seed: int = Field(default=0, ge=0)
    adequate_relative_error: float = Field(default=0.2, gt=0, lt=1)

    @model_validator(mode="after")
    def _ok(self) -> CLTInput:
        if (self.sample is None) == (self.distribution is None):
            raise ValueError("give a sample or a distribution, not both")
        if self.distribution == "student_t" and self.df is None:
            raise ValueError("student_t needs df")
        if self.distribution == "lognormal" and self.sigma is None:
            raise ValueError("lognormal needs sigma")
        return self


class CLTOutput(CalcOutput):
    skewness: float
    excess_kurtosis: float
    normal_tail_probability: float
    exact_tail_probability: float
    """Simulated probability that the standardised mean is beyond z (bootstrap from the
    sample, or draws from the distribution)."""
    exact_standard_error: float
    relative_error: float
    """|normal - exact| / exact."""
    berry_esseen_bound: float | None
    """Worst-case gap between the CDFs (constant 0.4748)."""
    adequate: bool


@calc("stats.clt_approximation_error")
def clt_approximation_error(inputs: CLTInput) -> CLTOutput:
    """Is the normal approximation good enough for a mean of n skewed or heavy-tailed
    returns? Compares the normal tail probability with the exact (simulated) one."""
    i = inputs
    g = rng(i.seed)
    if i.sample is not None:
        base = arr(i.sample)
        mu, sd = float(base.mean()), float(base.std())

        def draw(k: int) -> np.ndarray:
            return base[g.integers(0, base.size, size=(k, i.n))]

        sk = float(st.skew(base))
        ku = float(st.kurtosis(base))
        third = float(np.mean(np.abs(base - mu) ** 3))
    elif i.distribution == "student_t":
        nu = float(i.df)  # type: ignore[arg-type]
        mu, sd = 0.0, math.sqrt(nu / (nu - 2))

        def draw(k: int) -> np.ndarray:
            return g.standard_t(nu, size=(k, i.n))

        sk = 0.0
        ku = 6 / (nu - 4) if nu > 4 else float("inf")
        third = float(st.t.expect(lambda x: abs(x) ** 3, args=(nu,))) if nu > 3 else float("inf")
    else:
        s2 = float(i.sigma) ** 2  # type: ignore[arg-type]
        mu, sd = math.exp(s2 / 2), math.sqrt((math.exp(s2) - 1) * math.exp(s2))

        def draw(k: int) -> np.ndarray:
            return g.lognormal(0.0, float(i.sigma), size=(k, i.n))  # type: ignore[arg-type]

        sk = (math.exp(s2) + 2) * math.sqrt(math.exp(s2) - 1)
        ku = math.exp(4 * s2) + 2 * math.exp(3 * s2) + 3 * math.exp(2 * s2) - 6
        third = float(st.lognorm.expect(lambda x: abs(x - mu) ** 3, args=(float(i.sigma),)))  # type: ignore[arg-type]
    if sd <= 0:
        raise CalcError("the sample has no spread")
    hits = 0
    total = 0
    chunk = max(1, 10_000_000 // i.n)
    while total < i.replications:
        k = min(chunk, i.replications - total)
        z = (draw(k).mean(axis=1) - mu) / (sd / math.sqrt(i.n))
        hits += int((z <= -i.z).sum() if i.tail == "lower" else (z >= i.z).sum())
        total += k
    exact = hits / total
    normal = float(st.norm.sf(i.z))
    rel = abs(normal - exact) / exact if exact > 0 else float("inf")
    be = 0.4748 * third / (sd**3 * math.sqrt(i.n)) if math.isfinite(third) else None
    se = math.sqrt(exact * (1 - exact) / total)
    adequate = math.isfinite(rel) and rel <= i.adequate_relative_error
    warnings = []
    if not adequate:
        warnings.append(
            f"The normal approximation misstates this tail probability by "
            f"{'over 100%' if not math.isfinite(rel) else f'{rel:.0%}'} at n={i.n}."
        )
    if exact > 0 and se / exact > 0.1:
        warnings.append("Too few simulated tail hits for a precise exact value; add replications.")
    return CLTOutput(
        skewness=sk,
        excess_kurtosis=ku if math.isfinite(ku) else 1e9,
        normal_tail_probability=normal,
        exact_tail_probability=exact,
        exact_standard_error=se,
        relative_error=rel if math.isfinite(rel) else 1e9,
        berry_esseen_bound=finite(be),
        adequate=adequate,
        warnings=warnings,
    )


# --- effect sizes ------------------------------------------------------------------------


class EffectSizeInput(CalcInput):
    sample: list[float] | None = Field(
        default=None, min_length=3, max_length=1_000_000, description="Per-trade returns"
    )
    sample_b: list[float] | None = Field(
        default=None, min_length=3, max_length=1_000_000, description="Comparison group"
    )
    cost_per_trade: float | None = Field(default=None, ge=0, description="Round trip, as a return")
    confidence: float = Field(default=0.95, gt=0.5, lt=1)


class EffectSizeOutput(CalcOutput):
    effect_per_trade: float
    """Mean return (one sample) or difference in means (two samples)."""
    ci: tuple[float, float]
    p_value: float
    cohens_d: float
    cohens_d_ci: tuple[float, float]
    cost_per_trade: float | None
    net_effect: float | None
    net_ci: tuple[float, float] | None
    effect_to_cost_ratio: float | None
    significant_but_too_small: bool | None
    """p < 0.05, yet the effect does not clearly exceed the cost of trading it."""


@calc("stats.effect_size_interval")
def effect_size_interval(inputs: EffectSizeInput) -> EffectSizeOutput:
    """Effect size with its interval (not only the p-value), in the same units as trading
    costs, so a significant but uneconomic effect is visible."""
    i = inputs
    if i.sample is None:
        raise CalcError("give sample")
    a = arr(i.sample)
    alpha = 1 - i.confidence
    if i.sample_b is None:
        n = a.size
        eff = float(a.mean())
        sd = float(a.std(ddof=1))
        se = sd / math.sqrt(n)
        dfree = n - 1
        p = float(st.ttest_1samp(a, 0.0).pvalue)
        d = eff / sd if sd > 0 else 0.0
        d_se = math.sqrt(1 / n + d * d / (2 * n))
    else:
        b = arr(i.sample_b)
        n1, n2 = a.size, b.size
        eff = float(a.mean() - b.mean())
        v1, v2 = float(a.var(ddof=1)), float(b.var(ddof=1))
        se = math.sqrt(v1 / n1 + v2 / n2)
        dfree = (
            (v1 / n1 + v2 / n2) ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1))
            if se > 0
            else n1 + n2 - 2
        )
        p = float(st.ttest_ind(a, b, equal_var=False).pvalue)
        sp = math.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
        d = eff / sp if sp > 0 else 0.0
        d_se = math.sqrt((n1 + n2) / (n1 * n2) + d * d / (2 * (n1 + n2)))
        n = n1 + n2
    tq = float(st.t.ppf(1 - alpha / 2, dfree))
    ci = (eff - tq * se, eff + tq * se)
    zq = float(st.norm.ppf(1 - alpha / 2))
    net = net_ci = ratio = small = None
    if i.cost_per_trade is not None:
        net = eff - i.cost_per_trade
        net_ci = (ci[0] - i.cost_per_trade, ci[1] - i.cost_per_trade)
        ratio = eff / i.cost_per_trade if i.cost_per_trade > 0 else None
        small = bool(p < 0.05 and net_ci[0] <= 0)
    warnings = small_sample_warning(n)
    if small:
        warnings.append(
            "Statistically significant, but after costs the effect is not clearly positive."
        )
    return EffectSizeOutput(
        effect_per_trade=eff,
        ci=ci,
        p_value=finite(p) if finite(p) is not None else 1.0,  # type: ignore[arg-type]
        cohens_d=d,
        cohens_d_ci=(d - zq * d_se, d + zq * d_se),
        cost_per_trade=i.cost_per_trade,
        net_effect=net,
        net_ci=net_ci,
        effect_to_cost_ratio=ratio,
        significant_but_too_small=small,
        warnings=warnings,
    )


# --- power -------------------------------------------------------------------------------


class PowerInput(CalcInput):
    test: Literal["one_sample_t", "two_sample_t", "proportion"]
    n: int = Field(ge=2, le=100_000_000, description="Sample size (per group for two samples)")
    effect_size: float | None = Field(
        default=None, description="t tests: standardised (Cohen's d); proportion: the true rate"
    )
    null_proportion: float | None = Field(default=None, gt=0, lt=1)
    alpha: float = Field(default=0.05, gt=0, lt=0.5)
    alternative: Literal["two-sided", "larger"] = "two-sided"
    target_power: float = Field(default=0.8, gt=0.05, lt=1)
    effect_that_matters: float | None = Field(
        default=None, description="Smallest effect worth acting on, same units as effect_size"
    )
    observed_p_value: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def _ok(self) -> PowerInput:
        if self.test == "proportion" and self.null_proportion is None:
            raise ValueError("proportion test needs null_proportion")
        return self


class PowerOutput(CalcOutput):
    power: float | None
    """At effect_size."""
    minimum_detectable_effect: float
    """Smallest effect this n detects with target power (standardised, or a rate)."""
    n_needed: int | None
    """Sample size for target power at effect_size."""
    power_at_effect_that_matters: float | None
    can_rule_out_effect_that_matters: bool | None
    """A non-significant result only rules out an effect the test had high power to find."""


def _scalar(value: object) -> float:
    """A float from a statsmodels result, which is sometimes a one-element array."""
    return float(np.asarray(value, dtype=float).reshape(-1)[0])


@calc("stats.power_analysis")
def power_analysis(inputs: PowerInput) -> PowerOutput:
    """Statistical power, the minimum detectable effect and the sample size needed, so a
    non-significant result is read for what it can and cannot rule out."""
    from statsmodels.stats.power import NormalIndPower, TTestIndPower, TTestPower
    from statsmodels.stats.proportion import proportion_effectsize

    i = inputs
    alt = "two-sided" if i.alternative == "two-sided" else "larger"

    def std_effect(e: float) -> float:
        if i.test == "proportion":
            if not 0 < e < 1:
                raise CalcError("proportion effects are rates between 0 and 1")
            return float(proportion_effectsize(e, i.null_proportion))
        return e

    nk = "nobs1"
    if i.test == "one_sample_t":
        eng = TTestPower()
        kw: dict = {}
        nk = "nobs"
    elif i.test == "two_sample_t":
        eng = TTestIndPower()
        kw = {"ratio": 1.0}
    else:
        eng = NormalIndPower()
        kw = {"ratio": 0.0}

    def power_at(e: float) -> float:
        es = std_effect(e)
        if es == 0:
            return i.alpha
        return float(
            eng.power(effect_size=abs(es), **{nk: i.n}, alpha=i.alpha, alternative=alt, **kw)
        )

    pw = power_at(i.effect_size) if i.effect_size is not None else None
    # The solver can land on the mirror (negative) root of a two-sided test; the smallest
    # detectable effect is a size, so report its magnitude.
    mde_std = abs(
        _scalar(
            eng.solve_power(
                effect_size=None,
                **{nk: i.n},
                alpha=i.alpha,
                power=i.target_power,
                alternative=alt,
                **kw,
            )
        )
    )
    if i.test == "proportion":
        # invert Cohen's h: h = 2 asin(sqrt(p)) - 2 asin(sqrt(p0))
        p0 = float(i.null_proportion)  # type: ignore[arg-type]
        mde = math.sin(min(math.pi / 2, math.asin(math.sqrt(p0)) + mde_std / 2)) ** 2
    else:
        mde = mde_std
    need = None
    unsolved = False
    if i.effect_size is not None and std_effect(i.effect_size) != 0:
        # The solver returns NaN, with a convergence warning, when no sample size it can
        # reach gives the target power (a tiny effect); the output says so instead.
        with _warnings.catch_warnings():
            _warnings.simplefilter("ignore")
            raw_n = _scalar(
                eng.solve_power(
                    effect_size=abs(std_effect(i.effect_size)),
                    **{nk: None},
                    alpha=i.alpha,
                    power=i.target_power,
                    alternative=alt,
                    **kw,
                )
            )
        if math.isfinite(raw_n):
            need = math.ceil(raw_n)
        else:
            unsolved = True
    pm = rule = None
    if i.effect_that_matters is not None:
        pm = power_at(i.effect_that_matters)
        rule = pm >= i.target_power
    warnings = []
    if unsolved:
        warnings.append(
            "No practical sample size reaches the target power for this effect size: it is "
            "too small to detect."
        )
    if i.observed_p_value is not None and i.observed_p_value >= i.alpha and rule is False:
        warnings.append(
            "Not significant, but the test was underpowered for the effect that matters: "
            "the result cannot rule that effect out."
        )
    return PowerOutput(
        power=pw,
        minimum_detectable_effect=mde,
        n_needed=need,
        power_at_effect_that_matters=pm,
        can_rule_out_effect_that_matters=rule,
        warnings=warnings,
    )


# --- prior sensitivity -------------------------------------------------------------------


class AltPrior(CalcInput):
    name: str = Field(max_length=200)
    alpha: float | None = Field(default=None, gt=0)
    beta: float | None = Field(default=None, gt=0)
    mean: float | None = None
    sd: float | None = Field(default=None, gt=0)


class PriorSensitivityInput(CalcInput):
    model: Literal["beta_binomial", "normal"]
    successes: int | None = Field(default=None, ge=0)
    trials: int | None = Field(default=None, ge=0)
    prior_alpha: float | None = Field(default=None, gt=0)
    prior_beta: float | None = Field(default=None, gt=0)
    data_mean: float | None = None
    data_standard_error: float | None = Field(default=None, gt=0)
    prior_mean: float | None = None
    prior_sd: float | None = Field(default=None, gt=0)
    decision_threshold: float = Field(description="Decide yes when the posterior mean exceeds it")
    alternative_priors: list[AltPrior] = Field(default_factory=list, max_length=50)
    credible: float = Field(default=0.9, gt=0.5, lt=1)

    @model_validator(mode="after")
    def _ok(self) -> PriorSensitivityInput:
        if self.model == "beta_binomial":
            need = (self.successes, self.trials, self.prior_alpha, self.prior_beta)
            if any(v is None for v in need):
                raise ValueError("beta_binomial needs successes, trials, prior_alpha, prior_beta")
            if self.successes > self.trials:  # type: ignore[operator]
                raise ValueError("successes cannot exceed trials")
        else:
            need2 = (self.data_mean, self.data_standard_error, self.prior_mean, self.prior_sd)
            if any(v is None for v in need2):
                raise ValueError(
                    "normal needs data_mean, data_standard_error, prior_mean, prior_sd"
                )
        return self


class PosteriorRow(CalcRecord):
    prior: str
    posterior_mean: float
    lower: float
    upper: float
    decision: bool


class PriorSensitivityOutput(CalcOutput):
    prior_share_of_posterior: float
    """Share of the posterior's weight (precision, or pseudo-counts) that comes from the prior."""
    posterior: PosteriorRow
    weak_prior: PosteriorRow
    decision_flips_with_weak_prior: bool
    alternatives: list[PosteriorRow]
    decision_flips_under_any_alternative: bool


@calc("stats.prior_sensitivity")
def prior_sensitivity(inputs: PriorSensitivityInput) -> PriorSensitivityOutput:
    """How much of a Bayesian estimate comes from the prior, and whether the decision
    survives a weak prior or the alternatives given."""
    i = inputs
    tail = (1 - i.credible) / 2

    def beta_row(name: str, a0: float, b0: float) -> PosteriorRow:
        a, b = a0 + i.successes, b0 + i.trials - i.successes  # type: ignore[operator]
        m = a / (a + b)
        return PosteriorRow(
            prior=name,
            posterior_mean=m,
            lower=float(st.beta.ppf(tail, a, b)),
            upper=float(st.beta.ppf(1 - tail, a, b)),
            decision=m > i.decision_threshold,
        )

    def normal_row(name: str, m0: float, s0: float) -> PosteriorRow:
        pp, dp = 1 / s0**2, 1 / i.data_standard_error**2  # type: ignore[operator]
        m = (pp * m0 + dp * i.data_mean) / (pp + dp)  # type: ignore[operator]
        s = math.sqrt(1 / (pp + dp))
        zq = float(st.norm.ppf(1 - tail))
        return PosteriorRow(
            prior=name,
            posterior_mean=m,
            lower=m - zq * s,
            upper=m + zq * s,
            decision=m > i.decision_threshold,
        )

    alts = []
    if i.model == "beta_binomial":
        a0, b0 = float(i.prior_alpha), float(i.prior_beta)  # type: ignore[arg-type]
        post = beta_row("stated", a0, b0)
        weak = beta_row("uniform Beta(1,1)", 1.0, 1.0)
        share = (a0 + b0) / (a0 + b0 + i.trials)  # type: ignore[operator]
        for p in i.alternative_priors:
            if p.alpha is None or p.beta is None:
                raise CalcError(f"alternative prior {p.name!r} needs alpha and beta")
            alts.append(beta_row(p.name, p.alpha, p.beta))
    else:
        m0, s0 = float(i.prior_mean), float(i.prior_sd)  # type: ignore[arg-type]
        post = normal_row("stated", m0, s0)
        weak = normal_row("wide (100x the data standard error)", m0, 100 * i.data_standard_error)  # type: ignore[operator]
        pp, dp = 1 / s0**2, 1 / i.data_standard_error**2  # type: ignore[operator]
        share = pp / (pp + dp)
        for p in i.alternative_priors:
            if p.mean is None or p.sd is None:
                raise CalcError(f"alternative prior {p.name!r} needs mean and sd")
            alts.append(normal_row(p.name, p.mean, p.sd))
    flips = post.decision != weak.decision
    warnings = []
    if share > 0.5:
        warnings.append(f"The prior supplies {share:.0%} of the posterior's weight.")
    if flips:
        warnings.append("The decision changes under a weak prior: the prior carries it.")
    return PriorSensitivityOutput(
        prior_share_of_posterior=share,
        posterior=post,
        weak_prior=weak,
        decision_flips_with_weak_prior=flips,
        alternatives=alts,
        decision_flips_under_any_alternative=any(a.decision != post.decision for a in alts),
        warnings=warnings,
    )


# --- scoring rules -----------------------------------------------------------------------


class ScoringInput(CalcInput):
    forecasts: dict[str, list[float]] = Field(
        min_length=1, max_length=50, description="Forecaster name -> probability per event"
    )
    outcomes: list[int] = Field(min_length=10, max_length=1_000_000)
    bins: int = Field(default=10, ge=2, le=50)

    @model_validator(mode="after")
    def _ok(self) -> ScoringInput:
        if any(o not in (0, 1) for o in self.outcomes):
            raise ValueError("outcomes must be 0 or 1")
        for k, v in self.forecasts.items():
            if len(v) != len(self.outcomes):
                raise ValueError(f"forecaster {k!r} has a different number of forecasts")
            if any(not 0 <= p <= 1 for p in v):
                raise ValueError(f"forecaster {k!r} has probabilities outside 0-1")
        return self


class ForecasterScore(CalcRecord):
    name: str
    log_loss: float
    brier_score: float
    reliability: float
    """Calibration error term of the Brier decomposition (lower is better calibrated)."""
    resolution: float
    """How far forecasts move from the base rate when they should (higher is sharper)."""
    uncertainty: float
    sharpness: float
    """Variance of the forecasts."""
    brier_skill_score: float | None
    """1 - Brier / Brier of always forecasting the base rate."""


class ScoringOutput(CalcOutput):
    base_rate: float
    scores: list[ForecasterScore]
    best_log_loss: str
    best_brier: str
    best_calibrated: str
    sharpest: str


@calc("stats.scoring_rules")
def scoring_rules(inputs: ScoringInput) -> ScoringOutput:
    """Compare probability forecasters by proper scoring rules (log loss, Brier) and the
    Murphy decomposition into calibration (reliability) and sharpness (resolution)."""
    y = np.asarray(inputs.outcomes, float)
    base = float(y.mean())
    unc = base * (1 - base)
    rows = []
    for name, f in inputs.forecasts.items():
        p = np.asarray(f, float)
        pc = np.clip(p, 1e-15, 1 - 1e-15)
        ll = float(-np.mean(y * np.log(pc) + (1 - y) * np.log(1 - pc)))
        bs = float(np.mean((p - y) ** 2))
        idx = np.minimum((p * inputs.bins).astype(int), inputs.bins - 1)
        rel = res = 0.0
        for b in range(inputs.bins):
            m = idx == b
            if not m.any():
                continue
            w = m.mean()
            fb, ob = float(p[m].mean()), float(y[m].mean())
            rel += w * (fb - ob) ** 2
            res += w * (ob - base) ** 2
        rows.append(
            ForecasterScore(
                name=name,
                log_loss=ll,
                brier_score=bs,
                reliability=rel,
                resolution=res,
                uncertainty=unc,
                sharpness=float(p.var()),
                brier_skill_score=1 - bs / unc if unc > 0 else None,
            )
        )
    warnings = small_sample_warning(y.size, 100, "outcomes for comparing forecasters")
    return ScoringOutput(
        base_rate=base,
        scores=rows,
        best_log_loss=min(rows, key=lambda r: r.log_loss).name,
        best_brier=min(rows, key=lambda r: r.brier_score).name,
        best_calibrated=min(rows, key=lambda r: r.reliability).name,
        sharpest=max(rows, key=lambda r: r.resolution).name,
        warnings=warnings,
    )


# --- Markov chains -----------------------------------------------------------------------


class MarkovInput(CalcInput):
    counts: list[list[int]] | None = Field(default=None, description="Transition counts i -> j")
    sequence: list[str | int] | None = Field(default=None, min_length=2, max_length=10_000_000)
    state_names: list[str] | None = None
    confidence: float = Field(default=0.95, gt=0.5, lt=1)

    @model_validator(mode="after")
    def _ok(self) -> MarkovInput:
        if (self.counts is None) == (self.sequence is None):
            raise ValueError("give counts or sequence, not both")
        return self


class StateStats(CalcRecord):
    state: str
    exits_observed: int
    """Transitions out of this state to another state."""
    visits: int
    stay_probability: float
    stay_ci: tuple[float, float]
    expected_duration: float | None
    """1 / (1 - stay probability), in periods."""
    duration_range: tuple[float | None, float | None]
    """Expected duration at the ends of the stay-probability interval."""
    stationary_share: float


class MarkovOutput(CalcOutput):
    states: list[str]
    transition_matrix: list[list[float]]
    lower: list[list[float]]
    upper: list[list[float]]
    state_stats: list[StateStats]
    min_transitions_observed: int
    """Fewest observed exits from any state."""
    transition_ci_width: float
    """Width of the widest interval on a transition probability."""


def _wilson(k: int, n: int, z: float) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


@calc("stats.markov_chain_stats")
def markov_chain_stats(inputs: MarkovInput) -> MarkovOutput:
    """Regime transition probabilities with intervals, the stationary distribution and the
    expected time in each state, from counts or a state sequence."""
    if inputs.counts is not None:
        c = np.asarray(inputs.counts, int)
        if c.ndim != 2 or c.shape[0] != c.shape[1] or c.shape[0] < 2:
            raise CalcError("counts must be a square matrix with at least two states")
        if np.any(c < 0):
            raise CalcError("counts must be non-negative")
        names = inputs.state_names or [str(k) for k in range(c.shape[0])]
    else:
        seq = [str(s) for s in inputs.sequence]  # type: ignore[union-attr]
        names = inputs.state_names or sorted(set(seq))
        pos = {s: k for k, s in enumerate(names)}
        if any(s not in pos for s in seq):
            raise CalcError("the sequence has states missing from state_names")
        c = np.zeros((len(names), len(names)), int)
        for a, b in itertools.pairwise(seq):
            c[pos[a], pos[b]] += 1
    if len(names) != c.shape[0]:
        raise CalcError("state_names must match the number of states")
    k = c.shape[0]
    rows = c.sum(axis=1)
    if np.any(rows == 0):
        raise CalcError("a state is never left or visited; drop it or add data")
    p = c / rows[:, None]
    z = float(st.norm.ppf(0.5 + inputs.confidence / 2))
    lo = np.zeros((k, k))
    hi = np.zeros((k, k))
    for a in range(k):
        for b in range(k):
            lo[a, b], hi[a, b] = _wilson(int(c[a, b]), int(rows[a]), z)
    w, v = np.linalg.eig(p.T)
    j = int(np.argmin(np.abs(w - 1)))
    pi = np.real(v[:, j])
    pi = pi / pi.sum()
    stats = []
    for a in range(k):
        stay = float(p[a, a])
        dur = 1 / (1 - stay) if stay < 1 else None
        d_lo = 1 / (1 - lo[a, a]) if lo[a, a] < 1 else None
        d_hi = 1 / (1 - hi[a, a]) if hi[a, a] < 1 else None
        stats.append(
            StateStats(
                state=names[a],
                exits_observed=int(rows[a] - c[a, a]),
                visits=int(rows[a]),
                stay_probability=stay,
                stay_ci=(float(lo[a, a]), float(hi[a, a])),
                expected_duration=dur,
                duration_range=(d_lo, d_hi),
                stationary_share=float(pi[a]),
            )
        )
    min_exits = min(s.exits_observed for s in stats)
    width = float((hi - lo).max())
    warnings = []
    if min_exits < 10:
        warnings.append(
            f"A state was left only {min_exits} times: its persistence and expected duration "
            "are barely estimated."
        )
    return MarkovOutput(
        states=names,
        transition_matrix=p.tolist(),
        lower=lo.tolist(),
        upper=hi.tolist(),
        state_stats=stats,
        min_transitions_observed=min_exits,
        transition_ci_width=width,
        warnings=warnings,
    )


# --- tail dependence ---------------------------------------------------------------------


class TailDependenceInput(CalcInput):
    x: list[float] = Field(min_length=100, max_length=1_000_000)
    y: list[float] = Field(min_length=100, max_length=1_000_000)
    tail_quantile: float = Field(default=0.05, gt=0, le=0.25)

    @model_validator(mode="after")
    def _ok(self) -> TailDependenceInput:
        if len(self.x) != len(self.y):
            raise ValueError("x and y must be the same length")
        return self


class TailDependenceOutput(CalcOutput):
    pearson: float
    kendall_tau: float
    worst_days_corr: float
    """Correlation on the days x is in its worst tail_quantile."""
    lower_tail_dependence: float
    """P(both below their q-quantile) / q, from ranks."""
    upper_tail_dependence: float
    gaussian_benchmark: float
    """The same quantity under a Gaussian copula with the same Kendall tau."""
    best_copula: Literal["gaussian", "student_t"]
    student_t_df: float | None
    log_likelihood_gain_t_over_gaussian: float


def _t_copula_ll(u: np.ndarray, v: np.ndarray, rho: float, nu: float) -> float:
    x, y = st.t.ppf(u, nu), st.t.ppf(v, nu)
    r2 = 1 - rho * rho
    q = (x * x - 2 * rho * x * y + y * y) / (nu * r2)
    from scipy.special import gammaln

    log_c2 = gammaln((nu + 2) / 2) - gammaln(nu / 2) - math.log(nu * math.pi) - 0.5 * math.log(r2)
    ll2 = log_c2 - (nu + 2) / 2 * np.log1p(q)
    return float(np.sum(ll2 - st.t.logpdf(x, nu) - st.t.logpdf(y, nu)))


def _gauss_copula_ll(u: np.ndarray, v: np.ndarray, rho: float) -> float:
    x, y = st.norm.ppf(u), st.norm.ppf(v)
    r2 = 1 - rho * rho
    return float(
        np.sum(-0.5 * math.log(r2) - (rho * rho * (x * x + y * y) - 2 * rho * x * y) / (2 * r2))
    )


@calc("stats.tail_dependence")
def tail_dependence(inputs: TailDependenceInput) -> TailDependenceOutput:
    """Dependence in the tails, not just on average: correlation on the worst days, empirical
    tail dependence, and whether a Gaussian or Student-t copula fits better."""
    x, y = arr(inputs.x), arr(inputs.y)
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        raise CalcError("x and y both need some variation")
    n = x.size
    q = inputs.tail_quantile
    u = st.rankdata(x) / (n + 1)
    v = st.rankdata(y) / (n + 1)
    tau = float(st.kendalltau(x, y).statistic)
    rho = math.sin(math.pi * tau / 2)
    rho = max(min(rho, 0.999), -0.999)
    worst = x <= np.quantile(x, q)
    wc = float(np.corrcoef(x[worst], y[worst])[0, 1]) if worst.sum() > 2 else 0.0
    lower = float(np.mean((u <= q) & (v <= q)) / q)
    upper = float(np.mean((u > 1 - q) & (v > 1 - q)) / q)
    zq = float(st.norm.ppf(q))
    bench = float(st.multivariate_normal(mean=[0, 0], cov=[[1, rho], [rho, 1]]).cdf([zq, zq]) / q)
    g_ll = _gauss_copula_ll(u, v, rho)
    best_nu, best_ll = None, -math.inf
    for nu in (2.5, 3, 4, 5, 6, 8, 10, 15, 20, 30, 50):
        ll = _t_copula_ll(u, v, rho, nu)
        if ll > best_ll:
            best_nu, best_ll = float(nu), ll
    gain = best_ll - g_ll
    # one extra parameter: prefer t only if the likelihood gain clears a 5% chi2(1) bar
    t_better = gain > 1.92
    warnings = small_sample_warning(int((u <= q).sum()), 20, "tail observations")
    if lower > bench + 0.1:
        warnings.append(
            "Losses coincide in the tail more often than a Gaussian copula with the same "
            "correlation allows."
        )
    return TailDependenceOutput(
        pearson=float(np.corrcoef(x, y)[0, 1]),
        kendall_tau=tau,
        worst_days_corr=finite(wc) or 0.0,
        lower_tail_dependence=lower,
        upper_tail_dependence=upper,
        gaussian_benchmark=bench,
        best_copula="student_t" if t_better else "gaussian",
        student_t_df=best_nu if t_better else None,
        log_likelihood_gain_t_over_gaussian=gain,
        warnings=warnings,
    )


# --- gambler's ruin and martingale betting -------------------------------------------------


class GamblersRuinInput(CalcInput):
    mode: Literal["classic", "martingale"]
    win_probability: float = Field(gt=0, lt=1)
    start_units: int | None = Field(default=None, ge=1, le=1_000_000, description="classic")
    target_units: int | None = Field(default=None, ge=2, le=10_000_000, description="classic")
    base_stake: float | None = Field(default=None, gt=0, description="martingale")
    multiplier: float = Field(
        default=2.0, gt=1, le=10, description="martingale: stake x after a loss"
    )
    payout: float = Field(default=1.0, gt=0, description="Win per unit staked")
    capital: float | None = Field(default=None, gt=0, description="martingale: bankroll")
    rounds: int = Field(default=1000, ge=1, le=1_000_000)


class GamblersRuinOutput(CalcOutput):
    prob_ruin: float
    """Classic: probability of hitting zero before the target. Martingale: probability of a
    busting losing streak within the rounds."""
    expected_value: float
    """Expected profit over the game (classic: per unit bet; martingale: over the rounds,
    including the bust)."""
    max_losing_streak_affordable: int | None
    bust_loss: float | None
    prob_sequence_wins: float | None
    """Martingale: chance a betting sequence ends in its small win."""
    expected_value_per_bet: float


@calc("stats.gamblers_ruin")
def gamblers_ruin(inputs: GamblersRuinInput) -> GamblersRuinOutput:
    """Ruin probability for a random walk, or for a doubling (martingale) system with a
    bankroll cap: frequent small wins hide a rare loss of the whole bankroll."""
    i = inputs
    p = i.win_probability
    ev_bet = p * i.payout - (1 - p)
    if i.mode == "classic":
        if i.start_units is None or i.target_units is None:
            raise CalcError("classic mode needs start_units and target_units")
        if i.start_units >= i.target_units:
            raise CalcError("start_units must be below target_units")
        if i.payout != 1.0:
            raise CalcError("classic mode assumes even payout (one unit won or lost)")
        a, n = i.start_units, i.target_units
        if abs(p - 0.5) < 1e-15:
            ruin = 1 - a / n
        else:
            lr = math.log((1 - p) / p)
            la, ln_ = a * lr, n * lr
            if ln_ > 0:
                # divide through by r^n so nothing overflows
                ruin = -math.expm1(la - ln_) / -math.expm1(-ln_)
            else:
                ruin = (math.exp(la) - math.exp(ln_)) / -math.expm1(ln_)
            ruin = min(max(ruin, 0.0), 1.0)
        ev = (1 - ruin) * (n - a) - ruin * a
        return GamblersRuinOutput(
            prob_ruin=ruin,
            expected_value=ev,
            max_losing_streak_affordable=None,
            bust_loss=None,
            prob_sequence_wins=None,
            expected_value_per_bet=ev_bet,
        )
    if i.base_stake is None or i.capital is None:
        raise CalcError("martingale mode needs base_stake and capital")
    stakes = []
    spent = 0.0
    while True:
        s = i.base_stake * i.multiplier ** len(stakes)
        if spent + s > i.capital + 1e-9:
            break
        stakes.append(s)
        spent += s
        if len(stakes) > 200:
            break
    big_l = len(stakes)
    if big_l == 0:
        raise CalcError("the capital does not cover the base stake")
    bust_loss = sum(stakes)
    # DP over rounds: state = current losing streak (0..L-1); bust is absorbing
    state = np.zeros(big_l)
    state[0] = 1.0
    busted = 0.0
    ev = 0.0
    st_arr = np.asarray(stakes)
    for _ in range(i.rounds):
        ev += float(state @ (st_arr * ev_bet))
        new = np.zeros(big_l)
        new[0] = p * state.sum()
        new[1:] = (1 - p) * state[:-1]
        busted += (1 - p) * state[-1]
        state = new
    seq_win = 1 - (1 - p) ** big_l
    warnings = []
    if ev_bet <= 0:
        warnings.append(
            "Each bet has non-positive expected value: no staking pattern makes the system win "
            "on average; the doubling only trades many small wins for one large loss."
        )
    return GamblersRuinOutput(
        prob_ruin=float(busted),
        expected_value=ev,
        max_losing_streak_affordable=big_l,
        bust_loss=bust_loss,
        prob_sequence_wins=seq_win,
        expected_value_per_bet=ev_bet,
        warnings=warnings,
    )


class SizedTrade(CalcInput):
    pnl: float
    size: float = Field(gt=0)


class SizingScanInput(CalcInput):
    trades: list[SizedTrade] = Field(min_length=5, max_length=1_000_000)
    equity: float = Field(gt=0, description="Account equity")
    extra_losses: int = Field(default=2, ge=0, le=20)


class SizingScanOutput(CalcOutput):
    size_up_after_loss: bool
    """Size rises after losses on average (and more than after wins)."""
    mean_size_ratio_after_loss: float | None
    mean_size_ratio_after_win: float | None
    share_increases_after_loss: float | None
    longest_losing_streak: int
    inferred_multiplier: float
    loss_per_unit_size: float | None
    max_loss_streak_cost: float | None
    """Capital to follow the rule through the longest streak plus extra_losses more losses,
    as a share of equity."""


@calc("stats.sizing_sequence_scan")
def sizing_sequence_scan(inputs: SizingScanInput) -> SizingScanOutput:
    """Scan a trade log for size raised after losses (martingale betting) and the capital
    the rule needs through a losing streak."""
    t = inputs.trades
    after_loss = [t[k + 1].size / t[k].size for k in range(len(t) - 1) if t[k].pnl < 0]
    after_win = [t[k + 1].size / t[k].size for k in range(len(t) - 1) if t[k].pnl > 0]
    ml = float(np.mean(after_loss)) if after_loss else None
    mw = float(np.mean(after_win)) if after_win else None
    inc = float(np.mean(np.asarray(after_loss) > 1.0 + 1e-9)) if after_loss else None
    up = bool(ml is not None and ml > 1.05 and (mw is None or ml > mw + 0.05))
    streak = best = 0
    for tr in t:
        streak = streak + 1 if tr.pnl < 0 else 0
        best = max(best, streak)
    mult = float(np.median(after_loss)) if after_loss and up else 1.0
    mult = max(mult, 1.0)
    losers = [-tr.pnl / tr.size for tr in t if tr.pnl < 0]
    lpu = float(np.mean(losers)) if losers else None
    cost = None
    if lpu is not None:
        start_sizes = [t[k + 1].size for k in range(len(t) - 1) if t[k].pnl >= 0] or [t[0].size]
        s0 = float(np.median(start_sizes))
        n = best + inputs.extra_losses
        total = sum(s0 * mult**j for j in range(n))
        cost = lpu * total / inputs.equity
    warnings = []
    if up:
        warnings.append(
            f"Size rises after losses (x{ml:.2f} on average): a doubling-style rule needs "
            "capital that grows geometrically with the losing streak."
        )
    if cost is not None and cost > 0.5:
        warnings.append(
            f"Following the rule through the longest streak plus {inputs.extra_losses} losses "
            f"costs {cost:.0%} of equity."
        )
    return SizingScanOutput(
        size_up_after_loss=up,
        mean_size_ratio_after_loss=ml,
        mean_size_ratio_after_win=mw,
        share_increases_after_loss=inc,
        longest_losing_streak=best,
        inferred_multiplier=mult,
        loss_per_unit_size=lpu,
        max_loss_streak_cost=cost,
        warnings=warnings,
    )
