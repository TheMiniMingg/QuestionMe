# pyright: reportArgumentType=false, reportAttributeAccessIssue=false, reportCallIssue=false
"""Portfolio optimisation and bet sizing.

References: Markowitz (1952); Merton (1972) for the closed-form frontier with Lagrange
multipliers; Kelly (1956) and Thorp (2006) for the Kelly criterion.
"""

from __future__ import annotations

import math
from typing import Literal

import numpy as np
from pydantic import Field, model_validator

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc
from questionme.calc._util import square


class MeanVarianceInput(CalcInput):
    expected_returns: list[float] = Field(min_length=2, max_length=500)
    covariance: list[list[float]] = Field(min_length=2, max_length=500)
    objective: Literal["min_variance", "target_return", "max_sharpe"] = "max_sharpe"
    target_return: float | None = None
    risk_free: float = 0.0
    long_only: bool = True
    max_weight: float | None = Field(default=None, gt=0, le=1)
    names: list[str] | None = None

    @model_validator(mode="after")
    def _ok(self) -> MeanVarianceInput:
        n = len(self.expected_returns)
        if len(self.covariance) != n:
            raise ValueError("covariance must be n x n for n expected returns")
        if self.objective == "target_return" and self.target_return is None:
            raise ValueError("target_return objective needs target_return")
        if self.names is not None and len(self.names) != n:
            raise ValueError("names must match expected_returns")
        return self


class MeanVarianceOutput(CalcOutput):
    weights: dict[str, float]
    expected_return: float
    volatility: float
    sharpe: float | None
    method: str
    max_weight_used: float
    effective_number_of_assets: float
    """1 / sum of squared weights: how concentrated the result is."""
    unconstrained_closed_form: dict[str, float] | None
    """Lagrange-multiplier solution without bounds, for comparison."""


@calc("optimize.mean_variance")
def mean_variance(inputs: MeanVarianceInput) -> MeanVarianceOutput:
    """Mean-variance portfolio weights (minimum variance, target return or maximum Sharpe).

    Weights sum to 1. Small changes in expected returns can swing the weights a lot; the
    output says how concentrated they are.
    """
    from scipy.optimize import minimize

    mu = np.asarray(inputs.expected_returns, float)
    cov = square(inputs.covariance, "covariance")
    n = mu.size
    names = inputs.names or [f"asset_{k}" for k in range(n)]
    if np.max(np.abs(cov - cov.T)) > 1e-10 * max(1.0, np.abs(cov).max()):
        raise CalcError("covariance must be symmetric")
    if np.linalg.eigvalsh(cov)[0] < -1e-12:
        raise CalcError("covariance is not positive semi-definite (see linalg.psd_check)")
    lo = 0.0 if inputs.long_only else -1.0
    hi = inputs.max_weight if inputs.max_weight is not None else (1.0 if inputs.long_only else 2.0)
    if hi * n < 1 - 1e-12:
        raise CalcError("max_weight too small for weights to sum to 1")
    bounds = [(lo, hi)] * n
    cons: list[dict] = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    if inputs.objective == "target_return":
        cons.append({"type": "eq", "fun": lambda w: w @ mu - inputs.target_return})

    def var(w: np.ndarray) -> float:
        return float(w @ cov @ w)

    if inputs.objective == "max_sharpe":
        if np.all(mu <= inputs.risk_free):
            raise CalcError("no asset beats the risk-free rate; max Sharpe is undefined")

        def obj(w: np.ndarray) -> float:
            v = math.sqrt(max(var(w), 1e-18))
            return -float((w @ mu - inputs.risk_free) / v)
    else:
        obj = var
    best = None
    g = np.random.default_rng(0)
    starts = [np.full(n, 1 / n)] + [g.dirichlet(np.ones(n)) for _ in range(4)]
    for w0 in starts:
        r = minimize(
            obj,
            w0,
            method="SLSQP",
            bounds=bounds,
            constraints=cons,
            options={"maxiter": 500, "ftol": 1e-12},
        )
        if r.success and (best is None or r.fun < best.fun):
            best = r
    if best is None:
        raise CalcError("the optimiser found no feasible portfolio for these constraints")
    w = np.where(np.abs(best.x) < 1e-10, 0.0, best.x)
    ret = float(w @ mu)
    vol = math.sqrt(max(var(w), 0.0))
    closed = None
    try:
        inv = np.linalg.inv(cov)
        ones = np.ones(n)
        if inputs.objective == "min_variance":
            cw = inv @ ones / (ones @ inv @ ones)
        elif inputs.objective == "max_sharpe":
            ex = inv @ (mu - inputs.risk_free)
            cw = ex / ex.sum() if ex.sum() != 0 else None
        else:
            tgt = float(inputs.target_return or 0.0)
            a, b, c = ones @ inv @ ones, ones @ inv @ mu, mu @ inv @ mu
            d = a * c - b * b
            lam, gam = (c - b * tgt) / d, (a * tgt - b) / d
            cw = inv @ (lam * ones + gam * mu)
        if cw is not None:
            closed = {nm: float(v) for nm, v in zip(names, cw, strict=True)}
    except np.linalg.LinAlgError:
        closed = None
    warnings = []
    eff = 1 / float(np.sum(w**2))
    if eff < 3 and n >= 5:
        warnings.append(
            "Weights concentrate in fewer than 3 assets: the result leans heavily on "
            "the expected-return inputs."
        )
    return MeanVarianceOutput(
        weights={nm: float(v) for nm, v in zip(names, w, strict=True)},
        expected_return=ret,
        volatility=vol,
        sharpe=(ret - inputs.risk_free) / vol if vol > 0 else None,
        method="SLSQP with bounds" + (", long only" if inputs.long_only else ""),
        max_weight_used=float(np.max(np.abs(w))),
        effective_number_of_assets=eff,
        unconstrained_closed_form=closed,
        warnings=warnings,
    )


