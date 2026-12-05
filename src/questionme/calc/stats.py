# pyright: reportArgumentType=false, reportAttributeAccessIssue=false, reportOperatorIssue=false, reportReturnType=false
# (scipy's type stubs return arrays for scalar calls; tests check the values.)
"""Probability, statistics and inference for small, noisy, overlapping financial samples.

References: Wilson (1927); Newey and West (1987); Politis and Romano (1994); Benjamini and
Hochberg (1995); Benjamini and Yekutieli (2001); Holm (1979); Lo (2002) and Mertens (2002)
on the Sharpe ratio's standard error; Bailey and Lopez de Prado (2012, 2014) on the
probabilistic and deflated Sharpe ratio; Brier (1950) and Murphy (1973); Tufte (1983) on
the lie factor; Mantel and Haenszel (1959).
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Literal

import numpy as np
from pydantic import Field, computed_field, model_validator
from scipy import stats as st

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import (
    SMALL_SAMPLE,
    SMALL_SAMPLE_TAILS,
    FloatArray,
    arr,
    rng,
    small_sample_warning,
)

Values = list[float]
Confidence = float
Statistic = Literal["mean", "median", "std", "sharpe", "win_rate", "sum"]


def _conf_field(default: float = 0.95):
    return Field(default=default, gt=0.5, lt=1.0, description="Two-sided confidence level")


# --------------------------------------------------------------------------------------
# Descriptive
# --------------------------------------------------------------------------------------


class SummaryInput(CalcInput):
    values: Values = Field(min_length=1, max_length=1_000_000)


class SummaryOutput(CalcOutput):
    n: int
    mean: float
    median: float
    std: float | None
    """Sample standard deviation (n - 1)."""
    min: float
    max: float
    q05: float
    q25: float
    q75: float
    q95: float
    sum: float
    share_positive: float
    skewness: float | None
    excess_kurtosis: float | None

    @computed_field
    @property
    def mean_value(self) -> float:
        return self.mean

    @computed_field
    @property
    def median_value(self) -> float:
        return self.median


@calc("stats.summary_statistics")
def summary_statistics(inputs: SummaryInput) -> SummaryOutput:
    """Count, mean, median, spread, quantiles and shape of a list of numbers."""
    x = arr(inputs.values)
    n = x.size
    std = float(x.std(ddof=1)) if n > 1 else None
    q = np.quantile(x, [0.05, 0.25, 0.75, 0.95])
    warnings = small_sample_warning(n)
    if std and abs(x.mean() - np.median(x)) > 0.5 * std:
        warnings.append(
            "Mean and median differ by over half a standard deviation: a few values "
            "drive the average."
        )
    return SummaryOutput(
        n=n,
        mean=float(x.mean()),
        median=float(np.median(x)),
        std=std,
        min=float(x.min()),
        max=float(x.max()),
        q05=float(q[0]),
        q25=float(q[1]),
        q75=float(q[2]),
        q95=float(q[3]),
        sum=float(x.sum()),
        share_positive=float((x > 0).mean()),
        skewness=finite(st.skew(x, bias=False)) if n > 2 and std else None,
        excess_kurtosis=finite(st.kurtosis(x, bias=False)) if n > 3 and std else None,
        warnings=warnings,
    )


class MomentsOutput(CalcOutput):
    n: int
    mean: float
    variance: float
    std: float
    skewness: float
    excess_kurtosis: float
    jarque_bera: float
    jarque_bera_p: float
    normal_plausible: bool
    """False when Jarque-Bera rejects normality at 5%."""


@calc("stats.moments")
def moments(inputs: SummaryInput) -> MomentsOutput:
    """Mean, variance, skewness and excess kurtosis, with a Jarque-Bera test of normality."""
    x = arr(inputs.values, min_n=4)
    if x.std() == 0:
        raise CalcError("all values are equal; higher moments are undefined")
    jb = st.jarque_bera(x)
    warnings = small_sample_warning(x.size, SMALL_SAMPLE_TAILS, "observations for tail shape")
    return MomentsOutput(
        n=x.size,
        mean=float(x.mean()),
        variance=float(x.var(ddof=1)),
        std=float(x.std(ddof=1)),
        skewness=float(st.skew(x, bias=False)),
        excess_kurtosis=float(st.kurtosis(x, bias=False)),
        jarque_bera=float(jb.statistic),
        jarque_bera_p=float(jb.pvalue),
        normal_plausible=bool(jb.pvalue >= 0.05),
        warnings=warnings,
    )


class TailInput(CalcInput):
    values: Values = Field(min_length=10, max_length=1_000_000)
    thresholds_sd: list[float] = Field(default=[2.0, 3.0, 4.0], min_length=1, max_length=10)


class TailRow(CalcRecord):
    threshold_sd: float
    observed: int
    expected_normal: float
    ratio: float | None
    observed_down: int
    observed_up: int
    p_value_excess: float
    """Binomial probability of at least this many beyond the threshold if returns were normal."""


class TailOutput(CalcOutput):
    n: int
    rows: list[TailRow]
    worst_sd: float
    """Most extreme observation, in standard deviations from the mean."""


@calc("stats.empirical_tail_frequency")
def empirical_tail_frequency(inputs: TailInput) -> TailOutput:
    """How often moves beyond k standard deviations happen, against what a normal model expects."""
    x = arr(inputs.values)
    sd = x.std(ddof=1)
    if sd == 0:
        raise CalcError("all values are equal")
    z = (x - x.mean()) / sd
    n = x.size
    rows = []
    for k in inputs.thresholds_sd:
        p = 2 * st.norm.sf(k)
        obs = int((np.abs(z) > k).sum())
        exp = n * p
        rows.append(
            TailRow(
                threshold_sd=k,
                observed=obs,
                expected_normal=exp,
                ratio=obs / exp if exp > 0 else None,
                observed_down=int((z < -k).sum()),
                observed_up=int((z > k).sum()),
                p_value_excess=float(st.binom.sf(obs - 1, n, p)),
            )
        )
    warnings = small_sample_warning(n, SMALL_SAMPLE_TAILS, "observations for tail frequencies")
    return TailOutput(n=n, rows=rows, worst_sd=float(z[np.argmax(np.abs(z))]), warnings=warnings)


# --------------------------------------------------------------------------------------
# Rates and win rates
# --------------------------------------------------------------------------------------


class WilsonInput(CalcInput):
    successes: int = Field(ge=0)
    trials: int = Field(gt=0)
    confidence: float = _conf_field()

    @model_validator(mode="after")
    def _ok(self) -> WilsonInput:
        if self.successes > self.trials:
            raise ValueError("successes cannot exceed trials")
        return self


class WilsonOutput(CalcOutput):
    rate: float
    lower: float
    upper: float
    exact_lower: float
    """Clopper-Pearson exact interval, for comparison."""
    exact_upper: float
    confidence: float


def _wilson(k: int, n: int, conf: float) -> tuple[float, float]:
    z = st.norm.ppf(0.5 + conf / 2)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


@calc("stats.wilson_interval")
def wilson_interval(inputs: WilsonInput) -> WilsonOutput:
    """Confidence interval for a win rate or hit rate (Wilson score), with the exact interval."""
    k, n, c = inputs.successes, inputs.trials, inputs.confidence
    lo, hi = _wilson(k, n, c)
    ci = st.binomtest(k, n).proportion_ci(confidence_level=c, method="exact")
    return WilsonOutput(
        rate=k / n,
        lower=lo,
        upper=hi,
        exact_lower=float(ci.low),
        exact_upper=float(ci.high),
        confidence=c,
        warnings=small_sample_warning(n, SMALL_SAMPLE, "trials"),
    )


class BreakevenInput(CalcInput):
    average_win: float = Field(gt=0, description="Average gain on winners (positive)")
    average_loss: float = Field(gt=0, description="Average loss on losers (positive number)")
    cost_per_trade: float = Field(default=0.0, ge=0)
    wins: int | None = Field(default=None, ge=0, description="Observed wins, to compare")
    trials: int | None = Field(default=None, gt=0)
    confidence: float = _conf_field()


class BreakevenOutput(CalcOutput):
    breakeven_win_rate: float
    payoff_ratio: float
    observed_win_rate: float | None
    observed_lower: float | None
    observed_upper: float | None
    expectancy_per_trade: float | None
    clears_breakeven: Literal["yes", "no", "undetermined"] | None
    """'yes' only if the whole interval is above breakeven."""

    @computed_field
    @property
    def interval_includes_breakeven(self) -> bool | None:
        if self.observed_lower is None or self.observed_upper is None:
            return None
        return self.observed_lower <= self.breakeven_win_rate <= self.observed_upper


@calc("stats.breakeven_win_rate")
def breakeven_win_rate(inputs: BreakevenInput) -> BreakevenOutput:
    """The win rate needed to break even given average win, loss and costs, against the observed."""
    i = inputs
    be = (i.average_loss + i.cost_per_trade) / (i.average_win + i.average_loss)
    obs = lo = hi = exp = None
    verdict = None
    warnings: list[str] = []
    if be >= 1:
        warnings.append("Costs exceed the average win: no win rate breaks even.")
    if i.wins is not None and i.trials is not None:
        if i.wins > i.trials:
            raise CalcError("wins cannot exceed trials")
        obs = i.wins / i.trials
        lo, hi = _wilson(i.wins, i.trials, i.confidence)
        exp = obs * i.average_win - (1 - obs) * i.average_loss - i.cost_per_trade
        verdict = "yes" if lo > be else ("no" if hi < be else "undetermined")
        warnings += small_sample_warning(i.trials, SMALL_SAMPLE, "trades")
    return BreakevenOutput(
        breakeven_win_rate=min(be, 1.0),
        payoff_ratio=i.average_win / i.average_loss,
        observed_win_rate=obs,
        observed_lower=lo,
        observed_upper=hi,
        expectancy_per_trade=exp,
        clears_breakeven=verdict,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Bootstrap
# --------------------------------------------------------------------------------------


def _stat(x: FloatArray, which: Statistic, axis: int = -1) -> FloatArray:
    if which == "mean":
        return x.mean(axis=axis)
    if which == "median":
        return np.median(x, axis=axis)
    if which == "std":
        return x.std(axis=axis, ddof=1)
    if which == "sum":
        return x.sum(axis=axis)
    if which == "win_rate":
        return (x > 0).mean(axis=axis)
    sd = x.std(axis=axis, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 0, x.mean(axis=axis) / sd, np.nan)


class BootstrapInput(CalcInput):
    values: Values = Field(min_length=2, max_length=200_000)
    statistic: Statistic = "mean"
    resamples: int = Field(default=5000, ge=200, le=100_000)
    confidence: float = _conf_field()
    seed: int = Field(default=0, ge=0)


class BootstrapOutput(CalcOutput):
    estimate: float | None
    lower: float | None
    upper: float | None
    standard_error: float | None
    share_above_zero: float | None
    """Share of resamples with the statistic above 0."""
    resamples: int
    method: str


def _boot_summary(
    est: float, boots: FloatArray, conf: float, method: str, n: int
) -> BootstrapOutput:
    b = boots[np.isfinite(boots)]
    a = (1 - conf) / 2
    warnings = small_sample_warning(n)
    if b.size < boots.size:
        warnings.append(f"{boots.size - b.size} resamples had an undefined statistic.")
    if b.size == 0:
        return BootstrapOutput(
            estimate=finite(est),
            lower=None,
            upper=None,
            standard_error=None,
            share_above_zero=None,
            resamples=int(boots.size),
            method=method,
            warnings=warnings,
        )
    return BootstrapOutput(
        estimate=finite(est),
        lower=float(np.quantile(b, a)),
        upper=float(np.quantile(b, 1 - a)),
        standard_error=float(b.std(ddof=1)),
        share_above_zero=float((b > 0).mean()),
        resamples=int(boots.size),
        method=method,
        warnings=warnings,
    )


@calc("stats.bootstrap_ci")
def bootstrap_ci(inputs: BootstrapInput) -> BootstrapOutput:
    """Percentile bootstrap interval assuming independent observations.

    For overlapping or autocorrelated data use ``stats.block_bootstrap``.
    """
    x = arr(inputs.values, min_n=2)
    g = rng(inputs.seed)
    idx = g.integers(0, x.size, size=(inputs.resamples, x.size))
    boots = _stat(x[idx], inputs.statistic, axis=1)
    est = float(_stat(x[None, :], inputs.statistic, axis=1)[0])
    return _boot_summary(est, boots, inputs.confidence, "iid percentile", x.size)


class BlockBootstrapInput(BootstrapInput):
    block_length: int | None = Field(
        default=None, ge=1, description="Mean block length; default n^(1/3), or the horizon"
    )
    method: Literal["stationary", "moving"] = "stationary"


class BlockBootstrapOutput(BootstrapOutput):
    block_length: int
    iid_standard_error: float | None
    se_ratio_block_to_iid: float | None
    """Above 1 means treating the data as independent understates uncertainty."""


def _block_indices(n: int, b: int, reps: int, method: str, g: np.random.Generator) -> np.ndarray:
    if method == "moving":
        nblocks = math.ceil(n / b)
        starts = g.integers(0, n - b + 1, size=(reps, nblocks))
        idx = (starts[:, :, None] + np.arange(b)[None, None, :]).reshape(reps, -1)[:, :n]
        return idx
    # stationary bootstrap (Politis-Romano): geometric block lengths, wrap around
    idx = np.empty((reps, n), dtype=np.int64)
    idx[:, 0] = g.integers(0, n, size=reps)
    new_block = g.random((reps, n)) < 1.0 / b
    jumps = g.integers(0, n, size=(reps, n))
    for t in range(1, n):
        idx[:, t] = np.where(new_block[:, t], jumps[:, t], (idx[:, t - 1] + 1) % n)
    return idx


@calc("stats.block_bootstrap")
def block_bootstrap(inputs: BlockBootstrapInput) -> BlockBootstrapOutput:
    """Bootstrap interval that keeps runs of neighbouring observations together.

    Use for overlapping windows or autocorrelated returns; compares the result with the
    independent bootstrap so the understatement is visible.
    """
    x = arr(inputs.values, min_n=4)
    n = x.size
    b = inputs.block_length or max(1, round(n ** (1 / 3)))
    if b >= n:
        raise CalcError("block length must be shorter than the series")
    g = rng(inputs.seed)
    idx = _block_indices(n, b, inputs.resamples, inputs.method, g)
    boots = _stat(x[idx], inputs.statistic, axis=1)
    est = float(_stat(x[None, :], inputs.statistic, axis=1)[0])
    base = _boot_summary(est, boots, inputs.confidence, f"{inputs.method} block, length {b}", n)
    iid_idx = rng(inputs.seed + 1).integers(0, n, size=(inputs.resamples, n))
    iid = _stat(x[iid_idx], inputs.statistic, axis=1)
    iid = iid[np.isfinite(iid)]
    iid_se = float(iid.std(ddof=1)) if iid.size > 1 else None
    ratio = base.standard_error / iid_se if base.standard_error and iid_se else None
    warnings = list(base.warnings)
    if ratio is not None and ratio > 1.25:
        warnings.append(
            f"Block standard error is {ratio:.2f}x the independent one: observations are not "
            "independent, so naive intervals are too narrow."
        )
    return BlockBootstrapOutput(
        **base.model_dump(exclude={"warnings"}),
        block_length=b,
        iid_standard_error=iid_se,
        se_ratio_block_to_iid=ratio,
        warnings=warnings,
    )


class EdgeInput(CalcInput):
    values: Values = Field(min_length=2, max_length=200_000, description="Per-trade returns or P/L")
    confidence: float = _conf_field()
    seed: int = Field(default=0, ge=0)


class EdgeOutput(CalcOutput):
    n: int
    mean: float
    t_lower: float
    t_upper: float
    bootstrap_lower: float | None
    bootstrap_upper: float | None
    p_value_mean_le_zero: float
    """One-sided t-test p-value against no edge."""
    share_resamples_positive: float | None

    @computed_field
    @property
    def edge_lower_bound(self) -> float | None:
        """Lower end of the t interval for the mean edge."""
        return self.t_lower


@calc("stats.edge_interval")
def edge_interval(inputs: EdgeInput) -> EdgeOutput:
    """Interval for the average edge per trade (t and bootstrap), and the chance it is zero."""
    x = arr(inputs.values, min_n=2)
    n = x.size
    m = float(x.mean())
    se = float(x.std(ddof=1) / math.sqrt(n))
    tcrit = float(st.t.ppf(0.5 + inputs.confidence / 2, n - 1))
    p = float(st.t.sf(m / se, n - 1)) if se > 0 else (0.0 if m > 0 else 1.0)
    boot = bootstrap_ci(
        BootstrapInput(values=list(x), confidence=inputs.confidence, seed=inputs.seed)
    )
    warnings = small_sample_warning(n, SMALL_SAMPLE, "trades")
    if boot.lower is not None and boot.lower <= 0 < m:
        warnings.append("The interval includes zero: the edge is not distinguishable from none.")
    return EdgeOutput(
        n=n,
        mean=m,
        t_lower=m - tcrit * se,
        t_upper=m + tcrit * se,
        bootstrap_lower=boot.lower,
        bootstrap_upper=boot.upper,
        p_value_mean_le_zero=p,
        share_resamples_positive=boot.share_above_zero,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Overlap and autocorrelation
# --------------------------------------------------------------------------------------


def newey_west_se(x: FloatArray, lags: int) -> float:
    """HAC (Bartlett kernel) standard error of the mean of ``x``."""
    n = x.size
    e = x - x.mean()
    s = float(e @ e) / n
    for k in range(1, lags + 1):
        w = 1 - k / (lags + 1)
        s += 2 * w * float(e[k:] @ e[:-k]) / n
    return math.sqrt(max(s, 0.0) / n)


class NeweyWestInput(CalcInput):
    values: Values = Field(min_length=5, max_length=1_000_000)
    lags: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Default floor(4 (n/100)^(2/9)). For overlapping windows, the number of later "
            "observations each one shares periods with (overlap_horizon - 1)"
        ),
    )
    overlap_horizon: int | None = Field(
        default=None,
        ge=1,
        description=(
            "Observations each window spans, counted in sampling steps: the horizon divided by "
            "the step between window starts, rounded up (a 20-day return sampled every 2 days "
            "is 10). Sets lags to this minus one"
        ),
    )


class NeweyWestOutput(CalcOutput):
    n: int
    mean: float
    lags: int
    naive_se: float
    newey_west_se: float
    naive_t: float | None
    newey_west_t: float | None
    newey_west_p: float | None
    """Two-sided p-value of the Newey-West t-statistic (normal approximation)."""
    se_inflation: float | None


@calc("stats.newey_west_tstat")
def newey_west_tstat(inputs: NeweyWestInput) -> NeweyWestOutput:
    """t-statistic of a mean with Newey-West (HAC) errors, next to the naive one."""
    x = arr(inputs.values, min_n=5)
    n = x.size
    if inputs.overlap_horizon is not None and inputs.lags is None:
        lags = max(inputs.overlap_horizon - 1, 0)
    elif inputs.lags is not None:
        lags = inputs.lags
    else:
        lags = math.floor(4 * (n / 100) ** (2 / 9))
    if lags >= n:
        raise CalcError("lags must be fewer than the observations")
    naive = float(x.std(ddof=1) / math.sqrt(n))
    nw = newey_west_se(x, lags)
    m = float(x.mean())
    # Equal values have a rounding-error spread, not a real one: the t-statistic is undefined.
    if naive <= 1e-9 * float(np.abs(x).mean()):
        naive = nw = 0.0
    nw_t = m / nw if nw > 0 else None
    warnings = small_sample_warning(n)
    infl = nw / naive if naive > 0 else None
    if infl is not None and infl > 1.25:
        warnings.append(f"Autocorrelation inflates the standard error {infl:.2f}x.")
    return NeweyWestOutput(
        n=n,
        mean=m,
        lags=lags,
        naive_se=naive,
        newey_west_se=nw,
        naive_t=m / naive if naive > 0 else None,
        newey_west_t=nw_t,
        newey_west_p=float(2 * st.norm.sf(abs(nw_t))) if nw_t is not None else None,
        se_inflation=infl,
        warnings=warnings,
    )


class ESSInput(CalcInput):
    values: Values | None = Field(default=None, min_length=5, max_length=1_000_000)
    n: int | None = Field(default=None, ge=1, description="Observation count, if no values")
    overlap_horizon: int | None = Field(default=None, ge=1)
    max_lag: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def _some(self) -> ESSInput:
        if self.values is None and (self.n is None or self.overlap_horizon is None):
            raise ValueError("give values, or n with overlap_horizon")
        return self


class ESSOutput(CalcOutput):
    n: int
    effective_n_overlap: float | None
    """n / horizon: the count of non-overlapping windows."""
    effective_n_autocorrelation: float | None
    """n / (1 + 2 * sum of autocorrelations), truncated at the first non-positive pair."""
    autocorrelations: list[float]


@calc("stats.effective_sample_size")
def effective_sample_size(inputs: ESSInput) -> ESSOutput:
    """How many independent observations a sample of overlapping or autocorrelated ones is worth."""
    i = inputs
    n = len(i.values) if i.values is not None else int(i.n)  # type: ignore[arg-type]
    by_overlap = n / i.overlap_horizon if i.overlap_horizon else None
    by_ac = None
    acs: list[float] = []
    if i.values is not None:
        x = arr(i.values) - np.mean(i.values)
        denom = float(x @ x)
        if denom > 0:
            k_max = i.max_lag or min(n - 1, 1000)
            acs = [float(x[k:] @ x[:-k]) / denom for k in range(1, k_max + 1)]
            s = 0.0
            # Geyer initial positive sequence: stop when a pair sum turns non-positive
            for k in range(0, len(acs) - 1, 2):
                pair = acs[k] + acs[k + 1]
                if pair <= 0:
                    break
                s += pair
            by_ac = n / (1 + 2 * s)
    warnings = []
    eff = [e for e in (by_overlap, by_ac) if e is not None]
    if eff and min(eff) < SMALL_SAMPLE:
        warnings.append(
            f"Only about {min(eff):.0f} independent observations: far fewer than the {n} rows."
        )
    return ESSOutput(
        n=n,
        effective_n_overlap=by_overlap,
        effective_n_autocorrelation=by_ac,
        autocorrelations=acs,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Multiple testing and the Sharpe ratio
# --------------------------------------------------------------------------------------


class MultipleTestingInput(CalcInput):
    p_values: list[float] = Field(min_length=1, max_length=100_000)
    method: Literal["bonferroni", "holm", "fdr_bh", "fdr_by"] = "holm"
    alpha: float = Field(default=0.05, gt=0, lt=1)
    total_tests: int | None = Field(
        default=None, ge=1, description="Tests actually run, if more than the p-values listed"
    )

    @model_validator(mode="after")
    def _range(self) -> MultipleTestingInput:
        if any(not 0 <= p <= 1 for p in self.p_values):
            raise ValueError("p-values must be between 0 and 1")
        return self


class MultipleTestingOutput(CalcOutput):
    adjusted_p_values: list[float]
    reject: list[bool]
    tests_counted: int
    significant_before: int
    significant_after: int

    @computed_field
    @property
    def hypotheses_tested(self) -> int:
        return self.tests_counted


def adjust_p_values(p: FloatArray, method: str, m: int) -> FloatArray:
    """Adjusted p-values with ``m`` total tests (m may exceed len(p): unreported tests)."""
    order = np.argsort(p)
    ps = p[order]
    k = ps.size
    if method == "bonferroni":
        adj = np.minimum(ps * m, 1.0)
    elif method == "holm":
        adj = np.maximum.accumulate(np.minimum((m - np.arange(k)) * ps, 1.0))
    else:
        c = 1.0
        if method == "fdr_by":
            c = float(np.sum(1.0 / np.arange(1, m + 1)))
        raw = ps * m * c / np.arange(1, k + 1)
        adj = np.minimum(np.minimum.accumulate(raw[::-1])[::-1], 1.0)
    out = np.empty_like(adj)
    out[order] = adj
    return out


@calc("stats.multiple_testing_correction")
def multiple_testing_correction(inputs: MultipleTestingInput) -> MultipleTestingOutput:
    """Adjust p-values for testing many signals (Bonferroni, Holm, Benjamini-Hochberg/Yekutieli).

    ``total_tests`` counts tests that were run but not reported; leaving them out overstates
    significance.
    """
    p = np.asarray(inputs.p_values, dtype=float)
    m = max(inputs.total_tests or p.size, p.size)
    adj = adjust_p_values(p, inputs.method, m)
    warnings = []
    if inputs.total_tests is None:
        warnings.append(
            "Assumes the listed p-values are every test run; if more were tried, give total_tests."
        )
    return MultipleTestingOutput(
        adjusted_p_values=[float(v) for v in adj],
        reject=[bool(v <= inputs.alpha) for v in adj],
        tests_counted=m,
        significant_before=int((p <= inputs.alpha).sum()),
        significant_after=int((adj <= inputs.alpha).sum()),
        warnings=warnings,
    )


def _sharpe_se(sr: float, n: int, skew: float, kurt: float) -> float:
    """Mertens (2002) standard error of a per-period Sharpe ratio; kurt is non-excess."""
    v = (1 - skew * sr + (kurt - 1) / 4 * sr * sr) / (n - 1)
    return math.sqrt(max(v, 0.0))


def _psr(sr: float, benchmark: float, n: int, skew: float, kurt: float) -> float:
    se = _sharpe_se(sr, n, skew, kurt)
    if se == 0:
        return 1.0 if sr > benchmark else 0.0
    return float(st.norm.cdf((sr - benchmark) / se))


class SharpeSEInput(CalcInput):
    returns: Values | None = Field(default=None, min_length=3, max_length=1_000_000)
    sharpe: float | None = Field(default=None, description="Per-period Sharpe, if no returns")
    n: int | None = Field(default=None, ge=3)
    skewness: float = 0.0
    excess_kurtosis: float = 0.0
    periods_per_year: float = Field(default=252, gt=0)
    risk_free_per_period: float = 0.0
    confidence: float = _conf_field()

    @model_validator(mode="after")
    def _some(self) -> SharpeSEInput:
        if self.returns is None and (self.sharpe is None or self.n is None):
            raise ValueError("give returns, or sharpe with n")
        return self


class SharpeSEOutput(CalcOutput):
    n: int
    sharpe_per_period: float
    sharpe_annualised: float
    se_per_period: float
    se_annualised: float
    se_iid_normal_annualised: float
    """Lo (2002) standard error ignoring skew and fat tails, for comparison."""
    lower_annualised: float
    upper_annualised: float
    probabilistic_sharpe_vs_zero: float
    """Probability the true Sharpe is above 0 (Bailey and Lopez de Prado)."""


def _sr_inputs(i: SharpeSEInput) -> tuple[float, int, float, float]:
    if i.returns is not None:
        x = arr(i.returns, min_n=3) - i.risk_free_per_period
        sd = x.std(ddof=1)
        if sd == 0:
            raise CalcError("returns have zero variance")
        return (
            float(x.mean() / sd),
            x.size,
            float(st.skew(x, bias=False)),
            float(st.kurtosis(x, bias=False)) + 3.0,
        )
    return float(i.sharpe), int(i.n), i.skewness, i.excess_kurtosis + 3.0  # type: ignore[arg-type]


@calc("stats.sharpe_standard_error")
def sharpe_standard_error(inputs: SharpeSEInput) -> SharpeSEOutput:
    """Standard error and interval of a Sharpe ratio, allowing for skew and fat tails."""
    sr, n, skew, kurt = _sr_inputs(inputs)
    se = _sharpe_se(sr, n, skew, kurt)
    se_iid = math.sqrt((1 + 0.5 * sr * sr) / (n - 1))
    a = math.sqrt(inputs.periods_per_year)
    z = st.norm.ppf(0.5 + inputs.confidence / 2)
    warnings = small_sample_warning(n)
    warnings.append("Annualising by sqrt(periods) assumes returns are not autocorrelated.")
    return SharpeSEOutput(
        n=n,
        sharpe_per_period=sr,
        sharpe_annualised=sr * a,
        se_per_period=se,
        se_annualised=se * a,
        se_iid_normal_annualised=se_iid * a,
        lower_annualised=(sr - z * se) * a,
        upper_annualised=(sr + z * se) * a,
        probabilistic_sharpe_vs_zero=_psr(sr, 0.0, n, skew, kurt),
        warnings=warnings,
    )


class DeflatedSharpeInput(SharpeSEInput):
    trials: int = Field(ge=1, description="How many strategy variants were tried")
    trial_sharpes: list[float] | None = Field(
        default=None, min_length=2, description="Per-period Sharpe of each variant tried"
    )
    trial_sharpe_variance: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _var(self) -> DeflatedSharpeInput:
        if self.trial_sharpes is None and self.trial_sharpe_variance is None and self.trials > 1:
            raise ValueError("give trial_sharpes or trial_sharpe_variance")
        return self


class DeflatedSharpeOutput(CalcOutput):
    sharpe_per_period: float
    expected_max_sharpe_under_null: float
    """Per-period Sharpe the best of ``trials`` would reach by luck alone."""
    deflated_sharpe_ratio: float
    """Probability the true Sharpe beats that luck benchmark."""
    probabilistic_sharpe_vs_zero: float
    trials: int

    @computed_field
    @property
    def variants_tried(self) -> int | None:
        return self.trials


@calc("stats.deflated_sharpe_ratio")
def deflated_sharpe_ratio(inputs: DeflatedSharpeInput) -> DeflatedSharpeOutput:
    """Deflated Sharpe ratio: is the best backtest still good after counting how many were tried?"""
    sr, n, skew, kurt = _sr_inputs(inputs)
    trials = inputs.trials
    if inputs.trial_sharpes is not None:
        var = float(np.var(inputs.trial_sharpes, ddof=1))
        trials = max(trials, len(inputs.trial_sharpes))
    else:
        var = float(inputs.trial_sharpe_variance or 0.0)
    if trials > 1:
        g = 0.5772156649015329  # Euler-Mascheroni
        sr0 = math.sqrt(var) * (
            (1 - g) * st.norm.ppf(1 - 1 / trials) + g * st.norm.ppf(1 - 1 / (trials * math.e))
        )
    else:
        sr0 = 0.0
    dsr = _psr(sr, sr0, n, skew, kurt)
    warnings = []
    if dsr < 0.95:
        warnings.append("Deflated Sharpe below 0.95: the result is consistent with selection luck.")
    return DeflatedSharpeOutput(
        sharpe_per_period=sr,
        expected_max_sharpe_under_null=sr0,
        deflated_sharpe_ratio=dsr,
        probabilistic_sharpe_vs_zero=_psr(sr, 0.0, n, skew, kurt),
        trials=trials,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Forecast scoring
# --------------------------------------------------------------------------------------


class ForecastInput(CalcInput):
    probabilities: list[float] = Field(min_length=1, max_length=1_000_000)
    outcomes: list[int] = Field(min_length=1, max_length=1_000_000)
    bins: int = Field(default=10, ge=2, le=50)
    binning: Literal["uniform", "quantile"] = "uniform"

    @model_validator(mode="after")
    def _ok(self) -> ForecastInput:
        if len(self.probabilities) != len(self.outcomes):
            raise ValueError("probabilities and outcomes must be the same length")
        if any(not 0 <= p <= 1 for p in self.probabilities):
            raise ValueError("probabilities must be between 0 and 1")
        if any(o not in (0, 1) for o in self.outcomes):
            raise ValueError("outcomes must be 0 or 1")
        return self


class CalibrationRow(CalcRecord):
    lower: float
    upper: float
    count: int
    mean_forecast: float | None
    observed_rate: float | None
    observed_lower: float | None
    observed_upper: float | None
    gap: float | None
    """observed_rate - mean_forecast."""


def _bins(p: FloatArray, bins: int, binning: str) -> list[tuple[float, float, np.ndarray]]:
    if binning == "quantile":
        edges = np.unique(np.quantile(p, np.linspace(0, 1, bins + 1)))
    else:
        # Each edge is k/bins correctly rounded, so a forecast of exactly k/bins lands in the
        # bin that starts there: np.linspace gives 0.6000000000000001 for the 0.6 edge, which
        # put a forecast of exactly 0.60 in the bin below.
        edges = np.arange(bins + 1) / bins
    out = []
    for k in range(len(edges) - 1):
        lo, hi = edges[k], edges[k + 1]
        mask = (p >= lo) & ((p < hi) if k < len(edges) - 2 else (p <= hi))
        out.append((float(lo), float(hi), mask))
    return out


class CalibrationOutput(CalcOutput):
    rows: list[CalibrationRow]
    expected_calibration_error: float
    n: int


def _calibration(i: ForecastInput) -> CalibrationOutput:
    p = np.asarray(i.probabilities, float)
    y = np.asarray(i.outcomes, float)
    rows = []
    ece = 0.0
    for lo, hi, mask in _bins(p, i.bins, i.binning):
        c = int(mask.sum())
        if c == 0:
            rows.append(
                CalibrationRow(
                    lower=lo,
                    upper=hi,
                    count=0,
                    mean_forecast=None,
                    observed_rate=None,
                    observed_lower=None,
                    observed_upper=None,
                    gap=None,
                )
            )
            continue
        mf, orate = float(p[mask].mean()), float(y[mask].mean())
        wl, wh = _wilson(int(y[mask].sum()), c, 0.95)
        ece += c / p.size * abs(orate - mf)
        rows.append(
            CalibrationRow(
                lower=lo,
                upper=hi,
                count=c,
                mean_forecast=mf,
                observed_rate=orate,
                observed_lower=wl,
                observed_upper=wh,
                gap=orate - mf,
            )
        )
    warnings = small_sample_warning(p.size, 100, "forecasts for a calibration table")
    return CalibrationOutput(rows=rows, expected_calibration_error=ece, n=p.size, warnings=warnings)


@calc("stats.calibration_table")
def calibration_table(inputs: ForecastInput) -> CalibrationOutput:
    """Stated probabilities against what happened, bin by bin, with intervals on each rate."""
    return _calibration(inputs)


class BrierOutput(CalcOutput):
    n: int
    brier_score: float
    base_rate: float
    brier_base_rate: float
    """Brier score of always forecasting the base rate."""
    brier_skill_score: float | None
    """1 - brier / brier_base_rate: above 0 beats the base rate."""
    log_loss: float
    reliability: float
    resolution: float
    uncertainty: float

    @computed_field
    @property
    def resolved_forecasts(self) -> int:
        return self.n


@calc("stats.brier_score")
def brier_score(inputs: ForecastInput) -> BrierOutput:
    """Brier score, skill against the base rate, and the Murphy decomposition."""
    p = np.asarray(inputs.probabilities, float)
    y = np.asarray(inputs.outcomes, float)
    bs = float(np.mean((p - y) ** 2))
    base = float(y.mean())
    unc = base * (1 - base)
    rel = res = 0.0
    for _, _, mask in _bins(p, inputs.bins, inputs.binning):
        c = mask.sum()
        if c:
            rel += c / p.size * (p[mask].mean() - y[mask].mean()) ** 2
            res += c / p.size * (y[mask].mean() - base) ** 2
    eps = 1e-15
    pc = np.clip(p, eps, 1 - eps)
    ll = float(-np.mean(y * np.log(pc) + (1 - y) * np.log(1 - pc)))
    return BrierOutput(
        n=p.size,
        brier_score=bs,
        base_rate=base,
        brier_base_rate=unc,
        brier_skill_score=1 - bs / unc if unc > 0 else None,
        log_loss=ll,
        reliability=float(rel),
        resolution=float(res),
        uncertainty=unc,
        warnings=small_sample_warning(p.size, 50, "forecasts"),
    )


# --------------------------------------------------------------------------------------
# Conditional rates, Simpson's paradox, contributions
# --------------------------------------------------------------------------------------


#: Largest cell count: Fisher's exact test slows with the counts (half a second at 1e10,
#: minutes beyond) and loses precision past about 1e9.
_MAX_CELL = 100_000_000


class ConditionalInput(CalcInput):
    both: int = Field(ge=0, le=_MAX_CELL, description="Condition true and outcome true")
    condition_only: int = Field(ge=0, le=_MAX_CELL, description="Condition true, outcome false")
    outcome_only: int = Field(ge=0, le=_MAX_CELL, description="Condition false, outcome true")
    neither: int = Field(ge=0, le=_MAX_CELL)
    confidence: float = _conf_field()


class ConditionalOutput(CalcOutput):
    base_rate: float
    """P(outcome) over everything."""
    conditional_rate: float | None
    """P(outcome | condition)."""
    rate_without_condition: float | None
    lift: float | None
    """conditional_rate / base_rate."""
    difference: float | None
    """conditional_rate - rate_without_condition."""
    difference_lower: float | None
    difference_upper: float | None
    fisher_p: float
    n_condition: int
    n: int


@calc("stats.conditional_vs_base_rate")
def conditional_vs_base_rate(inputs: ConditionalInput) -> ConditionalOutput:
    """Does the condition really change the odds? Conditional rate against the base rate."""
    a, b, c, d = inputs.both, inputs.condition_only, inputs.outcome_only, inputs.neither
    n = a + b + c + d
    if n == 0:
        raise CalcError("the table is empty")
    n1, n0 = a + b, c + d
    base = (a + c) / n
    p1 = a / n1 if n1 else None
    p0 = c / n0 if n0 else None
    diff = lo = hi = None
    if p1 is not None and p0 is not None:
        diff = p1 - p0
        z = st.norm.ppf(0.5 + inputs.confidence / 2)
        se = math.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
        lo, hi = diff - z * se, diff + z * se
    fisher = float(st.fisher_exact([[a, b], [c, d]]).pvalue)
    warnings = small_sample_warning(n1, SMALL_SAMPLE, "cases with the condition")
    return ConditionalOutput(
        base_rate=base,
        conditional_rate=p1,
        rate_without_condition=p0,
        lift=p1 / base if p1 is not None and base > 0 else None,
        difference=diff,
        difference_lower=lo,
        difference_upper=hi,
        fisher_p=fisher,
        n_condition=n1,
        n=n,
        warnings=warnings,
    )


class StratumRow(CalcInput):
    stratum: str = Field(min_length=1, max_length=200)
    arm: Literal["a", "b"]
    successes: int = Field(ge=0)
    trials: int = Field(gt=0)


class StratifiedInput(CalcInput):
    rows: list[StratumRow] = Field(min_length=2, max_length=10_000)


class StratumResult(CalcRecord):
    stratum: str
    rate_a: float | None
    rate_b: float | None
    difference: float | None
    trials_a: int
    trials_b: int


class StratifiedOutput(CalcOutput):
    pooled_rate_a: float
    pooled_rate_b: float
    pooled_difference: float
    strata: list[StratumResult]
    mantel_haenszel_difference: float | None
    """Risk difference adjusted for strata."""
    reversal: bool
    """True when the pooled comparison points the other way from the stratum-adjusted one."""

    @computed_field
    @property
    def subgroups_checked(self) -> int:
        return len(self.strata)

    @computed_field
    @property
    def subgroups_reversed(self) -> int:
        """Strata whose difference points the other way from the pooled one."""
        p = self.pooled_difference
        return sum(1 for s in self.strata if s.difference is not None and s.difference * p < 0)


@calc("stats.stratified_comparison")
def stratified_comparison(inputs: StratifiedInput) -> StratifiedOutput:
    """Compare two arms within each subgroup and pooled, and flag Simpson's paradox."""
    cells: dict[str, dict[str, list[int]]] = defaultdict(lambda: {"a": [0, 0], "b": [0, 0]})
    for r in inputs.rows:
        cells[r.stratum][r.arm][0] += r.successes
        cells[r.stratum][r.arm][1] += r.trials
        if r.successes > r.trials:
            raise CalcError(f"stratum {r.stratum!r}: successes exceed trials")
    tot = {"a": [0, 0], "b": [0, 0]}
    strata = []
    num = den = 0.0
    for name, arms in cells.items():
        for k in ("a", "b"):
            tot[k][0] += arms[k][0]
            tot[k][1] += arms[k][1]
        (sa, na), (sb, nb) = arms["a"], arms["b"]
        ra = sa / na if na else None
        rb = sb / nb if nb else None
        strata.append(
            StratumResult(
                stratum=name,
                rate_a=ra,
                rate_b=rb,
                difference=ra - rb if ra is not None and rb is not None else None,
                trials_a=na,
                trials_b=nb,
            )
        )
        if na and nb:
            w = na * nb / (na + nb)
            num += w * (ra - rb)  # type: ignore[operator]
            den += w
    if not tot["a"][1] or not tot["b"][1]:
        raise CalcError("both arms need at least one trial")
    pa, pb = tot["a"][0] / tot["a"][1], tot["b"][0] / tot["b"][1]
    mh = num / den if den else None
    reversal = mh is not None and (pa - pb) * mh < 0 and abs(mh) > 1e-12
    warnings = []
    if reversal:
        warnings.append(
            "Simpson's paradox: the pooled result reverses inside the subgroups. "
            "Arm sizes differ across strata."
        )
    return StratifiedOutput(
        pooled_rate_a=pa,
        pooled_rate_b=pb,
        pooled_difference=pa - pb,
        strata=strata,
        mantel_haenszel_difference=mh,
        reversal=reversal,
        warnings=warnings,
    )


