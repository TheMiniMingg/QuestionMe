# pyright: reportArgumentType=false, reportAttributeAccessIssue=false
"""Backtest integrity checks: look-ahead, survivorship, overfitting, leakage and baselines.

References: Bailey, Borwein, Lopez de Prado and Zhu (2017), "The probability of backtest
overfitting" (CSCV); Lopez de Prado, *Advances in Financial Machine Learning* (2018),
chapter 7 on purging and embargo; Harvey, Liu and Zhu (2016) on multiple testing.
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, timedelta
from itertools import combinations
from typing import Literal

import numpy as np
from pydantic import AwareDatetime, Field, computed_field, model_validator
from scipy import stats as st

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import SMALL_SAMPLE, arr, matrix, rng, small_sample_warning

# --------------------------------------------------------------------------------------
# Look-ahead
# --------------------------------------------------------------------------------------


class InputUse(CalcInput):
    input: str = Field(min_length=1, max_length=200, description="Name of the data input")
    decision_time: AwareDatetime
    """When the backtest used the value to decide."""
    available_at: AwareDatetime | None = None
    """When the value was really first known (publication, filing acceptance, close print)."""
    period_end: AwareDatetime | None = None
    """End of the period the value describes, if available_at is unknown."""


class AvailabilityInput(CalcInput):
    uses: list[InputUse] = Field(min_length=1, max_length=1_000_000)
    publication_lag_seconds: dict[str, float] = Field(
        default_factory=dict,
        description="Per input: seconds from period_end to availability, if no available_at",
    )


class InputTiming(CalcRecord):
    input: str
    uses: int
    violations: int
    """Uses where the decision came before the value was available."""
    max_lead_seconds: float | None
    """Largest time by which a use preceded availability."""
    unknown_availability: int
    first_violation_time: AwareDatetime | None


class AvailabilityOutput(CalcOutput):
    inputs: list[InputTiming]
    total_violations: int
    leaking_inputs: list[str]

    @computed_field
    @property
    def inputs_checked(self) -> int:
        return len(self.inputs)

    @computed_field
    @property
    def inputs_without_availability_time(self) -> int:
        return sum(1 for r in self.inputs if r.unknown_availability > 0)

    @computed_field
    @property
    def inputs_available_after_decision(self) -> int:
        return sum(1 for r in self.inputs if r.violations > 0)


@calc("backtest.availability_timing_test")
def availability_timing_test(inputs: AvailabilityInput) -> AvailabilityOutput:
    """Was each input used before it was actually available? (look-ahead bias)

    Availability is the real publication or acceptance time. Values joined on the period
    they describe (a quarter end, a close) are a common leak: give period_end and the
    publication lag when the exact time is unknown.
    """
    agg: dict[str, dict] = defaultdict(
        lambda: {"uses": 0, "viol": 0, "lead": None, "unknown": 0, "first": None}
    )
    for u in inputs.uses:
        a = agg[u.input]
        a["uses"] += 1
        avail = u.available_at
        if avail is None and u.period_end is not None and u.input in inputs.publication_lag_seconds:
            avail = u.period_end + timedelta(seconds=inputs.publication_lag_seconds[u.input])
        if avail is None:
            a["unknown"] += 1
            continue
        lead = (avail - u.decision_time).total_seconds()
        if lead > 0:
            a["viol"] += 1
            a["lead"] = lead if a["lead"] is None else max(a["lead"], lead)
            if a["first"] is None or u.decision_time < a["first"]:
                a["first"] = u.decision_time
    rows = [
        InputTiming(
            input=k,
            uses=v["uses"],
            violations=v["viol"],
            max_lead_seconds=v["lead"],
            unknown_availability=v["unknown"],
            first_violation_time=v["first"],
        )
        for k, v in sorted(agg.items())
    ]
    leaking = [r.input for r in rows if r.violations]
    warnings = []
    unknown = [r.input for r in rows if r.unknown_availability]
    if unknown:
        warnings.append(
            "Availability unknown for: " + ", ".join(unknown) + ". These were not checked."
        )
    if leaking:
        warnings.append("Look-ahead: " + ", ".join(leaking) + " used before available.")
    return AvailabilityOutput(
        inputs=rows,
        total_violations=sum(r.violations for r in rows),
        leaking_inputs=leaking,
        warnings=warnings,
    )


class LagInput(CalcInput):
    signal: list[float] = Field(min_length=10, max_length=1_000_000)
    forward_returns: list[float] = Field(
        min_length=10,
        max_length=1_000_000,
        description="Return earned after acting on signal[t] (same index)",
    )
    max_lag: int = Field(default=3, ge=1, le=100)
    mode: Literal["sign", "value"] = "sign"
    """sign: position = sign(signal); value: position = signal."""

    @model_validator(mode="after")
    def _same(self) -> LagInput:
        if len(self.signal) != len(self.forward_returns):
            raise ValueError("signal and forward_returns must be the same length")
        return self


class LagRow(CalcRecord):
    lag: int
    mean_return: float
    sharpe_per_period: float | None
    hit_rate: float
    n: int


class LagOutput(CalcOutput):
    rows: list[LagRow]
    drop_at_lag1: float | None
    """Share of the lag-0 mean return lost by acting one period later."""


@calc("backtest.signal_lag_sensitivity")
def signal_lag_sensitivity(inputs: LagInput) -> LagOutput:
    """Rerun a signal acting 0, 1, 2... periods later. A collapse at lag 1 suggests look-ahead."""
    s = arr(inputs.signal)
    r = arr(inputs.forward_returns)
    rows = []
    for lag in range(inputs.max_lag + 1):
        pos = np.sign(s[: s.size - lag]) if inputs.mode == "sign" else s[: s.size - lag]
        pr = pos * r[lag:]
        sd = pr.std(ddof=1)
        rows.append(
            LagRow(
                lag=lag,
                mean_return=float(pr.mean()),
                sharpe_per_period=float(pr.mean() / sd) if sd > 0 else None,
                hit_rate=float((pr > 0).mean()),
                n=int(pr.size),
            )
        )
    m0 = rows[0].mean_return
    drop = (m0 - rows[1].mean_return) / m0 if m0 > 0 else None
    warnings = []
    if drop is not None and drop > 0.5:
        warnings.append(
            "Over half the return disappears when acting one period later: check "
            "whether the signal uses data from the period it trades."
        )
    return LagOutput(rows=rows, drop_at_lag1=drop, warnings=warnings)


# --------------------------------------------------------------------------------------
# Survivorship
# --------------------------------------------------------------------------------------


class Membership(CalcInput):
    symbol: str = Field(min_length=1, max_length=50)
    start: date
    end: date | None = None
    """Last day in the universe (delisting, removal); None if still a member."""
    period_return: float | None = Field(
        default=None,
        gt=-1.0001,
        description="Return over its time in the study window, incl. delisting",
    )


class UniverseInput(CalcInput):
    membership: list[Membership] = Field(min_length=1, max_length=200_000)
    study_universe: list[str] = Field(min_length=1, max_length=200_000)
    study_start: date
    study_end: date


class UniverseOutput(CalcOutput):
    point_in_time_count: int
    """Symbols that were members at any point in the study window."""
    study_count: int
    missing_from_study: list[str]
    """Point-in-time members the study left out (mostly delisted or removed names)."""
    missing_that_exited: int
    not_members_at_start: list[str]
    """Study symbols that joined after the start: picked with hindsight if held from the start."""
    survivorship_share: float
    """Share of point-in-time members missing from the study."""
    mean_return_point_in_time: float | None
    mean_return_study: float | None
    return_bias: float | None
    """Study minus point-in-time equal-weight return."""


@calc("backtest.universe_rebuild")
def universe_rebuild(inputs: UniverseInput) -> UniverseOutput:
    """Rebuild the universe as it was on each date and compare it with the one the study used."""
    i = inputs
    if i.study_end <= i.study_start:
        raise CalcError("study_end must be after study_start")
    pit = [
        m
        for m in i.membership
        if m.start <= i.study_end and (m.end is None or m.end >= i.study_start)
    ]
    pit_syms = {m.symbol for m in pit}
    study = set(i.study_universe)
    missing = sorted(pit_syms - study)
    exited = {m.symbol for m in pit if m.end is not None and m.end <= i.study_end}
    at_start = {m.symbol for m in pit if m.start <= i.study_start}
    late = sorted(s for s in study & pit_syms if s not in at_start)
    rets = {m.symbol: m.period_return for m in pit if m.period_return is not None}
    mp = ms = bias = None
    if rets:
        mp = (
            float(np.mean([rets[s] for s in pit_syms if s in rets]))
            if any(s in rets for s in pit_syms)
            else None
        )
        st_ = [rets[s] for s in study if s in rets]
        ms = float(np.mean(st_)) if st_ else None
        bias = ms - mp if ms is not None and mp is not None else None
    warnings = []
    if missing:
        warnings.append(f"{len(missing)} point-in-time members are absent from the study universe.")
    if late:
        warnings.append(f"{len(late)} study symbols were not members at the start.")
    unknown = sorted(study - pit_syms)
    if unknown:
        warnings.append(f"{len(unknown)} study symbols have no membership record.")
    return UniverseOutput(
        point_in_time_count=len(pit_syms),
        study_count=len(study),
        missing_from_study=missing,
        missing_that_exited=len(set(missing) & exited),
        not_members_at_start=late,
        survivorship_share=len(missing) / len(pit_syms) if pit_syms else 0.0,
        mean_return_point_in_time=mp,
        mean_return_study=ms,
        return_bias=bias,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Train / test leakage and overfitting
# --------------------------------------------------------------------------------------


class PurgeInput(CalcInput):
    train_indices: list[int] = Field(min_length=1, max_length=2_000_000)
    test_indices: list[int] = Field(min_length=1, max_length=2_000_000)
    label_horizon: int = Field(ge=0, description="Periods each label looks ahead")
    embargo: int = Field(default=0, ge=0, description="Periods after a test block to exclude")


class PurgeOutput(CalcOutput):
    overlapping_indices: int
    """Indices in both train and test."""
    label_leaks: int
    """Train samples whose label window overlaps a test sample."""
    embargo_violations: int
    """Train samples within the embargo after a test sample."""
    clean: bool
    indices_to_purge: list[int]


@calc("backtest.purged_split_check")
def purged_split_check(inputs: PurgeInput) -> PurgeOutput:
    """Does information leak between training and test periods through overlapping labels?"""
    tr = np.unique(np.asarray(inputs.train_indices, dtype=np.int64))
    te = np.unique(np.asarray(inputs.test_indices, dtype=np.int64))
    h, e = inputs.label_horizon, inputs.embargo
    both = np.intersect1d(tr, te)
    # nearest test index on either side of each train index
    pos = np.searchsorted(te, tr)
    far = 10**15
    nxt = np.where(pos < te.size, te[np.minimum(pos, te.size - 1)], far)
    prv = np.where(pos > 0, te[np.maximum(pos - 1, 0)], -far)
    # label of train i spans [i, i+h]; test j's label spans [j, j+h]: overlap if |i - j| <= h
    leak = ((nxt - tr) <= h) | ((tr - prv) <= h)
    # embargo: train samples just after a test sample, beyond the label overlap
    emb = ((tr - prv) > h) & ((tr - prv) <= h + e)
    leak &= ~np.isin(tr, both)
    purge = np.unique(np.concatenate([both, tr[leak], tr[emb]]))
    clean = both.size == 0 and not leak.any() and not emb.any()
    warnings = [] if clean else ["Train and test share information; purge the listed indices."]
    return PurgeOutput(
        overlapping_indices=int(both.size),
        label_leaks=int(leak.sum()),
        embargo_violations=int(emb.sum()),
        clean=clean,
        indices_to_purge=[int(v) for v in purge[:10_000]],
        warnings=warnings,
    )


class PBOInput(CalcInput):
    returns: list[list[float]] = Field(
        min_length=8, description="Rows are periods, columns are strategy configurations"
    )
    partitions: int = Field(default=16, ge=4, le=24)
    metric: Literal["sharpe", "mean"] = "sharpe"
    max_combinations: int = Field(default=5000, ge=50, le=100_000)
    seed: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _even(self) -> PBOInput:
        if self.partitions % 2:
            raise ValueError("partitions must be even")
        return self


class PBOOutput(CalcOutput):
    probability_of_overfitting: float
    """Share of splits where the in-sample best is below the median out of sample."""
    combinations_used: int
    configurations: int
    mean_oos_rank_of_best: float
    """0 = worst, 1 = best, out of sample."""
    performance_degradation_slope: float | None
    """Slope of out-of-sample on in-sample metric of the chosen configuration."""
    prob_oos_loss: float
    """Share of splits where the chosen configuration loses out of sample."""


def _metric(x: np.ndarray, which: str) -> np.ndarray:
    if which == "mean":
        return x.mean(axis=0)
    sd = x.std(axis=0, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 0, x.mean(axis=0) / sd, 0.0)


@calc("backtest.probability_of_backtest_overfitting")
def probability_of_backtest_overfitting(inputs: PBOInput) -> PBOOutput:
    """Probability of backtest overfitting by combinatorially symmetric cross-validation (CSCV)."""
    m = matrix(inputs.returns, "returns")
    t, n = m.shape
    s = inputs.partitions
    if n < 2:
        raise CalcError("need at least 2 configurations")
    if t < 2 * s:
        raise CalcError(f"need at least {2 * s} periods for {s} partitions")
    blocks = np.array_split(np.arange(t), s)
    combos = list(combinations(range(s), s // 2))
    if len(combos) > inputs.max_combinations:
        g = rng(inputs.seed)
        pick = g.choice(len(combos), inputs.max_combinations, replace=False)
        combos = [combos[k] for k in sorted(pick)]
    logits, ranks, is_best, oos_best = [], [], [], []
    for c in combos:
        is_idx = np.concatenate([blocks[k] for k in c])
        oos_idx = np.concatenate([blocks[k] for k in range(s) if k not in c])
        r_is = _metric(m[is_idx], inputs.metric)
        r_oos = _metric(m[oos_idx], inputs.metric)
        best = int(np.argmax(r_is))
        rank = float(st.rankdata(r_oos)[best]) / (n + 1)
        ranks.append(rank)
        logits.append(math.log(rank / (1 - rank)))
        is_best.append(float(r_is[best]))
        oos_best.append(float(r_oos[best]))
    lg = np.asarray(logits)
    slope = None
    if np.ptp(is_best) > 0:
        slope = float(np.polyfit(is_best, oos_best, 1)[0])
    pbo = float((lg <= 0).mean())
    warnings = []
    if pbo > 0.5:
        warnings.append(
            "Probability of overfitting above 50%: the best in-sample setting usually "
            "underperforms the median out of sample."
        )
    return PBOOutput(
        probability_of_overfitting=pbo,
        combinations_used=len(combos),
        configurations=n,
        mean_oos_rank_of_best=float(np.mean(ranks)),
        performance_degradation_slope=slope,
        prob_oos_loss=float((np.asarray(oos_best) < 0).mean()),
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Baselines and rule changes
# --------------------------------------------------------------------------------------


class RandomEntryInput(CalcInput):
    underlying_returns: list[float] = Field(min_length=20, max_length=1_000_000)
    holding_periods: list[int] = Field(min_length=1, max_length=100_000)
    """Holding period of each strategy trade."""
    strategy_trade_returns: list[float] = Field(min_length=1, max_length=100_000)
    side: Literal["long", "short"] = "long"
    simulations: int = Field(default=2000, ge=200, le=50_000)
    seed: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _same(self) -> RandomEntryInput:
        if len(self.holding_periods) != len(self.strategy_trade_returns):
            raise ValueError("one holding period per strategy trade")
        return self


class RandomEntryOutput(CalcOutput):
    strategy_mean: float
    baseline_mean: float
    baseline_p05: float
    baseline_p95: float
    strategy_percentile: float
    """Share of random-entry runs with a lower mean trade return."""
    p_value: float
    """Share of random-entry runs at or above the strategy's mean."""


