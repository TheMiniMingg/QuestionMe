# pyright: reportArgumentType=false, reportAttributeAccessIssue=false, reportCallIssue=false
"""Numerical methods checks: stationary points, optimiser and solver audits, interpolation,
densities, exact money arithmetic, floating-point equality and Monte Carlo error.

Objectives are given as polynomials (a list of terms), so the sandbox never runs code to
evaluate them. References: Nocedal and Wright, *Numerical Optimization* (2006); Fritsch and
Carlson (1980) for monotone interpolation; Goldberg (1991) on floating point; Glasserman
(2003) for Monte Carlo error and variance reduction.
"""

from __future__ import annotations

import ast
import math
import re
from decimal import Decimal, InvalidOperation
from typing import Literal

import numpy as np
from pydantic import Field, model_validator

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import FloatArray, arr, rng
from questionme.calc.options import OptionType, bsm

# --- polynomial objectives -----------------------------------------------------------------


class Term(CalcInput):
    coefficient: float
    powers: list[int] = Field(min_length=1, max_length=20, description="One power per variable")

    @model_validator(mode="after")
    def _ok(self) -> Term:
        if any(p < 0 or p > 8 for p in self.powers):
            raise ValueError("powers must be between 0 and 8")
        return self


class Polynomial(CalcInput):
    """f(x) = sum of coefficient x prod(x_j ** power_j) over the terms."""

    terms: list[Term] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def _ok(self) -> Polynomial:
        if len({len(t.powers) for t in self.terms}) != 1:
            raise ValueError("every term needs the same number of powers (one per variable)")
        return self

    @property
    def n_vars(self) -> int:
        return len(self.terms[0].powers)


class _Poly:
    def __init__(self, p: Polynomial) -> None:
        self.c = np.array([t.coefficient for t in p.terms], float)
        self.e = np.array([t.powers for t in p.terms], float)
        self.n = p.n_vars

    def _mono(self, x: FloatArray, e: FloatArray) -> FloatArray:
        with np.errstate(all="ignore"):
            return np.prod(np.where(e == 0, 1.0, x**e), axis=1)

    def f(self, x: FloatArray) -> float:
        return float(self.c @ self._mono(x, self.e))

    def grad(self, x: FloatArray) -> FloatArray:
        g = np.zeros(self.n)
        for j in range(self.n):
            ej = self.e.copy()
            coef = self.c * ej[:, j]
            ej[:, j] = np.maximum(ej[:, j] - 1, 0)
            g[j] = coef @ self._mono(x, ej)
        return g

    def hess(self, x: FloatArray) -> FloatArray:
        h = np.zeros((self.n, self.n))
        for j in range(self.n):
            for k in range(j, self.n):
                e = self.e.copy()
                coef = self.c * e[:, j]
                e[:, j] = np.maximum(e[:, j] - 1, 0)
                coef = coef * np.where(coef != 0, e[:, k], 0)
                e[:, k] = np.maximum(e[:, k] - 1, 0)
                h[j, k] = h[k, j] = coef @ self._mono(x, e)
        return h


def _classify(eig: FloatArray, tol: float) -> str:
    if np.all(eig > tol):
        return "minimum"
    if np.all(eig < -tol):
        return "maximum"
    if np.any(eig > tol) and np.any(eig < -tol):
        return "saddle"
    return "degenerate"


class HessianInput(CalcInput):
    objective: Polynomial
    points: list[list[float]] | None = Field(
        default=None, max_length=200, description="Points to analyse; if omitted, search"
    )
    search_lower: float = Field(default=-5.0, description="Box searched for stationary points")
    search_upper: float = Field(default=5.0)
    n_starts: int = Field(default=60, ge=1, le=2000)
    seed: int = Field(default=0, ge=0)
    eigen_tolerance: float = Field(default=1e-8, gt=0)


class StationaryPoint(CalcRecord):
    x: list[float]
    value: float
    gradient: list[float]
    gradient_norm: float
    hessian: list[list[float]]
    hessian_eigenvalues: list[float]
    classification: Literal["minimum", "maximum", "saddle", "degenerate"]
    """degenerate: a zero eigenvalue, so the second-order test cannot decide."""
    condition_number: float | None


class HessianOutput(CalcOutput):
    points: list[StationaryPoint]
    searched: bool