class KellyInput(CalcInput):
    mode: Literal["binary", "continuous"]
    win_probability: float | None = Field(default=None, gt=0, lt=1)
    payoff_ratio: float | None = Field(default=None, gt=0, description="Win amount per 1 risked")
    win_probability_lower: float | None = Field(
        default=None, gt=0, lt=1, description="Lower confidence bound, to size conservatively"
    )
    expected_excess_return: float | None = Field(default=None, description="Continuous: mean")
    variance: float | None = Field(default=None, gt=0, description="Continuous: variance")
    fraction_of_kelly: float = Field(default=0.5, gt=0, le=1)

    @model_validator(mode="after")
    def _ok(self) -> KellyInput:
        if self.mode == "binary" and (self.win_probability is None or self.payoff_ratio is None):
            raise ValueError("binary Kelly needs win_probability and payoff_ratio")
        if self.mode == "continuous" and (
            self.expected_excess_return is None or self.variance is None
        ):
            raise ValueError("continuous Kelly needs expected_excess_return and variance")
        return self


class KellyOutput(CalcOutput):
    full_kelly: float
    """Fraction of capital (negative = no edge, do not bet)."""
    sized: float
    """full_kelly x fraction_of_kelly, floored at 0."""
    kelly_at_lower_bound: float | None
    growth_rate_full: float | None
    """Expected log growth per bet at full Kelly."""
    growth_at_double_kelly: float | None
    """Betting twice Kelly: growth falls to about zero or below."""


