"""Comparing a real position with the plan it was meant to follow.

Used by the trade check (:mod:`questionme.brokers.check`): every number a trade question
shows (how far the price was outside the plan's range, how many minutes after the deadline,
how much larger than planned) comes from here, so it is computed by tested code and cited.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc

Right = Literal["call", "put"]
SideName = Literal["buy", "sell"]


def _dt(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        out = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise CalcError(f"{value[:40]!r} is not an ISO 8601 time") from None
    if out.tzinfo is None:
        raise CalcError(f"{value[:40]!r} has no time zone")
    return out


def _day(value: str | None) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise CalcError(f"{value[:20]!r} is not an ISO date") from None


class ContractTerms(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, frozen=True)

    symbol: str = Field(min_length=1, max_length=20)
    side: SideName
    right: Right | None = None
    strike: float | None = Field(default=None, gt=0)
    expiry: str | None = None
    """ISO date."""

    @field_validator("symbol")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.strip().upper()


class ComparePlanInput(CalcInput):
    filled: ContractTerms
    quantity: float = Field(gt=0)
    """Contracts or shares filled (opened, for an entry; closed, for an exit)."""
    average_price: float | None = Field(default=None, ge=0)
    """Per share (an option's premium per share)."""
    multiplier: float = Field(default=1, gt=0)
    fees: float | None = Field(default=None, ge=0)
    executed_at: str
    """When the position was opened (or closed, for an exit): ISO 8601 with an offset."""
    time_known: bool = True
    """False when the export gave only the date: deadlines are compared by day."""
    planned: ContractTerms | None = None
    plan_quantity: float | None = Field(default=None, gt=0)
    plan_price_low: float | None = Field(default=None, ge=0)
    plan_price_high: float | None = Field(default=None, ge=0)
    plan_max_cost: float | None = Field(default=None, gt=0)
    plan_valid_from: str | None = None
    plan_valid_until: str | None = None
    price_tolerance_pct: float = Field(default=2, ge=0, le=100)
    size_tolerance_pct: float = Field(default=10, ge=0, le=1000)
    late_grace_minutes: float = Field(default=15, ge=0)
    signal_at: str | None = None
    """When the latest signal on the symbol before the fill was made."""
    note_at: str | None = None
    """When the nearest journal note on the symbol was written."""


class TermsRow(CalcRecord):
    symbol: str
    side: str
    right: str | None
    strike: float | None
    expiry: str | None
    quantity: float | None
    price: float | None
    """Filled: the average price. Planned: the worst price the plan allowed (the top of its
    range for a buy, the bottom for a sale)."""
    cost: float | None
    """Filled: price x quantity x multiplier. Planned: the plan's maximum cost."""


class ComparePlanOutput(CalcOutput):
    filled: TermsRow
    planned: TermsRow | None
    """Side by side with ``filled`` (the comparison a question shows)."""
    contract_differences: list[str]
    """Which of symbol, side, right, strike and expiry differ from the plan."""
    fill_strike: float | None
    plan_strike: float | None
    strike_difference: float | None
    fill_expiry: str | None
    plan_expiry: str | None
    expiry_difference_days: int | None
    fill_quantity: float
    plan_quantity: float | None
    quantity_difference: float | None
    quantity_difference_pct: float | None
    size_off_plan: bool
    average_price: float | None
    plan_price_low: float | None
    plan_price_high: float | None
    price_beyond_range: float | None
    """Per share, how much worse than the plan's range the price was (paid above the top
    for a buy, received below the bottom for a sale); ``None`` when inside it."""
    price_beyond_range_pct: float | None
    price_outside_range: bool
    extra_cost: float | None
    """``price_beyond_range`` x quantity x multiplier: dollars given up against the plan."""
    position_cost: float | None
    """Average price x quantity x multiplier (premium paid or received, before fees)."""
    plan_max_cost: float | None
    max_cost_excess: float | None
    over_max_cost: bool
    minutes_after_deadline: float | None
    hours_after_deadline: float | None
    days_after_deadline: int | None
    entered_late: bool
    hours_before_start: float | None
    entered_early: bool
    hours_after_signal: float | None
    hours_from_note: float | None
    """Fill time minus note time: positive when the note was written first."""


def _round(x: float | None, places: int = 4) -> float | None:
    return None if x is None else round(x, places)


def _row(
    terms: ContractTerms, quantity: float | None, price: float | None, cost: float | None
) -> TermsRow:
    return TermsRow(
        symbol=terms.symbol,
        side=terms.side,
        right=terms.right,
        strike=terms.strike,
        expiry=terms.expiry,
        quantity=quantity,
        price=price,
        cost=cost,
    )


@calc("trades.compare_to_plan")
def compare_to_plan(inputs: ComparePlanInput) -> ComparePlanOutput:
    """How a real position differs from its plan: contract, size, price range, cost and timing.

    Prices are per share; ``multiplier`` turns them into dollars (100 for a standard equity
    option). A fill counts as outside the price range only when it is worse than the range
    by more than ``price_tolerance_pct``, and off-size only beyond ``size_tolerance_pct``.
    Late means after ``plan_valid_until`` plus ``late_grace_minutes``; with ``time_known``
    False (a date-only export) only a later calendar day counts as late.
    """
    warnings: list[str] = []
    f, p = inputs.filled, inputs.planned
    when = _dt(inputs.executed_at)
    assert when is not None
    differences: list[str] = []
    strike_diff = expiry_days = None
    if p is not None:
        for name in ("symbol", "side", "right", "strike", "expiry"):
            if getattr(f, name) != getattr(p, name):
                differences.append(name)
        if f.strike is not None and p.strike is not None:
            strike_diff = f.strike - p.strike
        fe, pe = _day(f.expiry), _day(p.expiry)
        if fe is not None and pe is not None:
            expiry_days = (fe - pe).days
    qty = inputs.quantity
    qty_diff = qty_pct = None
    size_off = False
    if inputs.plan_quantity is not None:
        qty_diff = qty - inputs.plan_quantity
        qty_pct = qty_diff / inputs.plan_quantity * 100
        size_off = abs(qty_pct) > inputs.size_tolerance_pct + 1e-9
    price = inputs.average_price
    low, high = inputs.plan_price_low, inputs.plan_price_high
    if low is not None and high is not None and low > high:
        raise CalcError("plan_price_low is above plan_price_high")
    beyond = beyond_pct = extra = None
    outside = False
    if price is not None and p is not None:
        side = f.side
        if side == "buy" and high is not None and price > high:
            beyond = price - high
            beyond_pct = beyond / high * 100 if high > 0 else None
        elif side == "sell" and low is not None and price < low:
            beyond = low - price
            beyond_pct = beyond / low * 100 if low > 0 else None
        if beyond is not None:
            outside = beyond_pct is None or beyond_pct > inputs.price_tolerance_pct + 1e-9
            extra = beyond * qty * inputs.multiplier
    elif price is None and (low is not None or high is not None):
        warnings.append("no fill price, so the price range was not checked")
    cost = price * qty * inputs.multiplier if price is not None else None
    excess = None
    over_cost = False
    if cost is not None and inputs.plan_max_cost is not None:
        excess = cost - inputs.plan_max_cost
        over_cost = excess > inputs.plan_max_cost * inputs.price_tolerance_pct / 100 + 1e-9
    minutes_late = days_late = None
    late = False
    deadline = _dt(inputs.plan_valid_until)
    if deadline is not None:
        if inputs.time_known:
            minutes_late = (when - deadline).total_seconds() / 60
            late = minutes_late > inputs.late_grace_minutes
        else:
            days_late = (when.date() - deadline.astimezone(when.tzinfo).date()).days
            late = days_late > 0
    start = _dt(inputs.plan_valid_from)
    hours_early = None
    early = False
    if start is not None:
        if inputs.time_known:
            hours_early = (start - when).total_seconds() / 3600
            early = hours_early > inputs.late_grace_minutes / 60
        else:
            early = when.date() < start.astimezone(when.tzinfo).date()
            hours_early = (start - when).total_seconds() / 3600 if early else None
    signal = _dt(inputs.signal_at)
    note = _dt(inputs.note_at)
    if not inputs.time_known:
        warnings.append("the export gave no time of day; times are compared by calendar day")
    return ComparePlanOutput(
        filled=_row(f, qty, _round(price), _round(cost, 2)),
        planned=_row(
            p, inputs.plan_quantity, (high if p.side == "buy" else low), inputs.plan_max_cost
        )
        if p is not None
        else None,
        contract_differences=differences,
        fill_strike=f.strike,
        plan_strike=p.strike if p else None,
        strike_difference=_round(strike_diff),
        fill_expiry=f.expiry,
        plan_expiry=p.expiry if p else None,
        expiry_difference_days=expiry_days,
        fill_quantity=qty,
        plan_quantity=inputs.plan_quantity,
        quantity_difference=_round(qty_diff),
        quantity_difference_pct=_round(qty_pct, 1),
        size_off_plan=size_off,
        average_price=_round(price),
        plan_price_low=low,
        plan_price_high=high,
        price_beyond_range=_round(beyond),
        price_beyond_range_pct=_round(beyond_pct, 1),
        price_outside_range=outside,
        extra_cost=_round(extra, 2),
        position_cost=_round(cost, 2),
        plan_max_cost=inputs.plan_max_cost,
        max_cost_excess=_round(excess, 2),
        over_max_cost=over_cost,
        minutes_after_deadline=_round(minutes_late, 1),
        hours_after_deadline=_round(minutes_late / 60, 1) if minutes_late is not None else None,
        days_after_deadline=days_late,
        entered_late=late,
        hours_before_start=_round(hours_early, 1),
        entered_early=early,
        hours_after_signal=_round((when - signal) / timedelta(hours=1), 1) if signal else None,
        hours_from_note=_round((when - note) / timedelta(hours=1), 1) if note else None,
        warnings=warnings,
    )