@calc("numerics.hessian_analysis")
def hessian_analysis(inputs: HessianInput) -> HessianOutput:
    """Gradient and Hessian of a polynomial objective, and whether each point is a minimum,
    maximum or saddle (second-order test from the Hessian's eigenvalues).

    Without points, searches the box for stationary points from many starts.
    """
    from scipy.optimize import root

    p = _Poly(inputs.objective)
    pts: list[FloatArray] = []
    searched = inputs.points is None
    if inputs.points is not None:
        for x in inputs.points:
            if len(x) != p.n:
                raise CalcError(f"each point needs {p.n} coordinates")
            pts.append(np.asarray(x, float))
    else:
        if inputs.search_upper <= inputs.search_lower:
            raise CalcError("search_upper must exceed search_lower")
        g = rng(inputs.seed)
        for _ in range(inputs.n_starts):
            x0 = g.uniform(inputs.search_lower, inputs.search_upper, p.n)
            r = root(p.grad, x0, jac=p.hess, method="hybr")
            x = r.x
            if not np.all(np.isfinite(x)) or np.linalg.norm(p.grad(x)) > 1e-7 * max(
                1.0, abs(p.f(x))
            ):
                continue
            if np.any(x < inputs.search_lower - 1e-9) or np.any(x > inputs.search_upper + 1e-9):
                continue
            if all(np.linalg.norm(x - q) > 1e-5 * max(1.0, np.linalg.norm(q)) for q in pts):
                pts.append(x)
        pts.sort(key=lambda v: tuple(np.round(v, 8)))
    rows = []
    for x in pts:
        gr = p.grad(x)
        h = p.hess(x)
        eig = np.linalg.eigvalsh(h)
        nz = np.abs(eig)
        rows.append(
            StationaryPoint(
                x=x.tolist(),
                value=p.f(x),
                gradient=gr.tolist(),
                gradient_norm=float(np.linalg.norm(gr)),
                hessian=h.tolist(),
                hessian_eigenvalues=eig.tolist(),
                classification=_classify(eig, inputs.eigen_tolerance),  # type: ignore[arg-type]
                condition_number=float(nz.max() / nz.min()) if nz.min() > 0 else None,
            )
        )
    warnings = []
    if searched and not rows:
        warnings.append("No stationary point found in the search box.")
    if inputs.points is not None and any(r.gradient_norm > 1e-6 for r in rows):
        warnings.append(
            "Some points are not stationary (gradient is not zero); the Hessian test only "
            "classifies stationary points."
        )
    return HessianOutput(points=rows, searched=searched, warnings=warnings)


class MultiStartInput(CalcInput):
    objective: Polynomial
    lower: list[float] = Field(min_length=1, max_length=20)
    upper: list[float] = Field(min_length=1, max_length=20)
    n_starts: int = Field(default=10, ge=2, le=1000)
    seed: int = Field(default=0, ge=0)


class StartResult(CalcRecord):
    start: list[float]
    x: list[float]
    value: float
    success: bool


class MultiStartOutput(CalcOutput):
    best_x: list[float]
    best_value: float
    starts: list[StartResult]
    successful_starts: int
    distinct_solutions: int
    objective_spread_across_starts: float
    """(worst - best) / max(|best|, 1e-12) over successful starts; 0 when all agree."""
    share_of_starts_at_best: float


@calc("numerics.multi_start_optimize")
def multi_start_optimize(inputs: MultiStartInput) -> MultiStartOutput:
    """Minimise a polynomial objective in a box from several random starts.

    Different answers from different starts mean a single run's result depends on where it
    began (local minima).
    """
    from scipy.optimize import minimize

    p = _Poly(inputs.objective)
    lo, hi = np.asarray(inputs.lower, float), np.asarray(inputs.upper, float)
    if lo.size != p.n or hi.size != p.n:
        raise CalcError(f"lower and upper need {p.n} values")
    if np.any(hi <= lo):
        raise CalcError("upper must exceed lower")
    g = rng(inputs.seed)
    res = []
    for _ in range(inputs.n_starts):
        x0 = g.uniform(lo, hi)
        r = minimize(p.f, x0, jac=p.grad, method="L-BFGS-B", bounds=list(zip(lo, hi, strict=True)))
        res.append(
            StartResult(
                start=x0.tolist(), x=r.x.tolist(), value=float(r.fun), success=bool(r.success)
            )
        )
    ok = [r for r in res if r.success] or res
    vals = np.array([r.value for r in ok])
    best = ok[int(np.argmin(vals))]
    scale = max(abs(best.value), 1e-12)
    tol = 1e-6 * max(1.0, abs(best.value))
    distinct: list[list[float]] = []
    for r in ok:
        if all(
            np.linalg.norm(np.subtract(r.x, d)) > 1e-4 * max(1.0, np.linalg.norm(d))
            for d in distinct
        ):
            distinct.append(r.x)
    spread = float((vals.max() - vals.min()) / scale)
    warnings = []
    if spread > 1e-6:
        warnings.append(
            "Starts end at different objective values: a single run may stop at a local minimum."
        )
    return MultiStartOutput(
        best_x=best.x,
        best_value=best.value,
        starts=res,
        successful_starts=sum(r.success for r in res),
        distinct_solutions=len(distinct),
        objective_spread_across_starts=spread if spread > 1e-12 else 0.0,
        share_of_starts_at_best=float(np.mean(vals <= vals.min() + tol)),
        warnings=warnings,
    )


class LinearConstraint(CalcInput):
    name: str | None = Field(default=None, max_length=200)
    coefficients: list[float] = Field(min_length=1, max_length=2000)
    kind: Literal["eq", "le", "ge"]
    rhs: float


class OptimizerDiagnosticsInput(CalcInput):
    solution: list[float] = Field(min_length=1, max_length=2000)
    reported_success: bool
    iterations: int | None = Field(default=None, ge=0)
    max_iterations: int | None = Field(default=None, ge=1)
    constraints: list[LinearConstraint] = Field(default_factory=list, max_length=2000)
    lower: list[float] | None = None
    upper: list[float] | None = None
    objective: Polynomial | None = Field(
        default=None, description="If given, the first-order (KKT) conditions are checked"
    )
    tolerance: float = Field(default=1e-6, gt=0)


class ConstraintCheck(CalcRecord):
    name: str
    value: float
    rhs: float
    violation: float
    active: bool


