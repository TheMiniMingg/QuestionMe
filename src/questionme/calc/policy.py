"""Policy and political events: exposure by segment, outcome scenarios, merger spreads,
event studies and tariff incidence.

Calculations behind the politics, policy and regulation pack (domain 10). References:
MacKinlay (1997) for the market-model event study; Mitchell and Pulvino (2001) for merger
arbitrage spreads; Amiti, Redding and Weinstein (2019) and Fajgelbaum et al. (2020) for who
pays a tariff.
"""

from __future__ import annotations

import math

import numpy as np
from pydantic import Field, model_validator
from scipy import stats as sps

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import arr

# --------------------------------------------------------------------------------------
# Exposure of earnings to a policy outcome
# --------------------------------------------------------------------------------------


class Segment(CalcInput):
    name: str = Field(min_length=1, max_length=200)
    revenue: float = Field(ge=0)
    operating_margin: float = Field(ge=-5, le=1)


class SegmentHit(CalcInput):
    segment: str = Field(min_length=1, max_length=200)
    revenue_change: float = Field(default=0.0, ge=-1, le=10)
    """Proportional change in the segment's revenue, e.g. -0.2 for a 20% fall."""
    margin_change: float = Field(default=0.0, ge=-5, le=1)
    """Absolute change in the segment's operating margin, e.g. -0.03 for three points."""


class PolicyScenario(CalcInput):
    name: str = Field(min_length=1, max_length=200)
    hits: list[SegmentHit] = Field(max_length=1000)
    probability: float | None = Field(default=None, ge=0, le=1)


class ExposureInput(CalcInput):
    segments: list[Segment] = Field(min_length=1, max_length=1000)
    scenarios: list[PolicyScenario] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def _check(self) -> ExposureInput:
        names = [s.name for s in self.segments]
        if len(set(names)) != len(names):
            raise ValueError("segment names must be unique")
        known = set(names)
        for sc in self.scenarios:
            for h in sc.hits:
                if h.segment not in known:
                    raise ValueError(f"scenario {sc.name!r} hits unknown segment {h.segment!r}")
        return self


class ScenarioResult(CalcRecord):
    name: str
    revenue: float
    operating_profit: float
    operating_profit_change: float
    operating_profit_change_share: float | None
    probability: float | None


class ExposureOutput(CalcOutput):
    total_revenue: float
    base_operating_profit: float
    policy_exposed_revenue_share: float
    """Revenue of segments that any scenario changes, as a share of total revenue."""
    exposed_segments: list[str]
    scenarios: list[ScenarioResult]
    worst_scenario: str
    worst_operating_profit_change_share: float | None
    expected_operating_profit_change: float | None
    """Probability-weighted change, when every scenario carries a probability."""


