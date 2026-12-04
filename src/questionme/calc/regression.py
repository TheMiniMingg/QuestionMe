# pyright: reportArgumentType=false, reportAttributeAccessIssue=false, reportOptionalMemberAccess=false, reportCallIssue=false
"""Regression, maximum likelihood and hedge ratios.

Fits use statsmodels and scipy, imported inside each function so the sandbox only loads
what a calculation needs.
"""

from __future__ import annotations

import math
from typing import Literal

import numpy as np
from pydantic import Field, computed_field, model_validator

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import arr, small_sample_warning


class Coefficient(CalcRecord):
    name: str
    estimate: float
    std_error: float | None
    t_stat: float | None
    p_value: float | None
    lower: float | None
    upper: float | None


class OLSInput(CalcInput):
    y: list[float] = Field(min_length=3, max_length=1_000_000)
    x: dict[str, list[float]] = Field(min_length=1, max_length=200, description="Named regressors")
    intercept: bool = True
    errors: Literal["classical", "robust", "newey_west"] = "classical"
    newey_west_lags: int | None = Field(default=None, ge=0)
    confidence: float = Field(default=0.95, gt=0.5, lt=1)

    @model_validator(mode="after")
    def _lengths(self) -> OLSInput:
        for k, v in self.x.items():
            if len(v) != len(self.y):
                raise ValueError(f"regressor {k!r} length differs from y")
        return self


class OLSOutput(CalcOutput):
    n: int
    coefficients: list[Coefficient]
    r_squared: float
    adj_r_squared: float
    residual_std: float
    f_p_value: float | None
    durbin_watson: float
    condition_number: float
    vif: dict[str, float | None]
    """Variance inflation factor per regressor; above 10 signals collinearity."""
    errors: str


def _ols(i: OLSInput):
    import statsmodels.api as sm
    from statsmodels.stats.outliers_influence import variance_inflation_factor
    from statsmodels.stats.stattools import durbin_watson

    names = list(i.x)
    y = arr(i.y)
    xm = np.column_stack([arr(i.x[k], k) for k in names])
    if i.intercept:
        xm = sm.add_constant(xm, has_constant="add")
        names = ["intercept", *names]
    if xm.shape[0] <= xm.shape[1]:
        raise CalcError("need more observations than coefficients")
    model = sm.OLS(y, xm)
    if i.errors == "robust":
        res = model.fit(cov_type="HC3")
    elif i.errors == "newey_west":
        lags = i.newey_west_lags
        if lags is None:
            lags = math.floor(4 * (y.size / 100) ** (2 / 9))
        res = model.fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    else:
        res = model.fit()
    ci = np.asarray(res.conf_int(alpha=1 - i.confidence))
    # An exact fit (a constant y, or y a straight combination of the x) leaves residuals of
    # rounding size, which would give t-statistics near 1e16: they are undefined instead.
    exact = math.sqrt(max(float(res.scale), 0.0)) <= 1e-9 * max(float(np.abs(y).mean()), 1e-300)

    def inferential(value: float) -> float | None:
        return None if exact else finite(value)

    coefs = [
        Coefficient(
            name=n,
            estimate=float(res.params[j]),
            std_error=inferential(res.bse[j]),
            t_stat=inferential(res.tvalues[j]),
            p_value=inferential(res.pvalues[j]),
            lower=inferential(ci[j, 0]),
            upper=inferential(ci[j, 1]),
        )
        for j, n in enumerate(names)
    ]
    vif: dict[str, float | None] = {}
    start = 1 if i.intercept else 0
    if xm.shape[1] - start > 1:
        for j in range(start, xm.shape[1]):
            vif[names[j]] = finite(variance_inflation_factor(xm, j))
    warnings = small_sample_warning(y.size)
    if exact:
        warnings.append(
            "y is fitted exactly (no residual variation), so standard errors, t-statistics "
            "and p-values are undefined."
        )
    if any(v is not None and v > 10 for v in vif.values()):
        warnings.append(
            "A variance inflation factor above 10: regressors are collinear, so "
            "individual coefficients are unreliable."
        )
    dw = float(durbin_watson(res.resid))
    if (dw < 1.5 or dw > 2.5) and i.errors == "classical":
        warnings.append(
            f"Durbin-Watson {dw:.2f}: residuals look autocorrelated; classical "
            "standard errors are too small. Try errors='newey_west'."
        )
    out = OLSOutput(
        n=int(y.size),
        coefficients=coefs,
        r_squared=float(res.rsquared),
        adj_r_squared=float(res.rsquared_adj),
        residual_std=float(math.sqrt(res.scale)),
        f_p_value=finite(res.f_pvalue) if xm.shape[1] > start else None,
        durbin_watson=dw,
        condition_number=float(np.linalg.cond(xm)),
        vif=vif,
        errors=i.errors,
        warnings=warnings,
    )
    return out, res