class OptimizerDiagnosticsOutput(CalcOutput):
    converged: bool
    """Reported success, under the iteration limit, and no constraint violated."""
    hit_iteration_limit: bool | None
    max_constraint_violation: float
    constraints: list[ConstraintCheck]
    kkt_stationarity_residual: float | None
    """Norm of gradient minus the best combination of active constraint normals (0 at a KKT
    point), relative to the gradient norm."""
    negative_inequality_multipliers: int | None
    """Active inequalities whose multiplier has the wrong sign: the point is not optimal."""


@calc("numerics.optimizer_diagnostics")
def optimizer_diagnostics(inputs: OptimizerDiagnosticsInput) -> OptimizerDiagnosticsOutput:
    """Check an optimiser's returned solution: status, iteration limit, constraint violations
    and (given the objective) the first-order optimality conditions."""
    i = inputs
    x = np.asarray(i.solution, float)
    n = x.size
    checks: list[ConstraintCheck] = []
    normals: list[tuple[FloatArray, str]] = []  # (gradient of constraint, kind)
    for k, c in enumerate(i.constraints):
        a = np.asarray(c.coefficients, float)
        if a.size != n:
            raise CalcError(f"constraint {k} needs {n} coefficients")
        v = float(a @ x)
        if c.kind == "eq":
            viol = abs(v - c.rhs)
        elif c.kind == "le":
            viol = max(0.0, v - c.rhs)
        else:
            viol = max(0.0, c.rhs - v)
        active = c.kind == "eq" or abs(v - c.rhs) <= i.tolerance * max(1.0, abs(c.rhs))
        checks.append(
            ConstraintCheck(
                name=c.name or f"constraint_{k}", value=v, rhs=c.rhs, violation=viol, active=active
            )
        )
        if active:
            normals.append((a if c.kind != "le" else -a, c.kind))
    for bound, kind in ((i.lower, "ge"), (i.upper, "le")):
        if bound is None:
            continue
        if len(bound) != n:
            raise CalcError(f"bounds need {n} values")
        for j, b in enumerate(bound):
            v = float(x[j])
            viol = max(0.0, b - v) if kind == "ge" else max(0.0, v - b)
            active = abs(v - b) <= i.tolerance * max(1.0, abs(b))
            checks.append(
                ConstraintCheck(
                    name=f"{'lower' if kind == 'ge' else 'upper'}_{j}",
                    value=v,
                    rhs=b,
                    violation=viol,
                    active=active,
                )
            )
            if active:
                e = np.zeros(n)
                e[j] = 1.0 if kind == "ge" else -1.0
                normals.append((e, "ineq"))
    max_viol = max((c.violation for c in checks), default=0.0)
    hit = None
    if i.iterations is not None and i.max_iterations is not None:
        hit = i.iterations >= i.max_iterations
    kkt = neg = None
    if i.objective is not None:
        p = _Poly(i.objective)
        if p.n != n:
            raise CalcError(f"objective has {p.n} variables but the solution has {n}")
        g = p.grad(x)
        if normals:
            a = np.column_stack([v for v, _ in normals])
            lam, *_ = np.linalg.lstsq(a, g, rcond=None)
            resid = g - a @ lam
            neg = int(
                sum(
                    1
                    for (_, kind), m in zip(normals, lam, strict=True)
                    if kind != "eq" and m < -1e-8 * max(1.0, float(np.abs(lam).max()))
                )
            )
        else:
            resid = g
            neg = 0
        kkt = float(np.linalg.norm(resid) / max(1.0, float(np.linalg.norm(g))))
    converged = bool(i.reported_success and not hit and max_viol <= i.tolerance)
    warnings = []
    if hit:
        warnings.append("The solver stopped at its iteration limit: the answer may be unfinished.")
    if max_viol > i.tolerance:
        warnings.append(f"A constraint is violated by {max_viol:.3g}.")
    if kkt is not None and kkt > 1e-4:
        warnings.append("The first-order optimality conditions do not hold at this solution.")
    if neg:
        warnings.append(
            "An active inequality has a negative multiplier: moving off it improves the objective."
        )
    if i.reported_success and not converged:
        warnings.append("The solver reported success, but the checks above disagree.")
    return OptimizerDiagnosticsOutput(
        converged=converged,
        hit_iteration_limit=hit,
        max_constraint_violation=max_viol,
        constraints=checks,
        kkt_stationarity_residual=kkt,
        negative_inequality_multipliers=neg,
        warnings=warnings,
    )


# --- solver audit ----------------------------------------------------------------------


class SolveRecord(CalcInput):
    returned_value: float | None
    iterations: int | None = Field(default=None, ge=0)
    max_iterations: int | None = Field(default=None, ge=1)
    residual: float | None = Field(default=None, description="|f(x)| at the returned value")
    tolerance: float | None = Field(default=None, gt=0)
    status: str | None = Field(default=None, max_length=200)


class IVReplay(CalcInput):
    option_type: OptionType
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    price: float = Field(ge=0)
    returned_vol: float | None = Field(default=None, ge=0, le=20)
    price_tolerance: float = Field(default=1e-4, gt=0)


class SolverAuditInput(CalcInput):
    solves: list[SolveRecord] = Field(default_factory=list, max_length=100_000)
    iv_replays: list[IVReplay] = Field(default_factory=list, max_length=100_000)


