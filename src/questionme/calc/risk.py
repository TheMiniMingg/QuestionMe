# pyright: reportArgumentType=false
"""Tail risk: Value at Risk, expected shortfall, drawdowns and stress replays.

References: Jorion, *Value at Risk*; Cornish and Fisher (1938); Artzner et al. (1999) on
expected shortfall; Kupiec (1995) and Christoffersen (1998) for VaR backtests; McNeil,
Frey and Embrechts, *Quantitative Risk Management*, for peaks over threshold.
"""

from __future__ import annotations

import math
from typing import Literal

import numpy as np
from pydantic import Field, model_validator
from scipy import stats as st

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc
from questionme.calc._util import SMALL_SAMPLE_TAILS, arr, small_sample_warning
from questionme.calc.options import Leg, position_pnl


class VaRInput(CalcInput):
    returns: list[float] = Field(min_length=20, max_length=1_000_000)
    confidence: float = Field(default=0.99, gt=0.5, lt=1)
    horizon_periods: int = Field(default=1, ge=1, le=250)
    position_value: float = Field(default=1.0, gt=0)


class VaRMethod(CalcRecord):
    method: str
    var: float
    """Loss at the confidence level, as a positive number in the position's units."""
    expected_shortfall: float
    """Average loss beyond the VaR."""


class VaROutput(CalcOutput):
    methods: list[VaRMethod]
    worst_observed_loss: float
    exceedances_of_historical_var: int
    es_to_var_ratio: float | None
    """Historical expected shortfall / historical VaR at the same level."""


@calc("risk.var_es")
def var_es(inputs: VaRInput) -> VaROutput:
    """Value at Risk and expected shortfall: historical, normal and Cornish-Fisher.

    Multi-period figures scale by sqrt(horizon), which assumes independent returns.
    """
    r = arr(inputs.returns)
    a = 1 - inputs.confidence
    h = math.sqrt(inputs.horizon_periods)
    v = inputs.position_value
    q = float(np.quantile(r, a))
    tail = r[r <= q]
    hist = VaRMethod(
        method="historical", var=-q * h * v, expected_shortfall=-float(tail.mean()) * h * v
    )
    mu, sd = float(r.mean()), float(r.std(ddof=1))
    z = st.norm.ppf(a)
    norm_var = -(mu + z * sd)
    norm_es = -(mu - sd * st.norm.pdf(z) / a)
    s, k = float(st.skew(r, bias=False)), float(st.kurtosis(r, bias=False))
    zcf = z + (z**2 - 1) * s / 6 + (z**3 - 3 * z) * k / 24 - (2 * z**3 - 5 * z) * s**2 / 36
    cf_var = -(mu + zcf * sd)
    # ES under Cornish-Fisher by averaging adjusted quantiles in the tail
    us = np.linspace(a / 200, a, 200)
    zs = st.norm.ppf(us)
    zs_cf = zs + (zs**2 - 1) * s / 6 + (zs**3 - 3 * zs) * k / 24 - (2 * zs**3 - 5 * zs) * s**2 / 36
    cf_es = -(mu + float(np.mean(zs_cf)) * sd)
    methods = [
        hist,
        VaRMethod(method="normal", var=norm_var * h * v, expected_shortfall=norm_es * h * v),
        VaRMethod(method="cornish_fisher", var=cf_var * h * v, expected_shortfall=cf_es * h * v),
    ]
    warnings = small_sample_warning(r.size, SMALL_SAMPLE_TAILS, "returns for tail estimates")
    if tail.size < 10:
        warnings.append(f"Only {tail.size} observations beyond the historical VaR.")
    if hist.var > 1.2 * methods[1].var:
        warnings.append(
            "Historical VaR exceeds normal VaR by over 20%: tails are fatter than normal."
        )
    return VaROutput(
        methods=methods,
        worst_observed_loss=-float(r.min()) * v,
        exceedances_of_historical_var=int((r < q).sum()),
        es_to_var_ratio=hist.expected_shortfall / hist.var if hist.var > 0 else None,
        warnings=warnings,
    )


class DrawdownInput(CalcInput):
    values: list[float] = Field(min_length=2, max_length=1_000_000)
    kind: Literal["returns", "equity"] = "returns"


