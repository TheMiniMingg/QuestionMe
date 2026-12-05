"""Curve risk, callable bonds, carry, bond funds, credit and capital structure.

Calculations behind the fixed income pack (domain 15). Rates use continuously compounded
zero rates unless a field says otherwise; cash-flow schedules start today with no day
counts, and every price here is a full price (it includes accrued interest).

References: Tuckman and Serrat, *Fixed Income Securities* (key rates, carry and roll-down);
Ho (1992) for key rate durations; Ho and Lee (1986) and Hull, *Options, Futures, and Other
Derivatives*, for the short-rate tree; Merton (1974) and Hull for credit; Fabozzi, *Bond
Markets, Analysis, and Strategies*.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Sequence
from typing import Literal

import numpy as np
from pydantic import Field, model_validator
from scipy import optimize
from scipy.stats import norm

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite

# --------------------------------------------------------------------------------------
# Shared curve and bond helpers
# --------------------------------------------------------------------------------------


class ZeroCurve(CalcInput):
    """Continuously compounded zero rates at increasing tenors (years)."""

    tenors: list[float] = Field(min_length=1, max_length=200)
    zero_rates: list[float] = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def _check(self) -> ZeroCurve:
        if len(self.tenors) != len(self.zero_rates):
            raise ValueError("tenors and zero_rates must be the same length")
        if any(t <= 0 for t in self.tenors) or any(
            b <= a for a, b in zip(self.tenors, self.tenors[1:], strict=False)
        ):
            raise ValueError("tenors must be positive and strictly increasing")
        if any(not -0.5 < r < 1.0 for r in self.zero_rates):
            raise ValueError("zero rates must be between -50% and 100%")
        return self


Shift = Callable[[float], float]


def _zero(curve: ZeroCurve, t: float, shift: Shift | None = None) -> float:
    """Linearly interpolated zero rate, flat beyond the ends, plus an optional shift."""
    z = float(np.interp(t, curve.tenors, curve.zero_rates))
    return z + (shift(t) if shift else 0.0)


def _df(curve: ZeroCurve, t: float, shift: Shift | None = None) -> float:
    return math.exp(-_zero(curve, t, shift) * t) if t > 0 else 1.0


class BondTerms(CalcInput):
    coupon_rate: float = Field(ge=0, le=1, description="Annual coupon rate")
    years_to_maturity: float = Field(gt=0, le=100)
    frequency: int = Field(default=2, ge=1, le=12, description="Coupons per year")
    face: float = Field(default=100, gt=0)


def _cash_flows(b: BondTerms) -> list[tuple[float, float]]:
    n = math.ceil(b.years_to_maturity * b.frequency - 1e-9)
    first = b.years_to_maturity - (n - 1) / b.frequency
    c = b.face * b.coupon_rate / b.frequency
    return [(first + k / b.frequency, c + (b.face if k == n - 1 else 0.0)) for k in range(n)]


def _pv(cfs: Sequence[tuple[float, float]], curve: ZeroCurve, shift: Shift | None = None) -> float:
    return sum(cf * _df(curve, t, shift) for t, cf in cfs)


def _parallel(bp: float) -> Shift:
    return lambda _t: bp / 10_000


def _piecewise(points: Sequence[float], values_bp: Sequence[float]) -> Shift:
    """Shift interpolated linearly between key tenors, flat beyond the ends (in bp)."""
    return lambda t: float(np.interp(t, points, values_bp)) / 10_000


# --------------------------------------------------------------------------------------
# Key rate durations and curve-shift scenarios
# --------------------------------------------------------------------------------------


class CurvePosition(BondTerms):
    name: str = Field(default="", max_length=100)
    quantity: float = Field(
        description="Face amount held, in units of face (negative for a short position)"
    )


class KeyRateInput(CalcInput):
    curve: ZeroCurve
    positions: list[CurvePosition] = Field(min_length=1, max_length=500)
    key_tenors: list[float] = Field(
        default_factory=lambda: [2.0, 5.0, 10.0, 30.0], min_length=2, max_length=30
    )
    twist_bp: float = Field(
        default=100, gt=0, le=1000, description="Size of the steepener, flattener and butterfly"
    )

    @model_validator(mode="after")
    def _check(self) -> KeyRateInput:
        k = self.key_tenors
        if any(t <= 0 for t in k) or any(b <= a for a, b in itertools.pairwise(k)):
            raise ValueError("key_tenors must be positive and strictly increasing")
        return self


class KeyRate(CalcRecord):
    tenor: float
    key_rate_duration: float
    """Percentage value change for a 1 point fall at this key rate (bumped triangularly)."""
    key_rate_dv01: float
    """Value change for a 1bp fall at this key rate."""


class Scenario(CalcRecord):
    name: str
    pnl: float


class KeyRateOutput(CalcOutput):
    value: float
    parallel_duration: float
    """Effective duration for a parallel shift: equals the sum of the key rate durations."""
    dv01: float
    key_rates: list[KeyRate]
    scenarios: list[Scenario]
    """P&L under a 100bp parallel rise and fall and twists of size twist_bp."""
    gross_parallel_loss: float
    """Sum over positions of each one's loss from a 100bp parallel move in its losing
    direction: the scale of rate risk before any offsetting."""
    worst_twist_name: str
    worst_twist_pnl: float
    worst_twist_loss_share: float | None
    """Worst twist loss as a share of the gross parallel loss (0 if no twist loses)."""


@calc("rates.key_rate_durations")
def key_rate_durations(inputs: KeyRateInput) -> KeyRateOutput:
    """Key rate durations and P&L under parallel, steepener, flattener and butterfly moves.

    Each key rate is bumped with a triangular shift (1 at its tenor, falling to 0 at the
    neighbouring keys, flat beyond the first and last), so the key rate durations add up to
    the parallel duration.
    """
    i = inputs
    keys = i.key_tenors
    legs = [(p, _cash_flows(p)) for p in i.positions]

    def book(shift: Shift | None = None) -> float:
        return sum(p.quantity / p.face * _pv(cfs, i.curve, shift) for p, cfs in legs)

    v0 = book()
    if abs(v0) < 1e-12:
        raise CalcError("the book's value is zero; durations are undefined")
    h = 1.0  # bp
    up, dn = book(_parallel(h)), book(_parallel(-h))
    dur = (dn - up) / (2 * v0 * h / 10_000)
    dv01 = (dn - up) / 2
    krs = []
    for j, tenor in enumerate(keys):
        tri = [0.0] * len(keys)
        tri[j] = h
        kup = book(_piecewise(keys, tri))
        kdn = book(_piecewise(keys, [-x for x in tri]))
        krs.append(
            KeyRate(
                tenor=tenor,
                key_rate_duration=(kdn - kup) / (2 * v0 * h / 10_000),
                key_rate_dv01=(kdn - kup) / 2,
            )
        )
    half = i.twist_bp / 2
    n = len(keys)
    steep = [-half + i.twist_bp * j / (n - 1) for j in range(n)]
    fly = [half if j in (0, n - 1) else -half for j in range(n)]
    shifts: dict[str, Shift] = {
        "parallel_up_100": _parallel(100),
        "parallel_down_100": _parallel(-100),
        "steepener": _piecewise(keys, steep),
        "flattener": _piecewise(keys, [-x for x in steep]),
        "butterfly": _piecewise(keys, fly),
    }
    scen = [Scenario(name=k, pnl=book(s) - v0) for k, s in shifts.items()]
    gross = 0.0
    for p, cfs in legs:
        base = p.quantity / p.face * _pv(cfs, i.curve)
        d_up = p.quantity / p.face * _pv(cfs, i.curve, _parallel(100)) - base
        d_dn = p.quantity / p.face * _pv(cfs, i.curve, _parallel(-100)) - base
        gross += max(0.0, -min(d_up, d_dn))
    twists = [s for s in scen if s.name in ("steepener", "flattener", "butterfly")]
    worst = min(twists, key=lambda s: s.pnl)
    loss = max(0.0, -worst.pnl)
    share = loss / gross if gross > 0 else None
    warnings = []
    if share is not None and share > 0.5:
        warnings.append(
            f"The worst twist ({worst.name}) loses {share:.0%} of the gross parallel loss: "
            "duration alone understates this book's curve risk."
        )
    return KeyRateOutput(
        value=v0,
        parallel_duration=dur,
        dv01=dv01,
        key_rates=krs,
        scenarios=scen,
        gross_parallel_loss=gross,
        worst_twist_name=worst.name,
        worst_twist_pnl=worst.pnl,
        worst_twist_loss_share=share,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Callable bonds in a Ho-Lee short-rate tree
# --------------------------------------------------------------------------------------


class CallableInput(BondTerms):
    curve: ZeroCurve
    rate_vol: float = Field(
        default=0.01, gt=0, le=0.1, description="Normal (absolute) short-rate volatility per year"
    )
    call_price: float | None = Field(
        default=None, gt=0, description="Price the issuer can call at; none for a straight bond"
    )
    first_call_years: float = Field(default=0, ge=0, description="Callable on coupon dates from")
    steps_per_coupon: int = Field(default=6, ge=1, le=50)
    shift_bp: float = Field(default=25, gt=0, le=200, description="Curve shift for effective risk")


class CallableOutput(CalcOutput):
    price: float
    straight_price: float
    option_value: float
    """Value of the issuer's call: straight price minus callable price."""
    effective_duration: float
    effective_convexity: float
    straight_effective_duration: float
    straight_effective_convexity: float
    has_embedded_option: bool
    duration_shortening: float
    """Straight minus callable effective duration, in years."""