class IVReplayRow(CalcRecord):
    index: int
    lower_bound: float
    upper_bound: float
    inside_bounds: bool
    returned_vol: float | None
    repriced: float | None
    price_error: float | None
    problem: str | None


class SolverAuditOutput(CalcOutput):
    solves: int
    nonconverged_returned: int
    """Solves that hit the iteration limit (or reported failure) but still returned a value."""
    residual_above_tolerance: int
    inputs_outside_bounds: int
    """IV replays whose price is outside the no-arbitrage bounds yet a vol was returned."""
    iv_rows: list[IVReplayRow]
    """Only rows with a problem, capped at 500."""


def european_bounds(
    kind: OptionType, s: float, k: float, t: float, r: float, q: float
) -> tuple[float, float]:
    """No-arbitrage bounds for a European option."""
    fs, fk = s * math.exp(-q * t), k * math.exp(-r * t)
    if kind == "call":
        return max(fs - fk, 0.0), fs
    return max(fk - fs, 0.0), fk


@calc("numerics.solver_audit")
def solver_audit(inputs: SolverAuditInput) -> SolverAuditOutput:
    """Audit a solver's log: values returned after hitting the iteration limit, residuals above
    tolerance, and implied-vol solves on prices with no solution (outside no-arbitrage bounds).
    """
    nonconv = resid_bad = 0
    for s in inputs.solves:
        if s.returned_value is None:
            continue
        hit = (
            s.iterations is not None
            and s.max_iterations is not None
            and s.iterations >= s.max_iterations
        )
        failed = s.status is not None and s.status.lower() in {
            "failed",
            "failure",
            "maxiter",
            "max_iterations",
            "not_converged",
            "nonconverged",
        }
        if hit or failed:
            nonconv += 1
        if s.residual is not None and s.tolerance is not None and abs(s.residual) > s.tolerance:
            resid_bad += 1
    rows: list[IVReplayRow] = []
    outside = 0
    for k, rp in enumerate(inputs.iv_replays):
        lo, hi = european_bounds(
            rp.option_type, rp.spot, rp.strike, rp.time_to_expiry, rp.rate, rp.dividend_yield
        )
        inside = lo - 1e-12 <= rp.price <= hi + 1e-12
        repriced = err = None
        problem = None
        if rp.returned_vol is not None:
            repriced = bsm(
                rp.spot,
                rp.strike,
                rp.time_to_expiry,
                rp.rate,
                rp.rate - rp.dividend_yield,
                max(rp.returned_vol, 1e-8),
                rp.option_type,
            )["price"]
            err = repriced - rp.price
            if not inside:
                outside += 1
                problem = "price outside no-arbitrage bounds, yet a vol was returned"
            elif abs(err) > rp.price_tolerance:
                resid_bad += 1
                problem = "returned vol does not reprice the quote"
        if problem and len(rows) < 500:
            rows.append(
                IVReplayRow(
                    index=k,
                    lower_bound=lo,
                    upper_bound=hi,
                    inside_bounds=inside,
                    returned_vol=rp.returned_vol,
                    repriced=repriced,
                    price_error=err,
                    problem=problem,
                )
            )
    warnings = []
    if nonconv:
        warnings.append(f"{nonconv} solves returned a value without converging.")
    if outside:
        warnings.append(f"{outside} implied vols were returned for prices with no solution.")
    return SolverAuditOutput(
        solves=len(inputs.solves) + len(inputs.iv_replays),
        nonconverged_returned=nonconv,
        residual_above_tolerance=resid_bad,
        inputs_outside_bounds=outside,
        iv_rows=rows,
        warnings=warnings,
    )


# --- interpolation and extrapolation ------------------------------------------------------


class ExtrapolationInput(CalcInput):
    data_x: list[float] = Field(min_length=1, max_length=100_000)
    eval_x: list[float] = Field(min_length=1, max_length=1_000_000)
    data_y: list[float] | None = Field(
        default=None, max_length=100_000, description="Second dimension (e.g. tenor), optional"
    )
    eval_y: list[float] | None = Field(default=None, max_length=1_000_000)

    @model_validator(mode="after")
    def _ok(self) -> ExtrapolationInput:
        if (self.data_y is None) != (self.eval_y is None):
            raise ValueError("give both data_y and eval_y, or neither")
        if self.eval_y is not None and len(self.eval_y) != len(self.eval_x):
            raise ValueError("eval_y must match eval_x")
        return self


class ExtrapolationOutput(CalcOutput):
    data_range_x: tuple[float, float]
    data_range_y: tuple[float, float] | None
    points_evaluated: int
    points_outside_range: int
    share_outside: float
    below_range: int
    above_range: int
    max_distance_beyond_range: float
    """Furthest evaluation beyond the data, as a multiple of the data range width."""


