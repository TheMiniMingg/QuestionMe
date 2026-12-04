"""Macro data and policy: real and nominal, release surprises, liquidity, lead times,
futures-implied policy rates, base effects, seasonal patterns and policy rules.

Calculations behind the macro pack (domain 9). References: Fisher, *The Theory of
Interest*; Andersen, Bollerslev, Diebold and Vega (2003) on standardised surprises;
Kuttner (2001) on fed funds futures; Taylor (1993); the Federal Reserve's H.4.1 release
for the reserves identity.
"""

from __future__ import annotations

import math
from datetime import date

import numpy as np
from pydantic import Field, model_validator

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import arr

# --------------------------------------------------------------------------------------
# Real and nominal (Fisher relation)
# --------------------------------------------------------------------------------------


class CashFlow(CalcInput):
    years: float = Field(gt=0, le=200)
    amount: float


class FisherInput(CalcInput):
    nominal_rate: float | None = Field(default=None, gt=-0.99, lt=10)
    real_rate: float | None = Field(default=None, gt=-0.99, lt=10)
    inflation: float | None = Field(default=None, gt=-0.99, lt=10)
    cash_flows: list[CashFlow] | None = Field(default=None, max_length=10_000)
    rate_basis: str | None = Field(default=None, pattern="^(real|nominal)$")
    cash_flow_basis: str | None = Field(default=None, pattern="^(real|nominal)$")

    @model_validator(mode="after")
    def _check(self) -> FisherInput:
        given = [x is not None for x in (self.nominal_rate, self.real_rate, self.inflation)]
        if sum(given) < 2:
            raise ValueError("give two of nominal_rate, real_rate and inflation")
        if self.cash_flows and (self.rate_basis is None or self.cash_flow_basis is None):
            raise ValueError("cash_flows need rate_basis and cash_flow_basis")
        return self


class FisherOutput(CalcOutput):
    nominal_rate: float
    real_rate: float
    inflation: float
    breakeven_inflation: float
    """Same as inflation: the rate that equates nominal and real (exact Fisher relation)."""
    real_rate_approximation: float
    """Nominal minus inflation: the shortcut."""
    approximation_error: float
    """Shortcut minus the exact real rate."""
    consistent: bool | None
    """When all three were given, whether they satisfy (1 + n) = (1 + r)(1 + i) within 1e-6."""
    value_as_given: float | None
    value_corrected: float | None
    value_error_share: float | None
    """(value_as_given - value_corrected) / value_corrected."""


