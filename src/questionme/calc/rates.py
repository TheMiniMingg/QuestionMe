"""Time value of money and bond math.

References: Fabozzi, *Bond Markets, Analysis, and Strategies*; Hull, chapter 4.
"""

from __future__ import annotations

import math
from typing import Literal

import numpy as np
from pydantic import Field

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc

Compounding = Literal["annual", "semiannual", "quarterly", "monthly", "daily", "continuous"]
_PER_YEAR = {"annual": 1, "semiannual": 2, "quarterly": 4, "monthly": 12, "daily": 365}


def _df(rate: float, t: float, comp: Compounding) -> float:
    if comp == "continuous":
        return math.exp(-rate * t)
    m = _PER_YEAR[comp]
    base = 1 + rate / m
    if base <= 0:
        raise CalcError("rate below -100% per period")
    return base ** (-m * t)


class TVMInput(CalcInput):
    rate: float = Field(ge=-0.99, le=10)
    years: float = Field(ge=0, le=200)
    compounding: Compounding = "annual"
    present_value: float | None = None
    future_value: float | None = None
    payment: float | None = Field(default=None, description="Level payment per period (annuity)")
    payment_timing: Literal["end", "begin"] = "end"


class TVMOutput(CalcOutput):
    discount_factor: float
    effective_annual_rate: float
    continuous_rate: float
    future_value_of_pv: float | None
    present_value_of_fv: float | None
    annuity_present_value: float | None
    annuity_future_value: float | None
    perpetuity_value: float | None
    """payment / periodic rate, if a payment is given and the rate is positive."""


@calc("rates.time_value_of_money")
def time_value_of_money(inputs: TVMInput) -> TVMOutput:
    """Discounting and compounding: present and future values, annuities and perpetuities."""
    i = inputs
    df = _df(i.rate, i.years, i.compounding)
    if i.compounding == "continuous":
        ear = math.exp(i.rate) - 1
        cont = i.rate
    else:
        m = _PER_YEAR[i.compounding]
        ear = (1 + i.rate / m) ** m - 1
        cont = m * math.log(1 + i.rate / m)
    apv = afv = perp = None
    if i.payment is not None:
        if i.compounding == "continuous":
            raise CalcError("annuities need a periodic compounding")
        m = _PER_YEAR[i.compounding]
        r = i.rate / m
        n = round(i.years * m)
        if r == 0:
            apv, afv = i.payment * n, i.payment * n
        else:
            apv = i.payment * (1 - (1 + r) ** -n) / r
            afv = i.payment * ((1 + r) ** n - 1) / r
        if i.payment_timing == "begin":
            apv *= 1 + r
            afv *= 1 + r
        perp = i.payment / r if r > 0 else None
    return TVMOutput(
        discount_factor=df,
        effective_annual_rate=ear,
        continuous_rate=cont,
        future_value_of_pv=None if i.present_value is None else i.present_value / df,
        present_value_of_fv=None if i.future_value is None else i.future_value * df,
        annuity_present_value=apv,
        annuity_future_value=afv,
        perpetuity_value=perp,
    )


class BondInput(CalcInput):
    face: float = Field(default=100, gt=0)
    coupon_rate: float = Field(ge=0, le=1, description="Annual coupon rate")
    years_to_maturity: float = Field(gt=0, le=100)
    frequency: int = Field(default=2, ge=1, le=12, description="Coupons per year")
    yield_to_maturity: float | None = Field(default=None, ge=-0.5, le=5)
    price: float | None = Field(
        default=None,
        gt=0,
        description="Clean (quoted) price, to solve for yield; accrued interest is added first",
    )
    shocks_bp: list[float] = Field(
        default_factory=lambda: [-200.0, -100.0, 100.0, 200.0],
        max_length=50,
        description="Parallel yield shocks, in basis points, to estimate and fully reprice",
    )