@calc("regression.ols")
def ols(inputs: OLSInput) -> OLSOutput:
    """Linear regression with classical, robust (HC3) or Newey-West standard errors."""
    return _ols(inputs)[0]


class FactorInput(CalcInput):
    returns: list[float] = Field(
        min_length=5, max_length=1_000_000, description="Strategy excess returns"
    )
    factors: dict[str, list[float]] = Field(min_length=1, max_length=50)
    periods_per_year: float = Field(default=252, gt=0)
    errors: Literal["classical", "robust", "newey_west"] = "newey_west"


class FactorOutput(CalcOutput):
    alpha_per_period: float
    alpha_annualised: float
    alpha_t: float | None
    alpha_p: float | None
    loadings: list[Coefficient]
    r_squared: float
    share_of_return_explained: float | None
    """Mean return explained by factor exposure, as a share of the mean return."""

    @computed_field
    @property
    def alpha_t_stat(self) -> float | None:
        return self.alpha_t


@calc("regression.factor_regression")
def factor_regression(inputs: FactorInput) -> FactorOutput:
    """Regress strategy returns on factors: how much of the return is alpha versus exposure."""
    o, _res = _ols(OLSInput(y=inputs.returns, x=inputs.factors, errors=inputs.errors))
    a = o.coefficients[0]
    mean_ret = float(np.mean(inputs.returns))
    explained = None
    if mean_ret != 0:
        expl = sum(c.estimate * float(np.mean(inputs.factors[c.name])) for c in o.coefficients[1:])
        explained = expl / mean_ret
    warnings = list(o.warnings)
    if a.p_value is not None and a.p_value > 0.05 and mean_ret > 0:
        warnings.append(
            "Alpha is not significant at 5%: the return is consistent with factor exposure alone."
        )
    return FactorOutput(
        alpha_per_period=a.estimate,
        alpha_annualised=a.estimate * inputs.periods_per_year,
        alpha_t=a.t_stat,
        alpha_p=a.p_value,
        loadings=o.coefficients[1:],
        r_squared=o.r_squared,
        share_of_return_explained=explained,
        warnings=warnings,
    )


class LogisticInput(CalcInput):
    y: list[int] = Field(min_length=10, max_length=1_000_000)
    x: dict[str, list[float]] = Field(min_length=1, max_length=100)
    intercept: bool = True

    @model_validator(mode="after")
    def _ok(self) -> LogisticInput:
        if any(v not in (0, 1) for v in self.y):
            raise ValueError("y must be 0 or 1")
        for k, v in self.x.items():
            if len(v) != len(self.y):
                raise ValueError(f"regressor {k!r} length differs from y")
        return self


class LogisticOutput(CalcOutput):
    n: int
    coefficients: list[Coefficient]
    odds_ratios: dict[str, float | None]
    pseudo_r_squared: float
    log_likelihood: float
    aic: float
    converged: bool
    events: int
    """Count of the rarer outcome."""
    predictors: int
    """Fitted coefficients excluding the intercept."""
    events_per_predictor: float
    """events / fitted coefficients excluding the intercept; below 10 the fit is unstable."""