@calc("optimize.kelly_fraction")
def kelly_fraction(inputs: KellyInput) -> KellyOutput:
    """Kelly bet size for a binary or continuous edge, with a conservative version.

    Full Kelly assumes the edge is known exactly; with an estimated edge, size from the
    lower bound or a fraction of Kelly.
    """
    i = inputs
    warnings: list[str] = []
    if i.mode == "binary":
        p, b = float(i.win_probability), float(i.payoff_ratio)  # type: ignore[arg-type]
        f = p - (1 - p) / b

        def growth(x: float) -> float | None:
            if x >= 1 or x <= -1 / b:
                return None
            return p * math.log(1 + b * x) + (1 - p) * math.log(1 - x)

        lower = None
        if i.win_probability_lower is not None:
            lower = i.win_probability_lower - (1 - i.win_probability_lower) / b
        g_full = growth(f) if f > 0 else None
        g_dbl = growth(2 * f) if f > 0 else None
    else:
        f = float(i.expected_excess_return) / float(i.variance)  # type: ignore[arg-type]
        lower = None
        g_full = f * float(i.expected_excess_return) / 2  # type: ignore[arg-type]
        g_dbl = 0.0
        if f > 1:
            warnings.append("Full Kelly is above 1x: it implies leverage.")
    if f <= 0:
        warnings.append("No edge at these inputs: Kelly says do not bet.")
    return KellyOutput(
        full_kelly=f,
        sized=max(0.0, f * i.fraction_of_kelly),
        kelly_at_lower_bound=lower,
        growth_rate_full=g_full,
        growth_at_double_kelly=g_dbl,
        warnings=warnings,
    )


# --- constrained quadratic portfolio with shadow prices ----------------------------------


class QPInput(CalcInput):
    covariance: list[list[float]] = Field(min_length=2, max_length=500)
    expected_returns: list[float] | None = Field(default=None, min_length=2, max_length=500)
    objective: Literal["min_variance", "target_return", "utility"] = "min_variance"
    target_return: float | None = None
    risk_aversion: float = Field(default=3.0, gt=0, description="Utility: mu'w - (a/2) w'Sw")
    budget: float = Field(default=1.0, description="Weights sum to this")
    long_only: bool = True
    max_weight: float | list[float] | None = None
    min_weight: float | list[float] | None = None
    names: list[str] | None = None

    @model_validator(mode="after")
    def _ok(self) -> QPInput:
        n = len(self.covariance)
        if self.objective != "min_variance" and self.expected_returns is None:
            raise ValueError(f"{self.objective} needs expected_returns")
        if self.expected_returns is not None and len(self.expected_returns) != n:
            raise ValueError("expected_returns must match the covariance size")
        if self.objective == "target_return" and self.target_return is None:
            raise ValueError("target_return objective needs target_return")
        for b in (self.max_weight, self.min_weight):
            if isinstance(b, list) and len(b) != n:
                raise ValueError("per-asset bounds must match the covariance size")
        if self.names is not None and len(self.names) != n:
            raise ValueError("names must match the covariance size")
        return self


class ShadowPrice(CalcRecord):
    constraint: str
    binding: bool
    shadow_price: float
    """Improvement in the objective per unit the constraint is loosened (0 if not binding).
    For equalities: change in the optimal objective per unit increase of the right side."""


class QPOutput(CalcOutput):
    weights: dict[str, float]
    objective_value: float
    expected_return: float | None
    volatility: float
    binding_constraints: list[str]
    shadow_prices: list[ShadowPrice]
    kkt_residual: float
    """Size of the first-order condition error at the solution (about 0 when solved)."""


def _bounds_vec(b: float | list[float] | None, n: int, default: float) -> np.ndarray:
    if b is None:
        return np.full(n, default)
    if isinstance(b, list):
        return np.asarray(b, float)
    return np.full(n, float(b))


def _check_cov(cov: np.ndarray) -> None:
    if np.max(np.abs(cov - cov.T)) > 1e-10 * max(1.0, np.abs(cov).max()):
        raise CalcError("covariance must be symmetric")
    if np.linalg.eigvalsh(cov)[0] < -1e-12 * max(1.0, np.abs(cov).max()):
        raise CalcError("covariance is not positive semi-definite (see linalg.nearest_correlation)")