class ShockRow(CalcRecord):
    shock_bp: float
    duration_estimate: float
    """First order: -modified duration x price x shock."""
    duration_convexity_estimate: float
    """Second order: adds 0.5 x convexity x price x shock squared."""
    full_reprice: float
    """Exact price change at the shocked yield."""
    first_order_error_share: float | None
    """|first-order estimate - full| / |full|."""
    second_order_error_share: float | None


class BondOutput(CalcOutput):
    price: float
    """Full (dirty) price: the cash flows discounted at the yield. Durations use it."""
    clean_price: float
    """Full price minus accrued interest: the quoted price."""
    accrued_interest: float
    """Coupon earned since the last coupon date, when maturity is not a whole number of
    coupon periods away (straight-line, no day count)."""
    yield_to_maturity: float
    macaulay_duration: float
    modified_duration: float
    convexity: float
    dv01: float
    """Price change for a 1 basis point fall in yield, per face."""
    price_change_up_100bp_estimate: float
    """Duration plus convexity estimate for +100bp."""
    price_change_up_100bp_exact: float
    shocks: list[ShockRow]
    approximation_error_share: float | None
    """First-order (duration-only) error as a share of full repricing, at the largest shock."""


def _bond_cfs(i: BondInput) -> list[tuple[float, float]]:
    n = math.ceil(i.years_to_maturity * i.frequency - 1e-9)
    first = i.years_to_maturity - (n - 1) / i.frequency
    c = i.face * i.coupon_rate / i.frequency
    cfs = []
    for k in range(n):
        t = first + k / i.frequency
        cfs.append((t, c + (i.face if k == n - 1 else 0.0)))
    return cfs


def _bond_price(cfs: list[tuple[float, float]], y: float, f: int) -> float:
    return sum(cf / (1 + y / f) ** (f * t) for t, cf in cfs)


@calc("rates.bond_analytics")
def bond_analytics(inputs: BondInput) -> BondOutput:
    """Bond price or yield, duration, convexity and DV01 (compounding at the coupon frequency).

    Uses a simple cash-flow schedule from today, with straight-line accrued interest and no
    day counts. A given price is the clean (quoted) price; accrued interest is added before
    solving for the yield, since the cash flows price the full amount a buyer pays.
    """
    from scipy.optimize import brentq

    i = inputs
    cfs = _bond_cfs(i)
    f = i.frequency
    # Share of the current coupon period already elapsed: the first coupon is cfs[0][0]
    # years away, a whole period is 1 / f.
    elapsed = max(0.0, 1.0 - cfs[0][0] * f)
    accrued = i.face * i.coupon_rate / f * elapsed
    if i.yield_to_maturity is None and i.price is None:
        raise CalcError("give yield_to_maturity or price")
    if i.yield_to_maturity is not None:
        y = i.yield_to_maturity
    else:
        full = i.price + accrued  # type: ignore[operator]
        # Search the same range a given yield may take (-50% to 500%). A lower end near
        # -100% per period underflows (1 + y/f)^(f t) to zero for long monthly bonds.
        lo, hi = -0.5, 5.0
        p_lo, p_hi = _bond_price(cfs, lo, f), _bond_price(cfs, hi, f)
        if not p_hi <= full <= p_lo:
            raise CalcError(
                f"no yield between -50% and 500% gives a full price of {full:.6g} "
                f"(the range is {p_hi:.6g} to {p_lo:.6g})"
            )
        y = float(brentq(lambda yy: _bond_price(cfs, yy, f) - full, lo, hi, xtol=1e-14))  # type: ignore[arg-type]
    p = _bond_price(cfs, y, f)
    mac = sum(t * cf / (1 + y / f) ** (f * t) for t, cf in cfs) / p
    mod = mac / (1 + y / f)
    conv = sum(cf * t * (t + 1 / f) / (1 + y / f) ** (f * t + 2) for t, cf in cfs) / p
    dv01 = _bond_price(cfs, y - 0.0001, f) - p
    exact = _bond_price(cfs, y + 0.01, f) - p
    est = p * (-mod * 0.01 + 0.5 * conv * 0.0001)
    rows = []
    for bp in i.shocks_bp:
        dy = bp / 10_000
        if y + dy <= -f:
            raise CalcError(f"a {bp:g}bp shock takes the yield below -100% per period")
        first = -mod * p * dy
        second = first + 0.5 * conv * p * dy * dy
        full = _bond_price(cfs, y + dy, f) - p
        rows.append(
            ShockRow(
                shock_bp=bp,
                duration_estimate=first,
                duration_convexity_estimate=second,
                full_reprice=full,
                first_order_error_share=abs(first - full) / abs(full) if full else None,
                second_order_error_share=abs(second - full) / abs(full) if full else None,
            )
        )
    big = max(rows, key=lambda r: abs(r.shock_bp), default=None)
    return BondOutput(
        shocks=rows,
        approximation_error_share=big.first_order_error_share if big else None,
        price=p,
        clean_price=p - accrued,
        accrued_interest=accrued,
        yield_to_maturity=y,
        macaulay_duration=mac,
        modified_duration=mod,
        convexity=conv,
        dv01=dv01,
        price_change_up_100bp_estimate=est,
        price_change_up_100bp_exact=exact,
    )