def _ho_lee_price(i: CallableInput, shift: float, callable_: bool) -> float:
    f = i.frequency
    m = i.steps_per_coupon
    dt = 1.0 / (f * m)
    cfs = _cash_flows(i)
    first = cfs[0][0]
    # Put the first coupon on a whole step: the schedule starts at first - k/f.
    n_steps = round(i.years_to_maturity / dt)
    if n_steps < 1 or n_steps > 20_000:
        raise CalcError("maturity and steps give too few or too many tree steps")
    coupon_step = {round(t / dt): cf for t, cf in cfs}
    if abs(round(first / dt) * dt - first) > 1e-6:
        raise CalcError("the first coupon must fall on a tree step; adjust steps_per_coupon")
    sig = i.rate_vol * math.sqrt(dt)
    sh = shift / 10_000
    # Forward induction: calibrate theta at each step to the shifted zero curve.
    q = np.array([1.0])
    rates: list[np.ndarray] = []
    for k in range(n_steps):
        j = np.arange(k + 1)
        dev = sig * (2 * j - k)
        target = math.exp(-(_zero(i.curve, (k + 1) * dt) + sh) * (k + 1) * dt)
        s = float(np.sum(q * np.exp(-dev * dt)))
        theta = -math.log(target / s) / dt
        r = theta + dev
        rates.append(r)
        disc = q * np.exp(-r * dt)
        nq = np.zeros(k + 2)
        nq[:-1] += 0.5 * disc
        nq[1:] += 0.5 * disc
        q = nq
    v = np.full(n_steps + 1, coupon_step.get(n_steps, 0.0))
    for k in range(n_steps - 1, -1, -1):
        v = 0.5 * (v[:-1] + v[1:]) * np.exp(-rates[k] * dt)
        t = k * dt
        cpn = coupon_step.get(k, 0.0)
        if (
            callable_
            and i.call_price is not None
            and k in coupon_step
            and k > 0
            and t >= i.first_call_years - 1e-9
        ):
            v = np.minimum(v, i.call_price)
        if k > 0:
            v = v + cpn
    return float(v[0])