def _solve_qp(
    cov: np.ndarray,
    mu: np.ndarray | None,
    objective: str,
    lo: np.ndarray,
    hi: np.ndarray,
    budget: float,
    target: float | None,
    risk_aversion: float,
    w0: np.ndarray | None = None,
):
    from scipy.optimize import minimize

    n = cov.shape[0]
    if objective == "utility":

        def f(w: np.ndarray) -> float:
            return float(0.5 * risk_aversion * w @ cov @ w - mu @ w)  # type: ignore[operator]

        def grad(w: np.ndarray) -> np.ndarray:
            return risk_aversion * cov @ w - mu  # type: ignore[operator]
    else:

        def f(w: np.ndarray) -> float:
            return float(w @ cov @ w)

        def grad(w: np.ndarray) -> np.ndarray:
            return 2 * cov @ w

    cons: list[dict] = [
        {"type": "eq", "fun": lambda w: np.sum(w) - budget, "jac": lambda w: np.ones(n)}
    ]
    if objective == "target_return":
        cons.append({"type": "eq", "fun": lambda w: w @ mu - target, "jac": lambda w: mu})
    if w0 is None:
        w0 = np.clip(np.full(n, budget / n), lo, hi)
    r = minimize(
        f,
        w0,
        jac=grad,
        method="SLSQP",
        bounds=list(zip(lo, hi, strict=True)),
        constraints=cons,
        options={"maxiter": 1000, "ftol": 1e-15},
    )
    if not r.success:
        raise CalcError(f"no feasible portfolio for these constraints ({r.message})")
    return np.where(np.abs(r.x) < 1e-12, 0.0, r.x), f, grad


@calc("optimize.qp_portfolio")
def qp_portfolio(inputs: QPInput) -> QPOutput:
    """Constrained quadratic portfolio (budget, long-only, caps, floors, target return) with
    the binding constraints and their shadow prices (Lagrange multipliers)."""
    i = inputs
    cov = square(i.covariance, "covariance")
    _check_cov(cov)
    n = cov.shape[0]
    mu = None if i.expected_returns is None else np.asarray(i.expected_returns, float)
    lo = _bounds_vec(i.min_weight, n, 0.0 if i.long_only else -np.inf)
    hi = _bounds_vec(i.max_weight, n, np.inf)
    if np.any(lo > hi):
        raise CalcError("a floor is above its cap")
    if lo.sum() > i.budget + 1e-12 or hi.sum() < i.budget - 1e-12:
        raise CalcError("the bounds make the budget impossible")
    w, f, grad = _solve_qp(cov, mu, i.objective, lo, hi, i.budget, i.target_return, i.risk_aversion)
    names = i.names or [f"asset_{k}" for k in range(n)]
    # Multipliers: grad f = sum_eq lambda_j a_j + sum_active nu_j e_j (lower) - nu_j e_j (upper)
    cols, labels, kinds = [np.ones(n)], ["budget"], ["eq"]
    if i.objective == "target_return":
        cols.append(mu)  # type: ignore[arg-type]
        labels.append("target_return")
        kinds.append("eq")
    tol = 1e-7
    for j in range(n):
        if np.isfinite(lo[j]) and w[j] - lo[j] <= tol * max(1.0, abs(lo[j])):
            e = np.zeros(n)
            e[j] = 1.0
            cols.append(e)
            labels.append(f"floor:{names[j]}")
            kinds.append("lower")
        if np.isfinite(hi[j]) and hi[j] - w[j] <= tol * max(1.0, abs(hi[j])):
            e = np.zeros(n)
            e[j] = -1.0
            cols.append(e)
            labels.append(f"cap:{names[j]}")
            kinds.append("upper")
    a = np.column_stack(cols)
    g = grad(w)
    lam, *_ = np.linalg.lstsq(a, g, rcond=None)
    kkt = float(np.linalg.norm(g - a @ lam) / max(1.0, float(np.linalg.norm(g))))
    prices = []
    seen = set()
    for lab, kind, m in zip(labels, kinds, lam, strict=True):
        seen.add(lab)
        prices.append(
            ShadowPrice(
                constraint=lab,
                binding=True,
                shadow_price=float(m) if kind == "eq" else float(max(m, 0.0)),
            )
        )
    for j in range(n):
        for lab, finite_b in (
            (f"floor:{names[j]}", np.isfinite(lo[j])),
            (f"cap:{names[j]}", np.isfinite(hi[j])),
        ):
            if finite_b and lab not in seen:
                prices.append(ShadowPrice(constraint=lab, binding=False, shadow_price=0.0))
    vol = math.sqrt(max(float(w @ cov @ w), 0.0))
    return QPOutput(
        weights={nm: float(v) for nm, v in zip(names, w, strict=True)},
        objective_value=f(w),
        expected_return=float(w @ mu) if mu is not None else None,
        volatility=vol,
        binding_constraints=[p.constraint for p in prices if p.binding],
        shadow_prices=prices,
        kkt_residual=kkt,
    )