@calc("numerics.extrapolation_scan")
def extrapolation_scan(inputs: ExtrapolationInput) -> ExtrapolationOutput:
    """Count evaluations of a curve or surface outside the range of its data."""
    dx, ex = arr(inputs.data_x), arr(inputs.eval_x)
    lo, hi = float(dx.min()), float(dx.max())
    width = max(hi - lo, 1e-12)
    below = ex < lo
    above = ex > hi
    dist = np.maximum(lo - ex, ex - hi) / width
    out = below | above
    ry = None
    if inputs.data_y is not None and inputs.eval_y is not None:
        dy, ey = arr(inputs.data_y), arr(inputs.eval_y)
        ylo, yhi = float(dy.min()), float(dy.max())
        yw = max(yhi - ylo, 1e-12)
        below = below | (ey < ylo)
        above = above | (ey > yhi)
        dist = np.maximum(dist, np.maximum(ylo - ey, ey - yhi) / yw)
        out = out | (ey < ylo) | (ey > yhi)
        ry = (ylo, yhi)
    n_out = int(out.sum())
    warnings = []
    if n_out:
        warnings.append(
            f"{n_out} of {ex.size} evaluations lie outside the data: the values there come "
            "from the extrapolation rule, not from quotes."
        )
    return ExtrapolationOutput(
        data_range_x=(lo, hi),
        data_range_y=ry,
        points_evaluated=int(ex.size),
        points_outside_range=n_out,
        share_outside=n_out / ex.size,
        below_range=int(below.sum()),
        above_range=int(above.sum()),
        max_distance_beyond_range=float(max(dist.max(), 0.0)),
        warnings=warnings,
    )


InterpMethod = Literal["linear", "natural_cubic", "not_a_knot_cubic", "pchip", "akima"]


class OvershootInput(CalcInput):
    x: list[float] = Field(min_length=3, max_length=10_000)
    y: list[float] = Field(min_length=3, max_length=10_000)
    methods: list[InterpMethod] = Field(
        default_factory=lambda: ["linear", "natural_cubic", "pchip"],
        min_length=1,
        description="First one is the method in use; the rest are for comparison",
    )
    points_per_interval: int = Field(default=50, ge=5, le=1000)

    @model_validator(mode="after")
    def _ok(self) -> OvershootInput:
        if len(self.x) != len(self.y):
            raise ValueError("x and y must be the same length")
        return self


class OvershootRow(CalcRecord):
    method: str
    fit_overshoot: float
    """Largest excursion beyond the neighbouring data values, relative to the data range."""
    overshoot_at_x: float | None
    monotonicity_breaks: int
    """Intervals where the fit reverses direction although the data are monotone there."""
    goes_negative: bool
    """The fit dips below zero although every data value is non-negative."""


class OvershootOutput(CalcOutput):
    data_monotone: bool
    fit_overshoot: float
    """Overshoot of the first method listed (the one in use)."""
    rows: list[OvershootRow]


def _interp(method: str, x: FloatArray, y: FloatArray):
    from scipy import interpolate as si

    if method == "linear":
        return lambda t: np.interp(t, x, y)
    if method == "natural_cubic":
        return si.CubicSpline(x, y, bc_type="natural")
    if method == "not_a_knot_cubic":
        return si.CubicSpline(x, y, bc_type="not-a-knot")
    if method == "pchip":
        return si.PchipInterpolator(x, y)
    return si.Akima1DInterpolator(x, y)


@calc("numerics.interpolation_overshoot")
def interpolation_overshoot(inputs: OvershootInput) -> OvershootOutput:
    """How far each interpolation scheme overshoots between data points (wiggles, false
    reversals, negative values) - e.g. a vol smile or yield curve fitted with a spline."""
    x, y = arr(inputs.x), arr(inputs.y)
    order = np.argsort(x)
    x, y = x[order], y[order]
    if np.any(np.diff(x) <= 0):
        raise CalcError("x values must be distinct")
    rng_y = max(float(y.max() - y.min()), 1e-12)
    dy = np.diff(y)
    monotone = bool(np.all(dy >= 0) or np.all(dy <= 0))
    rows = []
    for m in dict.fromkeys(inputs.methods):
        fn = _interp(m, x, y)
        worst, at, breaks = 0.0, None, 0
        neg = False
        for k in range(x.size - 1):
            t = np.linspace(x[k], x[k + 1], inputs.points_per_interval)
            v = np.asarray(fn(t), float)
            lo, hi = min(y[k], y[k + 1]), max(y[k], y[k + 1])
            exc = np.maximum(v - hi, lo - v)
            j = int(np.argmax(exc))
            if exc[j] > worst:
                worst, at = float(exc[j]), float(t[j])
            d = np.diff(v)
            eps = 1e-12 * rng_y
            if (dy[k] > 0 and np.any(d < -eps)) or (dy[k] < 0 and np.any(d > eps)):
                breaks += 1
            if y.min() >= 0 and v.min() < -1e-12 * rng_y:
                neg = True
        rows.append(
            OvershootRow(
                method=m,
                fit_overshoot=worst / rng_y if worst > 1e-12 * rng_y else 0.0,
                overshoot_at_x=at if worst > 1e-12 * rng_y else None,
                monotonicity_breaks=breaks,
                goes_negative=neg,
            )
        )
    warnings = []
    if any(r.fit_overshoot > 0.01 for r in rows):
        warnings.append(
            "A scheme overshoots the data by over 1% of its range; shape-preserving schemes "
            "(linear, pchip) do not."
        )
    return OvershootOutput(
        data_monotone=monotone, fit_overshoot=rows[0].fit_overshoot, rows=rows, warnings=warnings
    )


class DensityInput(CalcInput):
    x: list[float] = Field(min_length=3, max_length=1_000_000)
    density: list[float] = Field(min_length=3, max_length=1_000_000)

    @model_validator(mode="after")
    def _ok(self) -> DensityInput:
        if len(self.x) != len(self.density):
            raise ValueError("x and density must be the same length")
        return self