# --- rate conventions ------------------------------------------------------------------

RateCompounding = Literal[
    "simple", "annual", "semiannual", "quarterly", "monthly", "daily", "continuous"
]
DayCount = Literal["act/360", "act/365", "act/365.25", "30/360"]
_DAYS_IN_YEAR = {"act/360": 360.0, "act/365": 365.0, "act/365.25": 365.25, "30/360": 360.0}


class RateConvention(CalcInput):
    compounding: RateCompounding
    day_count: DayCount = "act/365"


class RateConversionInput(CalcInput):
    rate: float = Field(ge=-0.99, le=10)
    quoted: RateConvention
    target: RateConvention
    days: float = Field(gt=0, le=36_600, description="Calendar days to the cash flow")
    days_30_360: float | None = Field(
        default=None, gt=0, description="Day count under 30/360 if either side uses it"
    )
    cash_flow: float = Field(default=100.0, description="Amount discounted, for the value gap")


class RateConversionOutput(CalcOutput):
    quoted_convention: str
    formula_convention: str
    equivalent_rate: float
    """The rate in the target convention that gives the same discount factor."""
    discount_factor: float
    quoted_year_fraction: float
    target_year_fraction: float
    value_correct: float
    value_if_unconverted: float
    """Cash flow discounted by plugging the quoted rate straight into the target formula."""
    value_gap_bps: float
    """(unconverted - correct) / correct, in basis points of value."""


def _year_fraction(conv: RateConvention, days: float, days_30_360: float | None) -> float:
    if conv.day_count == "30/360":
        return (days_30_360 if days_30_360 is not None else days) / 360.0
    return days / _DAYS_IN_YEAR[conv.day_count]


def _df_conv(rate: float, tau: float, comp: str) -> float:
    if comp == "simple":
        base = 1 + rate * tau
        if base <= 0:
            raise CalcError("simple rate gives a non-positive growth factor")
        return 1 / base
    if comp == "continuous":
        return math.exp(-rate * tau)
    m = _PER_YEAR[comp]
    base = 1 + rate / m
    if base <= 0:
        raise CalcError("rate below -100% per period")
    return base ** (-m * tau)


def _rate_from_df(df: float, tau: float, comp: str) -> float:
    if comp == "simple":
        return (1 / df - 1) / tau
    if comp == "continuous":
        return -math.log(df) / tau
    m = _PER_YEAR[comp]
    return m * (df ** (-1 / (m * tau)) - 1)