@calc("regression.logistic")
def logistic(inputs: LogisticInput) -> LogisticOutput:
    """Logistic regression for a yes/no outcome (a trade wins, an event happens)."""
    import statsmodels.api as sm
    from statsmodels.tools.sm_exceptions import PerfectSeparationError

    names = list(inputs.x)
    y = np.asarray(inputs.y, float)
    xm = np.column_stack([arr(inputs.x[k], k) for k in names])
    if inputs.intercept:
        xm = sm.add_constant(xm, has_constant="add")
        names = ["intercept", *names]
    if y.min() == y.max():
        raise CalcError("y has only one class")
    try:
        res = sm.Logit(y, xm).fit(disp=0, maxiter=200)
    except (PerfectSeparationError, np.linalg.LinAlgError) as exc:
        raise CalcError(f"cannot fit: {exc} (perfect separation or collinear regressors)") from exc
    ci = np.asarray(res.conf_int())
    coefs = [
        Coefficient(
            name=n,
            estimate=float(res.params[j]),
            std_error=finite(res.bse[j]),
            t_stat=finite(res.tvalues[j]),
            p_value=finite(res.pvalues[j]),
            lower=finite(ci[j, 0]),
            upper=finite(ci[j, 1]),
        )
        for j, n in enumerate(names)
    ]
    events = int(min(y.sum(), y.size - y.sum()))
    predictors = max(1, xm.shape[1] - (1 if inputs.intercept else 0))
    warnings = []
    if events < 10 * predictors:
        warnings.append(
            "Fewer than 10 events per predictor: estimates are unstable and in-sample "
            "accuracy is optimistic (see regression.cross_validation)."
        )
    converged = bool(res.mle_retvals.get("converged", True))
    if not converged:
        warnings.append("The fit did not converge.")
    return LogisticOutput(
        n=int(y.size),
        coefficients=coefs,
        odds_ratios={
            c.name: finite(math.exp(c.estimate)) if c.estimate < 700 else None for c in coefs
        },
        pseudo_r_squared=float(res.prsquared),
        log_likelihood=float(res.llf),
        aic=float(res.aic),
        converged=converged,
        events=events,
        predictors=predictors,
        events_per_predictor=events / predictors,
        warnings=warnings,
    )


class MLEInput(CalcInput):
    values: list[float] = Field(min_length=10, max_length=1_000_000)
    families: list[
        Literal["normal", "student_t", "laplace", "lognormal", "exponential", "gamma"]
    ] = Field(default=["normal", "student_t", "laplace"], min_length=1, max_length=6)


class MLEFit(CalcRecord):
    family: str
    params: dict[str, float]
    log_likelihood: float
    aic: float
    bic: float
    ks_p_value: float
    """Kolmogorov-Smirnov p-value (optimistic: parameters were fitted on the same data)."""


class MLEOutput(CalcOutput):
    fits: list[MLEFit]
    """Sorted best (lowest AIC) first."""
    best: str


_PARAM_NAMES = {
    "normal": ["loc", "scale"],
    "student_t": ["df", "loc", "scale"],
    "laplace": ["loc", "scale"],
    "lognormal": ["shape", "loc", "scale"],
    "exponential": ["loc", "scale"],
    "gamma": ["shape", "loc", "scale"],
}


@calc("regression.mle_fit")
def mle_fit(inputs: MLEInput) -> MLEOutput:
    """Fit distributions by maximum likelihood and rank them by AIC (are tails fatter?)."""
    from scipy import stats as st

    x = arr(inputs.values)
    dists = {
        "normal": st.norm,
        "student_t": st.t,
        "laplace": st.laplace,
        "lognormal": st.lognorm,
        "exponential": st.expon,
        "gamma": st.gamma,
    }
    fits = []
    warnings = small_sample_warning(x.size, 100, "observations for a distribution fit")
    for fam in dict.fromkeys(inputs.families):
        if fam in ("lognormal", "exponential", "gamma") and x.min() <= 0:
            warnings.append(f"{fam} skipped: it needs positive values.")
            continue
        d = dists[fam]
        params = d.fit(x)
        ll = float(np.sum(d.logpdf(x, *params)))
        k = len(params)
        fits.append(
            MLEFit(
                family=fam,
                params=dict(zip(_PARAM_NAMES[fam], (float(p) for p in params), strict=True)),
                log_likelihood=ll,
                aic=2 * k - 2 * ll,
                bic=k * math.log(x.size) - 2 * ll,
                ks_p_value=float(st.kstest(x, d.cdf, args=params).pvalue),
            )
        )
    if not fits:
        raise CalcError("no family could be fitted")
    fits.sort(key=lambda f: f.aic)
    return MLEOutput(fits=fits, best=fits[0].family, warnings=warnings)


