# pyright: reportArgumentType=false, reportAttributeAccessIssue=false, reportCallIssue=false
"""Numerical checks on option models: tree convergence, explicit finite-difference stability,
finite-difference Greeks, no-arbitrage bounds, implied densities and Taylor approximations.

References: Hull, chapters 13 and 21; Wilmott, *Paul Wilmott on Quantitative Finance*
(explicit scheme stability); Breeden and Litzenberger (1978); Glasserman (2003), chapter 7,
for finite-difference Greeks and common random numbers.
"""

from __future__ import annotations

import itertools
import math
from typing import Literal

import numpy as np
from pydantic import Field, model_validator

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import rng
from questionme.calc.numerics import european_bounds
from questionme.calc.options import (
    CashDividend,
    Leg,
    OptionType,
    _crr,
    _position_greeks,
    bsm,
    position_pnl,
)


class _OptionTerms(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(gt=0, le=10)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    option_type: OptionType


# --- tree convergence --------------------------------------------------------------------


class TreeConvergenceInput(_OptionTerms):
    american: bool = True
    dividends: list[CashDividend] = Field(default_factory=list, max_length=200)
    step_counts: list[int] = Field(
        default_factory=lambda: [25, 50, 100, 200, 400, 800, 1600], min_length=2, max_length=20
    )
    tick_size: float = Field(default=0.01, gt=0)
    steps_in_use: int | None = Field(default=None, ge=2, le=5000)


class TreeRow(CalcRecord):
    steps: int
    price: float
    change_from_previous: float | None
    error_vs_reference: float


class TreeConvergenceOutput(CalcOutput):
    table: list[TreeRow]
    reference_price: float
    """Black-Scholes for European options; otherwise the average of the two finest trees
    (odd/even averaging damps the tree's oscillation)."""
    tolerance: float
    """Half the tick size."""
    smallest_steps_within_tolerance: int | None
    """Smallest step count from which every finer tree stays within half a tick."""
    steps_in_use: int | None
    price_change_on_doubling: float | None
    """|price at 2N - price at N| for the step count in use."""
    oscillates: bool


@calc("options.tree_convergence")
def tree_convergence(inputs: TreeConvergenceInput) -> TreeConvergenceOutput:
    """Convergence table for a binomial (CRR) price as the step count grows, and the smallest
    step count that holds the price within half a tick."""
    i = inputs
    steps = sorted(set(i.step_counts))
    if steps[0] < 2:
        raise CalcError("step counts must be at least 2")
    if steps[-1] > 5000:
        raise CalcError("step counts above 5000 are not supported")

    def price(n: int) -> float:
        return _crr(
            i.spot,
            i.strike,
            i.time_to_expiry,
            i.rate,
            i.dividend_yield,
            i.vol,
            i.option_type,
            n,
            i.dividends,
            i.american,
        )[0]

    prices = [price(n) for n in steps]
    if not i.american and not i.dividends:
        ref = bsm(
            i.spot,
            i.strike,
            i.time_to_expiry,
            i.rate,
            i.rate - i.dividend_yield,
            i.vol,
            i.option_type,
        )["price"]
    else:
        last = steps[-1]
        ref = 0.5 * (price(last) + price(last + 1))
    tol = i.tick_size / 2
    rows = []
    for k, (n, p) in enumerate(zip(steps, prices, strict=True)):
        rows.append(
            TreeRow(
                steps=n,
                price=p,
                change_from_previous=None if k == 0 else p - prices[k - 1],
                error_vs_reference=p - ref,
            )
        )
    smallest = None
    for k in range(len(steps)):
        if all(abs(r.error_vs_reference) <= tol for r in rows[k:]):
            smallest = steps[k]
            break
    doubling = None
    if i.steps_in_use is not None:
        if 2 * i.steps_in_use > 5000:
            raise CalcError("steps_in_use x 2 must be at most 5000")
        doubling = abs(price(2 * i.steps_in_use) - price(i.steps_in_use))
    changes = [r.change_from_previous for r in rows[1:] if r.change_from_previous is not None]
    osc = any(a * b < 0 for a, b in itertools.pairwise(changes))
    warnings = []
    if smallest is None:
        warnings.append("No step count in the table holds the price within half a tick.")
    if doubling is not None and doubling > tol:
        warnings.append(
            f"Doubling the steps in use moves the price by {doubling:.4g}, more than half a tick."
        )
    return TreeConvergenceOutput(
        table=rows,
        reference_price=ref,
        tolerance=tol,
        smallest_steps_within_tolerance=smallest,
        steps_in_use=i.steps_in_use,
        price_change_on_doubling=doubling,
        oscillates=osc,
        warnings=warnings,
    )


# --- explicit finite-difference stability -------------------------------------------------


class FDStabilityInput(_OptionTerms):
    s_max_multiple: float = Field(default=3.0, gt=1, le=20, description="Grid top / strike")
    space_steps: int = Field(ge=10, le=5000)
    time_steps: int = Field(ge=1, le=500_000)
    run: bool = Field(default=True, description="Also run the scheme and compare with BS")


class FDStabilityOutput(CalcOutput):
    dt_used: float
    dt_max_stable: float
    """Largest time step with non-negative explicit weights: 1 / (vol^2 I^2 + r)."""
    explicit_scheme_unstable: bool
    min_time_steps_needed: int
    fd_price: float | None
    """Price at the spot from the explicit scheme (None if it blew up)."""
    bs_price: float
    error: float | None
    blew_up: bool | None


@calc("options.fd_stability_check")
def fd_stability_check(inputs: FDStabilityInput) -> FDStabilityOutput:
    """Stability condition for an explicit finite-difference grid on the Black-Scholes PDE,
    and (optionally) what the scheme prices against the closed form (European, no early
    exercise)."""
    i = inputs
    if i.space_steps * i.time_steps > 50_000_000:
        raise CalcError("grid too large to run: space_steps x time_steps over 50 million")
    n, m = i.space_steps, i.time_steps
    dt = i.time_to_expiry / m
    r, q, v = i.rate, i.dividend_yield, i.vol
    dt_max = 1.0 / (v * v * n * n + max(r, 0.0))
    unstable = dt > dt_max * (1 + 1e-12)
    need = math.ceil(i.time_to_expiry / dt_max)
    bs = bsm(i.spot, i.strike, i.time_to_expiry, r, r - q, v, i.option_type)["price"]
    fd = err = None
    blew = None
    if i.run:
        s_max = i.s_max_multiple * max(i.strike, i.spot)
        ds = s_max / n
        j = np.arange(n + 1, dtype=float)
        s = j * ds
        sign = 1.0 if i.option_type == "call" else -1.0
        val = np.maximum(sign * (s - i.strike), 0.0)
        a = 0.5 * dt * (v * v * j * j - (r - q) * j)
        b = 1 - dt * (v * v * j * j + r)
        c = 0.5 * dt * (v * v * j * j + (r - q) * j)
        cap = 1e6 * max(i.strike, i.spot)
        blew = False
        with np.errstate(all="ignore"):
            for step in range(1, m + 1):
                tau = step * dt
                new = np.empty_like(val)
                new[1:-1] = a[1:-1] * val[:-2] + b[1:-1] * val[1:-1] + c[1:-1] * val[2:]
                if i.option_type == "call":
                    new[0] = 0.0
                    new[-1] = s_max * math.exp(-q * tau) - i.strike * math.exp(-r * tau)
                else:
                    new[0] = i.strike * math.exp(-r * tau)
                    new[-1] = 0.0
                val = new
                if not np.all(np.isfinite(val)) or np.abs(val).max() > cap:
                    blew = True
                    break
        if not blew:
            fd = float(np.interp(i.spot, s, val))
            err = fd - bs
    warnings = []
    if unstable:
        warnings.append(
            f"The time step is {dt / dt_max:.2g}x the stable limit: errors grow each step. "
            f"Use at least {need} time steps, or an implicit or Crank-Nicolson scheme."
        )
    return FDStabilityOutput(
        dt_used=dt,
        dt_max_stable=dt_max,
        explicit_scheme_unstable=unstable,
        min_time_steps_needed=need,
        fd_price=finite(fd),
        bs_price=bs,
        error=finite(err),
        blew_up=blew,
        warnings=warnings,
    )


# --- finite-difference Greeks -------------------------------------------------------------


class FDGreeksInput(_OptionTerms):
    greek: Literal["delta", "gamma", "vega"] = "delta"
    relative_bumps: list[float] = Field(
        default_factory=lambda: [1e-1, 1e-2, 1e-3, 1e-4], min_length=1, max_length=20
    )
    method: Literal["closed_form", "monte_carlo"] = "closed_form"
    paths: int = Field(default=100_000, ge=1000, le=2_000_000)
    common_random_numbers: bool = True
    seed: int = Field(default=0, ge=0)


class FDGreekRow(CalcRecord):
    relative_bump: float
    estimate: float
    abs_error: float
    rel_error: float | None


class FDGreeksOutput(CalcOutput):
    analytic: float
    rows: list[FDGreekRow]
    best_bump: float
    greek_bump_spread: float | None
    """(max - min) / |analytic| across bumps of 1e-2, 1e-3 and 1e-4 that were run."""
    same_random_numbers: bool
    """True for closed forms; for Monte Carlo, whether bumped runs reused the base draws."""


@calc("options.finite_difference_greeks")
def finite_difference_greeks(inputs: FDGreeksInput) -> FDGreeksOutput:
    """Central finite-difference Greeks at several bump sizes against the analytic Greek.

    Too large a bump adds truncation error; too small amplifies rounding or, for Monte
    Carlo with fresh random numbers, simulation noise.
    """
    i = inputs
    carry = i.rate - i.dividend_yield
    g = bsm(i.spot, i.strike, i.time_to_expiry, i.rate, carry, i.vol, i.option_type)
    analytic = g[i.greek]
    sign = 1.0 if i.option_type == "call" else -1.0
    base_z = rng(i.seed).standard_normal(i.paths) if i.method == "monte_carlo" else None
    counter = [i.seed]

    def price(s: float, vol: float) -> float:
        if i.method == "closed_form":
            return bsm(s, i.strike, i.time_to_expiry, i.rate, carry, vol, i.option_type)["price"]
        if i.common_random_numbers and base_z is not None:
            z = base_z
        else:
            counter[0] += 1
            z = rng(counter[0]).standard_normal(i.paths)
        t = i.time_to_expiry
        st = s * np.exp((carry - 0.5 * vol * vol) * t + vol * math.sqrt(t) * z)
        return float(math.exp(-i.rate * t) * np.maximum(sign * (st - i.strike), 0.0).mean())

    rows = []
    for h in i.relative_bumps:
        if not 0 < h < 1:
            raise CalcError("relative bumps must be between 0 and 1")
        if i.greek in ("delta", "gamma"):
            d = i.spot * h
            up, mid, dn = price(i.spot + d, i.vol), price(i.spot, i.vol), price(i.spot - d, i.vol)
            est = (up - dn) / (2 * d) if i.greek == "delta" else (up - 2 * mid + dn) / (d * d)
        else:
            d = i.vol * h
            est = (price(i.spot, i.vol + d) - price(i.spot, i.vol - d)) / (2 * d)
        err = abs(est - analytic)
        rows.append(
            FDGreekRow(
                relative_bump=h,
                estimate=est,
                abs_error=err,
                rel_error=err / abs(analytic) if analytic else None,
            )
        )
    best = min(rows, key=lambda r: r.abs_error)
    spread_rows = [
        r.estimate
        for r in rows
        if any(math.isclose(r.relative_bump, b) for b in (1e-2, 1e-3, 1e-4))
    ]
    spread = None
    if len(spread_rows) >= 2 and analytic:
        spread = (max(spread_rows) - min(spread_rows)) / abs(analytic)
    warnings = []
    if spread is not None and spread > 0.05:
        warnings.append(
            f"The Greek moves by {spread:.0%} across bump sizes: the choice of bump drives it."
        )
    if i.method == "monte_carlo" and not i.common_random_numbers:
        warnings.append(
            "Bumped prices use fresh random numbers: simulation noise is divided by the bump."
        )
    return FDGreeksOutput(
        analytic=analytic,
        rows=rows,
        best_bump=best.relative_bump,
        greek_bump_spread=spread,
        same_random_numbers=i.method == "closed_form" or i.common_random_numbers,
        warnings=warnings,
    )


# --- no-arbitrage bounds ------------------------------------------------------------------


class BoundQuote(CalcInput):
    option_type: OptionType
    style: Literal["european", "american"] = "european"
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    price: float = Field(ge=0)


class NoArbInput(CalcInput):
    quotes: list[BoundQuote] = Field(min_length=1, max_length=100_000)
    tolerance: float = Field(default=1e-6, ge=0, description="Absolute slack in price units")


class BoundRow(CalcRecord):
    index: int
    lower_bound: float
    upper_bound: float
    violation: Literal["below_lower", "above_upper"]
    gap: float


class CrossViolation(CalcRecord):
    kind: Literal["vertical", "butterfly", "calendar"]
    indices: list[int]
    detail: str


class NoArbOutput(CalcOutput):
    inputs_outside_bounds: int
    bound_violations: list[BoundRow]
    vertical_violations: int
    butterfly_violations: int
    calendar_violations: int
    cross_violations: list[CrossViolation]
    """Capped at 500."""


@calc("options.no_arbitrage_bounds")
def no_arbitrage_bounds(inputs: NoArbInput) -> NoArbOutput:
    """Check option prices against no-arbitrage bounds, and across strikes and expiries
    (vertical spreads, butterflies, calendars)."""
    tol = inputs.tolerance
    rows: list[BoundRow] = []
    for k, q in enumerate(inputs.quotes):
        lo, hi = european_bounds(
            q.option_type, q.spot, q.strike, q.time_to_expiry, q.rate, q.dividend_yield
        )
        if q.style == "american":
            intrinsic = max((1 if q.option_type == "call" else -1) * (q.spot - q.strike), 0.0)
            lo = max(lo, intrinsic)
            hi = q.spot if q.option_type == "call" else q.strike
        if q.price < lo - tol:
            rows.append(
                BoundRow(
                    index=k,
                    lower_bound=lo,
                    upper_bound=hi,
                    violation="below_lower",
                    gap=lo - q.price,
                )
            )
        elif q.price > hi + tol:
            rows.append(
                BoundRow(
                    index=k,
                    lower_bound=lo,
                    upper_bound=hi,
                    violation="above_upper",
                    gap=q.price - hi,
                )
            )
    cross: list[CrossViolation] = []
    counts = {"vertical": 0, "butterfly": 0, "calendar": 0}

    def add(kind: str, idx: list[int], detail: str) -> None:
        counts[kind] += 1
        if len(cross) < 500:
            cross.append(CrossViolation(kind=kind, indices=idx, detail=detail))  # type: ignore[arg-type]

    groups: dict[tuple, list[int]] = {}
    for k, q in enumerate(inputs.quotes):
        groups.setdefault((q.option_type, q.style, round(q.time_to_expiry, 10), q.spot), []).append(
            k
        )
    for (kind, style, t, _s), idx in groups.items():
        idx = sorted(idx, key=lambda j: inputs.quotes[j].strike)
        qs = [inputs.quotes[j] for j in idx]
        disc = math.exp(-qs[0].rate * t)
        if style == "american":
            # Early exercise can pay K2 - K1 today, so the spread bound is not discounted.
            disc = max(disc, 1.0)
        for a in range(len(qs) - 1):
            k1, k2 = qs[a].strike, qs[a + 1].strike
            if k2 <= k1:
                continue
            dp = qs[a + 1].price - qs[a].price
            if kind == "call" and (dp > tol or dp < -disc * (k2 - k1) - tol):
                add("vertical", [idx[a], idx[a + 1]], f"call spread {k1:g}/{k2:g} worth {-dp:.4g}")
            if kind == "put" and (dp < -tol or dp > disc * (k2 - k1) + tol):
                add("vertical", [idx[a], idx[a + 1]], f"put spread {k1:g}/{k2:g} worth {dp:.4g}")
        for a in range(len(qs) - 2):
            k1, k2, k3 = qs[a].strike, qs[a + 1].strike, qs[a + 2].strike
            if not k1 < k2 < k3:
                continue
            w = (k3 - k2) / (k3 - k1)
            fly = w * qs[a].price + (1 - w) * qs[a + 2].price - qs[a + 1].price
            if fly < -tol:
                add(
                    "butterfly",
                    [idx[a], idx[a + 1], idx[a + 2]],
                    f"butterfly {k1:g}/{k2:g}/{k3:g} worth {fly:.4g} (< 0)",
                )
    by_strike: dict[tuple, list[int]] = {}
    for k, q in enumerate(inputs.quotes):
        by_strike.setdefault((q.option_type, q.style, q.strike, q.spot), []).append(k)
    for (kind, style, _k, _s), idx in by_strike.items():
        idx = sorted(idx, key=lambda j: inputs.quotes[j].time_to_expiry)
        for a in range(len(idx) - 1):
            q1, q2 = inputs.quotes[idx[a]], inputs.quotes[idx[a + 1]]
            if q2.time_to_expiry <= q1.time_to_expiry:
                continue
            # Longer-dated American options, and European calls without dividends at r >= 0,
            # are worth at least the shorter-dated ones.
            applies = style == "american" or (
                kind == "call" and q1.dividend_yield <= 0 and q1.rate >= 0
            )
            if applies and q2.price < q1.price - tol:
                add(
                    "calendar",
                    [idx[a], idx[a + 1]],
                    f"{kind} {q1.strike:g}: longer expiry cheaper by {q1.price - q2.price:.4g}",
                )
    warnings = []
    if rows:
        warnings.append(f"{len(rows)} quotes break their no-arbitrage bounds.")
    if counts["butterfly"]:
        warnings.append("Butterfly arbitrage: the implied density goes negative there.")
    return NoArbOutput(
        inputs_outside_bounds=len(rows),
        bound_violations=rows[:500],
        vertical_violations=counts["vertical"],
        butterfly_violations=counts["butterfly"],
        calendar_violations=counts["calendar"],
        cross_violations=cross,
        warnings=warnings,
    )


# --- implied density -----------------------------------------------------------------------


class ImpliedDensityInput(CalcInput):
    strikes: list[float] = Field(min_length=4, max_length=10_000)
    call_prices: list[float] = Field(min_length=4, max_length=10_000)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)

    @model_validator(mode="after")
    def _ok(self) -> ImpliedDensityInput:
        if len(self.strikes) != len(self.call_prices):
            raise ValueError("strikes and call_prices must be the same length")
        return self