@calc("policy.exposure_scenario")
def exposure_scenario(inputs: ExposureInput) -> ExposureOutput:
    """Operating profit by policy scenario, from revenue and margin by segment."""
    seg = {s.name: s for s in inputs.segments}
    total_rev = sum(s.revenue for s in inputs.segments)
    if total_rev <= 0:
        raise CalcError("total revenue must be positive")
    base = sum(s.revenue * s.operating_margin for s in inputs.segments)
    exposed: set[str] = set()
    results: list[ScenarioResult] = []
    for sc in inputs.scenarios:
        rev = {n: s.revenue for n, s in seg.items()}
        margin = {n: s.operating_margin for n, s in seg.items()}
        for h in sc.hits:
            if h.revenue_change != 0 or h.margin_change != 0:
                exposed.add(h.segment)
            rev[h.segment] = rev[h.segment] * (1 + h.revenue_change)
            margin[h.segment] = margin[h.segment] + h.margin_change
        profit = sum(rev[n] * margin[n] for n in seg)
        change = profit - base
        results.append(
            ScenarioResult(
                name=sc.name,
                revenue=sum(rev.values()),
                operating_profit=profit,
                operating_profit_change=change,
                operating_profit_change_share=finite(change / abs(base)) if base else None,
                probability=sc.probability,
            )
        )
    worst = min(results, key=lambda r: r.operating_profit_change)
    expected = None
    probs = [r.probability for r in results]
    warnings: list[str] = []
    if all(p is not None for p in probs):
        total_p = sum(p for p in probs if p is not None)
        if abs(total_p - 1) > 1e-6:
            warnings.append(
                f"Scenario probabilities sum to {total_p:.3f}, not 1; the expected change "
                "assumes the remainder is a no-change outcome."
            )
        expected = sum(r.operating_profit_change * (r.probability or 0) for r in results)
    share = sum(seg[n].revenue for n in exposed) / total_rev
    if base <= 0:
        warnings.append("Base operating profit is not positive: profit-change shares are signed.")
    if share > 0.1:
        warnings.append(f"{share:.0%} of revenue sits in segments a scenario changes.")
    return ExposureOutput(
        total_revenue=total_rev,
        base_operating_profit=base,
        policy_exposed_revenue_share=share,
        exposed_segments=sorted(exposed),
        scenarios=results,
        worst_scenario=worst.name,
        worst_operating_profit_change_share=worst.operating_profit_change_share,
        expected_operating_profit_change=expected,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# A position whose payoff depends on an event outcome
# --------------------------------------------------------------------------------------


class Outcome(CalcInput):
    name: str = Field(min_length=1, max_length=200)
    probability: float = Field(ge=0, le=1)
    payoff: float
    """Profit or loss of the position in this outcome, in account currency."""


class EventScenariosInput(CalcInput):
    outcomes: list[Outcome] = Field(min_length=2, max_length=100)
    account_value: float = Field(gt=0)
    assumed_outcome: str | None = None
    """The outcome a plan takes as given, if any."""

    @model_validator(mode="after")
    def _check(self) -> EventScenariosInput:
        names = [o.name for o in self.outcomes]
        if len(set(names)) != len(names):
            raise ValueError("outcome names must be unique")
        if self.assumed_outcome is not None and self.assumed_outcome not in names:
            raise ValueError(f"assumed_outcome {self.assumed_outcome!r} is not an outcome")
        total = sum(o.probability for o in self.outcomes)
        if abs(total - 1) > 0.01:
            raise ValueError(f"outcome probabilities must sum to 1, got {total:.4f}")
        return self


class EventScenariosOutput(CalcOutput):
    expected_value: float
    expected_value_share: float
    """Expected value as a share of the account."""
    payoff_std: float
    probability_of_loss: float
    worst_outcome: str
    worst_payoff: float
    worst_loss_share: float
    """Loss in the worst outcome as a share of the account (0 when no outcome loses)."""
    outcome_probability: float | None
    """Probability of the assumed outcome."""
    payoff_if_assumed: float | None
    expected_value_gap: float | None
    """Payoff the plan expects minus the expected value across outcomes."""
    loss_if_wrong: float | None
    """Largest loss among the outcomes other than the assumed one (0 if none loses)."""
    loss_if_wrong_share: float | None


@calc("policy.event_scenarios")
def event_scenarios(inputs: EventScenariosInput) -> EventScenariosOutput:
    """Expected value, loss probability and loss-if-wrong for an event-driven position.

    Probabilities are renormalised to sum to exactly 1 (inputs within 0.01 are accepted).
    """
    total = sum(o.probability for o in inputs.outcomes)
    p = np.array([o.probability / total for o in inputs.outcomes])
    x = np.array([o.payoff for o in inputs.outcomes])
    ev = float(p @ x)
    sd = math.sqrt(max(float(p @ (x - ev) ** 2), 0.0))
    p_loss = float(p[x < 0].sum())
    w = int(np.argmin(x))
    acct = inputs.account_value
    outcome_p = payoff_assumed = gap = loss_wrong = loss_wrong_share = None
    warnings: list[str] = []
    if abs(total - 1) > 1e-9:
        warnings.append(f"Probabilities summed to {total:.4f} and were rescaled to 1.")
    if inputs.assumed_outcome is not None:
        k = [o.name for o in inputs.outcomes].index(inputs.assumed_outcome)
        outcome_p = float(p[k])
        payoff_assumed = float(x[k])
        gap = payoff_assumed - ev
        others = np.delete(x, k)
        loss_wrong = max(0.0, -float(others.min()))
        loss_wrong_share = loss_wrong / acct
        if outcome_p < 0.8 and loss_wrong_share > 0.02:
            warnings.append(
                f"The plan assumes an outcome with probability {outcome_p:.0%} and loses "
                f"{loss_wrong_share:.1%} of the account if it is wrong."
            )
    return EventScenariosOutput(
        expected_value=ev,
        expected_value_share=ev / acct,
        payoff_std=sd,
        probability_of_loss=p_loss,
        worst_outcome=inputs.outcomes[w].name,
        worst_payoff=float(x[w]),
        worst_loss_share=max(0.0, -float(x[w])) / acct,
        outcome_probability=outcome_p,
        payoff_if_assumed=payoff_assumed,
        expected_value_gap=gap,
        loss_if_wrong=loss_wrong,
        loss_if_wrong_share=loss_wrong_share,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Merger arbitrage
# --------------------------------------------------------------------------------------


class ClosingCase(CalcInput):
    label: str = Field(min_length=1, max_length=200)
    days: int = Field(gt=0, le=3650)


class MergerArbInput(CalcInput):
    offer_value: float = Field(gt=0)
    """Value of the offer per target share (cash plus stock at today's acquirer price)."""
    current_price: float = Field(gt=0)
    fallback_price: float = Field(gt=0)
    """Estimated target price if the deal breaks."""
    closing_cases: list[ClosingCase] = Field(min_length=1, max_length=20)


class ClosingResult(CalcRecord):
    label: str
    days: int
    annualized_return: float
    """(offer / price)^(365 / days) - 1 if the deal closes on that date."""


class MergerArbOutput(CalcOutput):
    implied_completion_probability: float
    """(price - fallback) / (offer - fallback): risk-neutral, ignoring time value."""
    gross_spread: float
    """(offer - price) / price."""
    gross_spread_amount: float
    downside_if_broken: float
    """(fallback - price) / price; negative when the price sits above the fallback."""
    upside_to_downside: float | None
    cases: list[ClosingResult]


@calc("policy.merger_arb")
def merger_arb(inputs: MergerArbInput) -> MergerArbOutput:
    """Completion probability, spread and annualised return implied by a merger spread."""
    o, p, f = inputs.offer_value, inputs.current_price, inputs.fallback_price
    if o <= f:
        raise CalcError("offer_value must exceed fallback_price")
    prob = (p - f) / (o - f)
    warnings: list[str] = []
    if p > o:
        warnings.append("The price is above the offer: the market expects a higher bid.")
    if p < f:
        warnings.append("The price is below the fallback estimate: the fallback looks too high.")
    cases = [
        ClosingResult(label=c.label, days=c.days, annualized_return=(o / p) ** (365.0 / c.days) - 1)
        for c in inputs.closing_cases
    ]
    if len(cases) > 1:
        lo = min(c.annualized_return for c in cases)
        hi = max(c.annualized_return for c in cases)
        if hi > 0 and lo < hi / 2:
            warnings.append("The annualised return more than halves on the later closing date.")
    down = p - f
    return MergerArbOutput(
        implied_completion_probability=prob,
        gross_spread=(o - p) / p,
        gross_spread_amount=o - p,
        downside_if_broken=(f - p) / p,
        upside_to_downside=finite((o - p) / down) if down > 0 else None,
        cases=cases,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Event study (market model)
# --------------------------------------------------------------------------------------


class EventStudyInput(CalcInput):
    asset_returns: list[float] = Field(min_length=30, max_length=100_000)
    market_returns: list[float] = Field(min_length=30, max_length=100_000)
    announcement_index: int = Field(ge=0)
    """Index of the announcement day in both series."""
    pre_window: int = Field(default=10, ge=1, le=250)
    """Days before the announcement in which a leak or run-up is measured."""
    post_window: int = Field(default=10, ge=1, le=250)
    estimation_length: int = Field(default=120, ge=20, le=5000)
    """Days used to fit the market model, ending the day before the pre-window."""
    entry_index: int | None = Field(default=None, ge=0)
    """Day a position was entered at the close; the post-entry return runs from the next day."""

    @model_validator(mode="after")
    def _check(self) -> EventStudyInput:
        n = len(self.asset_returns)
        if len(self.market_returns) != n:
            raise ValueError("asset_returns and market_returns must have the same length")
        a = self.announcement_index
        if a + self.post_window >= n:
            raise ValueError("the post-window runs past the end of the series")
        if a - self.pre_window < 20:
            raise ValueError("need at least 20 days before the pre-window to fit the model")
        if self.entry_index is not None and not (
            a - self.pre_window <= self.entry_index < a + self.post_window
        ):
            raise ValueError("entry_index must fall in the event window, before its last day")
        return self


class EventStudyOutput(CalcOutput):
    alpha: float
    beta: float
    residual_std: float
    estimation_days: int
    abnormal_returns: list[float]
    """Abnormal returns from the first pre-window day to the last post-window day."""
    car_pre: float
    car_event_day: float
    car_post: float
    car_total: float
    car_t_stat: float | None
    car_p_value: float | None
    """Two-sided, Student t with the estimation window's degrees of freedom."""
    pre_announcement_move_share: float | None
    """car_pre / (car_pre + car_event_day): the share of the move to the announcement close
    that happened before it. Can fall outside [0, 1] when the two parts have opposite signs."""
    post_entry_abnormal_return: float | None


@calc("policy.event_study")
def event_study(inputs: EventStudyInput) -> EventStudyOutput:
    """Market-model abnormal returns around an announcement (MacKinlay 1997).

    The model is fitted by OLS on the estimation window, which ends the day before the
    pre-window so that a leak does not contaminate beta. CARs are sums of abnormal returns.
    """
    y = arr(inputs.asset_returns, "asset_returns")
    m = arr(inputs.market_returns, "market_returns")
    a, pre, post = inputs.announcement_index, inputs.pre_window, inputs.post_window
    est_end = a - pre
    est_start = max(0, est_end - inputs.estimation_length)
    ye, me = y[est_start:est_end], m[est_start:est_end]
    warnings: list[str] = []
    if ye.size < inputs.estimation_length:
        warnings.append(f"Only {ye.size} days were available to fit the market model.")
    if float(np.var(me)) == 0:
        raise CalcError("market returns do not vary in the estimation window")
    beta = float(np.cov(ye, me, ddof=1)[0, 1] / np.var(me, ddof=1))
    alpha = float(ye.mean() - beta * me.mean())
    resid = ye - alpha - beta * me
    sd = float(np.sqrt(resid @ resid / (ye.size - 2)))
    lo, hi = a - pre, a + post + 1
    ar = y[lo:hi] - alpha - beta * m[lo:hi]
    car_pre = float(ar[:pre].sum())
    car_event = float(ar[pre])
    car_post = float(ar[pre + 1 :].sum())
    total = float(ar.sum())
    t = finite(total / (sd * math.sqrt(ar.size))) if sd > 0 else None
    to_close = car_pre + car_event
    share = finite(car_pre / to_close) if abs(to_close) > 1e-12 else None
    post_entry = None
    if inputs.entry_index is not None:
        post_entry = float(ar[inputs.entry_index - lo + 1 :].sum())
    if share is not None and share > 0.5:
        warnings.append("More than half the move came before the announcement.")
    if t is not None and abs(t) < 2:
        warnings.append("The cumulative abnormal return is within two standard errors of zero.")
    return EventStudyOutput(
        alpha=alpha,
        beta=beta,
        residual_std=sd,
        estimation_days=int(ye.size),
        abnormal_returns=[float(v) for v in ar],
        car_pre=car_pre,
        car_event_day=car_event,
        car_post=car_post,
        car_total=total,
        car_t_stat=t,
        car_p_value=float(2 * sps.t.sf(abs(t), ye.size - 2)) if t is not None else None,
        pre_announcement_move_share=share,
        post_entry_abnormal_return=post_entry,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Tariff incidence
# --------------------------------------------------------------------------------------


class TariffInput(CalcInput):
    revenue: float = Field(gt=0)
    cogs: float = Field(gt=0)
    imported_share_of_cogs: float = Field(ge=0, le=1)
    """Share of cost of goods that is imports subject to the tariff."""
    tariff_rate: float = Field(ge=0, le=10)
    supplier_absorption: float = Field(default=0.0, ge=0, le=1)
    """Share of the tariff the foreign supplier absorbs by cutting its price."""
    pass_through: float = Field(default=0.0, ge=0, le=1)
    """Share of the company's added cost it passes on to customers in price."""
    price_elasticity: float = Field(default=0.0, ge=-20, le=0)
    """Proportional volume change per proportional price change (zero or negative)."""


class TariffOutput(CalcOutput):
    affected_import_share_of_cogs: float
    tariff_rate: float
    tariff_cost: float
    """Added cost to the company: cogs x imported share x tariff x (1 - supplier absorption)."""
    cost_increase_share_of_cogs: float
    gross_profit_before: float
    gross_margin_before: float
    gross_profit_full_absorption: float
    gross_margin_full_absorption: float
    price_change_pass_through: float
    volume_change_pass_through: float
    gross_profit_pass_through: float
    gross_margin_pass_through: float
    gross_profit_change_share_pass_through: float | None
    price_rise_to_hold_margin: float
    """Price rise that keeps gross margin (a percentage) unchanged, before volume effects."""
    price_rise_to_hold_gross_profit: float
    """Price rise that keeps gross profit (an amount) unchanged, before volume effects."""


@calc("policy.tariff_impact")
def tariff_impact(inputs: TariffInput) -> TariffOutput:
    """Who pays a tariff, and what it does to gross margin under absorption and pass-through.

    Volume responds to the price change through a constant elasticity, floored at zero, and
    costs scale with volume.
    """
    r, c = inputs.revenue, inputs.cogs
    dc = c * inputs.imported_share_of_cogs * inputs.tariff_rate * (1 - inputs.supplier_absorption)
    gp0 = r - c
    gp_abs = r - c - dc
    dp = inputs.pass_through * dc / r
    q = max(0.0, 1 + inputs.price_elasticity * dp)
    rev_pt = q * r * (1 + dp)
    gp_pt = rev_pt - q * (c + dc)
    warnings: list[str] = []
    if c >= r:
        warnings.append("Cost of goods is at or above revenue before the tariff.")
    if q == 0:
        warnings.append("The elasticity wipes out all volume at the passed-through price.")
    if dc / c > 0.01:
        warnings.append(f"The tariff raises cost of goods by {dc / c:.1%}.")
    return TariffOutput(
        affected_import_share_of_cogs=inputs.imported_share_of_cogs,
        tariff_rate=inputs.tariff_rate,
        tariff_cost=dc,
        cost_increase_share_of_cogs=dc / c,
        gross_profit_before=gp0,
        gross_margin_before=gp0 / r,
        gross_profit_full_absorption=gp_abs,
        gross_margin_full_absorption=gp_abs / r,
        price_change_pass_through=dp,
        volume_change_pass_through=q - 1,
        gross_profit_pass_through=gp_pt,
        gross_margin_pass_through=gp_pt / rev_pt if rev_pt > 0 else 0.0,
        gross_profit_change_share_pass_through=finite((gp_pt - gp0) / abs(gp0)) if gp0 else None,
        price_rise_to_hold_margin=dc / c,
        price_rise_to_hold_gross_profit=dc / r,
        warnings=warnings,
    )