class ContributionItem(CalcInput):
    label: str = Field(min_length=1, max_length=200)
    value: float


class ContributionInput(CalcInput):
    items: list[ContributionItem] = Field(min_length=1, max_length=1_000_000)
    top_k: int = Field(default=3, ge=1)


class ContributionOutput(CalcOutput):
    total: float
    n: int
    top: list[ContributionItem]
    top1_share_of_total: float | None
    topk_share_of_total: float | None
    total_without_top1: float
    total_without_topk: float
    items_for_half_of_gains: int
    """Fewest items whose gains make up half of all positive values."""
    sign_flips_without_top1: bool

    @computed_field
    @property
    def top_share_of_total(self) -> float | None:
        return self.top1_share_of_total


@calc("stats.contribution_breakdown")
def contribution_breakdown(inputs: ContributionInput) -> ContributionOutput:
    """How much of a total a few items make: shares of the top items and the total without them."""
    vals = np.array([it.value for it in inputs.items])
    total = float(vals.sum())
    order = np.argsort(-vals)
    k = min(inputs.top_k, vals.size)
    top_items = [inputs.items[j] for j in order[:k]]
    t1 = float(vals[order[0]])
    tk = float(vals[order[:k]].sum())
    pos = np.sort(vals[vals > 0])[::-1]
    half = 0
    if pos.size:
        half = int(np.searchsorted(np.cumsum(pos), pos.sum() / 2) + 1)
    warnings = []
    if total != 0 and abs(t1 / total) > 0.5:
        warnings.append("One item makes more than half the total.")
    return ContributionOutput(
        total=total,
        n=vals.size,
        top=top_items,
        top1_share_of_total=t1 / total if total else None,
        topk_share_of_total=tk / total if total else None,
        total_without_top1=total - t1,
        total_without_topk=total - tk,
        items_for_half_of_gains=half,
        sign_flips_without_top1=(total > 0) != (total - t1 > 0) and total != 0,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Correlation and tests
# --------------------------------------------------------------------------------------


class PairedInput(CalcInput):
    x: Values = Field(min_length=3, max_length=1_000_000)
    y: Values = Field(min_length=3, max_length=1_000_000)
    confidence: float = _conf_field()

    @model_validator(mode="after")
    def _same(self) -> PairedInput:
        if len(self.x) != len(self.y):
            raise ValueError("x and y must be the same length")
        return self


class CorrelationOutput(CalcOutput):
    n: int
    pearson: float
    pearson_lower: float | None
    pearson_upper: float | None
    pearson_p: float
    spearman: float
    spearman_p: float
    r_squared: float
    pearson_without_most_influential: float | None
    """Pearson r after dropping the single point that moves it most."""

    @computed_field
    @property
    def return_correlation(self) -> float:
        return self.pearson


@calc("stats.correlation")
def correlation(inputs: PairedInput) -> CorrelationOutput:
    """Pearson and Spearman correlation with an interval, and how much one point drives it."""
    x, y = arr(inputs.x), arr(inputs.y)
    if x.std() == 0 or y.std() == 0:
        raise CalcError("a series is constant; correlation is undefined")
    n = x.size
    r, p = st.pearsonr(x, y)
    rho, sp = st.spearmanr(x, y)
    lo = hi = None
    if n > 3 and abs(r) < 1:
        z = math.atanh(r)
        zc = st.norm.ppf(0.5 + inputs.confidence / 2) / math.sqrt(n - 3)
        lo, hi = math.tanh(z - zc), math.tanh(z + zc)
    infl = None
    if n > 4:
        best, best_r = 0.0, None
        for j in range(n):
            xm, ym = np.delete(x, j), np.delete(y, j)
            if xm.std() and ym.std():
                rj = float(np.corrcoef(xm, ym)[0, 1])
                if abs(rj - r) > best:
                    best, best_r = abs(rj - r), rj
        infl = best_r
    warnings = small_sample_warning(n)
    if infl is not None and abs(infl - r) > 0.2:
        warnings.append("Dropping one point changes r by more than 0.2: an outlier drives it.")
    return CorrelationOutput(
        n=n,
        pearson=float(r),
        pearson_lower=lo,
        pearson_upper=hi,
        pearson_p=float(p),
        spearman=float(rho),  # type: ignore[arg-type]
        spearman_p=float(sp),  # type: ignore[arg-type]
        r_squared=float(r) ** 2,
        pearson_without_most_influential=infl,
        warnings=warnings,
    )


class TTestInput(CalcInput):
    kind: Literal["one_sample", "two_sample", "paired"]
    x: Values = Field(min_length=2, max_length=1_000_000)
    y: Values | None = Field(default=None, min_length=2, max_length=1_000_000)
    null_mean: float = 0.0
    alternative: Literal["two-sided", "greater", "less"] = "two-sided"
    confidence: float = _conf_field()


class TTestOutput(CalcOutput):
    statistic: float
    df: float
    p_value: float
    estimate: float
    """Mean (one sample), mean difference x - y (two sample or paired)."""
    lower: float
    upper: float
    cohens_d: float | None


@calc("stats.t_test")
def t_test(inputs: TTestInput) -> TTestOutput:
    """One-sample, Welch two-sample or paired t-test, with interval and effect size."""
    i = inputs
    x = arr(i.x, min_n=2)
    if i.kind != "one_sample":
        if i.y is None:
            raise CalcError("two_sample and paired tests need y")
        y = arr(i.y, min_n=2)
    if i.kind == "one_sample":
        r = st.ttest_1samp(x, i.null_mean, alternative=i.alternative)
        est, sd = float(x.mean()), float(x.std(ddof=1))
    elif i.kind == "paired":
        if x.size != y.size:
            raise CalcError("paired samples must be the same length")
        r = st.ttest_rel(x, y, alternative=i.alternative)
        dd = x - y
        est, sd = float(dd.mean()), float(dd.std(ddof=1))
    else:
        r = st.ttest_ind(x, y, equal_var=False, alternative=i.alternative)
        est = float(x.mean() - y.mean())
        sd = math.sqrt((x.var(ddof=1) + y.var(ddof=1)) / 2)
    ci = r.confidence_interval(confidence_level=i.confidence)
    return TTestOutput(
        statistic=float(r.statistic),
        df=float(r.df),
        p_value=float(r.pvalue),
        estimate=est,
        lower=float(ci.low),
        upper=float(ci.high),
        cohens_d=(est - (i.null_mean if i.kind == "one_sample" else 0.0)) / sd if sd > 0 else None,
        warnings=small_sample_warning(x.size),
    )


class BinomialTestInput(CalcInput):
    successes: int = Field(ge=0)
    trials: int = Field(gt=0)
    null_rate: float = Field(default=0.5, gt=0, lt=1)
    alternative: Literal["two-sided", "greater", "less"] = "two-sided"


class BinomialTestOutput(CalcOutput):
    rate: float
    p_value: float


@calc("stats.binomial_test")
def binomial_test(inputs: BinomialTestInput) -> BinomialTestOutput:
    """Exact binomial test of a hit rate against a null rate (such as 50% or a breakeven)."""
    if inputs.successes > inputs.trials:
        raise CalcError("successes cannot exceed trials")
    r = st.binomtest(
        inputs.successes, inputs.trials, inputs.null_rate, alternative=inputs.alternative
    )
    return BinomialTestOutput(
        rate=inputs.successes / inputs.trials,
        p_value=float(r.pvalue),
        warnings=small_sample_warning(inputs.trials, SMALL_SAMPLE, "trials"),
    )


# --------------------------------------------------------------------------------------
# Bayesian inference
# --------------------------------------------------------------------------------------


class BetaBinomialInput(CalcInput):
    successes: int = Field(ge=0)
    trials: int = Field(ge=0)
    prior_alpha: float = Field(default=1.0, gt=0)
    prior_beta: float = Field(default=1.0, gt=0)
    threshold: float | None = Field(default=None, gt=0, lt=1)
    credible: float = _conf_field()


class BetaBinomialOutput(CalcOutput):
    posterior_alpha: float
    posterior_beta: float
    posterior_mean: float
    lower: float
    upper: float
    prob_above_threshold: float | None


@calc("stats.bayes_beta_binomial")
def bayes_beta_binomial(inputs: BetaBinomialInput) -> BetaBinomialOutput:
    """Posterior for a hit rate from a Beta prior, and the probability it beats a threshold."""
    i = inputs
    if i.successes > i.trials:
        raise CalcError("successes cannot exceed trials")
    a = i.prior_alpha + i.successes
    b = i.prior_beta + i.trials - i.successes
    tail = (1 - i.credible) / 2
    warnings = []
    if i.trials < 10 * (i.prior_alpha + i.prior_beta) / 2:
        warnings.append("The prior still carries much of the posterior at this sample size.")
    return BetaBinomialOutput(
        posterior_alpha=a,
        posterior_beta=b,
        posterior_mean=a / (a + b),
        lower=float(st.beta.ppf(tail, a, b)),
        upper=float(st.beta.ppf(1 - tail, a, b)),
        prob_above_threshold=None if i.threshold is None else float(st.beta.sf(i.threshold, a, b)),
        warnings=warnings,
    )


class Hypothesis(CalcInput):
    name: str = Field(min_length=1, max_length=200)
    prior: float = Field(ge=0)
    likelihood: float = Field(ge=0, description="P(evidence | hypothesis)")


class BayesInput(CalcInput):
    hypotheses: list[Hypothesis] = Field(min_length=2, max_length=1000)


class Posterior(CalcRecord):
    name: str
    prior: float
    posterior: float


class BayesOutput(CalcOutput):
    posteriors: list[Posterior]
    evidence_probability: float
    """P(evidence) = sum of prior * likelihood."""


@calc("stats.bayes_update")
def bayes_update(inputs: BayesInput) -> BayesOutput:
    """Bayes' theorem over a set of hypotheses: priors and likelihoods in, posteriors out."""
    priors = np.array([h.prior for h in inputs.hypotheses])
    if priors.sum() <= 0:
        raise CalcError("priors must not all be zero")
    warnings = []
    if not math.isclose(priors.sum(), 1.0, abs_tol=1e-9):
        warnings.append(f"Priors summed to {priors.sum():.6g}; they were normalised.")
    priors = priors / priors.sum()
    lik = np.array([h.likelihood for h in inputs.hypotheses])
    joint = priors * lik
    pe = float(joint.sum())
    if pe == 0:
        raise CalcError("the evidence is impossible under every hypothesis")
    post = joint / pe
    return BayesOutput(
        posteriors=[
            Posterior(name=h.name, prior=float(p), posterior=float(q))
            for h, p, q in zip(inputs.hypotheses, priors, post, strict=True)
        ],
        evidence_probability=pe,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Distributions
# --------------------------------------------------------------------------------------


class DistributionInput(CalcInput):
    family: Literal[
        "normal", "lognormal", "student_t", "binomial", "poisson", "exponential", "uniform"
    ]
    params: dict[str, float] = Field(
        description=(
            "normal: mean, sd; lognormal: mu, sigma (of the log); student_t: df, loc, scale; "
            "binomial: n, p; poisson: rate; exponential: rate; uniform: low, high"
        )
    )
    x: list[float] = Field(
        default_factory=list, max_length=10_000, description="Points for cdf/sf/pdf"
    )
    probabilities: list[float] = Field(default_factory=list, max_length=10_000)
    interval: tuple[float, float] | None = None


class DistributionPoint(CalcRecord):
    x: float
    cdf: float
    sf: float
    density: float
    """pdf for continuous families, pmf for discrete."""


class DistributionOutput(CalcOutput):
    mean: float | None
    variance: float | None
    points: list[DistributionPoint]
    quantiles: list[float | None]
    interval_probability: float | None


def _frozen(family: str, p: dict[str, float]):
    try:
        if family == "normal":
            return st.norm(p.get("mean", 0.0), p["sd"]), False
        if family == "lognormal":
            return st.lognorm(s=p["sigma"], scale=math.exp(p.get("mu", 0.0))), False
        if family == "student_t":
            return st.t(p["df"], p.get("loc", 0.0), p.get("scale", 1.0)), False
        if family == "binomial":
            return st.binom(int(p["n"]), p["p"]), True
        if family == "poisson":
            return st.poisson(p["rate"]), True
        if family == "exponential":
            return st.expon(scale=1 / p["rate"]), False
        return st.uniform(p["low"], p["high"] - p["low"]), False
    except KeyError as exc:
        raise CalcError(f"{family} needs parameter {exc.args[0]!r}") from exc


@calc("stats.distribution")
def distribution(inputs: DistributionInput) -> DistributionOutput:
    """CDF, tail, density and quantiles of a standard distribution, and interval probabilities."""
    d, discrete = _frozen(inputs.family, inputs.params)
    pts = [
        DistributionPoint(
            x=v,
            cdf=float(d.cdf(v)),
            sf=float(d.sf(v)),
            density=float(d.pmf(v) if discrete else d.pdf(v)),  # type: ignore[attr-defined]
        )
        for v in inputs.x
    ]
    if any(not 0 <= q <= 1 for q in inputs.probabilities):
        raise CalcError("probabilities must be between 0 and 1")
    ip = None
    if inputs.interval is not None:
        a, b = inputs.interval
        lower = d.cdf(a - 1) if discrete and float(a).is_integer() else d.cdf(a)
        ip = float(d.cdf(b) - lower)
    return DistributionOutput(
        mean=finite(d.mean()),
        variance=finite(d.var()),
        points=pts,
        quantiles=[finite(d.ppf(q)) for q in inputs.probabilities],
        interval_probability=ip,
    )


# --------------------------------------------------------------------------------------
# Presentation checks
# --------------------------------------------------------------------------------------


class LieFactorInput(CalcInput):
    data_start: float
    data_end: float
    shown_start: float = Field(description="Size of the first mark as drawn (bar height, pixels)")
    shown_end: float


class LieFactorOutput(CalcOutput):
    data_change: float | None
    shown_change: float | None
    lie_factor: float | None
    """shown change / data change; 1 is faithful, above 1.05 or below 0.95 distorts (Tufte)."""


@calc("stats.lie_factor")
def lie_factor(inputs: LieFactorInput) -> LieFactorOutput:
    """Tufte's lie factor: how much a chart exaggerates or shrinks the change it shows."""
    i = inputs
    dc = (i.data_end - i.data_start) / abs(i.data_start) if i.data_start else None
    sc = (i.shown_end - i.shown_start) / abs(i.shown_start) if i.shown_start else None
    lf = sc / dc if dc and sc is not None else None
    warnings = []
    if lf is not None and not 0.95 <= lf <= 1.05:
        warnings.append(f"The chart shows the change {lf:.2f}x its real size.")
    return LieFactorOutput(data_change=dc, shown_change=sc, lie_factor=lf, warnings=warnings)


class WindowInput(CalcInput):
    returns: Values = Field(min_length=5, max_length=1_000_000)
    window_lengths: list[int] = Field(min_length=1, max_length=20)
    metric: Literal["total_return", "mean", "sharpe"] = "total_return"
    reported_start: int | None = Field(default=None, ge=0, description="Index of the shown window")
    reported_length: int | None = Field(default=None, ge=2)


class WindowRow(CalcRecord):
    length: int
    windows: int
    min: float
    median: float
    max: float
    share_positive: float


class WindowOutput(CalcOutput):
    rows: list[WindowRow]
    reported_value: float | None
    reported_percentile: float | None
    """Where the shown window ranks among all windows of its length (1.0 = the best)."""


def _window_metric(w: np.ndarray, metric: str) -> np.ndarray:
    if metric == "total_return":
        return np.prod(1 + w, axis=1) - 1
    if metric == "mean":
        return w.mean(axis=1)
    sd = w.std(axis=1, ddof=1)
    # A window of equal returns has a rounding-error spread (about 1e-18), not a real one:
    # its Sharpe ratio is undefined, not 1e16.
    scale = np.abs(w).mean(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 1e-9 * scale, w.mean(axis=1) / sd, np.nan)


@calc("stats.window_sensitivity")
def window_sensitivity(inputs: WindowInput) -> WindowOutput:
    """The metric over every start date and window length: is the shown window cherry-picked?"""
    x = arr(inputs.returns)
    rows = []
    for L in inputs.window_lengths:
        if x.size < L or L < 2:
            raise CalcError(f"window length {L} must be between 2 and {x.size}")
        w = np.lib.stride_tricks.sliding_window_view(x, L)
        m = _window_metric(w, inputs.metric)
        m = m[np.isfinite(m)]
        if m.size == 0:
            raise CalcError(
                f"the {inputs.metric} is undefined in every {L}-period window "
                "(for example, returns with no variation)"
            )
        rows.append(
            WindowRow(
                length=L,
                windows=int(m.size),
                min=float(m.min()),
                median=float(np.median(m)),
                max=float(m.max()),
                share_positive=float((m > 0).mean()),
            )
        )
    rv = pct = None
    if inputs.reported_start is not None and inputs.reported_length is not None:
        L, s = inputs.reported_length, inputs.reported_start
        if s + L > x.size:
            raise CalcError("the reported window runs past the data")
        all_m = _window_metric(np.lib.stride_tricks.sliding_window_view(x, L), inputs.metric)
        rv = finite(all_m[s])
        if rv is not None:
            pct = float((all_m[np.isfinite(all_m)] <= rv).mean())
    warnings = []
    if pct is not None and pct > 0.9:
        warnings.append("The shown window is in the top 10% of all windows of its length.")
    return WindowOutput(rows=rows, reported_value=rv, reported_percentile=pct, warnings=warnings)