class DensityPoint(CalcRecord):
    strike: float
    density: float


class ImpliedDensityOutput(CalcOutput):
    points: list[DensityPoint]
    density_integral: float
    """Total probability of the implied distribution: the interior mass plus both tail
    masses, each tail counted only when it is not negative. It is 1 for quotes that respect
    the vertical-spread bounds, and moves away from 1 when a tail comes out negative. Mass
    outside the quoted strikes is not missing: the outer slopes price it."""
    interior_mass: float
    """Probability mass between the first and last slope midpoints (the strikes' grid):
    what a density read only on the quoted strikes integrates to."""
    prob_below_range: float
    prob_above_range: float
    total_probability: float
    """Interior mass plus both tails with their signs. Always 1 up to rounding, because the
    tails are defined as what the interior leaves; use ``density_integral`` to test."""
    min_density_ratio: float
    negative_density_strikes: list[float]
    butterfly_violations: int


@calc("options.implied_density")
def implied_density(inputs: ImpliedDensityInput) -> ImpliedDensityOutput:
    """Risk-neutral density from call prices by Breeden-Litzenberger: e^{rT} d2C/dK2.

    Negative density means butterfly arbitrage in the quotes.
    """
    k = np.asarray(inputs.strikes, float)
    c = np.asarray(inputs.call_prices, float)
    order = np.argsort(k)
    k, c = k[order], c[order]
    if np.any(np.diff(k) <= 0):
        raise CalcError("strikes must be distinct")
    g = math.exp(inputs.rate * inputs.time_to_expiry)
    # slopes on each interval and second derivative at interior strikes (non-uniform grid)
    slope = np.diff(c) / np.diff(k)
    mid = 0.5 * (k[:-1] + k[1:])
    d2 = np.diff(slope) / np.diff(mid)
    dens = g * d2
    pts = [
        DensityPoint(strike=float(x), density=float(f)) for x, f in zip(k[1:-1], dens, strict=True)
    ]
    # mass between the first and last slope midpoints = e^{rT} (slope_last - slope_first)
    interior = float(g * (slope[-1] - slope[0]))
    below = float(1 + g * slope[0])
    above = float(-g * slope[-1])
    peak = float(dens.max())
    negs = [float(x) for x, f in zip(k[1:-1], dens, strict=True) if f < -1e-12 * max(peak, 1e-12)]
    warnings = []
    if negs:
        warnings.append(
            f"The density is negative at {len(negs)} strikes: butterfly arbitrage in the quotes."
        )
    total = interior + below + above
    mass = interior + max(below, 0.0) + max(above, 0.0)
    if below + above > 0.05:
        warnings.append(
            f"{below + above:.0%} of the probability lies outside the quoted strikes: a density "
            "read only on these strikes integrates to "
            f"{interior:.3f}, and probabilities from it miss the tails."
        )
    if below < -1e-9 or above < -1e-9:
        warnings.append(
            "A tail probability is negative: call prices break the vertical-spread bound."
        )
    return ImpliedDensityOutput(
        points=pts,
        density_integral=mass,
        interior_mass=interior,
        prob_below_range=below,
        prob_above_range=above,
        total_probability=total,
        min_density_ratio=float(dens.min() / peak) if peak > 0 else -1.0,
        negative_density_strikes=negs,
        butterfly_violations=len(negs),
        warnings=warnings,
    )