class HedgeInput(CalcInput):
    exposure_returns: list[float] = Field(min_length=5, max_length=1_000_000)
    hedge_returns: list[float] = Field(min_length=5, max_length=1_000_000)

    @model_validator(mode="after")
    def _same(self) -> HedgeInput:
        if len(self.exposure_returns) != len(self.hedge_returns):
            raise ValueError("series must be the same length")
        return self


class HedgeOutput(CalcOutput):
    hedge_ratio: float
    """Units of hedge per unit of exposure that minimise variance: cov / var(hedge)."""
    correlation: float
    hedge_effectiveness: float
    """Share of variance removed (correlation squared)."""
    residual_vol_ratio: float
    """Hedged volatility over unhedged volatility."""
    n: int

    @computed_field
    @property
    def return_correlation(self) -> float:
        return self.correlation


@calc("regression.min_variance_hedge_ratio")
def min_variance_hedge_ratio(inputs: HedgeInput) -> HedgeOutput:
    """Minimum-variance hedge ratio and how much risk the hedge really removes."""
    e, h = arr(inputs.exposure_returns), arr(inputs.hedge_returns)
    vh = float(h.var(ddof=1))
    if vh == 0 or e.var() == 0:
        raise CalcError("a series has zero variance")
    cov = float(np.cov(e, h, ddof=1)[0, 1])
    beta = cov / vh
    rho = cov / math.sqrt(vh * float(e.var(ddof=1)))
    resid = e - beta * h
    warnings = small_sample_warning(e.size)
    if rho * rho < 0.5:
        warnings.append("The hedge removes under half the variance: basis risk dominates.")
    return HedgeOutput(
        hedge_ratio=beta,
        correlation=rho,
        hedge_effectiveness=rho * rho,
        residual_vol_ratio=float(resid.std(ddof=1) / e.std(ddof=1)),
        n=int(e.size),
        warnings=warnings,
    )


class ResidualDiagnosticsInput(OLSInput):
    coefficient_of_interest: str | None = Field(
        default=None, description="Regressor whose t-statistics to compare; default the first"
    )
    ljung_box_lags: int = Field(default=10, ge=1, le=100)


class ResidualDiagnosticsOutput(CalcOutput):
    coefficient: str
    naive_tstat: float | None
    """t-statistic with plain OLS standard errors."""
    robust_tstat: float | None
    """t-statistic with Newey-West (HAC) standard errors."""
    hc3_tstat: float | None
    ljung_box_pvalue: float
    """Autocorrelation in the residuals."""
    breusch_pagan_pvalue: float
    """Variance of the residuals changing with the regressors."""
    jarque_bera_pvalue: float
    durbin_watson: float
    newey_west_lags: int