@calc("backtest.random_entry_baseline")
def random_entry_baseline(inputs: RandomEntryInput) -> RandomEntryOutput:
    """Same trade count and holding periods, random entry dates: does the strategy beat luck?"""
    r = arr(inputs.underlying_returns)
    hp = np.asarray(inputs.holding_periods)
    if hp.max() >= r.size or hp.min() < 1:
        raise CalcError("holding periods must be between 1 and the series length")
    logcum = np.concatenate([[0.0], np.cumsum(np.log1p(r))])
    g = rng(inputs.seed)
    sign = 1.0 if inputs.side == "long" else -1.0
    means = np.empty(inputs.simulations)
    for k in range(inputs.simulations):
        starts = g.integers(0, r.size - hp + 1)
        trade = np.expm1(logcum[starts + hp] - logcum[starts])
        means[k] = float(np.mean(sign * trade))
    sm = float(np.mean(inputs.strategy_trade_returns))
    warnings = small_sample_warning(len(inputs.strategy_trade_returns), SMALL_SAMPLE, "trades")
    p = float((means >= sm).mean())
    if p > 0.05:
        warnings.append(
            "The strategy is not distinguishable from random entries with the same holding periods."
        )
    return RandomEntryOutput(
        strategy_mean=sm,
        baseline_mean=float(means.mean()),
        baseline_p05=float(np.quantile(means, 0.05)),
        baseline_p95=float(np.quantile(means, 0.95)),
        strategy_percentile=float((means < sm).mean()),
        p_value=p,
        warnings=warnings,
    )