class ResampleInput(CalcInput):
    expected_returns: list[float] = Field(min_length=2, max_length=200)
    covariance: list[list[float]] = Field(min_length=2, max_length=200)
    standard_errors: list[float] | None = Field(
        default=None, description="Standard error of each expected return"
    )
    n_observations: int | None = Field(
        default=None, ge=2, description="If no standard errors: se = vol / sqrt(n)"
    )
    objective: Literal["utility", "min_variance_target"] = "utility"
    risk_aversion: float = Field(default=3.0, gt=0)
    long_only: bool = True
    max_weight: float | None = Field(default=None, gt=0, le=1)
    n_resamples: int = Field(default=200, ge=10, le=2000)
    seed: int = Field(default=0, ge=0)
    names: list[str] | None = None


class ResampleOutput(CalcOutput):
    base_weights: dict[str, float]
    resampled_average_weights: dict[str, float]
    weight_change_under_noise: float
    """Average total absolute weight change when expected returns are perturbed by their
    standard errors."""
    weight_std: dict[str, float]
    top_asset_changes_share: float
    """Share of resamples where the largest holding is a different asset."""


@calc("optimize.resampled_weights")
def resampled_weights(inputs: ResampleInput) -> ResampleOutput:
    """How much optimal weights move when expected returns are perturbed within their
    standard errors (Michaud resampling)."""
    i = inputs
    cov = square(i.covariance, "covariance")
    _check_cov(cov)
    n = cov.shape[0]
    mu = np.asarray(i.expected_returns, float)
    if mu.size != n:
        raise CalcError("expected_returns must match the covariance size")
    if i.standard_errors is not None:
        se = np.asarray(i.standard_errors, float)
        if se.size != n or np.any(se < 0):
            raise CalcError("standard_errors must be n non-negative numbers")
    elif i.n_observations is not None:
        se = np.sqrt(np.diag(cov) / i.n_observations)
    else:
        raise CalcError("give standard_errors or n_observations")
    lo = np.full(n, 0.0 if i.long_only else -1.0)
    hi = np.full(n, i.max_weight if i.max_weight is not None else (1.0 if i.long_only else 2.0))
    if hi.sum() < 1 - 1e-12:
        raise CalcError("max_weight too small for weights to sum to 1")
    obj = "utility" if i.objective == "utility" else "target_return"

    def solve(m: np.ndarray) -> np.ndarray:
        tgt = float(np.mean(m)) if obj == "target_return" else None
        return _solve_qp(cov, m, obj, lo, hi, 1.0, tgt, i.risk_aversion)[0]

    base = solve(mu)
    g = np.random.default_rng(i.seed)
    ws = []
    for _ in range(i.n_resamples):
        try:
            ws.append(solve(mu + se * g.standard_normal(n)))
        except CalcError:
            continue
    if not ws:
        raise CalcError("no resample produced a feasible portfolio")
    w = np.asarray(ws)
    change = float(np.mean(np.abs(w - base).sum(axis=1)))
    names = i.names or [f"asset_{k}" for k in range(n)]
    top = int(np.argmax(base))
    warnings = []
    if change > 0.5:
        warnings.append(
            f"Weights move by {change:.0%} in total under one-standard-error noise: the "
            "optimiser is fitting noise in the expected returns."
        )
    return ResampleOutput(
        base_weights={nm: float(v) for nm, v in zip(names, base, strict=True)},
        resampled_average_weights={nm: float(v) for nm, v in zip(names, w.mean(0), strict=True)},
        weight_change_under_noise=change,
        weight_std={nm: float(v) for nm, v in zip(names, w.std(0), strict=True)},
        top_asset_changes_share=float(np.mean(np.argmax(w, axis=1) != top)),
        warnings=warnings,
    )