@calc("rates.rate_conversion")
def rate_conversion(inputs: RateConversionInput) -> RateConversionOutput:
    """Convert a rate between compounding and day-count conventions, and show the cost of not.

    The equivalent rate gives the same discount factor for the same cash-flow date.
    """
    i = inputs
    tq = _year_fraction(i.quoted, i.days, i.days_30_360)
    tt = _year_fraction(i.target, i.days, i.days_30_360)
    df = _df_conv(i.rate, tq, i.quoted.compounding)
    eq = _rate_from_df(df, tt, i.target.compounding)
    wrong = i.cash_flow * _df_conv(i.rate, tt, i.target.compounding)
    right = i.cash_flow * df
    warnings = []
    if "30/360" in (i.quoted.day_count, i.target.day_count) and i.days_30_360 is None:
        warnings.append("30/360 approximated from calendar days; give days_30_360 for accuracy.")
    return RateConversionOutput(
        quoted_convention=f"{i.quoted.day_count} {i.quoted.compounding}",
        formula_convention=f"{i.target.day_count} {i.target.compounding}",
        equivalent_rate=eq,
        discount_factor=df,
        quoted_year_fraction=tq,
        target_year_fraction=tt,
        value_correct=right,
        value_if_unconverted=wrong,
        value_gap_bps=(wrong - right) / right * 10_000 if right else 0.0,
        warnings=warnings,
    )


# --- curve bootstrap -------------------------------------------------------------------


class CurveInstrument(CalcInput):
    kind: Literal["zero", "deposit", "par_bond"]
    tenor_years: float = Field(gt=0, le=100)
    rate: float = Field(ge=-0.2, le=2)
    frequency: int = Field(default=2, ge=1, le=12, description="Par bonds: coupons per year")


class CurveBootstrapInput(CalcInput):
    instruments: list[CurveInstrument] = Field(min_length=1, max_length=200)
    schemes: list[Literal["linear_zero", "log_linear_discount", "cubic_zero"]] = Field(
        default_factory=lambda: ["linear_zero", "log_linear_discount"], min_length=1
    )
    output_tenors: list[float] | None = Field(default=None, max_length=1000)
    forward_tenor: float = Field(
        default=0.25, gt=0, le=10, description="Length of the forward rates reported"
    )


class CurvePoint(CalcRecord):
    tenor: float
    zero_rate: float
    """Continuously compounded."""
    discount_factor: float
    forward_rate: float | None
    """Continuously compounded forward from tenor to tenor + forward_tenor (None past the
    last pillar, where it would rest on extrapolation)."""


class CurveScheme(CalcRecord):
    scheme: str
    points: list[CurvePoint]
    negative_forward_tenors: list[float]
    kink_tenors: list[float]
    """Tenors where the forward curve bends (second difference) by over 5x its typical bend
    and over 5bp: the sawtooth that piecewise schemes leave at pillars."""


class CurveBootstrapOutput(CalcOutput):
    pillar_tenors: list[float]
    pillar_zero_rates: dict[str, list[float]]
    schemes: list[CurveScheme]
    max_scheme_gap_bp: float
    """Largest gap between schemes in any reported forward, in basis points."""


class _Curve:
    def __init__(self, scheme: str) -> None:
        self.scheme = scheme
        self.t: list[float] = []
        self.z: list[float] = []

    def zero(self, t: float) -> float:
        ts, zs = np.asarray(self.t), np.asarray(self.z)
        if ts.size == 0:
            raise CalcError("empty curve")
        if t <= ts[0]:
            return float(zs[0])
        if t >= ts[-1]:
            if self.scheme == "log_linear_discount" and ts.size >= 2:
                # flat instantaneous forward beyond the last pillar
                f = (zs[-1] * ts[-1] - zs[-2] * ts[-2]) / (ts[-1] - ts[-2])
                return float((zs[-1] * ts[-1] + f * (t - ts[-1])) / t)
            return float(zs[-1])
        if self.scheme == "linear_zero" or (self.scheme == "cubic_zero" and ts.size < 3):
            return float(np.interp(t, ts, zs))
        if self.scheme == "log_linear_discount":
            return float(np.interp(t, ts, zs * ts) / t)
        from scipy.interpolate import CubicSpline

        return float(CubicSpline(ts, zs, bc_type="natural")(t))

    def df(self, t: float) -> float:
        return 1.0 if t <= 0 else math.exp(-self.zero(t) * t)