class DensityOutput(CalcOutput):
    density_integral: float
    """Trapezoid integral over the grid (should be about 1)."""
    min_density: float
    peak_density: float
    min_density_ratio: float
    """Lowest value / peak, so rounding noise near zero does not count as negative."""
    negative_points: int
    negative_mass: float
    """Integral of the negative part."""
    mean: float | None
    std: float | None


@calc("numerics.density_integral")
def density_integral(inputs: DensityInput) -> DensityOutput:
    """Integrate a probability density on its grid and check it is a valid density."""
    x, f = arr(inputs.x), arr(inputs.density)
    order = np.argsort(x)
    x, f = x[order], f[order]
    total = float(np.trapezoid(f, x))
    peak = float(f.max())
    neg = np.minimum(f, 0.0)
    mean = std = None
    if total > 0:
        mean = float(np.trapezoid(f * x, x) / total)
        var = float(np.trapezoid(f * (x - mean) ** 2, x) / total)
        std = math.sqrt(var) if var >= 0 else None
    warnings = []
    if abs(total - 1) > 0.02:
        warnings.append(f"The density integrates to {total:.4f}, not 1.")
    if peak > 0 and f.min() / peak < -1e-6:
        warnings.append("The density goes negative: the inputs contain an arbitrage or noise.")
    return DensityOutput(
        density_integral=total,
        min_density=float(f.min()),
        peak_density=peak,
        min_density_ratio=float(f.min() / peak) if peak > 0 else 0.0,
        negative_points=int((f < 0).sum()),
        negative_mass=float(-np.trapezoid(neg, x)),
        mean=mean,
        std=std,
        warnings=warnings,
    )


# --- money arithmetic and floating point --------------------------------------------------


def _dec(v: str | float, what: str) -> Decimal:
    try:
        d = Decimal(v) if isinstance(v, str) else Decimal(repr(float(v)))
    except InvalidOperation as exc:
        raise CalcError(f"{what}: {v!r} is not a number") from exc
    if not d.is_finite():
        raise CalcError(f"{what}: {v!r} is not finite")
    return d


class MoneyComparison(CalcInput):
    name: str = Field(max_length=200)
    amounts: list[str | float] = Field(min_length=1, max_length=100_000)
    expected: str | float


class DecimalReconInput(CalcInput):
    amounts: list[str | float] = Field(
        min_length=1, max_length=1_000_000, description="Ledger amounts; strings keep exact value"
    )
    currency_places: int = Field(default=2, ge=0, le=8)
    comparisons: list[MoneyComparison] = Field(default_factory=list, max_length=1000)


class ComparisonResult(CalcRecord):
    name: str
    exact_equal: bool
    float_equal: bool
    fails_in_float: bool
    """The amounts match exactly, but the float comparison says they differ (or the reverse)."""
    float_gap: float


class DecimalReconOutput(CalcOutput):
    exact_total: str
    float_total: float
    float_drift: float
    reconciliation_error_cents: float
    """|float total - exact total| in hundredths of the currency unit."""
    max_running_drift_cents: float
    sum_of_rounded_lines: str
    rounded_total: str
    rounding_gap: str
    """Sum of lines rounded first minus the total rounded once."""
    comparisons: list[ComparisonResult]
    comparisons_failing_in_float: int


@calc("numerics.decimal_reconciliation")
def decimal_reconciliation(inputs: DecimalReconInput) -> DecimalReconOutput:
    """Recompute money totals in exact decimal arithmetic and compare with binary floats.

    Shows the float drift, the gap from rounding lines before summing, and which equality
    checks give the wrong answer in floating point.
    """
    q = Decimal(1).scaleb(-inputs.currency_places)
    exact = Decimal(0)
    fl = 0.0
    max_drift = 0.0
    rounded_lines = Decimal(0)
    for k, a in enumerate(inputs.amounts):
        d = _dec(a, f"amount {k}")
        exact += d
        fl += float(d)
        max_drift = max(max_drift, abs(fl - float(exact)))
        rounded_lines += d.quantize(q)
    drift = fl - float(exact)
    comps = []
    for c in inputs.comparisons:
        ex = sum((_dec(a, c.name) for a in c.amounts), Decimal(0))
        target = _dec(c.expected, c.name)
        fsum = 0.0
        for a in c.amounts:
            fsum += float(_dec(a, c.name))
        f_eq = fsum == float(target)
        e_eq = ex == target
        comps.append(
            ComparisonResult(
                name=c.name,
                exact_equal=e_eq,
                float_equal=f_eq,
                fails_in_float=e_eq != f_eq,
                float_gap=fsum - float(target),
            )
        )
    rt = exact.quantize(q)
    failing = sum(c.fails_in_float for c in comps)
    warnings = []
    if failing:
        warnings.append(
            f"{failing} equality checks give the wrong answer in binary floating point; "
            "compare money in integer cents or decimals, or with a tolerance."
        )
    return DecimalReconOutput(
        exact_total=str(exact),
        float_total=fl,
        float_drift=drift,
        reconciliation_error_cents=abs(drift) * 100,
        max_running_drift_cents=max_drift * 100,
        sum_of_rounded_lines=str(rounded_lines),
        rounded_total=str(rt),
        rounding_gap=str(rounded_lines - rt),
        comparisons=comps,
        comparisons_failing_in_float=failing,
        warnings=warnings,
    )