# --- log growth --------------------------------------------------------------------------


class Outcome(CalcInput):
    ret: float = Field(ge=-1e6, description="Return per unit staked (e.g. +1.0 win, -1.0 loss)")
    probability: float = Field(gt=0, le=1)


class LogGrowthInput(CalcInput):
    outcomes: list[Outcome] | None = Field(default=None, min_length=2, max_length=10_000)
    sample_returns: list[float] | None = Field(
        default=None, min_length=2, max_length=1_000_000, description="Per-bet returns per unit"
    )
    fraction: float = Field(gt=0, le=100, description="Planned stake as a share of capital")

    @model_validator(mode="after")
    def _ok(self) -> LogGrowthInput:
        if (self.outcomes is None) == (self.sample_returns is None):
            raise ValueError("give outcomes or sample_returns, not both")
        if self.outcomes is not None:
            tot = sum(o.probability for o in self.outcomes)
            if abs(tot - 1) > 1e-6:
                raise ValueError(f"outcome probabilities sum to {tot}, not 1")
        return self


class LogGrowthOutput(CalcOutput):
    expected_value: float
    """Expected return on capital per bet at the planned size."""
    expected_log_growth: float | None
    """E[log(1 + f r)] per bet; None when an outcome wipes out capital at this size."""
    wipes_out_capital: bool
    """True when an outcome loses all the capital at this size (log growth is minus
    infinity, so ``expected_log_growth`` is None)."""
    growth_optimal_fraction: float
    growth_at_optimal: float
    max_safe_fraction: float | None
    """Largest fraction for which the worst outcome leaves capital positive."""
    size_vs_optimal: float | None


def _outcome_arrays(i: LogGrowthInput) -> tuple[np.ndarray, np.ndarray]:
    if i.outcomes is not None:
        r = np.array([o.ret for o in i.outcomes], float)
        p = np.array([o.probability for o in i.outcomes], float)
    else:
        r = np.asarray(i.sample_returns, float)
        p = np.full(r.size, 1 / r.size)
    return r, p


@calc("optimize.log_growth")
def log_growth(inputs: LogGrowthInput) -> LogGrowthOutput:
    """Expected value and expected log growth of capital per bet at a planned size.

    A bet can have positive expected value and still shrink capital over time when it is
    sized too large; the growth-optimal (Kelly) fraction is shown for comparison.
    """
    from scipy.optimize import minimize_scalar

    i = inputs
    r, p = _outcome_arrays(i)
    worst = float(r.min())
    cap = -1 / worst if worst < 0 else None

    def g(f: float) -> float | None:
        x = 1 + f * r
        if np.any(x <= 0):
            return None
        return float(p @ np.log(x))

    ev = float(i.fraction * (p @ r))
    hi = (cap * (1 - 1e-9)) if cap is not None else 100.0
    res = minimize_scalar(
        lambda f: -(g(f) or -1e300), bounds=(0.0, hi), method="bounded", options={"xatol": 1e-10}
    )
    fopt = float(res.x) if (p @ r) > 0 else 0.0
    gopt = g(fopt) or 0.0
    growth = g(i.fraction)
    warnings = []
    if growth is None:
        warnings.append("At this size the worst outcome wipes out capital.")
    elif ev > 0 and growth < 0:
        warnings.append(
            "Positive expected value but negative expected log growth: at this size capital "
            "shrinks over time on most paths."
        )
    if fopt > 0 and i.fraction > 2 * fopt:
        warnings.append("The planned size is over twice the growth-optimal fraction.")
    return LogGrowthOutput(
        expected_value=ev,
        expected_log_growth=growth,
        wipes_out_capital=growth is None,
        growth_optimal_fraction=fopt,
        growth_at_optimal=gopt,
        max_safe_fraction=cap,
        size_vs_optimal=i.fraction / fopt if fopt > 0 else None,
        warnings=warnings,
    )