@calc("rates.callable_bond")
def callable_bond(inputs: CallableInput) -> CallableOutput:
    """Callable bond price, call value, and effective duration and convexity (Ho-Lee tree).

    The tree is calibrated to the zero curve at every step, so with no call it reprices the
    straight bond exactly. Effective measures come from shifting the curve up and down by
    ``shift_bp`` and recalibrating. The issuer calls on coupon dates (after the coupon) when
    the bond is worth more than the call price.
    """
    i = inputs
    dy = i.shift_bp / 10_000
    is_callable = i.call_price is not None

    def measures(callable_: bool) -> tuple[float, float, float]:
        p0 = _ho_lee_price(i, 0.0, callable_)
        pu = _ho_lee_price(i, i.shift_bp, callable_)
        pd = _ho_lee_price(i, -i.shift_bp, callable_)
        return p0, (pd - pu) / (2 * p0 * dy), (pd + pu - 2 * p0) / (p0 * dy * dy)

    sp, sd, sc = measures(False)
    cp, cd, cc = measures(True) if is_callable else (sp, sd, sc)
    warnings = []
    if is_callable and cc < 0:
        warnings.append(
            "Negative effective convexity: the call caps the price as rates fall; "
            "modified duration overstates the gain from falling rates."
        )
    return CallableOutput(
        price=cp,
        straight_price=sp,
        option_value=sp - cp,
        effective_duration=cd,
        effective_convexity=cc,
        straight_effective_duration=sd,
        straight_effective_convexity=sc,
        has_embedded_option=is_callable,
        duration_shortening=sd - cd,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Carry and roll-down
# --------------------------------------------------------------------------------------


class CarryInput(BondTerms):
    curve: ZeroCurve
    horizon_years: float = Field(gt=0, le=10)
    yield_changes_bp: list[float] | None = Field(
        default=None,
        max_length=100_000,
        description="Past changes in the bond's yield over periods as long as the horizon (bp)",
    )
    yield_vol_bp_annual: float | None = Field(
        default=None, gt=0, description="Annual standard deviation of yield changes (bp)"
    )

    @model_validator(mode="after")
    def _check(self) -> CarryInput:
        if self.horizon_years >= self.years_to_maturity:
            raise ValueError("horizon must end before the bond matures")
        return self


class CarryOutput(CalcOutput):
    price: float
    horizon_price_unchanged_curve: float
    coupons_received: float
    """Coupons paid during the horizon (not reinvested)."""
    carry_rolldown_return: float
    """Total return over the horizon if the zero curve does not move."""
    breakeven_yield_rise_bp: float
    """Parallel rise in the curve at the horizon that wipes out the return."""
    yield_move_1sd_bp: float | None
    breakeven_in_sd: float | None


@calc("rates.carry_rolldown")
def carry_rolldown(inputs: CarryInput) -> CarryOutput:
    """Carry and roll-down return over a horizon, and the rate rise that wipes it out."""
    i = inputs
    cfs = _cash_flows(i)
    p0 = _pv(cfs, i.curve)
    h = i.horizon_years
    coupons = sum(cf for t, cf in cfs if t <= h + 1e-12)
    rest = [(t - h, cf) for t, cf in cfs if t > h + 1e-12]

    def total(bp: float) -> float:
        return _pv(rest, i.curve, _parallel(bp)) + coupons - p0

    ph = _pv(rest, i.curve)
    ret = (ph + coupons - p0) / p0
    if total(0.0) <= 0:
        be = 0.0
    else:
        hi = 50.0
        while total(hi) > 0:
            hi *= 2
            if hi > 100_000:
                raise CalcError("no breakeven rate rise found")
        be = float(optimize.brentq(total, 0.0, hi, xtol=1e-9))  # pyright: ignore[reportArgumentType]
    sd = None
    if i.yield_changes_bp is not None and len(i.yield_changes_bp) >= 2:
        sd = float(np.std(i.yield_changes_bp, ddof=1))
    elif i.yield_vol_bp_annual is not None:
        sd = i.yield_vol_bp_annual * math.sqrt(h)
    warnings = []
    if sd is not None and be < sd:
        warnings.append("A one-standard-deviation rise in yields wipes out the carry.")
    return CarryOutput(
        price=p0,
        horizon_price_unchanged_curve=ph,
        coupons_received=coupons,
        carry_rolldown_return=ret,
        breakeven_yield_rise_bp=be,
        yield_move_1sd_bp=sd,
        breakeven_in_sd=finite(be / sd) if sd else None,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# A bond fund at constant duration against a bond held to maturity
# --------------------------------------------------------------------------------------


class FundInput(CalcInput):
    starting_yield: float = Field(gt=-0.05, lt=0.5, description="Continuously compounded")
    duration: float = Field(gt=0, le=40, description="Fund duration in years, held constant")
    rate_shock_bp: float = Field(ge=-1000, le=1000, description="Instant parallel move")
    horizon_years: float = Field(default=10, gt=0, le=40)
    claimed_recovery_years: float | None = Field(
        default=None, ge=0, description="When a plan says the loss is gone"
    )


class FundPoint(CalcRecord):
    years: float
    fund_value: float
    unshocked_value: float


class FundOutput(CalcOutput):
    value_after_shock: float
    """Fund value right after the shock, per 100 invested."""
    years_to_recover_value: float | None
    """Years until the fund is back to 100 (None if yields fall to zero or below)."""
    years_to_match_unshocked_path: float
    """Years until the fund catches the path it would have had without the shock."""
    months_to_recover_value: float | None
    claim_supported: bool | None
    """Whether the plan's recovery date is at or after the fund's recovery."""
    path: list[FundPoint]


@calc("rates.constant_duration_fund")
def constant_duration_fund(inputs: FundInput) -> FundOutput:
    """How a bond fund held at constant duration recovers from an instant rate shock.

    The fund is modelled as a rolling zero-coupon position at constant maturity on a flat
    curve: the shock costs exp(-D * dy), then the fund earns the new yield. It catches up
    with its unshocked path after exactly its duration; it never 'matures'.
    """
    i = inputs
    dy = i.rate_shock_bp / 10_000
    y1 = i.starting_yield + dy
    v_after = 100 * math.exp(-i.duration * dy)
    if v_after >= 100:
        rec = 0.0
    elif y1 > 0:
        rec = i.duration * dy / y1
    else:
        rec = None
    match = i.duration if dy != 0 else 0.0
    steps = 40
    path = [
        FundPoint(
            years=t,
            fund_value=v_after * math.exp(y1 * t),
            unshocked_value=100 * math.exp(i.starting_yield * t),
        )
        for t in (i.horizon_years * k / steps for k in range(steps + 1))
    ]
    claim = None
    if i.claimed_recovery_years is not None:
        claim = rec is not None and i.claimed_recovery_years >= rec - 1e-9
    warnings = []
    if claim is False:
        warnings.append("The stated recovery date comes before the fund can recover.")
    return FundOutput(
        value_after_shock=v_after,
        years_to_recover_value=rec,
        years_to_match_unshocked_path=match,
        months_to_recover_value=None if rec is None else rec * 12,
        claim_supported=claim,
        path=path,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Credit: spreads, default and recovery
# --------------------------------------------------------------------------------------


class SpreadDefaultInput(CalcInput):
    spread_bp: float = Field(gt=0, le=10_000)
    recovery: float = Field(ge=0, lt=1)
    horizon_years: float = Field(default=5, gt=0, le=50)
    historical_default_rate: float | None = Field(
        default=None, gt=0, le=1, description="Real-world cumulative default rate over the horizon"
    )
    comparison_recovery: float | None = Field(
        default=None, ge=0, lt=1, description="Historical recovery for the same seniority"
    )
    recovery_grid: list[float] = Field(default_factory=lambda: [0.0, 0.2, 0.4, 0.6], max_length=50)


class RecoveryRow(CalcRecord):
    recovery: float
    hazard_rate: float
    cumulative_default_probability: float


class SpreadDefaultOutput(CalcOutput):
    hazard_rate: float
    """Average risk-neutral hazard rate, spread / (1 - recovery)."""
    cumulative_default_probability: float
    """Risk-neutral probability of default by the horizon, 1 - exp(-hazard x T)."""
    implied_to_historical_ratio: float | None
    recovery_assumed: float
    historical_recovery_for_seniority: float | None
    loss_change_share: float | None
    """Relative change in expected loss, at a fixed real-world default probability, when the
    comparison recovery replaces the assumed one: (1 - R_c) / (1 - R) - 1."""
    by_recovery: list[RecoveryRow]


@calc("credit.spread_implied_default")
def spread_implied_default(inputs: SpreadDefaultInput) -> SpreadDefaultOutput:
    """Risk-neutral default probability implied by a credit spread and a recovery rate."""
    i = inputs
    s = i.spread_bp / 10_000

    def row(r: float) -> RecoveryRow:
        lam = s / (1 - r)
        return RecoveryRow(
            recovery=r,
            hazard_rate=lam,
            cumulative_default_probability=1 - math.exp(-lam * i.horizon_years),
        )

    main = row(i.recovery)
    ratio = (
        main.cumulative_default_probability / i.historical_default_rate
        if i.historical_default_rate
        else None
    )
    lcs = None
    if i.comparison_recovery is not None:
        lcs = (1 - i.comparison_recovery) / (1 - i.recovery) - 1
    warnings = []
    if ratio is not None and ratio > 1.5:
        warnings.append(
            "The spread-implied default probability is well above the historical rate: it "
            "includes liquidity and risk premia and is not a real-world forecast."
        )
    return SpreadDefaultOutput(
        hazard_rate=main.hazard_rate,
        cumulative_default_probability=main.cumulative_default_probability,
        implied_to_historical_ratio=ratio,
        recovery_assumed=i.recovery,
        historical_recovery_for_seniority=i.comparison_recovery,
        loss_change_share=lcs,
        by_recovery=[row(r) for r in i.recovery_grid if 0 <= r < 1],
        warnings=warnings,
    )


class MertonInput(CalcInput):
    equity_value: float = Field(gt=0)
    equity_vol: float = Field(gt=0, le=5, description="Annualised equity volatility")
    debt_face: float = Field(gt=0, description="Face value of debt due at the horizon")
    risk_free_rate: float = Field(default=0.04, ge=-0.05, le=0.5, description="Continuous")
    horizon_years: float = Field(default=1, gt=0, le=30)


class MertonOutput(CalcOutput):
    asset_value: float
    asset_vol: float
    distance_to_default: float
    """d2: standard deviations of asset value between today and the default point."""
    risk_neutral_default_probability: float
    debt_value: float
    credit_spread: float
    """Yield on the risky debt minus the risk-free rate (continuous)."""


@calc("credit.merton_model")
def merton_model(inputs: MertonInput) -> MertonOutput:
    """Merton structural model: asset value and volatility from equity, distance to default."""
    i = inputs
    T, r, D, E = i.horizon_years, i.risk_free_rate, i.debt_face, i.equity_value
    pv_d = D * math.exp(-r * T)

    def eqs(x: np.ndarray) -> list[float]:
        v, sv = float(x[0]), float(x[1])
        if v <= 0 or sv <= 0:
            return [1e6, 1e6]
        d1 = (math.log(v / D) + (r + 0.5 * sv * sv) * T) / (sv * math.sqrt(T))
        d2 = d1 - sv * math.sqrt(T)
        return [
            float((v * norm.cdf(d1) - pv_d * norm.cdf(d2) - E) / E),
            float((norm.cdf(d1) * sv * v - i.equity_vol * E) / (i.equity_vol * E)),
        ]

    v0 = E + pv_d
    sol, _info, ok, msg = optimize.fsolve(
        eqs, [v0, i.equity_vol * E / v0], full_output=True, xtol=1e-12
    )
    if ok != 1 or max(abs(x) for x in eqs(sol)) > 1e-7:
        raise CalcError(f"could not solve for asset value and volatility: {msg}")
    v, sv = float(sol[0]), float(sol[1])
    d2 = (math.log(v / D) + (r - 0.5 * sv * sv) * T) / (sv * math.sqrt(T))
    debt = v - E
    spread = -math.log(debt / D) / T - r
    warnings = []
    if d2 < 1.5:
        warnings.append("Distance to default below 1.5: the model puts default close.")
    return MertonOutput(
        asset_value=v,
        asset_vol=sv,
        distance_to_default=d2,
        risk_neutral_default_probability=float(norm.cdf(-d2)),
        debt_value=debt,
        credit_spread=spread,
        warnings=warnings,
    )


class RatingSpread(CalcInput):
    rating: str = Field(min_length=1, max_length=10)
    median_spread_bp: float = Field(gt=0)


class RatingGapInput(CalcInput):
    spread_bp: float = Field(gt=0, le=10_000)
    agency_rating: str = Field(min_length=1, max_length=10)
    rating_table: list[RatingSpread] = Field(
        min_length=2, max_length=40, description="Ratings from best to worst with median spreads"
    )

    @model_validator(mode="after")
    def _check(self) -> RatingGapInput:
        names = [r.rating for r in self.rating_table]
        if len(set(names)) != len(names):
            raise ValueError("ratings in rating_table must be unique")
        if self.agency_rating not in names:
            raise ValueError("agency_rating must be in rating_table")
        s = [r.median_spread_bp for r in self.rating_table]
        if any(b <= a for a, b in itertools.pairwise(s)):
            raise ValueError("median spreads must rise from the best rating to the worst")
        return self


class RatingGapOutput(CalcOutput):
    market_implied_rating: str
    implied_rating_gap_notches: int
    """Notches from the agency rating to the market-implied one; positive = market worse.

    Counted on the agencies' notch scale (BBB to B is six notches: BBB-, BB+, BB, BB-, B+,
    B), whatever rows the table happens to list. Only when a rating is not on that scale
    does it fall back to rows of the table, with a warning."""


# The agencies' notch scales, best first. S&P and Fitch share one; Moody's uses its own
# names for the same steps. AAA/Aaa has no plus or minus; below CCC- (Caa3) come CC (Ca)
# and C.
_SP_NOTCHES = [
    "AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-", "BB+", "BB", "BB-",
    "B+", "B", "B-", "CCC+", "CCC", "CCC-", "CC", "C",
]  # fmt: skip
_MOODYS_NOTCHES = [
    "Aaa", "Aa1", "Aa2", "Aa3", "A1", "A2", "A3", "Baa1", "Baa2", "Baa3", "Ba1", "Ba2", "Ba3",
    "B1", "B2", "B3", "Caa1", "Caa2", "Caa3", "Ca", "C",
]  # fmt: skip


def _notch(rating: str) -> int | None:
    r = rating.strip()
    for scale in (_SP_NOTCHES, _MOODYS_NOTCHES):
        if r in scale:
            return scale.index(r)
    up = r.upper()
    return _SP_NOTCHES.index(up) if up in _SP_NOTCHES else None


@calc("credit.spread_rating_gap")
def spread_rating_gap(inputs: RatingGapInput) -> RatingGapOutput:
    """The rating whose median spread is closest (in log terms) to the issuer's spread."""
    i = inputs
    logs = [abs(math.log(i.spread_bp / r.median_spread_bp)) for r in i.rating_table]
    k = int(np.argmin(logs))
    names = [r.rating for r in i.rating_table]
    warnings = []
    implied, agency = _notch(names[k]), _notch(i.agency_rating)
    if implied is not None and agency is not None:
        gap = implied - agency
    else:
        gap = k - names.index(i.agency_rating)
        warnings.append(
            "A rating is not on the agencies' notch scale, so the gap counts rows of the "
            "table rather than notches."
        )
    if gap >= 3:
        warnings.append("The market prices the issuer three or more notches below its rating.")
    return RatingGapOutput(
        market_implied_rating=names[k], implied_rating_gap_notches=gap, warnings=warnings
    )


# --------------------------------------------------------------------------------------
# Capital structure: maturities, covenants, pledged shares
# --------------------------------------------------------------------------------------


class Tranche(CalcInput):
    years: float = Field(gt=0, le=100, description="Years until it matures")
    amount: float = Field(gt=0)
    coupon_rate: float = Field(ge=0, le=1)


class MaturityInput(CalcInput):
    tranches: list[Tranche] = Field(min_length=1, max_length=500)
    cash: float = Field(ge=0)
    undrawn_committed: float = Field(default=0, ge=0)
    annual_free_cash_flow: float = 0
    ebit: float
    market_yield: float = Field(ge=-0.05, le=1, description="Yield to refinance at today")
    window_years: float = Field(default=2, gt=0, le=10)
    refinance_window_years: float = Field(default=3, gt=0, le=30)
    other_interest: float = Field(default=0, ge=0, description="Interest on debt not listed")


class MaturityOutput(CalcOutput):
    debt_due_24m: float
    """Principal due within window_years (24 months by default)."""
    liquidity_sources_24m: float
    """Cash, committed undrawn lines and free cash flow over the same window."""
    funding_gap: float
    interest_expense: float
    interest_after_refinancing: float
    coverage_before: float | None
    coverage_after_refinancing: float | None
    coupon_gap_bp: float | None
    """Market yield minus the average coupon on debt maturing within the refinance window."""
    maturing_share: float
    """Share of listed debt maturing within the refinance window."""


@calc("credit.maturity_wall")
def maturity_wall(inputs: MaturityInput) -> MaturityOutput:
    """Debt due against liquidity, and interest coverage after refinancing at today's yield."""
    i = inputs
    due = sum(t.amount for t in i.tranches if t.years <= i.window_years + 1e-9)
    sources = i.cash + i.undrawn_committed + i.annual_free_cash_flow * i.window_years
    interest = sum(t.amount * t.coupon_rate for t in i.tranches) + i.other_interest
    refi = [t for t in i.tranches if t.years <= i.refinance_window_years + 1e-9]
    refi_amt = sum(t.amount for t in refi)
    after = interest + sum(t.amount * (i.market_yield - t.coupon_rate) for t in refi)
    gap_bp = None
    if refi_amt > 0:
        avg_c = sum(t.amount * t.coupon_rate for t in refi) / refi_amt
        gap_bp = (i.market_yield - avg_c) * 10_000
    total = sum(t.amount for t in i.tranches)
    cov_b = finite(i.ebit / interest) if interest > 0 else None
    cov_a = finite(i.ebit / after) if after > 0 else None
    warnings = []
    if due > sources:
        warnings.append("More debt is due in the window than cash, lines and cash flow cover.")
    if cov_a is not None and cov_a < 2:
        warnings.append("Interest coverage after refinancing is below 2x.")
    return MaturityOutput(
        debt_due_24m=due,
        liquidity_sources_24m=sources,
        funding_gap=max(0.0, due - sources),
        interest_expense=interest,
        interest_after_refinancing=after,
        coverage_before=cov_b,
        coverage_after_refinancing=cov_a,
        coupon_gap_bp=gap_bp,
        maturing_share=refi_amt / total,
        warnings=warnings,
    )


class CovenantInput(CalcInput):
    total_debt: float = Field(ge=0)
    cash: float = Field(default=0, ge=0)
    ebitda: float = Field(gt=0)
    interest_expense: float = Field(ge=0)
    max_net_leverage: float | None = Field(default=None, gt=0, description="Net debt / EBITDA cap")
    min_interest_coverage: float | None = Field(
        default=None, gt=0, description="EBITDA / interest floor"
    )
    stress_ebitda_decline: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode="after")
    def _check(self) -> CovenantInput:
        if self.max_net_leverage is None and self.min_interest_coverage is None:
            raise ValueError("give at least one covenant")
        return self


class CovenantOutput(CalcOutput):
    net_leverage: float
    interest_coverage: float | None
    decline_to_breach_leverage: float | None
    decline_to_breach_coverage: float | None
    ebitda_decline_to_breach: float
    """Smallest fall in EBITDA, as a fraction, that breaches a covenant (0 if already)."""
    binding_covenant: Literal["leverage", "coverage"]
    stress_ebitda_decline: float | None
    breached_under_stress: bool | None


@calc("credit.covenant_headroom")
def covenant_headroom(inputs: CovenantInput) -> CovenantOutput:
    """How far EBITDA can fall before a leverage or coverage covenant is breached."""
    i = inputs
    net = i.total_debt - i.cash
    lev = net / i.ebitda
    cov = i.ebitda / i.interest_expense if i.interest_expense > 0 else None
    d_lev = d_cov = None
    if i.max_net_leverage is not None:
        d_lev = 1.0 if net <= 0 else max(0.0, 1 - net / (i.max_net_leverage * i.ebitda))
    if i.min_interest_coverage is not None:
        d_cov = (
            1.0
            if i.interest_expense == 0
            else max(0.0, 1 - i.min_interest_coverage * i.interest_expense / i.ebitda)
        )
    options = {k: v for k, v in (("leverage", d_lev), ("coverage", d_cov)) if v is not None}
    binding = min(options, key=lambda k: options[k])
    d = options[binding]
    breach = None if i.stress_ebitda_decline is None else i.stress_ebitda_decline >= d
    warnings = []
    if d == 0:
        warnings.append("A covenant is already breached at today's figures.")
    elif breach:
        warnings.append("The stress decline breaches a covenant.")
    return CovenantOutput(
        net_leverage=lev,
        interest_coverage=cov,
        decline_to_breach_leverage=d_lev,
        decline_to_breach_coverage=d_cov,
        ebitda_decline_to_breach=d,
        binding_covenant=binding,  # type: ignore[arg-type]
        stress_ebitda_decline=i.stress_ebitda_decline,
        breached_under_stress=breach,
        warnings=warnings,
    )


class PledgeInput(CalcInput):
    pledged_shares: float = Field(gt=0)
    share_price: float = Field(gt=0)
    float_shares: float = Field(gt=0)
    average_daily_volume: float = Field(gt=0)
    participation: float = Field(default=0.2, gt=0, le=1)
    loan_amount: float | None = Field(default=None, gt=0)
    maintenance_ltv: float | None = Field(
        default=None, gt=0, lt=1, description="Loan-to-value at which the lender calls margin"
    )


class PledgeOutput(CalcOutput):
    pledged_share_of_float: float
    days_of_volume_to_sell: float
    collateral_value: float
    current_ltv: float | None
    margin_call_price: float | None
    margin_call_drawdown: float | None
    """Fall in the share price, as a fraction, that triggers a margin call (0 if already)."""


@calc("credit.pledged_share_risk")
def pledged_share_risk(inputs: PledgeInput) -> PledgeOutput:
    """Pledged insider shares against float and volume, and the price that forces sales."""
    i = inputs
    coll = i.pledged_shares * i.share_price
    ltv = i.loan_amount / coll if i.loan_amount else None
    mcp = dd = None
    if i.loan_amount and i.maintenance_ltv:
        mcp = i.loan_amount / (i.maintenance_ltv * i.pledged_shares)
        dd = max(0.0, 1 - mcp / i.share_price)
    share = i.pledged_shares / i.float_shares
    days = i.pledged_shares / (i.average_daily_volume * i.participation)
    warnings = []
    if dd is not None and dd < 0.3:
        warnings.append("A fall of less than 30% would trigger a margin call.")
    if days > 5:
        warnings.append("Selling the pledged shares would take more than five days of volume.")
    return PledgeOutput(
        pledged_share_of_float=share,
        days_of_volume_to_sell=days,
        collateral_value=coll,
        current_ltv=ltv,
        margin_call_price=mcp,
        margin_call_drawdown=dd,
        warnings=warnings,
    )