@calc("regression.residual_diagnostics")
def residual_diagnostics(inputs: ResidualDiagnosticsInput) -> ResidualDiagnosticsOutput:
    """Test OLS residuals for autocorrelation, changing variance and non-normality, and
    compare the plain t-statistic with robust ones."""
    import statsmodels.api as sm
    from statsmodels.stats.diagnostic import acorr_ljungbox, het_breuschpagan
    from statsmodels.stats.stattools import durbin_watson, jarque_bera

    names = list(inputs.x)
    target = inputs.coefficient_of_interest or names[0]
    if target not in names:
        raise CalcError(f"{target!r} is not a regressor")
    y = arr(inputs.y)
    xm = np.column_stack([arr(inputs.x[k], k) for k in names])
    xm = sm.add_constant(xm, has_constant="add") if inputs.intercept else xm
    j = names.index(target) + (1 if inputs.intercept else 0)
    if xm.shape[0] <= xm.shape[1] + 2:
        raise CalcError("need more observations than coefficients")
    model = sm.OLS(y, xm)
    plain = model.fit()
    lags = inputs.newey_west_lags
    if lags is None:
        lags = math.floor(4 * (y.size / 100) ** (2 / 9))
    hac = model.fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    hc3 = model.fit(cov_type="HC3")
    lb = acorr_ljungbox(plain.resid, lags=[min(inputs.ljung_box_lags, y.size // 2)])
    lb_p = float(np.asarray(lb["lb_pvalue"])[0])
    if inputs.intercept:
        bp_p = float(het_breuschpagan(plain.resid, xm)[1])
    else:
        bp_p = float(het_breuschpagan(plain.resid, sm.add_constant(xm, has_constant="add"))[1])
    jb_p = float(jarque_bera(plain.resid)[1])
    naive, robust = finite(plain.tvalues[j]), finite(hac.tvalues[j])
    warnings = small_sample_warning(y.size)
    if lb_p < 0.05 or bp_p < 0.05:
        warnings.append(
            "The residuals are autocorrelated or heteroskedastic: plain OLS standard errors "
            "are wrong; use the robust t-statistic."
        )
    if naive is not None and robust is not None and abs(naive) > 2 > abs(robust):
        warnings.append("Significant with plain errors but not with Newey-West errors.")
    return ResidualDiagnosticsOutput(
        coefficient=target,
        naive_tstat=naive,
        robust_tstat=robust,
        hc3_tstat=finite(hc3.tvalues[j]),
        ljung_box_pvalue=lb_p,
        breusch_pagan_pvalue=bp_p,
        jarque_bera_pvalue=jb_p,
        durbin_watson=float(durbin_watson(plain.resid)),
        newey_west_lags=lags,
        warnings=warnings,
    )


class CrossValidationInput(CalcInput):
    y: list[float] = Field(min_length=20, max_length=1_000_000)
    x: dict[str, list[float]] = Field(min_length=1, max_length=100)
    model: Literal["logistic", "linear"] = "logistic"
    scheme: Literal["kfold", "walk_forward"] = "walk_forward"
    folds: int = Field(default=5, ge=2, le=50)
    embargo: int = Field(
        default=0, ge=0, description="Walk-forward: observations dropped between train and test"
    )
    ridge: float = Field(default=0.0, ge=0, description="L2 penalty (0 = none)")

    @model_validator(mode="after")
    def _ok(self) -> CrossValidationInput:
        for k, v in self.x.items():
            if len(v) != len(self.y):
                raise ValueError(f"regressor {k!r} length differs from y")
        if self.model == "logistic" and any(v not in (0, 1) for v in self.y):
            raise ValueError("logistic y must be 0 or 1")
        return self


class FoldResult(CalcRecord):
    train_size: int
    test_size: int
    score: float | None


class CrossValidationOutput(CalcOutput):
    metric: str
    """accuracy and log loss (logistic) or R-squared (linear); in-sample vs held out."""
    in_sample_score: float
    out_of_sample_score: float | None
    in_sample_log_loss: float | None
    out_of_sample_log_loss: float | None
    base_rate_accuracy: float | None
    """Accuracy of always predicting the majority class."""
    events: int | None
    predictors: int
    folds: list[FoldResult]


def _design(x: dict[str, list[float]]) -> np.ndarray:
    m = np.column_stack([np.asarray(v, float) for v in x.values()])
    return np.column_stack([np.ones(m.shape[0]), m])


def _fit(model: str, xm: np.ndarray, y: np.ndarray, ridge: float) -> np.ndarray:
    from scipy.optimize import minimize

    k = xm.shape[1]
    pen = np.full(k, ridge)
    pen[0] = 0.0
    if model == "linear":
        a = xm.T @ xm + np.diag(pen) * xm.shape[0]
        return np.linalg.lstsq(a, xm.T @ y, rcond=None)[0]

    def nll(b: np.ndarray) -> tuple[float, np.ndarray]:
        z = xm @ b
        ll = float(np.sum(y * z - np.logaddexp(0, z)))
        p = 1 / (1 + np.exp(-z))
        grad = xm.T @ (y - p)
        n = xm.shape[0]
        return -ll / n + 0.5 * float(pen @ b**2), -grad / n + pen * b

    r = minimize(nll, np.zeros(k), jac=True, method="L-BFGS-B", options={"maxiter": 500})
    return r.x


def _score(model: str, xm: np.ndarray, y: np.ndarray, b: np.ndarray) -> tuple[float, float | None]:
    z = xm @ b
    if model == "linear":
        ss = float(((y - y.mean()) ** 2).sum())
        return (1 - float(((y - z) ** 2).sum()) / ss if ss > 0 else 0.0), None
    p = np.clip(1 / (1 + np.exp(-z)), 1e-12, 1 - 1e-12)
    acc = float(np.mean((p >= 0.5) == (y == 1)))
    ll = float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
    return acc, ll


@calc("regression.cross_validation")
def cross_validation(inputs: CrossValidationInput) -> CrossValidationOutput:
    """In-sample against held-out performance for a logistic or linear model (k-fold, or
    walk-forward with an embargo for time series)."""
    i = inputs
    y = np.asarray(i.y, float)
    xm = _design(i.x)
    n = y.size
    pred = xm.shape[1] - 1
    b_all = _fit(i.model, xm, y, i.ridge)
    ins, ins_ll = _score(i.model, xm, y, b_all)
    folds: list[FoldResult] = []
    scores, lls, weights = [], [], []
    edges = np.linspace(0, n, i.folds + 1).astype(int)
    for f in range(i.folds):
        lo, hi = edges[f], edges[f + 1]
        test = np.arange(lo, hi)
        if i.scheme == "walk_forward":
            if f == 0:
                continue
            train = np.arange(0, max(lo - i.embargo, 0))
        else:
            train = np.concatenate([np.arange(0, lo), np.arange(hi, n)])
        ok = train.size > xm.shape[1] + 1 and test.size > 0
        if ok and i.model == "logistic" and len(set(y[train])) < 2:
            ok = False
        if not ok:
            folds.append(
                FoldResult(train_size=int(train.size), test_size=int(test.size), score=None)
            )
            continue
        b = _fit(i.model, xm[train], y[train], i.ridge)
        s, ll = _score(i.model, xm[test], y[test], b)
        folds.append(FoldResult(train_size=int(train.size), test_size=int(test.size), score=s))
        scores.append(s)
        weights.append(test.size)
        if ll is not None:
            lls.append(ll)
    oos = float(np.average(scores, weights=weights)) if scores else None
    oos_ll = float(np.average(lls, weights=weights)) if lls else None
    events = base = None
    if i.model == "logistic":
        events = int(min(y.sum(), n - y.sum()))
        base = float(max(y.mean(), 1 - y.mean()))
    warnings = []
    if events is not None and events < 10 * pred:
        warnings.append(
            f"{events} events for {pred} predictors (under 10 per predictor): expect the "
            "held-out score to fall well below the in-sample one."
        )
    if oos is not None and ins - oos > 0.1:
        warnings.append("The model does much better in sample than held out: it is overfitted.")
    if base is not None and oos is not None and oos <= base:
        warnings.append("Held-out accuracy is no better than always predicting the majority class.")
    return CrossValidationOutput(
        metric="accuracy" if i.model == "logistic" else "r_squared",
        in_sample_score=ins,
        out_of_sample_score=oos,
        in_sample_log_loss=ins_ll,
        out_of_sample_log_loss=oos_ll,
        base_rate_accuracy=base,
        events=events,
        predictors=pred,
        folds=folds,
        warnings=warnings,
    )
