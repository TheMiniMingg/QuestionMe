"""Market regimes: results by regime, rolling correlation, exit horizons under stress,
structural breaks, regime filtering and stop fills through gaps.

Calculations behind the market dynamics and regimes pack (domain 27). References:
Chow (1960) and Andrews (1993) on break tests; Hamilton (1989, 1994) for the switching
filter and Kim (1994) for the smoother; McLean and Pontiff (2016) on post-publication decay.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import NDArray
from pydantic import Field, model_validator
from scipy import stats as sps

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import FloatArray, arr, rng, square

# --------------------------------------------------------------------------------------
# Results by regime
# --------------------------------------------------------------------------------------


class RegimeSplitInput(CalcInput):
    returns: list[float] = Field(min_length=2, max_length=1_000_000)
    labels: list[str] = Field(min_length=2, max_length=1_000_000)
    before_label: str | None = None
    """With ``after_label``, the two labels whose mean returns form the decay ratio
    (for example "pre-publication" and "post-publication")."""
    after_label: str | None = None

    @model_validator(mode="after")
    def _check(self) -> RegimeSplitInput:
        if len(self.returns) != len(self.labels):
            raise ValueError("returns and labels must have the same length")
        if (self.before_label is None) != (self.after_label is None):
            raise ValueError("give both before_label and after_label, or neither")
        for lab in (self.before_label, self.after_label):
            if lab is not None and lab not in self.labels:
                raise ValueError(f"label {lab!r} does not appear in labels")
        return self


class RegimeStats(CalcRecord):
    label: str
    count: int
    mean: float
    std: float | None
    hit_rate: float
    total: float
    share_of_total_pnl: float | None
    t_stat: float | None


class RegimeSplitOutput(CalcOutput):
    regimes: list[RegimeStats]
    regimes_in_sample: int
    total_pnl: float
    best_regime: str
    top_regime_pnl_share: float | None
    """Profit of the best regime over total profit; above 1 when other regimes lose."""
    post_publication_edge_ratio: float | None
    """Mean return under ``after_label`` over mean return under ``before_label``."""


@calc("regimes.regime_split")
def regime_split(inputs: RegimeSplitInput) -> RegimeSplitOutput:
    """Count, mean, hit rate and share of profit of a return series in each labelled regime.

    Returns are summed, so pass per-period profits or simple returns on a fixed stake.
    """
    x = arr(inputs.returns, "returns")
    labels = np.asarray(inputs.labels)
    total = float(x.sum())
    rows: list[RegimeStats] = []
    for lab in dict.fromkeys(inputs.labels):  # first-seen order
        v = x[labels == lab]
        sd = float(v.std(ddof=1)) if v.size > 1 else None
        if sd is not None and sd <= 1e-9 * float(np.abs(v).mean()):
            sd = 0.0  # equal values: a rounding-error spread, so no t-statistic
        rows.append(
            RegimeStats(
                label=lab,
                count=int(v.size),
                mean=float(v.mean()),
                std=sd,
                hit_rate=float((v > 0).mean()),
                total=float(v.sum()),
                share_of_total_pnl=finite(float(v.sum()) / total) if total > 0 else None,
                t_stat=finite(float(v.mean()) / (sd / math.sqrt(v.size))) if sd else None,
            )
        )
    best = max(rows, key=lambda r: r.total)
    top_share = finite(best.total / total) if total > 0 else None
    ratio = None
    warnings: list[str] = []
    if inputs.before_label is not None and inputs.after_label is not None:
        b = next(r for r in rows if r.label == inputs.before_label).mean
        a = next(r for r in rows if r.label == inputs.after_label).mean
        ratio = finite(a / b) if b != 0 else None
        if b <= 0:
            warnings.append("The mean before is not positive: the decay ratio is not meaningful.")
    if total <= 0:
        warnings.append("Total profit is not positive: profit shares are not reported.")
    elif top_share is not None and top_share > 0.7:
        warnings.append(f"{top_share:.0%} of total profit comes from the {best.label!r} regime.")
    small = [r.label for r in rows if r.count < 30]
    if small:
        warnings.append(f"Fewer than 30 observations in: {', '.join(small)}.")
    return RegimeSplitOutput(
        regimes=rows,
        regimes_in_sample=len(rows),
        total_pnl=total,
        best_regime=best.label,
        top_regime_pnl_share=top_share,
        post_publication_edge_ratio=ratio,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Rolling correlation
# --------------------------------------------------------------------------------------


class RollingCorrelationInput(CalcInput):
    x: list[float] = Field(min_length=10, max_length=1_000_000)
    y: list[float] = Field(min_length=10, max_length=1_000_000)
    window: int = Field(ge=5, le=100_000)

    @model_validator(mode="after")
    def _check(self) -> RollingCorrelationInput:
        if len(self.x) != len(self.y):
            raise ValueError("x and y must have the same length")
        if self.window > len(self.x):
            raise ValueError("window is longer than the series")
        return self


class RollingCorrelationOutput(CalcOutput):
    correlations: list[float | None]
    """One per window ending at index window-1, window, ..., n-1 (None if a side is flat)."""
    full_sample_correlation: float | None
    min_rolling_correlation: float | None
    max_rolling_correlation: float | None
    mean_rolling_correlation: float | None
    latest_rolling_correlation: float | None
    share_positive: float | None
    sign_changes: int


@calc("regimes.rolling_correlation")
def rolling_correlation(inputs: RollingCorrelationInput) -> RollingCorrelationOutput:
    """Pearson correlation over a rolling window, with its range and sign changes."""
    x = arr(inputs.x, "x")
    y = arr(inputs.y, "y")
    w = inputs.window
    xs = np.lib.stride_tricks.sliding_window_view(x, w)
    ys = np.lib.stride_tricks.sliding_window_view(y, w)
    xd = xs - xs.mean(axis=1, keepdims=True)
    yd = ys - ys.mean(axis=1, keepdims=True)
    num = (xd * yd).sum(axis=1)
    den = np.sqrt((xd**2).sum(axis=1) * (yd**2).sum(axis=1))
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)
    r = np.clip(r, -1, 1)
    valid = r[~np.isnan(r)]
    signs = np.sign(valid[valid != 0])
    changes = int((signs[1:] != signs[:-1]).sum()) if signs.size > 1 else 0
    full = None
    if x.std() > 0 and y.std() > 0:
        full = float(np.corrcoef(x, y)[0, 1])
    warnings: list[str] = []
    if valid.size < r.size:
        warnings.append(f"{r.size - valid.size} windows had a flat series and no correlation.")
    if valid.size and valid.min() < 0 < valid.max():
        warnings.append("The rolling correlation changes sign within the sample.")
    if w < 30:
        warnings.append(f"A {w}-observation window gives noisy correlations.")
    return RollingCorrelationOutput(
        correlations=[None if np.isnan(v) else float(v) for v in r],
        full_sample_correlation=full,
        min_rolling_correlation=float(valid.min()) if valid.size else None,
        max_rolling_correlation=float(valid.max()) if valid.size else None,
        mean_rolling_correlation=float(valid.mean()) if valid.size else None,
        latest_rolling_correlation=None if np.isnan(r[-1]) else float(r[-1]),
        share_positive=float((valid > 0).mean()) if valid.size else None,
        sign_changes=changes,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Liquidation horizon under stress
# --------------------------------------------------------------------------------------


class LiquidationInput(CalcInput):
    position_shares: float = Field(gt=0)
    price: float = Field(gt=0)
    normal_adv: float = Field(gt=0)
    """Normal average daily volume, in shares."""
    stressed_adv: float | None = Field(default=None, gt=0)
    stress_volume_factor: float | None = Field(default=None, gt=0, le=1)
    """Stressed volume as a fraction of normal, if ``stressed_adv`` is not given."""
    participation: float = Field(default=0.2, gt=0, le=1)
    """Largest share of each day's volume the exit may take."""
    normal_spread_bps: float = Field(default=0.0, ge=0, le=10_000)
    stressed_spread_bps: float | None = Field(default=None, ge=0, le=10_000)

    @model_validator(mode="after")
    def _check(self) -> LiquidationInput:
        if (self.stressed_adv is None) == (self.stress_volume_factor is None):
            raise ValueError("give exactly one of stressed_adv and stress_volume_factor")
        return self