class DrawdownOutput(CalcOutput):
    max_drawdown: float
    """Largest peak-to-trough fall, as a fraction of the peak."""
    peak_index: int
    trough_index: int
    recovery_index: int | None
    """First index back at the old peak; None if never recovered."""
    longest_underwater_periods: int
    current_drawdown: float
    calmar_like: float | None
    """Total return over max drawdown."""


@calc("risk.drawdown")
def drawdown(inputs: DrawdownInput) -> DrawdownOutput:
    """Maximum drawdown, its dates, recovery and time spent under water."""
    x = arr(inputs.values)
    if inputs.kind == "returns":
        if np.any(x < -1):
            raise CalcError("a return below -100% is not possible; pass kind='equity' for levels")
        if float(np.median(np.abs(x))) >= 0.5:
            # An equity curve or price series sent as returns (the default) compounds into
            # nonsense, or into a plausible-looking but wrong drawdown when it sits near 1.
            raise CalcError(
                "these look like equity or price levels, not returns (median size "
                f"{float(np.median(np.abs(x))):.2f}); pass kind='equity'"
            )
        eq = np.concatenate([[1.0], np.cumprod(1 + x)])
    else:
        eq = x
        if np.any(eq <= 0):
            raise CalcError("equity values must be positive")
    peaks = np.maximum.accumulate(eq)
    dd = 1 - eq / peaks
    trough = int(np.argmax(dd))
    peak = int(np.argmax(eq[: trough + 1])) if trough > 0 else 0
    rec = None
    after = np.nonzero(eq[trough:] >= peaks[trough])[0]
    if dd[trough] > 0 and after.size:
        rec = trough + int(after[0])
    under = dd > 0
    longest = run = 0
    for u in under:
        run = run + 1 if u else 0
        longest = max(longest, run)
    total = float(eq[-1] / eq[0] - 1)
    return DrawdownOutput(
        max_drawdown=float(dd[trough]),
        peak_index=peak,
        trough_index=trough,
        recovery_index=rec,
        longest_underwater_periods=longest,
        current_drawdown=float(dd[-1]),
        calmar_like=total / float(dd[trough]) if dd[trough] > 0 else None,
    )


class StressStep(CalcInput):
    underlying_return: float = Field(gt=-1, description="Return of the underlying this step")
    vol_change: float = Field(default=0.0, ge=-5, le=5, description="Change in implied vol")
    days: float = Field(default=1, ge=0, le=365)