def _bootstrap(instruments: list[CurveInstrument], scheme: str) -> _Curve:
    from scipy.optimize import brentq

    curve = _Curve(scheme)
    for ins in sorted(instruments, key=lambda x: x.tenor_years):
        t = ins.tenor_years
        if curve.t and t <= curve.t[-1] + 1e-12:
            raise CalcError(f"two instruments at tenor {t:g}")
        if ins.kind == "zero":
            curve.t.append(t)
            curve.z.append(ins.rate)
            continue
        if ins.kind == "deposit":
            curve.t.append(t)
            curve.z.append(math.log(1 + ins.rate * t) / t)
            continue
        f = ins.frequency
        c = ins.rate / f
        n = math.ceil(t * f - 1e-9)
        times = [t - k / f for k in range(n)][::-1]

        def resid(z: float, times: list[float] = times, c: float = c, t: float = t) -> float:
            curve.t.append(t)
            curve.z.append(z)
            try:
                pv = sum(c * curve.df(s) for s in times) + curve.df(t)
            finally:
                curve.t.pop()
                curve.z.pop()
            return pv - 1.0

        try:
            z = float(brentq(resid, -0.5, 2.0, xtol=1e-14))  # type: ignore[arg-type]
        except ValueError as exc:
            raise CalcError(f"no zero rate reprices the par bond at {t:g}y") from exc
        curve.t.append(t)
        curve.z.append(z)
    return curve


@calc("rates.curve_bootstrap")
def curve_bootstrap(inputs: CurveBootstrapInput) -> CurveBootstrapOutput:
    """Bootstrap a zero curve from deposits, zeros and par bonds under several interpolations.

    Reports zero rates and forwards per scheme, and flags negative or kinked forwards; the
    gap between schemes shows how much the answer depends on the interpolation choice.
    """
    i = inputs
    curves = {s: _bootstrap(i.instruments, s) for s in dict.fromkeys(i.schemes)}
    first = next(iter(curves.values()))
    pillars = list(first.t)
    tenors = i.output_tenors or sorted(
        set(pillars)
        | {round(x, 6) for x in np.arange(i.forward_tenor, pillars[-1], i.forward_tenor)}
    )
    h = i.forward_tenor
    out: list[CurveScheme] = []
    fwd_by_scheme: dict[str, np.ndarray] = {}
    last = pillars[-1]
    for name, cv in curves.items():
        pts = []
        for t in tenors:
            z = cv.zero(t)
            fwd = None
            if t + h <= last + 1e-9:
                fwd = (cv.zero(t + h) * (t + h) - z * t) / h
            pts.append(
                CurvePoint(tenor=t, zero_rate=z, discount_factor=math.exp(-z * t), forward_rate=fwd)
            )
        with_fwd = [p for p in pts if p.forward_rate is not None]
        fw = np.array([p.forward_rate for p in with_fwd], dtype=float)
        fwd_by_scheme[name] = fw
        bend = np.abs(np.diff(fw, 2)) if fw.size >= 3 else np.zeros(0)
        typical = float(np.median(bend)) if bend.size else 0.0
        kinks = [
            with_fwd[k + 1].tenor for k in range(bend.size) if bend[k] > max(5 * typical, 5e-4)
        ]
        out.append(
            CurveScheme(
                scheme=name,
                points=pts,
                negative_forward_tenors=[p.tenor for p in with_fwd if (p.forward_rate or 0) < 0],
                kink_tenors=kinks,
            )
        )
    arrays = list(fwd_by_scheme.values())
    gap = max((float(np.max(np.abs(a - b))) for a in arrays for b in arrays if a.size), default=0.0)
    warnings = []
    if any(s.negative_forward_tenors for s in out):
        warnings.append("Negative forward rates appear: check the inputs and the scheme.")
    if gap > 0.0025:
        warnings.append(
            f"Forwards differ by up to {gap * 1e4:.0f}bp between schemes: the interpolation "
            "choice matters for anything priced off forwards."
        )
    return CurveBootstrapOutput(
        pillar_tenors=pillars,
        pillar_zero_rates={n: list(c.z) for n, c in curves.items()},
        schemes=out,
        max_scheme_gap_bp=gap * 1e4,
        warnings=warnings,
    )