class VersionedResult(CalcInput):
    version: str = Field(min_length=1, max_length=100)
    value: float


class VersionInput(CalcInput):
    results: list[VersionedResult] = Field(min_length=2, max_length=1_000_000)
    order: list[str] | None = Field(default=None, description="Versions in time order")


class VersionRow(CalcRecord):
    version: str
    n: int
    mean: float
    total: float
    win_rate: float
    std: float | None


class VersionOutput(CalcOutput):
    rows: list[VersionRow]
    pooled_mean: float
    versions: int
    difference_p_value: float | None
    """Welch test, first vs last version."""
    pooled_hides_change: bool
    """True when the latest version's mean differs in sign from the pooled mean."""

    @computed_field
    @property
    def rule_versions_in_period(self) -> int:
        return self.versions


@calc("backtest.results_by_version")
def results_by_version(inputs: VersionInput) -> VersionOutput:
    """Split a track record by rule version: is the headline number mixing different strategies?"""
    groups: dict[str, list[float]] = defaultdict(list)
    for r in inputs.results:
        groups[r.version].append(r.value)
    order = inputs.order or list(dict.fromkeys(r.version for r in inputs.results))
    missing = [v for v in groups if v not in order]
    order = [v for v in order if v in groups] + missing
    rows = []
    for v in order:
        x = np.asarray(groups[v])
        rows.append(
            VersionRow(
                version=v,
                n=int(x.size),
                mean=float(x.mean()),
                total=float(x.sum()),
                win_rate=float((x > 0).mean()),
                std=float(x.std(ddof=1)) if x.size > 1 else None,
            )
        )
    allv = np.asarray([r.value for r in inputs.results])
    p = None
    first, last = groups[order[0]], groups[order[-1]]
    if len(order) > 1 and len(first) > 1 and len(last) > 1:
        p = finite(st.ttest_ind(first, last, equal_var=False).pvalue)
    pooled = float(allv.mean())
    hides = len(order) > 1 and rows[-1].mean * pooled < 0
    warnings = []
    if len(order) > 1:
        warnings.append(
            f"The record mixes {len(order)} rule versions; judge the current one on its own trades."
        )
    if rows[-1].n < SMALL_SAMPLE:
        warnings.append(f"Current version has only {rows[-1].n} results.")
    return VersionOutput(
        rows=rows,
        pooled_mean=pooled,
        versions=len(order),
        difference_p_value=p,
        pooled_hides_change=hides,
        warnings=warnings,
    )