# --- Taylor approximation vs full revaluation ---------------------------------------------


class TaylorInput(CalcInput):
    legs: list[Leg] = Field(min_length=1, max_length=50)
    spot: float = Field(gt=0)
    rate: float = Field(default=0.0, ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    moves: list[float] = Field(
        default_factory=lambda: [-0.2, -0.1, -0.05, 0.05, 0.1, 0.2],
        min_length=1,
        max_length=200,
        description="Relative spot moves",
    )


class TaylorRow(CalcRecord):
    move: float
    delta_estimate: float
    delta_gamma_estimate: float
    full_revaluation: float
    first_order_error_share: float | None
    second_order_error_share: float | None


class TaylorOutput(CalcOutput):
    rows: list[TaylorRow]
    approximation_error_share: float | None
    """First-order error as a share of full revaluation at the largest move."""
    second_order_error_share: float | None


@calc("options.taylor_vs_full_reval")
def taylor_vs_full_reval(inputs: TaylorInput) -> TaylorOutput:
    """Delta and delta-gamma estimates of a position's P/L against full repricing, per move."""
    i = inputs
    for leg in i.legs:
        if leg.kind != "stock" and leg.vol is None:
            raise CalcError("option legs need a vol")
    g = _position_greeks(i.legs, i.spot, i.rate, i.dividend_yield)
    base = position_pnl(i.legs, i.spot, 0.0, i.rate, i.dividend_yield)
    rows = []
    for m in i.moves:
        if m <= -1:
            raise CalcError("moves must be above -100%")
        ds = i.spot * m
        first = g.delta_shares * ds
        second = first + 0.5 * g.gamma_shares * ds * ds
        full = position_pnl(i.legs, i.spot + ds, 0.0, i.rate, i.dividend_yield) - base
        rows.append(
            TaylorRow(
                move=m,
                delta_estimate=first,
                delta_gamma_estimate=second,
                full_revaluation=full,
                first_order_error_share=abs(first - full) / abs(full)
                if abs(full) > 1e-12
                else None,
                second_order_error_share=abs(second - full) / abs(full)
                if abs(full) > 1e-12
                else None,
            )
        )
    big = max(rows, key=lambda r: abs(r.move))
    warnings = []
    if (big.first_order_error_share or 0) > 0.1:
        warnings.append(
            f"At a {big.move:+.0%} move the delta estimate is off by "
            f"{big.first_order_error_share:.0%} of the true P/L."
        )
    return TaylorOutput(
        rows=rows,
        approximation_error_share=big.first_order_error_share,
        second_order_error_share=big.second_order_error_share,
        warnings=warnings,
    )