_MONEYISH = re.compile(
    r"(price|amount|amt|total|pnl|p_l|cost|value|balance|cash|fee|notional|vol|rate|weight|"
    r"return|ret|spread|mid|bid|ask|equity|nav|qty_frac|ratio|prob)",
    re.IGNORECASE,
)


class FloatScanInput(CalcInput):
    code: str = Field(min_length=1, max_length=2_000_000)
    language: Literal["python", "other"] = "python"


class FloatFinding(CalcRecord):
    line: int
    text: str
    reason: str


class FloatScanOutput(CalcOutput):
    float_equality_comparisons: int
    findings: list[FloatFinding]
    """Capped at 200."""
    tolerant_comparisons: int
    """Uses of isclose, approx or allclose: comparisons already done with a tolerance."""
    parsed: bool


def _floaty(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, float):
        return "float literal"
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Div):
            return "result of a division"
        for side in (node.left, node.right):
            r = _floaty(side)
            if r:
                return r
    if isinstance(node, ast.Call):
        fn = node.func
        name = (
            fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else ""
        )
        if name in {"float", "sum", "mean", "round", "sqrt", "log", "exp", "fsum"}:
            return f"result of {name}()"
    if isinstance(node, ast.Name) and _MONEYISH.search(node.id):
        return f"money or measure name {node.id!r}"
    if isinstance(node, ast.Attribute) and _MONEYISH.search(node.attr):
        return f"money or measure name {node.attr!r}"
    if isinstance(node, ast.Subscript):
        sl = node.slice
        if (
            isinstance(sl, ast.Constant)
            and isinstance(sl.value, str)
            and _MONEYISH.search(sl.value)
        ):
            return f"money or measure field {sl.value!r}"
    return None