class AdjustmentInput(CalcInput):
    adjusted_prices: list[float] = Field(min_length=2, max_length=1_000_000)
    unadjusted_prices: list[float] = Field(min_length=2, max_length=1_000_000)
    min_price: float | None = Field(default=None, gt=0)
    max_price: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _ok(self) -> AdjustmentInput:
        if len(self.adjusted_prices) != len(self.unadjusted_prices):
            raise ValueError("price series must be the same length")
        if self.min_price is None and self.max_price is None:
            raise ValueError("give min_price or max_price")
        return self


class AdjustmentOutput(CalcOutput):
    periods: int
    differing_periods: int
    """Periods where the filter passes on one series and fails on the other."""
    share_differing: float
    first_differing_index: int | None
    last_differing_index: int | None
    passes_adjusted: int
    passes_unadjusted: int


@calc("backtest.unadjusted_filter_rerun")
def unadjusted_filter_rerun(inputs: AdjustmentInput) -> AdjustmentOutput:
    """Rerun a price-level filter on unadjusted prices: back-adjustment changes what passed."""
    a = arr(inputs.adjusted_prices)
    u = arr(inputs.unadjusted_prices)

    def passes(x: np.ndarray) -> np.ndarray:
        ok = np.ones(x.size, dtype=bool)
        if inputs.min_price is not None:
            ok &= x >= inputs.min_price
        if inputs.max_price is not None:
            ok &= x <= inputs.max_price
        return ok

    pa, pu = passes(a), passes(u)
    diff = np.nonzero(pa != pu)[0]
    warnings = []
    if diff.size:
        warnings.append(
            f"The filter decision changes on {diff.size} periods when using the "
            "prices traders actually saw."
        )
    return AdjustmentOutput(
        periods=int(a.size),
        differing_periods=int(diff.size),
        share_differing=float(diff.size / a.size),
        first_differing_index=int(diff[0]) if diff.size else None,
        last_differing_index=int(diff[-1]) if diff.size else None,
        passes_adjusted=int(pa.sum()),
        passes_unadjusted=int(pu.sum()),
        warnings=warnings,
    )