class StressInput(CalcInput):
    spot: float = Field(gt=0)
    legs: list[Leg] = Field(min_length=1, max_length=20)
    path: list[StressStep] = Field(min_length=1, max_length=2000)
    rate: float = Field(default=0.0, ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    premium_record: list[float] | None = Field(
        default=None, description="The strategy's calm-period P/L per trade, for comparison"
    )


class StressOutput(CalcOutput):
    pnl_path: list[float]
    worst_pnl: float
    final_pnl: float
    worst_in_calm_trades: float | None
    """How many average calm-period trades the worst stress loss erases."""


@calc("risk.stress_replay")
def stress_replay(inputs: StressInput) -> StressOutput:
    """Replay a stress path (price moves and vol shocks) through a position, marked each step.

    Answers whether a strategy that looked steady in calm data is selling crash risk.
    """
    s = inputs.spot
    elapsed = 0.0
    vol_shift = 0.0
    path = []
    for step in inputs.path:
        s *= 1 + step.underlying_return
        vol_shift += step.vol_change
        elapsed += step.days / 365.0
        path.append(
            position_pnl(inputs.legs, s, elapsed, inputs.rate, inputs.dividend_yield, vol_shift)
        )
    worst = min(path)
    calm = None
    if inputs.premium_record:
        avg = float(np.mean(inputs.premium_record))
        if avg > 0 and worst < 0:
            calm = -worst / avg
    warnings = []
    if calm is not None and calm > 20:
        warnings.append(f"One stress episode erases about {calm:.0f} average calm-period trades.")
    return StressOutput(
        pnl_path=path,
        worst_pnl=worst,
        final_pnl=path[-1],
        worst_in_calm_trades=calm,
        warnings=warnings,
    )


# --- VaR backtest ------------------------------------------------------------------------


class VaRBacktestInput(CalcInput):
    pnl: list[float] = Field(min_length=20, max_length=1_000_000, description="Realised P/L")
    var_forecasts: list[float] = Field(
        min_length=20, max_length=1_000_000, description="VaR for the same day, as positive losses"
    )
    es_forecasts: list[float] | None = Field(default=None, max_length=1_000_000)
    confidence: float = Field(default=0.99, gt=0.5, lt=1)

    @model_validator(mode="after")
    def _ok(self) -> VaRBacktestInput:
        if len(self.pnl) != len(self.var_forecasts):
            raise ValueError("pnl and var_forecasts must line up day by day")
        if self.es_forecasts is not None and len(self.es_forecasts) != len(self.pnl):
            raise ValueError("es_forecasts must line up with pnl")
        return self


class VaRBacktestOutput(CalcOutput):
    days: int
    exceedances: int
    expected_exceedances: float
    kupiec_pvalue: float
    """Proportion-of-failures test: is the exceedance rate the stated one?"""
    christoffersen_independence_pvalue: float | None
    """Do exceedances cluster (one makes the next more likely)?"""
    conditional_coverage_pvalue: float | None
    basel_zone: Literal["green", "yellow", "red"] | None
    """Basel traffic light, scaled to 250 days at 99%."""
    average_loss_beyond_var: float | None
    """Mean realised loss on exceedance days."""
    es_to_var_ratio: float | None
    """Realised average loss on exceedance days / average VaR on those days."""
    es_forecast_shortfall: float | None
    """Average (realised loss - ES forecast) on exceedance days; positive = ES too low."""


def _lr_pof(x: int, n: int, p: float) -> float:
    phat = x / n
    ll0 = (n - x) * math.log(1 - p) + x * math.log(p)
    ll1 = 0.0
    if 0 < x < n:
        ll1 = (n - x) * math.log(1 - phat) + x * math.log(phat)
    return -2 * (ll0 - ll1)


@calc("risk.var_backtest")
def var_backtest(inputs: VaRBacktestInput) -> VaRBacktestOutput:
    """Backtest daily VaR forecasts: exceedances against expected, Kupiec and Christoffersen
    tests, and the size of the losses beyond VaR."""
    pnl = arr(inputs.pnl, "pnl")
    var = arr(inputs.var_forecasts, "var_forecasts")
    if np.any(var < 0):
        raise CalcError("VaR forecasts must be positive loss amounts")
    n = pnl.size
    p = 1 - inputs.confidence
    hit = (-pnl) > var
    x = int(hit.sum())
    kup = float(st.chi2.sf(_lr_pof(x, n, p), 1))
    ind = cc = None
    h = hit.astype(int)
    n00 = int(((h[:-1] == 0) & (h[1:] == 0)).sum())
    n01 = int(((h[:-1] == 0) & (h[1:] == 1)).sum())
    n10 = int(((h[:-1] == 1) & (h[1:] == 0)).sum())
    n11 = int(((h[:-1] == 1) & (h[1:] == 1)).sum())
    if n01 + n11 > 0 and n00 + n10 > 0:
        pi0 = n01 / (n00 + n01) if n00 + n01 else 0.0
        pi1 = n11 / (n10 + n11) if n10 + n11 else 0.0
        pi = (n01 + n11) / (n00 + n01 + n10 + n11)

        def ll(k: int, q: float) -> float:
            return k * math.log(q) if k else 0.0

        l0 = ll(n00 + n10, 1 - pi) + ll(n01 + n11, pi)
        l1 = ll(n00, 1 - pi0) + ll(n01, pi0) + ll(n10, 1 - pi1) + ll(n11, pi1)
        lr_ind = max(-2 * (l0 - l1), 0.0)
        ind = float(st.chi2.sf(lr_ind, 1))
        cc = float(st.chi2.sf(_lr_pof(x, n, p) + lr_ind, 2))
    zone = None
    if abs(inputs.confidence - 0.99) < 1e-9:
        scaled = x * 250 / n
        zone = "green" if scaled <= 4 else "yellow" if scaled <= 9 else "red"
    beyond = ratio = es_gap = None
    if x:
        losses = -pnl[hit]
        beyond = float(losses.mean())
        ratio = beyond / float(var[hit].mean()) if var[hit].mean() > 0 else None
        if inputs.es_forecasts is not None:
            es = np.asarray(inputs.es_forecasts, float)
            es_gap = float((losses - es[hit]).mean())
    warnings = small_sample_warning(n, 250, "days for a VaR backtest")
    if kup < 0.05:
        warnings.append(
            f"{x} exceedances against {n * p:.1f} expected: the VaR level is not what it says."
        )
    if ind is not None and ind < 0.05:
        warnings.append("Exceedances cluster: the VaR reacts too slowly to changing risk.")
    return VaRBacktestOutput(
        days=n,
        exceedances=x,
        expected_exceedances=n * p,
        kupiec_pvalue=kup,
        christoffersen_independence_pvalue=ind,
        conditional_coverage_pvalue=cc,
        basel_zone=zone,  # type: ignore[arg-type]
        average_loss_beyond_var=beyond,
        es_to_var_ratio=ratio,
        es_forecast_shortfall=es_gap,
        warnings=warnings,
    )


# --- extreme value theory ----------------------------------------------------------------


class EVTInput(CalcInput):
    losses: list[float] = Field(
        min_length=50, max_length=1_000_000, description="Losses as positive numbers"
    )
    threshold_quantile: float = Field(default=0.9, ge=0.5, lt=1)
    target_quantile: float = Field(default=0.999, gt=0.5, lt=1)
    n_boot: int = Field(default=300, ge=50, le=5000)
    seed: int = Field(default=0, ge=0)


class EVTOutput(CalcOutput):
    threshold: float
    exceedances_over_threshold: int
    shape_xi: float
    """GPD shape: above 0 means a power-law (fat) tail."""
    scale_beta: float
    pot_quantile: float
    """Peaks-over-threshold estimate of the loss at the target quantile."""
    pot_expected_shortfall: float | None
    empirical_quantile: float
    tail_observations: int
    """Observations beyond the empirical target quantile."""
    ci90: tuple[float, float]
    """Bootstrap 90% interval for the POT quantile."""
    tail_estimate_ci_ratio: float | None
    """Upper end of the interval / point estimate."""


def _gpd_fit(exc: np.ndarray) -> tuple[float, float]:
    xi, _loc, beta = st.genpareto.fit(exc, floc=0.0)
    return float(xi), float(beta)


def _pot_q(u: float, xi: float, beta: float, n: int, nu: int, q: float) -> float:
    tail = n / nu * (1 - q)
    if abs(xi) < 1e-9:
        return u - beta * math.log(tail)
    return u + beta / xi * (tail ** (-xi) - 1)


@calc("risk.evt_pot_fit")
def evt_pot_fit(inputs: EVTInput) -> EVTOutput:
    """Peaks-over-threshold fit (generalised Pareto) for losses beyond the data, with a
    bootstrap interval, against the empirical quantile."""
    x = arr(inputs.losses, "losses")
    n = x.size
    u = float(np.quantile(x, inputs.threshold_quantile))
    exc = x[x > u] - u
    if exc.size < 20:
        raise CalcError(f"only {exc.size} losses above the threshold; need 20 or lower it")
    xi, beta = _gpd_fit(exc)
    q = _pot_q(u, xi, beta, n, exc.size, inputs.target_quantile)
    es = None
    if xi < 1:
        es = (q + beta - xi * u) / (1 - xi)
    emp = float(np.quantile(x, inputs.target_quantile))
    g = np.random.default_rng(inputs.seed)
    boots = []
    for _ in range(inputs.n_boot):
        b = x[g.integers(0, n, n)]
        ub = float(np.quantile(b, inputs.threshold_quantile))
        eb = b[b > ub] - ub
        if eb.size < 10:
            continue
        try:
            xb, bb = _gpd_fit(eb)
        except (ValueError, RuntimeError):
            continue
        val = _pot_q(ub, xb, bb, n, eb.size, inputs.target_quantile)
        if math.isfinite(val):
            boots.append(val)
    if len(boots) < 10:
        raise CalcError("the bootstrap failed to fit; the tail sample is too small")
    lo, hi = (float(v) for v in np.quantile(boots, [0.05, 0.95]))
    tail_obs = int((x > emp).sum())
    warnings = []
    if tail_obs < 10:
        warnings.append(
            f"Only {tail_obs} observations beyond the target quantile: the empirical figure "
            "rests on a handful of points."
        )
    if xi > 0.5:
        warnings.append("Shape above 0.5: the tail is so fat the variance may not exist.")
    return EVTOutput(
        threshold=u,
        exceedances_over_threshold=int(exc.size),
        shape_xi=xi,
        scale_beta=beta,
        pot_quantile=q,
        pot_expected_shortfall=es,
        empirical_quantile=emp,
        tail_observations=tail_obs,
        ci90=(lo, hi),
        tail_estimate_ci_ratio=hi / q if q > 0 else None,
        warnings=warnings,
    )


# --- stress correlation --------------------------------------------------------------------


class StressCorrInput(CalcInput):
    returns: list[list[float]] = Field(
        min_length=20, description="Rows are periods, columns assets"
    )
    market: list[float] = Field(min_length=20, description="Broad market return per period")
    stress_quantile: float = Field(default=0.05, gt=0, lt=0.5)
    weights: list[float] | None = None


class StressCorrOutput(CalcOutput):
    full_sample_corr: float
    """Average pairwise correlation over all periods."""
    stress_corr: float
    """Average pairwise correlation on the market's worst periods."""
    calm_corr: float
    stress_periods: int
    portfolio_vol_full: float | None
    portfolio_vol_with_stress_corr: float | None
    """Portfolio volatility using full-sample vols but stress correlations."""


def _avg_corr(x: np.ndarray) -> tuple[float, np.ndarray]:
    c = np.corrcoef(x, rowvar=False)
    n = c.shape[0]
    iu = np.triu_indices(n, 1)
    return float(np.nanmean(c[iu])), c


@calc("risk.stress_correlation")
def stress_correlation(inputs: StressCorrInput) -> StressCorrOutput:
    """Correlations on the market's worst days against the full sample: diversification
    measured in calm markets often disappears when it is needed.

    Stress days are chosen by the market, not by the book's own losses (which would bias the
    correlation down)."""
    if len({len(row) for row in inputs.returns}) != 1:
        raise CalcError("every row of returns needs one value per asset")
    x = np.asarray(inputs.returns, float)
    m = arr(inputs.market, "market")
    if x.ndim != 2 or x.shape[1] < 2:
        raise CalcError("returns need at least two asset columns")
    if x.shape[0] != m.size:
        raise CalcError("market must have one value per period")
    cut = float(np.quantile(m, inputs.stress_quantile))
    stress = m <= cut
    if stress.sum() < 5:
        raise CalcError("fewer than 5 stress periods; use more data or a larger quantile")
    full, cfull = _avg_corr(x)
    sc, cstress = _avg_corr(x[stress])
    calm, _ = _avg_corr(x[~stress])
    pv = pvs = None
    if inputs.weights is not None:
        w = np.asarray(inputs.weights, float)
        if w.size != x.shape[1]:
            raise CalcError("weights must match the number of assets")
        sd = x.std(axis=0, ddof=1)
        pv = math.sqrt(max(float(w @ (cfull * np.outer(sd, sd)) @ w), 0.0))
        cs = np.where(np.isfinite(cstress), cstress, cfull)
        pvs = math.sqrt(max(float(w @ (cs * np.outer(sd, sd)) @ w), 0.0))
    warnings = small_sample_warning(int(stress.sum()), 30, "stress periods")
    if sc > full + 0.15:
        warnings.append(
            f"Correlation rises from {full:.2f} to {sc:.2f} on stress days: diversification "
            "is overstated when measured over the full sample."
        )
    return StressCorrOutput(
        full_sample_corr=full,
        stress_corr=sc,
        calm_corr=calm,
        stress_periods=int(stress.sum()),
        portfolio_vol_full=pv,
        portfolio_vol_with_stress_corr=pvs,
        warnings=warnings,
    )