def _trivial(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and (
        node.value is None or isinstance(node.value, (str, bool, bytes))
    )


@calc("numerics.float_comparison_scan")
def float_comparison_scan(inputs: FloatScanInput) -> FloatScanOutput:
    """Static scan for exact == / != comparisons on computed floats or money values.

    Python is parsed properly; other languages use a line-based heuristic. The code is only
    read, never run.
    """
    findings: list[FloatFinding] = []
    count = 0
    tolerant = len(re.findall(r"\b(isclose|approx|allclose|assert_allclose)\b", inputs.code))
    parsed = False
    lines = inputs.code.splitlines()
    if inputs.language == "python":
        try:
            tree = ast.parse(inputs.code)
            parsed = True
        except SyntaxError:
            tree = None
        if tree is not None:
            for node in ast.walk(tree):
                if not isinstance(node, ast.Compare):
                    continue
                operands = [node.left, *node.comparators]
                for k, op in enumerate(node.ops):
                    if not isinstance(op, (ast.Eq, ast.NotEq)):
                        continue
                    a, b = operands[k], operands[k + 1]
                    if _trivial(a) or _trivial(b):
                        continue
                    reason = _floaty(a) or _floaty(b)
                    if reason:
                        count += 1
                        if len(findings) < 200:
                            ln = getattr(node, "lineno", 0)
                            findings.append(
                                FloatFinding(
                                    line=ln,
                                    text=lines[ln - 1].strip()[:300]
                                    if 0 < ln <= len(lines)
                                    else "",
                                    reason=reason,
                                )
                            )
    if not parsed:
        pat = re.compile(r"(?<![=!<>])(==|!=)(?!=)")
        for ln, text in enumerate(lines, 1):
            if pat.search(text) and (
                re.search(r"\d\.\d", text) or _MONEYISH.search(text) or "/" in text
            ):
                if re.search(r"(==|!=)\s*(None|null|nil|['\"])", text):
                    continue
                count += 1
                if len(findings) < 200:
                    findings.append(
                        FloatFinding(line=ln, text=text.strip()[:300], reason="heuristic match")
                    )
    warnings = []
    if count:
        warnings.append(
            f"{count} exact equality tests on floating-point values; use a tolerance or "
            "integer cents."
        )
    return FloatScanOutput(
        float_equality_comparisons=count,
        findings=findings,
        tolerant_comparisons=tolerant,
        parsed=parsed,
        warnings=warnings,
    )


# --- Monte Carlo error ---------------------------------------------------------------------


class MCOptionSpec(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(gt=0, le=10)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    option_type: OptionType
    paths: int = Field(default=20_000, ge=1000, le=2_000_000)


class MCErrorInput(CalcInput):
    samples: list[float] | None = Field(
        default=None, max_length=5_000_000, description="Per-path results, if available"
    )
    estimate: float | None = None
    standard_error: float | None = Field(default=None, gt=0)
    n_paths: int | None = Field(default=None, ge=2)
    seed_estimates: list[float] | None = Field(
        default=None, min_length=2, max_length=10_000, description="The estimate under other seeds"
    )
    decision_threshold: float | None = None
    target_standard_error: float | None = Field(default=None, gt=0)
    option: MCOptionSpec | None = Field(
        default=None, description="A European option to show what variance reduction buys"
    )
    seed: int = Field(default=0, ge=0)


class VarianceReduction(CalcRecord):
    method: str
    estimate: float
    standard_error: float
    variance_ratio: float
    """Plain variance / this method's variance at the same path count."""
    paths_for_target: int | None


class MCErrorOutput(CalcOutput):
    mc_estimate: float
    mc_standard_error: float
    """Per-run standard error (or the spread across seeds when no paths are given)."""
    decision_threshold: float | None
    n_paths: int | None
    ci95: tuple[float, float]
    seed_spread_std: float | None
    distance_to_threshold_in_se: float | None
    probability_wrong_side: float | None
    """Chance the true value is on the other side of the threshold, under a normal error."""
    decision_could_flip: bool | None
    """The threshold lies inside the 95% band."""
    paths_needed_for_target: int | None
    option_exact_value: float | None
    """Black-Scholes value of the demonstration option (not of the estimate above)."""
    variance_reduction: list[VarianceReduction]


@calc("numerics.monte_carlo_error")
def monte_carlo_error(inputs: MCErrorInput) -> MCErrorOutput:
    """Standard error of a Monte Carlo estimate, whether its noise could flip a decision,
    the paths needed for a target precision, and what antithetic and control variates buy."""
    from scipy.stats import norm

    i = inputs
    n = i.n_paths
    if i.samples is not None:
        x = arr(i.samples, "samples", 2)
        est = float(x.mean())
        se = float(x.std(ddof=1) / math.sqrt(x.size))
        n = int(x.size)
    elif i.estimate is not None and i.standard_error is not None:
        est, se = i.estimate, i.standard_error
    elif i.seed_estimates is not None:
        s = arr(i.seed_estimates)
        est, se = float(s.mean()), float(s.std(ddof=1))
    else:
        raise CalcError("give samples, estimate and standard_error, or seed_estimates")
    spread = None
    if i.seed_estimates is not None:
        spread = float(np.std(i.seed_estimates, ddof=1))
        if i.samples is None and i.standard_error is None:
            n = None
    se_eff = max(se, spread or 0.0)
    z = prob = flip = None
    if i.decision_threshold is not None and se_eff > 0:
        z = abs(est - i.decision_threshold) / se_eff
        prob = float(norm.sf(z))
        flip = z < 1.96
    need = None
    if i.target_standard_error is not None and n is not None and se > 0:
        need = math.ceil(n * (se / i.target_standard_error) ** 2)
    vr: list[VarianceReduction] = []
    exact = None
    if i.option is not None:
        o = i.option
        g = rng(i.seed)
        m = o.paths // 2 * 2
        z0 = g.standard_normal(m // 2)
        zz = np.concatenate([z0, -z0])
        zp = g.standard_normal(m)
        drift = (o.rate - o.dividend_yield - 0.5 * o.vol**2) * o.time_to_expiry
        sd = o.vol * math.sqrt(o.time_to_expiry)
        disc = math.exp(-o.rate * o.time_to_expiry)
        sign = 1.0 if o.option_type == "call" else -1.0
        fwd = o.spot * math.exp((o.rate - o.dividend_yield) * o.time_to_expiry)
        exact = bsm(
            o.spot,
            o.strike,
            o.time_to_expiry,
            o.rate,
            o.rate - o.dividend_yield,
            o.vol,
            o.option_type,
        )["price"]

        def pay(zv: FloatArray) -> tuple[FloatArray, FloatArray]:
            st = o.spot * np.exp(drift + sd * zv)
            return disc * np.maximum(sign * (st - o.strike), 0.0), st

        def cv(y: FloatArray, st: FloatArray) -> FloatArray:
            c = st - fwd
            vc = float(c.var())
            b = float(np.cov(y, c)[0, 1] / vc) if vc > 0 else 0.0
            return y - b * c

        plain, st_p = pay(zp)
        anti, st_a = pay(zz)
        anti_pairs = 0.5 * (anti[: m // 2] + anti[m // 2 :])
        cvp = cv(plain, st_p)
        both = cv(anti, st_a)
        both_pairs = 0.5 * (both[: m // 2] + both[m // 2 :])
        base_var = float(plain.var(ddof=1))
        for name, y, per in (
            ("plain", plain, 1),
            ("antithetic", anti_pairs, 2),
            ("control_variate", cvp, 1),
            ("antithetic_and_control", both_pairs, 2),
        ):
            # variance per path, so methods compare at equal path counts
            var_per_path = float(y.var(ddof=1)) / per if per == 1 else float(y.var(ddof=1)) * 2
            se_m = math.sqrt(var_per_path / m)
            tgt = None
            if i.target_standard_error is not None:
                tgt = math.ceil(var_per_path / i.target_standard_error**2)
            vr.append(
                VarianceReduction(
                    method=name,
                    estimate=float(y.mean()),
                    standard_error=se_m,
                    variance_ratio=base_var / var_per_path if var_per_path > 0 else 0.0,
                    paths_for_target=tgt,
                )
            )
    warnings = []
    if flip:
        warnings.append(
            "The decision threshold is within the Monte Carlo noise: another seed could flip it."
        )
    if spread is not None and se > 0 and i.samples is not None and spread > 2 * se:
        warnings.append(
            "Estimates across seeds vary more than the reported standard error implies."
        )
    return MCErrorOutput(
        mc_estimate=est,
        mc_standard_error=se,
        decision_threshold=i.decision_threshold,
        n_paths=n,
        ci95=(est - 1.96 * se_eff, est + 1.96 * se_eff),
        seed_spread_std=spread,
        distance_to_threshold_in_se=finite(z),
        probability_wrong_side=prob,
        decision_could_flip=flip,
        paths_needed_for_target=need,
        option_exact_value=exact,
        variance_reduction=vr,
        warnings=warnings,
    )