class CostInput(CalcInput):
    gross_trade_returns: list[float] = Field(min_length=1, max_length=1_000_000)
    cost_levels_bps: list[float] = Field(
        default=[0, 5, 10, 25, 50, 100],
        min_length=1,
        max_length=50,
        description="Round-trip cost per trade in basis points of notional",
    )
    assumed_cost_bps: float | None = Field(default=None, ge=0)
    realised_cost_bps: float | None = Field(default=None, ge=0)


class CostRow(CalcRecord):
    cost_bps: float
    mean_net: float
    total_net: float
    win_rate_net: float


class CostOutput(CalcOutput):
    rows: list[CostRow]
    breakeven_cost_bps: float
    """Round-trip cost at which the mean trade nets zero."""
    margin_over_assumed_bps: float | None
    margin_over_realised_bps: float | None


@calc("backtest.cost_sensitivity")
def cost_sensitivity(inputs: CostInput) -> CostOutput:
    """How results change with trading costs, and the cost at which the edge disappears."""
    x = arr(inputs.gross_trade_returns)
    rows = []
    for c in inputs.cost_levels_bps:
        net = x - c / 1e4
        rows.append(
            CostRow(
                cost_bps=c,
                mean_net=float(net.mean()),
                total_net=float(net.sum()),
                win_rate_net=float((net > 0).mean()),
            )
        )
    be = float(x.mean() * 1e4)
    warnings = []
    if inputs.realised_cost_bps is not None and inputs.realised_cost_bps >= be:
        warnings.append("Realised costs are at or above breakeven: the edge does not survive them.")
    if (
        inputs.assumed_cost_bps is not None
        and inputs.realised_cost_bps is not None
        and inputs.realised_cost_bps > 1.5 * inputs.assumed_cost_bps
    ):
        warnings.append("Realised costs are over 1.5x what the backtest assumed.")
    return CostOutput(
        rows=rows,
        breakeven_cost_bps=be,
        margin_over_assumed_bps=None
        if inputs.assumed_cost_bps is None
        else be - inputs.assumed_cost_bps,
        margin_over_realised_bps=None
        if inputs.realised_cost_bps is None
        else be - inputs.realised_cost_bps,
        warnings=warnings,
    )