@calc("macro.fisher")
def fisher(inputs: FisherInput) -> FisherOutput:
    """Exact Fisher relation between nominal and real rates (or growth) and inflation.

    Optionally values annual-compounded cash flows at the rate on ``rate_basis`` and again on
    the cash flows' own basis, to size the error from mixing real and nominal.
    """
    i = inputs
    n, r, pi = i.nominal_rate, i.real_rate, i.inflation
    consistent = None
    if n is not None and r is not None and pi is not None:
        consistent = abs((1 + n) - (1 + r) * (1 + pi)) < 1e-6
    elif n is None:
        n = (1 + r) * (1 + pi) - 1  # type: ignore[operator]
    elif r is None:
        r = (1 + n) / (1 + pi) - 1  # type: ignore[operator]
    else:
        pi = (1 + n) / (1 + r) - 1
    assert n is not None
    assert r is not None
    assert pi is not None
    v_given = v_corr = err = None
    if i.cash_flows:
        rates = {"nominal": n, "real": r}

        def value(rate: float) -> float:
            if rate <= -1:
                raise CalcError("discount rate at or below -100%")
            return sum(cf.amount / (1 + rate) ** cf.years for cf in i.cash_flows or [])

        v_given = value(rates[i.rate_basis or "nominal"])
        v_corr = value(rates[i.cash_flow_basis or "nominal"])
        err = finite((v_given - v_corr) / v_corr) if v_corr else None
    warnings = []
    if consistent is False:
        warnings.append("The three rates given do not satisfy the Fisher relation.")
    if err is not None and abs(err) > 0.02:
        warnings.append("Mixing real and nominal moves the value by more than 2%.")
    approx = n - pi
    return FisherOutput(
        nominal_rate=n,
        real_rate=r,
        inflation=pi,
        breakeven_inflation=pi,
        real_rate_approximation=approx,
        approximation_error=approx - r,
        consistent=consistent,
        value_as_given=v_given,
        value_corrected=v_corr,
        value_error_share=err,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Release surprises and revisions
# --------------------------------------------------------------------------------------


class SurpriseInput(CalcInput):
    actual: float
    consensus: float
    prior_revisions: list[float] = Field(
        default_factory=list, max_length=24, description="Revisions to earlier periods, signed"
    )
    surprise_history: list[float] | None = Field(
        default=None, max_length=10_000, description="Past actual-minus-consensus surprises"
    )


class SurpriseOutput(CalcOutput):
    headline_surprise: float
    standardized_surprise: float | None
    """Surprise divided by the standard deviation of past surprises (needs 5 or more)."""
    net_prior_revision: float
    surprise_including_revisions: float
    revisions_outweigh_headline: bool


@calc("macro.release_surprise")
def release_surprise(inputs: SurpriseInput) -> SurpriseOutput:
    """An economic release as surprise against consensus, standardised, plus revisions."""
    i = inputs
    s = i.actual - i.consensus
    z = None
    if i.surprise_history is not None and len(i.surprise_history) >= 5:
        sd = float(np.std(i.surprise_history, ddof=1))
        z = finite(s / sd) if sd > 0 else None
    net = float(sum(i.prior_revisions))
    warnings = []
    if abs(net) > abs(s):
        warnings.append("Revisions to earlier periods outweigh the headline surprise.")
    return SurpriseOutput(
        headline_surprise=s,
        standardized_surprise=z,
        net_prior_revision=net,
        surprise_including_revisions=s + net,
        revisions_outweigh_headline=abs(net) > abs(s),
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Reserves and liquidity
# --------------------------------------------------------------------------------------


class LiquidityInput(CalcInput):
    total_assets: float = Field(gt=0, description="Fed total assets")
    currency: float = Field(ge=0, description="Currency in circulation")
    treasury_general_account: float = Field(ge=0)
    reverse_repo: float = Field(ge=0)
    other_liabilities: float = Field(default=0, ge=0, description="Other liabilities and capital")
    asset_change: float = Field(default=0, description="Planned change, e.g. runoff (negative)")
    tga_change: float = 0
    reverse_repo_change: float = 0
    currency_change: float = 0


class LiquidityOutput(CalcOutput):
    reserves_now: float
    reserves_projected: float
    reserve_change: float
    reserve_change_share: float


@calc("macro.net_liquidity")
def net_liquidity(inputs: LiquidityInput) -> LiquidityOutput:
    """Bank reserves from the Fed balance sheet identity, now and after planned changes.

    Reserves = assets - currency - Treasury General Account - reverse repos - other
    liabilities and capital (the H.4.1 factors).
    """
    i = inputs
    now = (
        i.total_assets
        - i.currency
        - i.treasury_general_account
        - i.reverse_repo
        - i.other_liabilities
    )
    if now <= 0:
        raise CalcError("the inputs leave no reserves; check the balance sheet figures")
    later = now + i.asset_change - i.tga_change - i.reverse_repo_change - i.currency_change
    change = later - now
    warnings = []
    if later <= 0:
        warnings.append("The planned changes would drain all reserves.")
    elif abs(change / now) > 0.05:
        warnings.append("Reserves move by more than 5% over the horizon.")
    return LiquidityOutput(
        reserves_now=now,
        reserves_projected=later,
        reserve_change=change,
        reserve_change_share=change / now,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Lead times of a signal before events
# --------------------------------------------------------------------------------------


class LeadInput(CalcInput):
    signal_dates: list[date] = Field(min_length=1, max_length=10_000)
    event_dates: list[date] = Field(min_length=1, max_length=10_000)
    max_lead_months: float = Field(default=36, gt=0, le=240)


class Lead(CalcRecord):
    signal: date
    event: date
    lead_months: float


class LeadOutput(CalcOutput):
    leads: list[Lead]
    min_lead_months: float | None
    median_lead_months: float | None
    max_lead_months: float | None
    false_signals: list[date]
    """Signals with no event within max_lead_months after them."""
    missed_events: list[date]
    """Events with no signal within max_lead_months before them."""
    hit_rate: float


_MONTH_DAYS = 365.25 / 12


@calc("macro.signal_lead_times")
def signal_lead_times(inputs: LeadInput) -> LeadOutput:
    """How long after each signal the next event came, with false signals and misses."""
    sig = sorted(set(inputs.signal_dates))
    ev = sorted(set(inputs.event_dates))
    lim = inputs.max_lead_months
    leads: list[Lead] = []
    false: list[date] = []
    for s in sig:
        nxt = next((e for e in ev if e >= s), None)
        if nxt is not None and (nxt - s).days / _MONTH_DAYS <= lim:
            leads.append(Lead(signal=s, event=nxt, lead_months=(nxt - s).days / _MONTH_DAYS))
        else:
            false.append(s)
    missed = [e for e in ev if not any(s <= e and (e - s).days / _MONTH_DAYS <= lim for s in sig)]
    vals = [x.lead_months for x in leads]
    warnings = []
    if vals and max(vals) - min(vals) > 12:
        warnings.append("Lead times vary by more than a year: the signal is not a timer.")
    if len(vals) < 10:
        warnings.append(f"Only {len(vals)} matched signals: lead-time statistics are rough.")
    return LeadOutput(
        leads=leads,
        min_lead_months=min(vals) if vals else None,
        median_lead_months=float(np.median(vals)) if vals else None,
        max_lead_months=max(vals) if vals else None,
        false_signals=false,
        missed_events=missed,
        hit_rate=len(leads) / len(sig),
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Policy path implied by fed funds futures
# --------------------------------------------------------------------------------------


class FuturesInput(CalcInput):
    meeting_month_price: float = Field(gt=80, lt=110, description="Futures price, 100 - rate")
    rate_before_meeting: float | None = Field(
        default=None,
        ge=-0.05,
        le=0.3,
        description="Expected average rate before the meeting; if absent, read from "
        "prior_month_price",
    )
    prior_month_price: float | None = Field(default=None, gt=80, lt=110)
    meeting_day: int = Field(ge=1, le=31, description="Day of month of the decision")
    days_in_month: int = Field(ge=28, le=31)
    move_size: float = Field(default=0.0025, gt=0, le=0.02)
    view_rate: float | None = Field(default=None, ge=-0.05, le=0.3)

    @model_validator(mode="after")
    def _check(self) -> FuturesInput:
        if self.meeting_day >= self.days_in_month:
            raise ValueError("a decision on the last day leaves no days at the new rate")
        if self.rate_before_meeting is None and self.prior_month_price is None:
            raise ValueError("give rate_before_meeting or prior_month_price")
        return self


class FuturesOutput(CalcOutput):
    average_rate_meeting_month: float
    rate_before_meeting: float
    post_meeting_rate: float
    implied_change_bp: float
    implied_move_probability: float
    """Implied change divided by the move size (may exceed 1 for a bigger move)."""
    view_vs_market_bp: float | None


@calc("macro.futures_implied_path")
def futures_implied_path(inputs: FuturesInput) -> FuturesOutput:
    """Post-meeting policy rate and move probability implied by fed funds futures.

    The meeting month's contract settles on the month's average rate: the old rate for the
    days up to and including the decision day, the new rate after it.
    """
    i = inputs
    avg = (100 - i.meeting_month_price) / 100
    r0 = (
        i.rate_before_meeting
        if i.rate_before_meeting is not None
        else (100 - float(i.prior_month_price or 0)) / 100
    )
    d, n = i.meeting_day, i.days_in_month
    r1 = (avg - d / n * r0) * n / (n - d)
    change = r1 - r0
    warnings = []
    if n - d < 7:
        warnings.append(
            "The decision is late in the month: few days at the new rate make the implied "
            "rate sensitive to small price changes; use the next month's contract."
        )
    return FuturesOutput(
        average_rate_meeting_month=avg,
        rate_before_meeting=r0,
        post_meeting_rate=r1,
        implied_change_bp=change * 10_000,
        implied_move_probability=change / i.move_size,
        view_vs_market_bp=None if i.view_rate is None else (i.view_rate - r1) * 10_000,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Base effects and seasonal patterns
# --------------------------------------------------------------------------------------


class BaseEffectInput(CalcInput):
    index_levels: list[float] = Field(
        min_length=14, max_length=10_000, description="Monthly index levels, oldest first"
    )


class BaseEffectOutput(CalcOutput):
    latest_yoy: float
    previous_yoy: float
    change_in_yoy: float
    new_month_change: float
    """Log change in the latest month."""
    dropped_month_change: float
    """Log change in the month leaving the 12-month window."""
    base_effect_share: float | None
    """|dropped| / (|new| + |dropped|): how much of the move in the annual rate comes from
    the month dropping out."""
    latest_mom: float
    annualized_3m: float | None
    annualized_6m: float | None


@calc("macro.base_effects")
def base_effects(inputs: BaseEffectInput) -> BaseEffectOutput:
    """Splits a change in a year-over-year rate into the new month and the month dropping out.

    In logs, the change in the annual rate equals the latest month's change minus the change
    in the same month a year earlier.
    """
    x = arr(inputs.index_levels, "index_levels", 14)
    if np.any(x <= 0):
        raise CalcError("index levels must be positive")
    yoy = x[-1] / x[-13] - 1
    prev = x[-2] / x[-14] - 1
    new = math.log(x[-1] / x[-2])
    dropped = math.log(x[-13] / x[-14])
    denom = abs(new) + abs(dropped)
    share = abs(dropped) / denom if denom > 0 else None
    a3 = (x[-1] / x[-4]) ** 4 - 1 if x.size >= 4 else None
    a6 = (x[-1] / x[-7]) ** 2 - 1 if x.size >= 7 else None
    warnings = []
    if share is not None and share > 0.5:
        warnings.append("Most of the move in the annual rate comes from the month dropping out.")
    return BaseEffectOutput(
        latest_yoy=yoy,
        previous_yoy=prev,
        change_in_yoy=yoy - prev,
        new_month_change=new,
        dropped_month_change=dropped,
        base_effect_share=share,
        latest_mom=x[-1] / x[-2] - 1,
        annualized_3m=a3,
        annualized_6m=a6,
        warnings=warnings,
    )


class SeasonalInput(CalcInput):
    values: list[float] = Field(min_length=37, max_length=10_000)
    first_month: int = Field(ge=1, le=12, description="Calendar month of the first value")


class SeasonalOutput(CalcOutput):
    latest_month: int
    latest_change: float
    """Log change in the latest month."""
    typical_seasonal_change: float
    """Average log change for this calendar month in earlier years, minus the average
    change across all months (the trend)."""
    adjusted_change: float
    seasonal_share_of_change: float | None
    years_used: int


@calc("macro.seasonal_check")
def seasonal_check(inputs: SeasonalInput) -> SeasonalOutput:
    """How much of the latest month-on-month change matches the usual seasonal move.

    A rough check from same-month averages in earlier years, not a full seasonal adjustment
    (such as X-13ARIMA-SEATS).
    """
    x = arr(inputs.values, "values", 37)
    if np.any(x <= 0):
        raise CalcError("values must be positive")
    ch = np.diff(np.log(x))
    months = [((inputs.first_month - 1 + k + 1) % 12) + 1 for k in range(ch.size)]
    m = months[-1]
    earlier = [ch[k] for k in range(ch.size - 1) if months[k] == m]
    if len(earlier) < 2:
        raise CalcError("need at least two earlier years of the same month")
    trend = float(np.mean(ch[:-1]))
    s = float(np.mean(earlier)) - trend
    c = float(ch[-1])
    share = finite(s / c) if c != 0 else None
    warnings = []
    if share is not None and share > 0.3:
        warnings.append("The usual seasonal move explains much of this change.")
    elif share is not None and share < -0.3:
        warnings.append(
            "The change runs against the usual seasonal move, so the seasonally adjusted "
            "change is larger than the raw one."
        )
    if len(earlier) < 5:
        warnings.append(f"Seasonal pattern from only {len(earlier)} earlier years.")
    return SeasonalOutput(
        latest_month=m,
        latest_change=c,
        typical_seasonal_change=s,
        adjusted_change=c - s,
        seasonal_share_of_change=share,
        years_used=len(earlier),
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Taylor rule
# --------------------------------------------------------------------------------------


class TaylorInput(CalcInput):
    inflation: float = Field(gt=-0.2, lt=1)
    output_gap: float = Field(gt=-0.5, lt=0.5, description="As a fraction of potential output")
    neutral_real_rate: float = Field(default=0.02, gt=-0.1, lt=0.2)
    inflation_target: float = Field(default=0.02, gt=-0.1, lt=0.2)
    inflation_weight: float = Field(default=0.5, ge=0, le=5)
    gap_weight: float = Field(default=0.5, ge=0, le=5)
    neutral_rate_range: tuple[float, float] | None = None
    output_gap_range: tuple[float, float] | None = None
    inflation_range: tuple[float, float] | None = None


class TaylorOutput(CalcOutput):
    prescription: float
    prescription_low: float
    prescription_high: float
    prescription_range_bp: float


@calc("macro.taylor_rule")
def taylor_rule(inputs: TaylorInput) -> TaylorOutput:
    """Taylor-rule policy rate, and its range across plausible inputs.

    rate = r* + inflation + a (inflation - target) + b (output gap). Taylor (1993) uses
    r* = 2%, target 2%, a = b = 0.5.
    """
    i = inputs

    def rule(rstar: float, gap: float, pi: float) -> float:
        return rstar + pi + i.inflation_weight * (pi - i.inflation_target) + i.gap_weight * gap

    p = rule(i.neutral_real_rate, i.output_gap, i.inflation)
    rs = i.neutral_rate_range or (i.neutral_real_rate, i.neutral_real_rate)
    gs = i.output_gap_range or (i.output_gap, i.output_gap)
    ps = i.inflation_range or (i.inflation, i.inflation)
    corners = [rule(a, b, c) for a in rs for b in gs for c in ps] + [p]
    lo, hi = min(corners), max(corners)
    warnings = []
    if (hi - lo) * 10_000 > 50:
        warnings.append("Plausible inputs move the prescription by more than 50bp.")
    return TaylorOutput(
        prescription=p,
        prescription_low=lo,
        prescription_high=hi,
        prescription_range_bp=(hi - lo) * 10_000,
        warnings=warnings,
    )