class LiquidationOutput(CalcOutput):
    position_value: float
    position_share_of_adv: float
    stressed_adv: float
    days_to_exit_normal: float
    days_to_exit_stressed: float
    trading_days_normal: int
    trading_days_stressed: int
    spread_cost_normal: float
    """Half the quoted spread on the whole position, in currency."""
    spread_cost_stressed: float
    spread_cost_normal_share: float
    spread_cost_stressed_share: float


@calc("regimes.liquidation_horizon")
def liquidation_horizon(inputs: LiquidationInput) -> LiquidationOutput:
    """Days to exit at a participation limit, in normal and stressed volume, and spread cost.

    Spread cost is half the quoted spread on every share (crossing to the far side); it leaves
    out market impact, which grows with participation.
    """
    i = inputs
    stressed = (
        i.stressed_adv
        if i.stressed_adv is not None
        else i.normal_adv * (i.stress_volume_factor or 1.0)
    )
    d_norm = i.position_shares / (i.participation * i.normal_adv)
    d_str = i.position_shares / (i.participation * stressed)
    value = i.position_shares * i.price
    s_norm = i.normal_spread_bps / 1e4
    s_str = i.stressed_spread_bps if i.stressed_spread_bps is not None else i.normal_spread_bps
    s_str /= 1e4
    warnings: list[str] = []
    if d_str > 1:
        warnings.append(f"The exit takes {d_str:.1f} days in stressed volume.")
    if i.stressed_spread_bps is None:
        warnings.append("No stressed spread given: the normal spread is used for stress too.")
    if i.participation > 0.25:
        warnings.append("Participation above 25% of volume usually moves the price a lot.")
    return LiquidationOutput(
        position_value=value,
        position_share_of_adv=i.position_shares / i.normal_adv,
        stressed_adv=stressed,
        days_to_exit_normal=d_norm,
        days_to_exit_stressed=d_str,
        trading_days_normal=math.ceil(d_norm - 1e-9),
        trading_days_stressed=math.ceil(d_str - 1e-9),
        spread_cost_normal=value * s_norm / 2,
        spread_cost_stressed=value * s_str / 2,
        spread_cost_normal_share=s_norm / 2,
        spread_cost_stressed_share=s_str / 2,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Structural break (Chow test, and a searched break with simulated critical values)
# --------------------------------------------------------------------------------------


class ChowInput(CalcInput):
    y: list[float] = Field(min_length=10, max_length=100_000)
    regressors: list[list[float]] = Field(min_length=1, max_length=20)
    """Each inner list is one regressor series, the same length as ``y``. An intercept is
    added."""
    break_index: int = Field(ge=1)
    """First observation of the second regime."""
    search: bool = False
    """Also search every candidate break in the trimmed range and report the sup-F test."""
    trim: float = Field(default=0.15, gt=0, lt=0.5)
    simulations: int = Field(default=499, ge=99, le=9999)
    seed: int = 7

    @model_validator(mode="after")
    def _check(self) -> ChowInput:
        n = len(self.y)
        for r in self.regressors:
            if len(r) != n:
                raise ValueError("each regressor must have the same length as y")
        return self


class ChowOutput(CalcOutput):
    n: int
    k: int
    """Coefficients per regime, including the intercept."""
    f_stat: float
    break_p_value: float
    """p-value of the Chow F test at the given date, valid only if the date was fixed in
    advance."""
    coefficients_before: list[float]
    coefficients_after: list[float]
    ssr_pooled: float
    ssr_split: float
    sup_f: float | None
    sup_f_index: int | None
    naive_p_value_at_sup_f: float | None
    """The ordinary F p-value at the searched date: too small, because the date was chosen."""
    sup_f_p_value: float | None
    """p-value of the sup-F statistic, from simulation under no break."""
    sup_f_critical_5pct: float | None


def _segment_ssr(
    xtx: FloatArray, xty: FloatArray, yty: FloatArray
) -> tuple[FloatArray, FloatArray]:
    try:
        beta = np.linalg.solve(xtx, xty[..., None])[..., 0]
    except np.linalg.LinAlgError as exc:
        raise CalcError(
            "a regressor is constant (or collinear) on one side of a break; the test is "
            "undefined there"
        ) from exc
    ssr = yty - np.einsum("...k,...k->...", beta, xty)
    return beta, np.maximum(ssr, 0.0)


def _split_f(
    x: FloatArray, y: FloatArray, candidates: NDArray[np.intp]
) -> tuple[FloatArray, FloatArray, FloatArray, float]:
    """F statistics for every candidate break, using cumulative cross-products."""
    n, k = x.shape
    outer = x[:, :, None] * x[:, None, :]
    cxx = np.cumsum(outer, axis=0)
    cxy = np.cumsum(x * y[:, None], axis=0)
    cyy = np.cumsum(y * y)
    idx = candidates - 1
    left_xx, left_xy, left_yy = cxx[idx], cxy[idx], cyy[idx]
    b1, s1 = _segment_ssr(left_xx, left_xy, left_yy)
    b2, s2 = _segment_ssr(cxx[-1] - left_xx, cxy[-1] - left_xy, cyy[-1] - left_yy)
    _, sp = _segment_ssr(cxx[-1], cxy[-1], np.asarray(cyy[-1]))
    split = s1 + s2
    with np.errstate(divide="ignore", invalid="ignore"):
        f = ((float(sp) - split) / k) / (split / (n - 2 * k))
    return f, b1, b2, float(sp)


@calc("regimes.chow_test")
def chow_test(inputs: ChowInput) -> ChowOutput:
    """Chow (1960) F test for a coefficient change at a known date, and optionally the
    Andrews (1993) sup-F test over searched dates with simulated critical values.

    The sup-F null distribution is simulated by redrawing normal errors with the pooled
    residual variance around the pooled fit, holding the regressors fixed (seeded).
    """
    y = arr(inputs.y, "y")
    n = y.size
    x = np.column_stack([np.ones(n)] + [arr(r, "regressor") for r in inputs.regressors])
    k = x.shape[1]
    b = inputs.break_index
    if b < k + 1 or n - b < k + 1:
        raise CalcError(f"each side of the break needs more than {k} observations")
    if np.linalg.matrix_rank(x) < k:
        raise CalcError("the regressors are collinear")
    f, b1, b2, sp = _split_f(x, y, np.array([b]))
    f_val = float(f[0])
    if not math.isfinite(f_val):
        raise CalcError("the regression fits one side exactly; the F test is undefined")
    p = float(sps.f.sf(f_val, k, n - 2 * k))
    warnings: list[str] = []
    sup_f = sup_idx = naive = sup_p = crit = None
    if inputs.search:
        lo = max(k + 1, math.floor(inputs.trim * n))
        hi = min(n - k - 1, math.ceil((1 - inputs.trim) * n))
        if hi <= lo:
            raise CalcError("the trimmed search range is empty; use more data or less trim")
        cands = np.arange(lo, hi + 1)
        fs, _, _, _ = _split_f(x, y, cands)
        fs = np.where(np.isfinite(fs), fs, -np.inf)
        j = int(np.argmax(fs))
        sup_f, sup_idx = float(fs[j]), int(cands[j])
        naive = float(sps.f.sf(sup_f, k, n - 2 * k))
        beta_pooled = np.linalg.lstsq(x, y, rcond=None)[0]
        fitted = x @ beta_pooled
        sigma = math.sqrt(sp / (n - k))
        g = rng(inputs.seed)
        sims = np.empty(inputs.simulations)
        for s in range(inputs.simulations):
            ys = fitted + g.normal(0.0, sigma, n)
            fsim, _, _, _ = _split_f(x, ys, cands)
            sims[s] = np.nanmax(np.where(np.isfinite(fsim), fsim, np.nan))
        sup_p = float((1 + (sims >= sup_f).sum()) / (1 + sims.size))
        crit = float(np.quantile(sims, 0.95))
        warnings.append(
            "A break date chosen by searching needs sup-F (Andrews) critical values: the "
            f"ordinary p-value at the searched date is {naive:.3g}, the corrected one "
            f"{sup_p:.3g}."
        )
    if b < 0.15 * n or b > 0.85 * n:
        warnings.append("The break sits near the edge of the sample, where the test is weak.")
    return ChowOutput(
        n=n,
        k=k,
        f_stat=f_val,
        break_p_value=p,
        coefficients_before=[float(v) for v in b1[0]],
        coefficients_after=[float(v) for v in b2[0]],
        ssr_pooled=sp,
        ssr_split=_split_ssr(x, y, b),
        sup_f=sup_f,
        sup_f_index=sup_idx,
        naive_p_value_at_sup_f=naive,
        sup_f_p_value=sup_p,
        sup_f_critical_5pct=crit,
        warnings=warnings,
    )


def _split_ssr(x: FloatArray, y: FloatArray, b: int) -> float:
    total = 0.0
    for xs, ys in ((x[:b], y[:b]), (x[b:], y[b:])):
        beta = np.linalg.lstsq(xs, ys, rcond=None)[0]
        r = ys - xs @ beta
        total += float(r @ r)
    return total


# --------------------------------------------------------------------------------------
# Markov-switching filter and smoother (known parameters)
# --------------------------------------------------------------------------------------


class MarkovFilterInput(CalcInput):
    returns: list[float] = Field(min_length=2, max_length=200_000)
    means: list[float] = Field(min_length=2, max_length=6)
    vols: list[float] = Field(min_length=2, max_length=6)
    transition: list[list[float]]
    """transition[i][j] = probability of moving from state i to state j."""
    initial: list[float] | None = None
    """Starting state probabilities; defaults to the chain's stationary distribution."""

    @model_validator(mode="after")
    def _check(self) -> MarkovFilterInput:
        s = len(self.means)
        if len(self.vols) != s or len(self.transition) != s:
            raise ValueError("means, vols and transition must have one entry per state")
        if any(v <= 0 for v in self.vols):
            raise ValueError("vols must be positive")
        for row in self.transition:
            if len(row) != s or any(p < 0 for p in row) or abs(sum(row) - 1) > 1e-6:
                raise ValueError(
                    "each transition row must have one probability per state and sum to 1"
                )
        if self.initial is not None and (
            len(self.initial) != s
            or any(p < 0 for p in self.initial)
            or abs(sum(self.initial) - 1) > 1e-6
        ):
            raise ValueError("initial must be a probability per state summing to 1")
        return self


class MarkovFilterOutput(CalcOutput):
    filtered: list[list[float]]
    """P(state | returns up to t), one row per period: usable in real time."""
    smoothed: list[list[float]]
    """P(state | all returns): uses data after t, so not usable for decisions at t."""
    filtered_labels: list[int]
    smoothed_labels: list[int]
    label_disagreement_share: float
    switches_filtered: int
    switches_smoothed: int
    current_state_probabilities: list[float]
    log_likelihood: float
    regimes_in_sample: int
    """Distinct states that the filtered labels visit."""


@calc("regimes.markov_switching_filter")
def markov_switching_filter(inputs: MarkovFilterInput) -> MarkovFilterOutput:
    """Hamilton (1989) filter and Kim (1994) smoother for a Gaussian switching mean and
    volatility with known parameters."""
    r = arr(inputs.returns, "returns")
    mu = np.asarray(inputs.means, dtype=float)
    sd = np.asarray(inputs.vols, dtype=float)
    p = square(inputs.transition, "transition")
    s = mu.size
    if inputs.initial is not None:
        xi0 = np.asarray(inputs.initial, dtype=float)
    else:
        a = np.vstack([p.T - np.eye(s), np.ones(s)])
        rhs = np.zeros(s + 1)
        rhs[-1] = 1
        xi0 = np.clip(np.linalg.lstsq(a, rhs, rcond=None)[0], 0, None)
        xi0 = xi0 / xi0.sum()
    n = r.size
    filt = np.empty((n, s))
    pred = np.empty((n, s))
    ll = 0.0
    prev = xi0
    for t in range(n):
        pr = prev @ p if t > 0 else xi0
        dens = sps.norm.pdf(r[t], mu, sd)
        joint = pr * dens
        tot = float(joint.sum())
        if tot <= 0 or not math.isfinite(tot):
            raise CalcError(f"return at period {t} is impossible under every state")
        ll += math.log(tot)
        pred[t] = pr
        filt[t] = joint / tot
        prev = filt[t]
    smooth = np.empty_like(filt)
    smooth[-1] = filt[-1]
    for t in range(n - 2, -1, -1):
        ratio = np.divide(smooth[t + 1], pred[t + 1], out=np.zeros(s), where=pred[t + 1] > 0)
        smooth[t] = filt[t] * (p @ ratio)
        smooth[t] /= smooth[t].sum()
    fl = filt.argmax(axis=1)
    sl = smooth.argmax(axis=1)
    disagree = float((fl != sl).mean())
    warnings: list[str] = []
    if disagree > 0.02:
        warnings.append(
            f"Filtered and smoothed labels differ on {disagree:.1%} of periods: a backtest "
            "that uses smoothed labels trades on information it did not have."
        )
    return MarkovFilterOutput(
        filtered=filt.tolist(),
        smoothed=smooth.tolist(),
        filtered_labels=[int(v) for v in fl],
        smoothed_labels=[int(v) for v in sl],
        label_disagreement_share=disagree,
        switches_filtered=int((fl[1:] != fl[:-1]).sum()),
        switches_smoothed=int((sl[1:] != sl[:-1]).sum()),
        current_state_probabilities=filt[-1].tolist(),
        log_likelihood=ll,
        regimes_in_sample=int(np.unique(fl).size),
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Stops filled through gaps
# --------------------------------------------------------------------------------------


class StopGapInput(CalcInput):
    open: list[float] = Field(min_length=2, max_length=1_000_000)
    high: list[float] = Field(min_length=2, max_length=1_000_000)
    low: list[float] = Field(min_length=2, max_length=1_000_000)
    close: list[float] = Field(min_length=2, max_length=1_000_000)
    stop_pct: float = Field(gt=0, lt=1)
    """Trailing stop distance below the highest close since entry (long positions)."""
    reenter: bool = True
    """After a stop, buy again at that day's close and start a new trailing stop."""

    @model_validator(mode="after")
    def _check(self) -> StopGapInput:
        n = len(self.close)
        if not (len(self.open) == len(self.high) == len(self.low) == n):
            raise ValueError("open, high, low and close must have the same length")
        for t in range(n):
            o, h, lo, c = self.open[t], self.high[t], self.low[t], self.close[t]
            if min(o, h, lo, c) <= 0:
                raise ValueError(f"prices must be positive (day {t})")
            if not (lo <= min(o, c) and h >= max(o, c)):
                raise ValueError(f"day {t}: low and high must bracket open and close")
        return self


class StopEvent(CalcRecord):
    day: int
    stop_price: float
    fill_price: float
    gapped: bool
    """True when the day opened below the stop, so the fill is the open."""
    shortfall: float
    """(stop - fill) / stop: how far beyond the stop the fill was."""


class StopGapOutput(CalcOutput):
    events: list[StopEvent]
    n_stops: int
    n_gapped: int
    gapped_share: float | None
    worst_gap_through_stop: float
    mean_shortfall: float | None


@calc("regimes.stop_gap_scan")
def stop_gap_scan(inputs: StopGapInput) -> StopGapOutput:
    """Replays a long trailing stop and fills it at the first available price.

    Entry is at the first close. The stop sits ``stop_pct`` below the highest close since
    entry, set after each close. A day that opens at or below the stop fills at the open; a
    day that trades down to it fills at the stop.
    """
    o, lo, c = inputs.open, inputs.low, inputs.close
    events: list[StopEvent] = []
    peak = c[0]
    in_pos = True
    for t in range(1, len(c)):
        if in_pos:
            stop = peak * (1 - inputs.stop_pct)
            fill = None
            if o[t] <= stop:
                fill = o[t]
            elif lo[t] <= stop:
                fill = stop
            if fill is not None:
                events.append(
                    StopEvent(
                        day=t,
                        stop_price=stop,
                        fill_price=fill,
                        gapped=fill < stop,
                        shortfall=(stop - fill) / stop,
                    )
                )
                in_pos = inputs.reenter
                peak = c[t]
                continue
        if in_pos:
            peak = max(peak, c[t])
    n_gap = sum(e.gapped for e in events)
    worst = max((e.shortfall for e in events), default=0.0)
    warnings: list[str] = []
    if worst > 0.02:
        warnings.append(f"The worst stop filled {worst:.1%} beyond its price.")
    if not events:
        warnings.append("No stop was hit in this path.")
    return StopGapOutput(
        events=events,
        n_stops=len(events),
        n_gapped=n_gap,
        gapped_share=n_gap / len(events) if events else None,
        worst_gap_through_stop=worst,
        mean_shortfall=float(np.mean([e.shortfall for e in events])) if events else None,
        warnings=warnings,
    )
