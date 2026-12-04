# pyright: reportArgumentType=false, reportAttributeAccessIssue=false, reportOptionalMemberAccess=false, reportCallIssue=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""Time-series tests and models: stationarity, cointegration, ARIMA, GARCH, jumps.

References: Dickey and Fuller (1979); Kwiatkowski, Phillips, Schmidt and Shin (1992);
Engle and Granger (1987); Box and Jenkins; Ljung and Box (1978); Engle (1982) ARCH-LM;
Bollerslev (1986) GARCH; Barndorff-Nielsen and Shephard (2004, 2006) bipower variation.
"""

from __future__ import annotations

import math
import warnings as _warnings
from typing import Literal

import numpy as np
from pydantic import Field, computed_field, model_validator

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, calc, finite
from questionme.calc._util import arr, small_sample_warning


class SeriesInput(CalcInput):
    values: list[float] = Field(min_length=20, max_length=1_000_000)


class StationarityInput(SeriesInput):
    regression: Literal["c", "ct"] = Field(
        default="c", description="c: constant; ct: constant and trend"
    )


class StationarityOutput(CalcOutput):
    adf_statistic: float
    adf_p_value: float
    adf_lags: int
    kpss_statistic: float
    kpss_p_value: float
    """KPSS p-values are interpolated from a table and clipped to [0.01, 0.10]."""
    verdict: Literal["stationary", "unit_root", "conflicting", "trend_or_break"]
    n: int


@calc("timeseries.stationarity")
def stationarity(inputs: StationarityInput) -> StationarityOutput:
    """ADF (null: unit root) and KPSS (null: stationary) together, with a combined verdict."""
    from statsmodels.tsa.stattools import adfuller, kpss

    x = arr(inputs.values)
    if np.ptp(x) == 0:
        raise CalcError("series is constant")
    with _warnings.catch_warnings():
        # statsmodels 0.15 warns that the tuple return will change in 0.16; we index it.
        _warnings.simplefilter("ignore", FutureWarning)
        adf = adfuller(x, regression=inputs.regression, autolag="AIC")
    with _warnings.catch_warnings():
        _warnings.simplefilter("ignore")  # KPSS warns when p is outside its table
        kp = kpss(x, regression=inputs.regression, nlags="auto")
    adf_rej = adf[1] < 0.05
    kpss_rej = kp[1] < 0.05
    if adf_rej and not kpss_rej:
        verdict = "stationary"
    elif not adf_rej and kpss_rej:
        verdict = "unit_root"
    elif adf_rej and kpss_rej:
        verdict = "trend_or_break"
    else:
        verdict = "conflicting"
    warnings = small_sample_warning(x.size, 100, "observations for unit-root tests")
    if verdict in ("conflicting", "trend_or_break"):
        warnings.append(
            "ADF and KPSS disagree: the series may be near a unit root, trend "
            "stationary or have a structural break."
        )
    return StationarityOutput(
        adf_statistic=float(adf[0]),
        adf_p_value=float(adf[1]),
        adf_lags=int(adf[2]),
        kpss_statistic=float(kp[0]),
        kpss_p_value=float(kp[1]),
        verdict=verdict,
        n=int(x.size),
        warnings=warnings,
    )


class CointegrationInput(CalcInput):
    y: list[float] = Field(min_length=30, max_length=1_000_000)
    x: list[float] = Field(min_length=30, max_length=1_000_000)

    @model_validator(mode="after")
    def _same(self) -> CointegrationInput:
        if len(self.x) != len(self.y):
            raise ValueError("series must be the same length")
        return self


class CointegrationOutput(CalcOutput):
    statistic: float
    p_value: float
    cointegrated_at_5pct: bool
    hedge_ratio: float
    """OLS slope of y on x: the spread is y - hedge_ratio * x - intercept."""
    intercept: float
    spread_half_life: float | None
    """Periods for the spread to close half its gap (AR(1) fit); None if it does not revert."""
    half_life_days: float | None
    """The same half-life, read as trading days when the data are daily."""
    residual_adf_pvalue: float
    """Unit-root p-value on the levels-regression residuals (Engle-Granger critical values)."""
    r_squared: float
    """R-squared of the levels regression: high values mean nothing on their own."""
    coint_pvalue_recent: float | None
    """Engle-Granger p-value on the last third of the sample (None if under 30 points)."""


def _half_life(s: np.ndarray) -> float | None:
    lag = s[:-1]
    d = np.diff(s)
    lag_c = lag - lag.mean()
    denom = float(lag_c @ lag_c)
    if denom == 0:
        return None
    b = float(lag_c @ (d - d.mean())) / denom
    phi = 1 + b
    if b >= 0 or abs(phi) >= 1:
        return None
    if phi == 0:
        return 0.0
    # phi < 0 means the spread overshoots and flips sign each period while it decays.
    return -math.log(2) / math.log(abs(phi))


@calc("timeseries.cointegration")
def cointegration(inputs: CointegrationInput) -> CointegrationOutput:
    """Engle-Granger test: do two prices share a long-run relation (does a spread revert)?"""
    from statsmodels.tsa.stattools import coint

    y, x = arr(inputs.y), arr(inputs.x)
    if np.ptp(y) == 0 or np.ptp(x) == 0:
        raise CalcError("y and x both need some variation")
    stat, p, _ = coint(y, x)
    slope, icpt = np.polyfit(x, y, 1)
    spread = y - slope * x - icpt
    tss = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - float((spread**2).sum()) / tss if tss > 0 else 0.0
    recent = None
    k = y.size - y.size // 3
    if y.size - k >= 30:
        recent = float(coint(y[k:], x[k:])[1])
    hl = _half_life(spread)
    warnings = small_sample_warning(y.size, 100, "observations for a cointegration test")
    warnings.append("Test the relation out of sample: in-sample cointegration often breaks.")
    if recent is not None and p < 0.05 <= recent:
        warnings.append("Cointegrated over the full sample but not in the most recent third.")
    if p >= 0.05 and r2 > 0.5:
        warnings.append(
            "High R-squared without cointegration: the levels regression may be spurious."
        )
    return CointegrationOutput(
        half_life_days=hl,
        residual_adf_pvalue=float(p),
        r_squared=r2,
        coint_pvalue_recent=recent,
        statistic=float(stat),
        p_value=float(p),
        cointegrated_at_5pct=bool(p < 0.05),
        hedge_ratio=float(slope),
        intercept=float(icpt),
        spread_half_life=hl,
        warnings=warnings,
    )


class HalfLifeOutput(CalcOutput):
    half_life: float | None
    ar1_coefficient: float | None
    mean_reverting: bool


@calc("timeseries.half_life")
def half_life(inputs: SeriesInput) -> HalfLifeOutput:
    """Mean-reversion half-life of a level series from an AR(1) fit of its changes."""
    x = arr(inputs.values)
    hl = _half_life(x)
    lag_c = x[:-1] - x[:-1].mean()
    d = np.diff(x)
    b = float(lag_c @ (d - d.mean())) / float(lag_c @ lag_c) if float(lag_c @ lag_c) else None
    return HalfLifeOutput(
        half_life=hl, ar1_coefficient=None if b is None else 1 + b, mean_reverting=hl is not None
    )


class ARIMAInput(SeriesInput):
    order: tuple[int, int, int] = Field(default=(1, 0, 0), description="(p, d, q)")
    forecast_steps: int = Field(default=5, ge=0, le=500)
    trend: Literal["n", "c", "t", "ct"] | None = None


class ARIMAOutput(CalcOutput):
    params: dict[str, float]
    aic: float
    bic: float
    log_likelihood: float
    forecast: list[float]
    forecast_lower: list[float]
    forecast_upper: list[float]
    residual_ljung_box_p: float | None
    """Ljung-Box p-value of the residuals at 10 lags; low means structure is left over."""


@calc("timeseries.arima")
def arima(inputs: ARIMAInput) -> ARIMAOutput:
    """Fit an ARIMA(p, d, q) model, forecast with 95% intervals, and check the residuals."""
    from statsmodels.stats.diagnostic import acorr_ljungbox
    from statsmodels.tsa.arima.model import ARIMA

    x = arr(inputs.values)
    p, d, q = inputs.order
    if min(p, d, q) < 0:
        raise CalcError("order terms cannot be negative")
    if p > 10 or d > 2 or q > 10:
        raise CalcError("order too large (p, q up to 10; d up to 2)")
    with _warnings.catch_warnings(record=True) as caught:
        _warnings.simplefilter("always")
        res = ARIMA(x, order=inputs.order, trend=inputs.trend).fit()
    names = (
        list(res.param_names)
        if hasattr(res, "param_names")
        else [f"p{j}" for j in range(len(res.params))]
    )
    fc_lo: list[float] = []
    fc_hi: list[float] = []
    fc: list[float] = []
    if inputs.forecast_steps:
        f = res.get_forecast(inputs.forecast_steps)
        fc = [float(v) for v in np.asarray(f.predicted_mean)]
        ci = np.asarray(f.conf_int(alpha=0.05))
        fc_lo, fc_hi = [float(v) for v in ci[:, 0]], [float(v) for v in ci[:, 1]]
    lb = None
    resid = np.asarray(res.resid)[d:]
    if resid.size > 15:
        lb = float(np.asarray(acorr_ljungbox(resid, lags=[10])["lb_pvalue"])[0])
    warnings = small_sample_warning(x.size, 50, "observations for ARIMA")
    if any("converg" in str(w.message).lower() for w in caught):
        warnings.append("The optimiser did not fully converge.")
    if lb is not None and lb < 0.05:
        warnings.append("Residuals are still autocorrelated: the model misses structure.")
    return ARIMAOutput(
        params={n: float(v) for n, v in zip(names, np.asarray(res.params), strict=True)},
        aic=float(res.aic),
        bic=float(res.bic),
        log_likelihood=float(res.llf),
        forecast=fc,
        forecast_lower=fc_lo,
        forecast_upper=fc_hi,
        residual_ljung_box_p=lb,
        warnings=warnings,
    )


class GARCHInput(CalcInput):
    returns: list[float] = Field(min_length=100, max_length=1_000_000)
    p: int = Field(default=1, ge=1, le=3)
    q: int = Field(default=1, ge=1, le=3)
    distribution: Literal["normal", "t"] = "t"
    forecast_steps: int = Field(default=5, ge=1, le=250)
    periods_per_year: float = Field(default=252, gt=0)
    scale: float = Field(
        default=100.0, gt=0, description="Returns are multiplied by this before fitting"
    )


class GARCHOutput(CalcOutput):
    params: dict[str, float]
    persistence: float
    """Sum of alpha and beta terms; near 1 means shocks to volatility decay slowly."""
    volatility_half_life: float | None
    """Periods for a volatility shock to halve."""
    long_run_vol_annualised: float | None
    current_vol_annualised: float
    forecast_vol_annualised: list[float]
    log_likelihood: float
    aic: float


@calc("timeseries.garch")
def garch(inputs: GARCHInput) -> GARCHOutput:
    """Fit a GARCH(p, q) volatility model: persistence, long-run vol and a volatility forecast."""
    from arch import arch_model

    r = arr(inputs.returns) * inputs.scale
    am = arch_model(
        r,
        mean="Constant",
        vol="GARCH",
        p=inputs.p,
        q=inputs.q,
        dist="t" if inputs.distribution == "t" else "normal",
    )
    res = am.fit(disp="off", show_warning=False)
    params = {k: float(v) for k, v in res.params.items()}
    alpha = sum(v for k, v in params.items() if k.startswith("alpha"))
    beta = sum(v for k, v in params.items() if k.startswith("beta"))
    pers = alpha + beta
    omega = params.get("omega", 0.0)
    ann = math.sqrt(inputs.periods_per_year) / inputs.scale
    lr = math.sqrt(omega / (1 - pers)) * ann if pers < 1 else None
    hl = math.log(0.5) / math.log(pers) if 0 < pers < 1 else None
    f = res.forecast(horizon=inputs.forecast_steps, reindex=False)
    fvar = np.asarray(f.variance)[-1]
    cond = np.asarray(res.conditional_volatility)
    warnings = small_sample_warning(r.size, 500, "returns for GARCH")
    if pers >= 0.999:
        warnings.append("Persistence near or above 1 (integrated GARCH): long-run vol undefined.")
    conv = getattr(res, "convergence_flag", 0)
    if conv:
        warnings.append("The optimiser reported a convergence problem.")
    return GARCHOutput(
        params=params,
        persistence=pers,
        volatility_half_life=hl,
        long_run_vol_annualised=lr,
        current_vol_annualised=float(cond[-1]) * ann,
        forecast_vol_annualised=[float(math.sqrt(v)) * ann for v in fvar],
        log_likelihood=float(res.loglikelihood),
        aic=float(res.aic),
        warnings=warnings,
    )


class ClusteringInput(CalcInput):
    returns: list[float] = Field(min_length=30, max_length=1_000_000)
    lags: int = Field(default=5, ge=1, le=50)


class ClusteringOutput(CalcOutput):
    arch_lm_statistic: float
    arch_lm_pvalue: float
    ljung_box_squared_p_value: float
    """Ljung-Box on squared returns at ``lags``."""
    clustering: bool
    """True if either test rejects 'no volatility clustering' at 5%."""

    @computed_field
    @property
    def jumps_or_vol_clustering_found(self) -> bool:
        return self.clustering


@calc("timeseries.vol_clustering_test")
def vol_clustering_test(inputs: ClusteringInput) -> ClusteringOutput:
    """Does volatility cluster? ARCH-LM and Ljung-Box on squared returns."""
    from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch

    r = arr(inputs.returns)
    with _warnings.catch_warnings():
        _warnings.simplefilter("ignore", FutureWarning)
        arch_res = het_arch(r - r.mean(), nlags=inputs.lags)
    lm, lm_p = float(arch_res[0]), float(arch_res[1])
    lb = float(np.asarray(acorr_ljungbox((r - r.mean()) ** 2, lags=[inputs.lags])["lb_pvalue"])[0])
    clustered = bool(lm_p < 0.05 or lb < 0.05)
    warnings = small_sample_warning(r.size, 250, "returns")
    if clustered:
        warnings.append(
            "Volatility clusters: constant-volatility models (Black-Scholes, "
            "normal VaR) understate risk after a shock."
        )
    return ClusteringOutput(
        arch_lm_statistic=float(lm),
        arch_lm_pvalue=float(lm_p),
        ljung_box_squared_p_value=lb,
        clustering=clustered,
        warnings=warnings,
    )


class LjungBoxInput(SeriesInput):
    lags: int = Field(default=10, ge=1, le=200)


class LjungBoxOutput(CalcOutput):
    statistic: float
    p_value: float
    autocorrelations: list[float]


@calc("timeseries.ljung_box")
def ljung_box(inputs: LjungBoxInput) -> LjungBoxOutput:
    """Ljung-Box test for autocorrelation up to a lag, with the autocorrelations themselves."""
    from statsmodels.stats.diagnostic import acorr_ljungbox
    from statsmodels.tsa.stattools import acf

    x = arr(inputs.values)
    if inputs.lags >= x.size:
        raise CalcError("lags must be fewer than the observations")
    t = acorr_ljungbox(x, lags=[inputs.lags])
    return LjungBoxOutput(
        statistic=float(np.asarray(t["lb_stat"])[0]),
        p_value=float(np.asarray(t["lb_pvalue"])[0]),
        autocorrelations=[float(v) for v in acf(x, nlags=inputs.lags, fft=True)[1:]],
    )


class JumpInput(CalcInput):
    returns: list[float] = Field(min_length=30, max_length=1_000_000)
    threshold_sd: float = Field(default=4.0, gt=1, le=20)
    window: int = Field(default=20, ge=5, le=500, description="Periods for local volatility")


class JumpOutput(CalcOutput):
    jump_indices: list[int]
    jump_sizes_sd: list[float]
    expected_beyond_threshold_normal: float
    bns_ratio: float | None
    """1 - bipower / realised variance: the share of variance from jumps (0 if none)."""
    bns_z: float | None
    bns_p_value: float | None
    """Barndorff-Nielsen-Shephard ratio test p-value (null: no jumps)."""

    @computed_field
    @property
    def jumps_or_vol_clustering_found(self) -> bool:
        return bool(self.jump_indices) or (self.bns_p_value is not None and self.bns_p_value < 0.05)


@calc("timeseries.jump_test")
def jump_test(inputs: JumpInput) -> JumpOutput:
    """Find jumps: moves beyond k local standard deviations, and the bipower-variation jump test."""
    from scipy import stats as st

    r = arr(inputs.returns)
    n = r.size
    w = inputs.window
    absr = np.abs(r)
    mu1 = math.sqrt(2 / math.pi)
    jumps, sizes = [], []
    for t in range(w, n):
        seg = absr[t - w : t]
        bv = float(np.sum(seg[1:] * seg[:-1])) / (w - 1) / mu1**2
        if bv <= 0:
            continue
        z = r[t] / math.sqrt(bv)
        if abs(z) > inputs.threshold_sd:
            jumps.append(t)
            sizes.append(float(z))
    rv = float(np.sum(r**2))
    bvt = float(np.sum(absr[1:] * absr[:-1])) / mu1**2 * n / (n - 1)
    ratio = z_stat = p = None
    if rv > 0 and bvt > 0:
        ratio = max(0.0, 1 - bvt / rv)
        tq = n * (n / (n - 2)) * float(np.sum(np.abs(r[2:] * r[1:-1] * r[:-2]) ** (4 / 3)))
        tq /= (2 ** (2 / 3) * math.gamma(7 / 6) / math.gamma(0.5)) ** 3
        theta = math.pi**2 / 4 + math.pi - 5
        denom = math.sqrt(theta / n * max(1.0, tq / bvt**2))
        z_stat = (1 - bvt / rv) / denom
        p = float(st.norm.sf(z_stat))
    expected = (n - w) * 2 * float(st.norm.sf(inputs.threshold_sd))
    warnings = []
    if len(jumps) > max(1.0, 3 * expected):
        warnings.append(
            "Far more large moves than a diffusion allows: price jumps (earnings, "
            "news, gaps) matter, so diffusion-only models misprice tails."
        )
    return JumpOutput(
        jump_indices=jumps,
        jump_sizes_sd=sizes,
        expected_beyond_threshold_normal=expected,
        bns_ratio=finite(ratio),
        bns_z=finite(z_stat),
        bns_p_value=p,
        warnings=warnings,
    )


class RealisedVolInput(CalcInput):
    closes: list[float] = Field(min_length=22, max_length=1_000_000)
    highs: list[float] | None = None
    lows: list[float] | None = None
    opens: list[float] | None = None
    recent_window: int = Field(default=20, ge=5, le=1000)
    periods_per_year: float = Field(default=252, gt=0)
    vol_in_use: float | None = Field(
        default=None, gt=0, description="Annualised volatility the target uses, if known"
    )
    ewma_lambda: float = Field(default=0.94, gt=0, lt=1)

    @model_validator(mode="after")
    def _ok(self) -> RealisedVolInput:
        n = len(self.closes)
        for name in ("highs", "lows", "opens"):
            v = getattr(self, name)
            if v is not None and len(v) != n:
                raise ValueError(f"{name} must match closes")
        if (self.highs is None) != (self.lows is None):
            raise ValueError("give highs and lows together")
        return self


class RealisedVolOutput(CalcOutput):
    close_to_close_full: float
    """Annualised, over the whole sample."""
    recent_close_to_close: float
    """Annualised, over the recent window."""
    ewma_current: float
    parkinson_recent: float | None
    garman_klass_recent: float | None
    long_run_vol: float
    """vol_in_use when given, else the full-sample close-to-close figure."""
    recent_to_longrun_vol: float
    """Recent realised volatility / the long-run figure."""


@calc("timeseries.realised_volatility")
def realised_volatility(inputs: RealisedVolInput) -> RealisedVolOutput:
    """Realised volatility (close-to-close, EWMA, and Parkinson / Garman-Klass from ranges),
    recent against long-run."""
    i = inputs
    c = arr(i.closes, "closes")
    if np.any(c <= 0):
        raise CalcError("closes must be positive")
    r = np.diff(np.log(c))
    ann = math.sqrt(i.periods_per_year)
    w = min(i.recent_window, r.size)
    full = float(r.std(ddof=1)) * ann
    recent = float(r[-w:].std(ddof=1)) * ann
    var = float(r[: min(20, r.size)].var())
    for x in r:
        var = i.ewma_lambda * var + (1 - i.ewma_lambda) * x * x
    ewma = math.sqrt(var) * ann
    park = gk = None
    if i.highs is not None and i.lows is not None:
        h, lo = arr(i.highs)[-w:], arr(i.lows)[-w:]
        if np.any(lo <= 0) or np.any(h < lo):
            raise CalcError("highs must be at least lows, and both positive")
        hl = np.log(h / lo)
        park = math.sqrt(float(np.mean(hl**2)) / (4 * math.log(2))) * ann
        if i.opens is not None:
            o = arr(i.opens)[-w:]
            cl = c[-w:]
            co = np.log(cl / o)
            gk_var = float(np.mean(0.5 * hl**2 - (2 * math.log(2) - 1) * co**2))
            gk = math.sqrt(max(gk_var, 0.0)) * ann
    long_run = i.vol_in_use if i.vol_in_use is not None else full
    ratio = recent / long_run
    warnings = []
    if ratio > 1.5 or ratio < 0.67:
        warnings.append(
            f"Recent volatility is {ratio:.2f}x the long-run figure: a constant volatility "
            "input is out of date."
        )
    return RealisedVolOutput(
        close_to_close_full=full,
        recent_close_to_close=recent,
        ewma_current=ewma,
        parkinson_recent=park,
        garman_klass_recent=gk,
        long_run_vol=long_run,
        recent_to_longrun_vol=ratio,
        warnings=warnings,
    )
