# pyright: reportArgumentType=false
"""Calculations for the wave 3 equity packs (W13): fundamentals and accounting, valuation,
flows and positioning, sector and industry dynamics, international and currency.

References (paraphrased; see each pack's ``sources.toml``): Sloan (1996) on accruals;
Beneish (1999) on the M-score; Damodaran on discounted cash flow, the equity bridge and
the cost of capital; Gordon (1962) on constant-growth value; Cheng and Madhavan (2009) on
leveraged ETF rebalancing; Moskowitz, Ooi and Pedersen (2012) on time-series momentum;
SEC Rule 10b-18 on issuer repurchases; Herfindahl-Hirschman concentration; covered interest
parity.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

import numpy as np
from pydantic import Field, model_validator
from scipy import optimize as sopt

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc
from questionme.calc._util import arr


def _norm_label(label: str) -> str:
    """Compare category labels loosely: case, spaces and hyphens do not matter."""
    return "_".join(label.strip().lower().replace("-", " ").split())


def _ratio(num: float, den: float) -> float | None:
    return num / den if den != 0 else None


# ======================================================================================
# Fundamentals and accounting
# ======================================================================================


class SharePeriod(CalcInput):
    label: str = Field(min_length=1, max_length=50)
    diluted_shares: float = Field(gt=0)
    sbc: float = Field(ge=0)
    """Stock-based compensation expense in the period."""
    free_cash_flow: float
    buyback_spend: float = Field(default=0.0, ge=0)


class SbcDilutionInput(CalcInput):
    periods: list[SharePeriod] = Field(min_length=2, max_length=200)
    """Oldest first. The first period sets the share-count base; totals of pay, cash flow and
    buybacks cover the periods after it."""
    periods_per_year: float = Field(default=1.0, gt=0, le=12)
    """1 for yearly periods, 4 for quarters: converts per-period dilution to a yearly rate."""


class SbcDilutionOutput(CalcOutput):
    share_count_change: float
    """Diluted shares, last over first, minus one."""
    net_dilution_per_period: float
    """Geometric average change in diluted shares per period (positive = dilution)."""
    net_dilution_per_year: float
    """The same rate compounded to a year with ``periods_per_year``."""
    sbc_total: float
    free_cash_flow_total: float
    fcf_after_sbc: float
    """Free cash flow minus stock-based pay: what is left if pay were in cash."""
    sbc_share_of_fcf: float | None
    """Stock-based pay / free cash flow (None when free cash flow is not positive)."""
    buyback_total: float
    buyback_share_of_fcf: float | None
    """Buyback spending / free cash flow (None when free cash flow is not positive)."""
    buybacks_to_sbc: float | None
    buybacks_absorbed_by_dilution: bool
    """True when money was spent on buybacks and the share count still did not fall."""


@calc("fundamentals.sbc_dilution")
def sbc_dilution(inputs: SbcDilutionInput) -> SbcDilutionOutput:
    """How much stock-based pay dilutes holders and how much of free cash flow it is.

    Adjusted figures that add back stock-based pay treat it as free; it is a real cost paid
    in shares, and buybacks that only offset it return nothing to holders."""
    p = inputs.periods
    first, last = p[0].diluted_shares, p[-1].diluted_shares
    n = len(p) - 1
    sbc = sum(x.sbc for x in p[1:])
    fcf = sum(x.free_cash_flow for x in p[1:])
    bb = sum(x.buyback_spend for x in p[1:])
    return SbcDilutionOutput(
        share_count_change=last / first - 1,
        net_dilution_per_period=(last / first) ** (1 / n) - 1,
        net_dilution_per_year=(last / first) ** (inputs.periods_per_year / n) - 1,
        sbc_total=sbc,
        free_cash_flow_total=fcf,
        fcf_after_sbc=fcf - sbc,
        sbc_share_of_fcf=sbc / fcf if fcf > 0 else None,
        buyback_total=bb,
        buyback_share_of_fcf=bb / fcf if fcf > 0 else None,
        buybacks_to_sbc=_ratio(bb, sbc),
        buybacks_absorbed_by_dilution=bb > 0 and last >= first,
        warnings=["Free cash flow is not positive over the window."] if fcf <= 0 else [],
    )


class Adjustment(CalcInput):
    category: str = Field(min_length=1, max_length=100)
    amount: float
    """Added to the reported figure to reach the adjusted one (positive raises it)."""


class AdjustedPeriod(CalcInput):
    label: str = Field(min_length=1, max_length=50)
    reported: float
    adjustments: list[Adjustment] = Field(default_factory=list, max_length=100)


class AdjustedInput(CalcInput):
    periods: list[AdjustedPeriod] = Field(min_length=1, max_length=200)
    """Oldest first."""
    recurring_min_periods: int = Field(default=3, ge=2)
    """A 'one-time' category seen in at least this many periods counts as recurring."""
    sbc_categories: list[str] = Field(
        default_factory=lambda: ["stock_based_compensation"], max_length=20
    )
    ongoing_categories: list[str] = Field(
        default_factory=lambda: [
            "amortization_of_intangibles",
            "amortization_of_intangible_assets",
            "amortization_of_acquired_intangibles",
            "amortization_of_acquired_intangible_assets",
        ],
        max_length=20,
    )
    """Adjustments the company does not call one-time (labels compared loosely). They and
    the stock-pay categories never count as recurring 'one-time' charges, since they recur
    by nature and are not claimed otherwise."""


class AdjustedRow(CalcRecord):
    label: str
    reported: float
    adjusted: float
    gap: float
    gap_share: float | None
    """gap / |adjusted| (None when adjusted is zero)."""


class AdjustedOutput(CalcOutput):
    rows: list[AdjustedRow]
    reported_total: float
    adjusted_total: float
    gap_total: float
    gap_share_total: float | None
    """Total gap / |total adjusted|: the share of adjusted earnings the adjustments make."""
    recurring_categories: list[str]
    """Categories presented as one-time that appear in ``recurring_min_periods`` or more
    periods (stock pay and ``ongoing_categories`` are left out)."""
    recurring_category_count: int
    """How many categories recur (the count checks compare; the list names them)."""
    recurring_adjustment_share: float | None
    """Share of all upward adjustments that come from recurring categories."""
    excludes_sbc: bool
    reported_growth: float | None
    adjusted_growth: float | None


@calc("fundamentals.adjusted_vs_reported")
def adjusted_vs_reported(inputs: AdjustedInput) -> AdjustedOutput:
    """Reconcile adjusted (non-GAAP) to reported figures: how big the gap is, whether
    'one-time' items recur, and whether stock-based pay is added back."""
    rows: list[AdjustedRow] = []
    seen: dict[str, int] = {}
    up_by_cat: dict[str, float] = {}
    for p in inputs.periods:
        adj = p.reported + sum(a.amount for a in p.adjustments)
        gap = adj - p.reported
        rows.append(
            AdjustedRow(
                label=p.label,
                reported=p.reported,
                adjusted=adj,
                gap=gap,
                gap_share=gap / abs(adj) if adj != 0 else None,
            )
        )
        for cat in {_norm_label(a.category) for a in p.adjustments}:
            seen[cat] = seen.get(cat, 0) + 1
        for a in p.adjustments:
            if a.amount > 0:
                key = _norm_label(a.category)
                up_by_cat[key] = up_by_cat.get(key, 0.0) + a.amount
    not_one_time = {_norm_label(c) for c in [*inputs.sbc_categories, *inputs.ongoing_categories]}
    recurring = sorted(
        c for c, k in seen.items() if k >= inputs.recurring_min_periods and c not in not_one_time
    )
    up_total = sum(up_by_cat.values())
    rep = sum(r.reported for r in rows)
    adj = sum(r.adjusted for r in rows)

    def growth(a: float, b: float) -> float | None:
        return b / a - 1 if a > 0 and b > 0 else None

    return AdjustedOutput(
        rows=rows,
        reported_total=rep,
        adjusted_total=adj,
        gap_total=adj - rep,
        gap_share_total=(adj - rep) / abs(adj) if adj != 0 else None,
        recurring_categories=recurring,
        recurring_category_count=len(recurring),
        recurring_adjustment_share=(
            sum(up_by_cat.get(c, 0.0) for c in recurring) / up_total if up_total > 0 else None
        ),
        excludes_sbc=any(
            _norm_label(a.category) in {_norm_label(c) for c in inputs.sbc_categories}
            and a.amount > 0
            for p in inputs.periods
            for a in p.adjustments
        ),
        reported_growth=growth(rows[0].reported, rows[-1].reported) if len(rows) > 1 else None,
        adjusted_growth=growth(rows[0].adjusted, rows[-1].adjusted) if len(rows) > 1 else None,
        warnings=(
            [
                f"Only {len(rows)} periods: too few to tell whether a 'one-time' charge recurs "
                f"(that needs {inputs.recurring_min_periods})."
            ]
            if len(rows) < inputs.recurring_min_periods
            else []
        ),
    )


class AccrualPeriod(CalcInput):
    label: str = Field(min_length=1, max_length=50)
    net_income: float
    operating_cash_flow: float
    total_assets_start: float = Field(gt=0)
    total_assets_end: float = Field(gt=0)


class AccrualsInput(CalcInput):
    periods: list[AccrualPeriod] = Field(min_length=1, max_length=200)


class AccrualRow(CalcRecord):
    label: str
    accruals: float
    accruals_ratio: float
    """(net income - operating cash flow) / average total assets."""
    cash_conversion: float | None
    """Operating cash flow / net income (None when net income is not positive)."""


class AccrualsOutput(CalcOutput):
    rows: list[AccrualRow]
    latest_accruals_ratio: float
    mean_accruals_ratio: float
    latest_cash_conversion: float | None
    periods_income_above_cash: int


@calc("fundamentals.accruals")
def accruals(inputs: AccrualsInput) -> AccrualsOutput:
    """Earnings ahead of cash: the accruals ratio (Sloan 1996), cash-flow version.

    High accruals mean reported profit is running ahead of the cash it brings in; Sloan found
    the accrual part of earnings persists less than the cash part."""
    rows = []
    for p in inputs.periods:
        acc = p.net_income - p.operating_cash_flow
        avg = (p.total_assets_start + p.total_assets_end) / 2
        rows.append(
            AccrualRow(
                label=p.label,
                accruals=acc,
                accruals_ratio=acc / avg,
                cash_conversion=(
                    p.operating_cash_flow / p.net_income if p.net_income > 0 else None
                ),
            )
        )
    return AccrualsOutput(
        rows=rows,
        latest_accruals_ratio=rows[-1].accruals_ratio,
        mean_accruals_ratio=float(np.mean([r.accruals_ratio for r in rows])),
        latest_cash_conversion=rows[-1].cash_conversion,
        periods_income_above_cash=sum(r.accruals > 0 for r in rows),
    )


class WorkingCapitalPeriod(CalcInput):
    label: str = Field(min_length=1, max_length=50)
    revenue: float = Field(gt=0)
    cost_of_goods_sold: float = Field(gt=0)
    receivables: float = Field(ge=0)
    inventory: float = Field(default=0.0, ge=0)
    payables: float = Field(default=0.0, ge=0)
    days: float = Field(default=365.0, gt=0, le=366)
    """Days in the period (365 for a year, about 91 for a quarter)."""


class WorkingCapitalInput(CalcInput):
    periods: list[WorkingCapitalPeriod] = Field(min_length=2, max_length=200)
    """Oldest first, all the same period length."""


class WorkingCapitalRow(CalcRecord):
    label: str
    dso: float
    """Days sales outstanding: receivables / revenue x days."""
    dio: float
    dpo: float
    cash_conversion_cycle: float


class WorkingCapitalOutput(CalcOutput):
    rows: list[WorkingCapitalRow]
    revenue_growth: float
    """Last period over first, minus one."""
    receivables_growth: float | None
    inventory_growth: float | None
    receivables_minus_revenue_growth: float | None
    """Receivables growth minus revenue growth (positive: receivables outrun sales)."""
    inventory_minus_cogs_growth: float | None
    dso_change: float
    dio_change: float
    ccc_change: float


@calc("fundamentals.working_capital")
def working_capital(inputs: WorkingCapitalInput) -> WorkingCapitalOutput:
    """Days sales outstanding, inventory and payable days, and whether receivables or
    inventory are growing faster than the sales they should follow."""
    rows = []
    for p in inputs.periods:
        dso = p.receivables / p.revenue * p.days
        dio = p.inventory / p.cost_of_goods_sold * p.days
        dpo = p.payables / p.cost_of_goods_sold * p.days
        rows.append(
            WorkingCapitalRow(
                label=p.label, dso=dso, dio=dio, dpo=dpo, cash_conversion_cycle=dso + dio - dpo
            )
        )
    a, b = inputs.periods[0], inputs.periods[-1]
    if len({p.days for p in inputs.periods}) > 1:
        raise CalcError("periods must all have the same length (days)")
    rev_g = b.revenue / a.revenue - 1
    cogs_g = b.cost_of_goods_sold / a.cost_of_goods_sold - 1
    rec_g = b.receivables / a.receivables - 1 if a.receivables > 0 else None
    inv_g = b.inventory / a.inventory - 1 if a.inventory > 0 else None
    return WorkingCapitalOutput(
        rows=rows,
        revenue_growth=rev_g,
        receivables_growth=rec_g,
        inventory_growth=inv_g,
        receivables_minus_revenue_growth=rec_g - rev_g if rec_g is not None else None,
        inventory_minus_cogs_growth=inv_g - cogs_g if inv_g is not None else None,
        dso_change=rows[-1].dso - rows[0].dso,
        dio_change=rows[-1].dio - rows[0].dio,
        ccc_change=rows[-1].cash_conversion_cycle - rows[0].cash_conversion_cycle,
    )


class OrganicGrowthInput(CalcInput):
    prior_revenue: float = Field(gt=0)
    current_revenue: float = Field(ge=0)
    acquired_revenue: float = Field(default=0.0, ge=0)
    """Current-period revenue from businesses bought since the prior period."""
    divested_revenue: float = Field(default=0.0, ge=0)
    """Prior-period revenue from businesses sold since."""
    fx_effect: float = 0.0
    """Change in current revenue caused by currency translation (positive = helped)."""


class OrganicGrowthOutput(CalcOutput):
    reported_growth: float
    organic_growth: float
    acquisition_contribution: float
    fx_contribution: float
    divestiture_contribution: float
    organic_share_of_growth: float | None
    """Organic growth / reported growth (None when reported growth is zero)."""


@calc("fundamentals.organic_growth")
def organic_growth(inputs: OrganicGrowthInput) -> OrganicGrowthOutput:
    """Split reported revenue growth into organic growth, acquisitions, divestitures and
    currency translation."""
    base = inputs.prior_revenue - inputs.divested_revenue
    if base <= 0:
        raise CalcError("divested revenue must be smaller than prior revenue")
    p = inputs.prior_revenue
    rep = inputs.current_revenue / p - 1
    organic_cur = inputs.current_revenue - inputs.acquired_revenue - inputs.fx_effect
    org = organic_cur / base - 1
    return OrganicGrowthOutput(
        reported_growth=rep,
        organic_growth=org,
        acquisition_contribution=inputs.acquired_revenue / p,
        fx_contribution=inputs.fx_effect / p,
        divestiture_contribution=-inputs.divested_revenue / p,
        organic_share_of_growth=org / rep if rep != 0 else None,
        warnings=(
            ["Organic growth is measured on the base without divested revenue."]
            if inputs.divested_revenue
            else []
        ),
    )


class BeneishYear(CalcInput):
    receivables: float = Field(ge=0)
    sales: float = Field(gt=0)
    cost_of_goods_sold: float = Field(ge=0)
    current_assets: float = Field(ge=0)
    net_ppe: float = Field(ge=0)
    securities: float = Field(default=0.0, ge=0)
    total_assets: float = Field(gt=0)
    depreciation: float = Field(ge=0)
    sga: float = Field(ge=0)
    income_continuing_ops: float
    operating_cash_flow: float
    current_liabilities: float = Field(ge=0)
    long_term_debt: float = Field(ge=0)


class BeneishInput(CalcInput):
    prior: BeneishYear
    current: BeneishYear
    threshold: float = -1.78
    """Beneish (1999) cut-off for the eight-variable model."""


class BeneishOutput(CalcOutput):
    dsri: float
    gmi: float
    aqi: float
    sgi: float
    depi: float
    sgai: float
    lvgi: float
    tata: float
    m_score: float
    above_threshold: bool
    largest_contributor: str
    """The index whose weighted deviation from a neutral value of 1 (0 for TATA) adds most."""


_BENEISH = {
    "dsri": 0.920,
    "gmi": 0.528,
    "aqi": 0.404,
    "sgi": 0.892,
    "depi": 0.115,
    "sgai": -0.172,
    "tata": 4.679,
    "lvgi": -0.327,
}


@calc("fundamentals.beneish_m_score")
def beneish_m_score(inputs: BeneishInput) -> BeneishOutput:
    """Beneish (1999) eight-variable M-score: a screen for earnings manipulation built from
    receivables, margins, asset quality, growth, depreciation, overheads, accruals and
    leverage. A screen, not proof: growth companies score high without manipulating."""
    a, b = inputs.prior, inputs.current

    def gm(y: BeneishYear) -> float:
        return (y.sales - y.cost_of_goods_sold) / y.sales

    def aq(y: BeneishYear) -> float:
        return 1 - (y.current_assets + y.net_ppe + y.securities) / y.total_assets

    def dep(y: BeneishYear) -> float:
        d = y.depreciation + y.net_ppe
        if d == 0:
            raise CalcError("depreciation plus net PP&E is zero")
        return y.depreciation / d

    def div(x: float, y: float, what: str) -> float:
        if y == 0:
            raise CalcError(f"{what}: the prior-year value is zero, so the index is undefined")
        return x / y

    if a.receivables == 0 or gm(b) == 0 or aq(a) == 0 or dep(b) == 0 or a.sga == 0:
        raise CalcError("a prior-year base (receivables, SG&A, margin or asset quality) is zero")
    lev_a = (a.current_liabilities + a.long_term_debt) / a.total_assets
    lev_b = (b.current_liabilities + b.long_term_debt) / b.total_assets
    v = {
        "dsri": (b.receivables / b.sales) / (a.receivables / a.sales),
        "gmi": gm(a) / gm(b),
        "aqi": aq(b) / aq(a),
        "sgi": b.sales / a.sales,
        "depi": dep(a) / dep(b),
        "sgai": (b.sga / b.sales) / (a.sga / a.sales),
        "lvgi": div(lev_b, lev_a, "leverage"),
        "tata": (b.income_continuing_ops - b.operating_cash_flow) / b.total_assets,
    }
    m = -4.84 + sum(_BENEISH[k] * v[k] for k in _BENEISH)
    contrib = {k: _BENEISH[k] * (v[k] - (0 if k == "tata" else 1)) for k in _BENEISH}
    return BeneishOutput(
        **v,
        m_score=m,
        above_threshold=m > inputs.threshold,
        largest_contributor=max(contrib, key=lambda k: contrib[k]),
    )


class CashRunwayInput(CalcInput):
    cash: float = Field(ge=0)
    monthly_net_burn: list[float] = Field(min_length=1, max_length=600)
    """Recent months of net cash used (positive = burning cash), oldest first."""
    undrawn_credit: float = Field(default=0.0, ge=0)
    minimum_cash: float = Field(default=0.0, ge=0)
    """Cash the business cannot go below (covenants, working capital)."""


class CashRunwayOutput(CalcOutput):
    average_burn: float
    latest_burn: float
    burn_trend_per_month: float | None
    """Slope of burn over time (positive = burning faster)."""
    months_of_runway: float | None
    """(cash - minimum cash) / the higher of the average and the latest month's burn: the
    shorter runway, so a burn that is rising is not averaged away (None when not burning)."""
    months_of_runway_average: float | None
    """(cash - minimum cash) / average burn."""
    months_of_runway_latest: float | None
    """(cash - minimum cash) / the latest month's burn."""
    months_of_runway_trend: float | None
    """Months until cash runs out if burn keeps rising at ``burn_trend_per_month`` from the
    latest month (None unless burn is rising)."""
    months_with_credit: float | None
    """Like ``months_of_runway``, with the undrawn credit added to the cash."""


@calc("fundamentals.cash_runway")
def cash_runway(inputs: CashRunwayInput) -> CashRunwayOutput:
    """Months of cash left at the recent burn rate (the higher of the average and the latest
    month), with and without undrawn credit, and when burn keeps rising."""
    b = arr(inputs.monthly_net_burn, "monthly_net_burn")
    avg = float(b.mean())
    last = float(b[-1])
    usable = inputs.cash - inputs.minimum_cash
    slope = float(np.polyfit(np.arange(b.size), b, 1)[0]) if b.size >= 3 else None
    burn = max(avg, last)
    trend: float | None = None
    warnings = ["Usable cash is already below the minimum."] if usable < 0 else []
    if slope is not None and slope > 0 and last > 0 and usable > 0:
        # Burn starts at the latest month and grows by `slope` a month: the cash spent by
        # month t is last * t + slope * t**2 / 2.
        trend = (-last + math.sqrt(last * last + 2 * slope * usable)) / slope
        warnings.append(
            f"Burn is rising by about {slope:.4g} a month. If it keeps rising, usable cash "
            f"lasts about {trend:.1f} months, not {usable / burn:.1f}."
        )
    return CashRunwayOutput(
        average_burn=avg,
        latest_burn=last,
        burn_trend_per_month=slope,
        months_of_runway=usable / burn if burn > 0 else None,
        months_of_runway_average=usable / avg if avg > 0 else None,
        months_of_runway_latest=usable / last if last > 0 else None,
        months_of_runway_trend=trend,
        months_with_credit=(usable + inputs.undrawn_credit) / burn if burn > 0 else None,
        warnings=warnings,
    )


# ======================================================================================
# Valuation
# ======================================================================================


class DcfInput(CalcInput):
    cash_flows: list[float] = Field(min_length=1, max_length=100)
    """Free cash flow for years 1..N."""
    discount_rate: float = Field(gt=-0.5, lt=1)
    terminal_growth: float | None = Field(default=None, gt=-0.5, lt=1)
    terminal_multiple: float | None = Field(default=None, gt=0)
    """Exit multiple of the final year's cash flow, instead of a growth rate."""
    mid_year: bool = False
    terminal_reinvestment_rate: float | None = Field(default=None, ge=-1, le=2)
    """Share of after-tax operating profit reinvested after the forecast (net capital spending
    plus the rise in working capital, over after-tax operating profit). Optional: with
    ``terminal_return_on_capital`` it gives the growth the reinvestment pays for."""
    terminal_return_on_capital: float | None = Field(default=None, gt=-1, lt=5)
    """Return on new invested capital assumed after the forecast."""

    @model_validator(mode="after")
    def _one_terminal(self) -> DcfInput:
        if (self.terminal_growth is None) == (self.terminal_multiple is None):
            raise ValueError("give terminal_growth or terminal_multiple, exactly one")
        return self


class DcfOutput(CalcOutput):
    pv_explicit: float
    terminal_value: float
    """Value at the end of year N, before discounting."""
    pv_terminal: float
    enterprise_value: float
    terminal_share: float | None
    """Present value of the terminal value / total value."""
    implied_exit_multiple: float | None
    """Terminal value / final-year cash flow."""
    implied_terminal_growth: float | None
    """Growth rate a given exit multiple implies (Gordon model, inverted)."""
    growth_paid_for: float | None
    """Terminal reinvestment rate x return on new capital: the growth the reinvestment can
    pay for (None unless both are given)."""
    unfunded_growth: float | None
    """Terminal growth (stated or implied) minus ``growth_paid_for``: growth the model books
    without the reinvestment to pay for it (None unless both are given)."""


def _dcf(cfs: list[float], r: float, g: float | None, mult: float | None, mid: bool):
    n = len(cfs)
    shift = 0.5 if mid else 0.0
    pv = sum(cf / (1 + r) ** (t + 1 - shift) for t, cf in enumerate(cfs))
    last = cfs[-1]
    if g is not None:
        if g >= r:
            raise CalcError(
                "terminal growth is at or above the discount rate: the constant-growth value "
                "is undefined (infinite)"
            )
        tv = last * (1 + g) / (r - g)
    else:
        if mult is None:  # pragma: no cover - validated
            raise CalcError("no terminal assumption")
        tv = last * mult
    # A growth (Gordon) terminal value is the value of flows that, under the mid-year
    # convention, also arrive mid-year: discount it on the same timing as the flows before it.
    # An exit multiple prices a sale at the end of year n, so it is discounted a full n years
    # either way (Rosenbaum and Pearl, *Investment Banking*, ch. 3).
    pv_tv = tv / (1 + r) ** (n - shift if g is not None else n)
    return pv, tv, pv_tv


@calc("valuation.dcf")
def dcf(inputs: DcfInput) -> DcfOutput:
    """Discounted cash flow value with a constant-growth (Gordon) or exit-multiple terminal
    value, and how much of the value the terminal value carries."""
    r, g = inputs.discount_rate, inputs.terminal_growth
    pv, tv, pv_tv = _dcf(inputs.cash_flows, r, g, inputs.terminal_multiple, inputs.mid_year)
    ev = pv + pv_tv
    last = inputs.cash_flows[-1]
    implied_g = None
    if inputs.terminal_multiple is not None:
        # tv = last (1+g)/(r-g)  =>  g = (m r - 1) / (m + 1)
        m = inputs.terminal_multiple
        implied_g = (m * r - 1) / (m + 1)
    warnings = []
    growth = g if g is not None else implied_g
    if growth is not None and growth > 0.04:
        warnings.append(
            f"Terminal growth of {growth:.1%} is above 4%, more than long-run nominal growth "
            "in most developed economies; no company can outgrow the economy forever, so "
            "compare it with the risk-free rate of the model's currency."
        )
    paid_for = unfunded = None
    rr, roc = inputs.terminal_reinvestment_rate, inputs.terminal_return_on_capital
    if rr is not None and roc is not None and growth is not None:
        paid_for = rr * roc
        unfunded = growth - paid_for
        if unfunded > 0.01:
            warnings.append(
                f"Terminal growth of {growth:.1%} is more than the {paid_for:.1%} that "
                "reinvestment at the assumed return pays for (growth = reinvestment rate x "
                "return on new capital)."
            )
    if last <= 0:
        warnings.append("The final-year cash flow is not positive, so the terminal value is not.")
    return DcfOutput(
        pv_explicit=pv,
        terminal_value=tv,
        pv_terminal=pv_tv,
        enterprise_value=ev,
        terminal_share=pv_tv / ev if ev > 0 else None,
        implied_exit_multiple=tv / last if last != 0 else None,
        implied_terminal_growth=implied_g,
        growth_paid_for=paid_for,
        unfunded_growth=unfunded,
        warnings=warnings,
    )


class DcfSensitivityInput(CalcInput):
    cash_flows: list[float] = Field(min_length=1, max_length=100)
    discount_rate: float = Field(gt=-0.5, lt=1)
    terminal_growth: float = Field(gt=-0.5, lt=1)
    rate_shifts: list[float] = Field(
        default_factory=lambda: [-0.01, 0.0, 0.01], min_length=1, max_length=21
    )
    growth_shifts: list[float] = Field(
        default_factory=lambda: [-0.01, 0.0, 0.01], min_length=1, max_length=21
    )
    rate_bump: float = Field(default=0.01, gt=0, le=0.05)

    @model_validator(mode="after")
    def _small_shifts(self) -> DcfSensitivityInput:
        if any(abs(x) > 0.2 for x in [*self.rate_shifts, *self.growth_shifts]):
            raise ValueError("shifts must be within +/- 0.2 (20 points)")
        return self

    """Shift used for the headline rate sensitivity and duration."""


class DcfGridRow(CalcRecord):
    discount_rate: float
    terminal_growth: float
    value: float | None
    """None where growth is at or above the rate."""


class DcfSensitivityOutput(CalcOutput):
    base_value: float
    value_rate_up: float
    value_rate_down: float
    change_rate_up: float
    """Relative change in value when the discount rate rises by ``rate_bump``."""
    change_rate_down: float
    effective_duration: float
    """-(V(r+h) - V(r-h)) / (2 h V): percent value change per point of discount rate."""
    grid: list[DcfGridRow]
    grid_min: float
    grid_max: float
    grid_max_over_min: float | None


@calc("valuation.dcf_sensitivity")
def dcf_sensitivity(inputs: DcfSensitivityInput) -> DcfSensitivityOutput:
    """How far a DCF value moves with the discount rate and terminal growth, as a grid and as
    an effective duration (value sensitivity to rates, like a bond's)."""
    cfs, r, g, h = inputs.cash_flows, inputs.discount_rate, inputs.terminal_growth, inputs.rate_bump

    def val(rr: float, gg: float) -> float | None:
        if gg >= rr or rr <= -0.5:
            return None
        pv, _, pv_tv = _dcf(cfs, rr, gg, None, False)
        return pv + pv_tv

    base = val(r, g)
    up, down = val(r + h, g), val(r - h, g)
    if base is None or up is None or down is None or base <= 0:
        raise CalcError("growth must stay below the discount rate across the bump, value > 0")
    grid = [
        DcfGridRow(discount_rate=r + dr, terminal_growth=g + dg, value=val(r + dr, g + dg))
        for dr in inputs.rate_shifts
        for dg in inputs.growth_shifts
    ]
    vals = [row.value for row in grid if row.value is not None]
    if not vals:
        raise CalcError("no grid point has growth below the discount rate")
    lo, hi = min(vals), max(vals)
    return DcfSensitivityOutput(
        base_value=base,
        value_rate_up=up,
        value_rate_down=down,
        change_rate_up=up / base - 1,
        change_rate_down=down / base - 1,
        effective_duration=-(up - down) / (2 * h * base),
        grid=grid,
        grid_min=lo,
        grid_max=hi,
        grid_max_over_min=hi / lo if lo > 0 else None,
        warnings=(
            ["Some grid points have growth at or above the rate and are left out."]
            if len(vals) < len(grid)
            else []
        ),
    )


class ReverseDcfInput(CalcInput):
    target_value: float = Field(gt=0)
    """Enterprise value the market price implies (or a target to justify)."""
    base_cash_flow: float = Field(gt=0)
    """Cash flow in year 0; year t is base x (1 + g)^t during the explicit years."""
    years: int = Field(ge=1, le=50)
    discount_rate: float = Field(gt=0, lt=1)
    terminal_growth: float = Field(gt=-0.5, lt=1)
    historical_growth: float | None = None


class ReverseDcfOutput(CalcOutput):
    implied_growth: float
    """Constant annual growth over the explicit years that makes the DCF equal the target."""
    gap_to_history: float | None
    """Implied minus historical growth."""
    final_year_cash_flow: float
    cash_flow_multiple_of_base: float


@calc("valuation.reverse_dcf")
def reverse_dcf(inputs: ReverseDcfInput) -> ReverseDcfOutput:
    """The growth rate a price implies: solve the DCF backwards."""
    r, gt, n = inputs.discount_rate, inputs.terminal_growth, inputs.years
    if gt >= r:
        raise CalcError("terminal growth must be below the discount rate")
    cf0 = inputs.base_cash_flow

    def f(g: float) -> float:
        cfs = [cf0 * (1 + g) ** t for t in range(1, n + 1)]
        pv, _, pv_tv = _dcf(cfs, r, gt, None, False)
        return pv + pv_tv - inputs.target_value

    lo, hi = -0.9, 3.0
    if f(lo) > 0 or f(hi) < 0:
        raise CalcError("no growth rate between -90% and +300% a year reaches the target")
    g = float(sopt.brentq(f, lo, hi, xtol=1e-12))
    final = cf0 * (1 + g) ** n
    return ReverseDcfOutput(
        implied_growth=g,
        gap_to_history=(
            g - inputs.historical_growth if inputs.historical_growth is not None else None
        ),
        final_year_cash_flow=final,
        cash_flow_multiple_of_base=final / cf0,
    )


class OptionGrant(CalcInput):
    count: float = Field(ge=0)
    strike: float = Field(ge=0)


class Convertible(CalcInput):
    shares_if_converted: float = Field(gt=0)
    face_value: float = Field(gt=0)
    """Included in ``debt``; removed from it when conversion is in the money."""


class EvBridgeInput(CalcInput):
    enterprise_value: float
    debt: float = Field(default=0.0, ge=0)
    cash: float = Field(default=0.0, ge=0)
    leases: float = Field(default=0.0, ge=0)
    minority_interest: float = Field(default=0.0, ge=0)
    preferred: float = Field(default=0.0, ge=0)
    pension_deficit: float = Field(default=0.0, ge=0)
    non_operating_assets: float = Field(default=0.0, ge=0)
    basic_shares: float = Field(gt=0)
    share_price: float = Field(gt=0)
    """Market price, used for the treasury stock method and conversion tests."""
    options: list[OptionGrant] = Field(default_factory=list, max_length=500)
    rsus: float = Field(default=0.0, ge=0)
    convertibles: list[Convertible] = Field(default_factory=list, max_length=50)


class EvBridgeOutput(CalcOutput):
    net_claims: float
    """Debt + leases + minorities + preferred + pension deficit - cash - other assets."""
    equity_value: float
    diluted_shares: float
    added_shares: float
    value_per_basic_share: float
    value_per_diluted_share: float
    dilution_effect: float
    """Per-diluted-share value / per-basic-share value - 1."""
    upside_vs_price: float
    """Per-diluted-share value / price - 1."""


@calc("valuation.ev_bridge")
def ev_bridge(inputs: EvBridgeInput) -> EvBridgeOutput:
    """From enterprise value to value per diluted share: subtract every claim ahead of common
    holders and count options (treasury stock method), RSUs and in-the-money convertibles."""
    p = inputs.share_price
    debt = inputs.debt
    added = inputs.rsus
    for o in inputs.options:
        if o.strike < p:
            added += o.count - o.count * o.strike / p
    for c in inputs.convertibles:
        if c.shares_if_converted * p > c.face_value:
            added += c.shares_if_converted
            debt -= c.face_value
    if debt < -1e-9:
        raise CalcError("convertible face values exceed total debt; include them in debt")
    claims = (
        max(debt, 0.0)
        + inputs.leases
        + inputs.minority_interest
        + inputs.preferred
        + inputs.pension_deficit
        - inputs.cash
        - inputs.non_operating_assets
    )
    eq = inputs.enterprise_value - claims
    diluted = inputs.basic_shares + added
    per_basic = eq / inputs.basic_shares
    per_dil = eq / diluted
    return EvBridgeOutput(
        net_claims=claims,
        equity_value=eq,
        diluted_shares=diluted,
        added_shares=added,
        value_per_basic_share=per_basic,
        value_per_diluted_share=per_dil,
        dilution_effect=inputs.basic_shares / diluted - 1,
        upside_vs_price=per_dil / p - 1,
        warnings=["Equity value is negative: claims exceed enterprise value."] if eq < 0 else [],
    )


class WaccInput(CalcInput):
    risk_free: float = Field(ge=-0.05, le=0.3)
    beta: float = Field(ge=-3, le=5)
    equity_risk_premium: float = Field(ge=0, le=0.3)
    pre_tax_cost_of_debt: float = Field(ge=0, le=0.5)
    tax_rate: float = Field(ge=0, lt=1)
    equity_market_value: float = Field(gt=0)
    debt_market_value: float = Field(ge=0)
    equity_book_value: float | None = Field(default=None, gt=0)
    debt_book_value: float | None = Field(default=None, ge=0)


class WaccOutput(CalcOutput):
    cost_of_equity: float
    after_tax_cost_of_debt: float
    equity_weight: float
    debt_weight: float
    wacc: float
    """Weighted at market values."""
    wacc_book_weights: float | None
    book_minus_market: float | None


@calc("valuation.wacc")
def wacc(inputs: WaccInput) -> WaccOutput:
    """Weighted average cost of capital: CAPM cost of equity, after-tax cost of debt, weights
    at market value (and at book value, to show how much the choice moves it)."""
    ke = inputs.risk_free + inputs.beta * inputs.equity_risk_premium
    kd = inputs.pre_tax_cost_of_debt * (1 - inputs.tax_rate)
    e, d = inputs.equity_market_value, inputs.debt_market_value
    we = e / (e + d)
    w = we * ke + (1 - we) * kd
    wb = None
    if inputs.equity_book_value is not None and inputs.debt_book_value is not None:
        eb, db = inputs.equity_book_value, inputs.debt_book_value
        wb = eb / (eb + db) * ke + db / (eb + db) * kd
    return WaccOutput(
        cost_of_equity=ke,
        after_tax_cost_of_debt=kd,
        equity_weight=we,
        debt_weight=1 - we,
        wacc=w,
        wacc_book_weights=wb,
        book_minus_market=wb - w if wb is not None else None,
        warnings=(["Cost of equity is below the after-tax cost of debt."] if ke < kd else []),
    )


class PeerFundamentals(CalcInput):
    name: str = Field(min_length=1, max_length=50)
    roe: float = Field(gt=0, le=5)
    growth: float = Field(gt=-0.5, lt=1)
    observed_pe: float = Field(gt=0)


class JustifiedMultipleInput(CalcInput):
    peers: list[PeerFundamentals] = Field(min_length=1, max_length=500)
    cost_of_equity: float = Field(gt=0, lt=1)


class JustifiedRow(CalcRecord):
    name: str
    payout: float
    """Sustainable payout, 1 - growth / ROE."""
    justified_pe: float | None
    """payout / (cost of equity - growth): forward P/E the fundamentals support."""
    observed_to_justified: float | None


class JustifiedMultipleOutput(CalcOutput):
    rows: list[JustifiedRow]
    cheapest_on_observed: str
    cheapest_on_justified: str | None
    """Lowest observed / justified ratio: cheapest once growth and returns are allowed for."""
    same_answer: bool | None


@calc("valuation.justified_multiple")
def justified_multiple(inputs: JustifiedMultipleInput) -> JustifiedMultipleOutput:
    """The forward P/E each company's growth and return on equity justify, so peers are
    compared on observed / justified rather than on raw multiples."""
    k = inputs.cost_of_equity
    rows = []
    for p in inputs.peers:
        payout = 1 - p.growth / p.roe
        ok = p.growth < k and payout > 0
        jpe = payout / (k - p.growth) if ok else None
        rows.append(
            JustifiedRow(
                name=p.name,
                payout=payout,
                justified_pe=jpe,
                observed_to_justified=p.observed_pe / jpe if jpe else None,
            )
        )
    cheap_obs = min(inputs.peers, key=lambda p: p.observed_pe).name
    rated = [r for r in rows if r.observed_to_justified is not None]
    cheap_j = min(rated, key=lambda r: r.observed_to_justified or 0).name if rated else None
    return JustifiedMultipleOutput(
        rows=rows,
        cheapest_on_observed=cheap_obs,
        cheapest_on_justified=cheap_j,
        same_answer=cheap_j == cheap_obs if cheap_j is not None else None,
        warnings=(
            [
                "Some peers grow at or above the cost of equity, or retain more than they earn; "
                "no justified multiple."
            ]
            if len(rated) < len(rows)
            else []
        ),
    )


class Scenario(CalcInput):
    name: str = Field(min_length=1, max_length=50)
    probability: float = Field(ge=0, le=1)
    value: float


class ScenarioValueInput(CalcInput):
    scenarios: list[Scenario] = Field(min_length=2, max_length=50)
    price: float = Field(gt=0)

    @model_validator(mode="after")
    def _sum_to_one(self) -> ScenarioValueInput:
        if abs(sum(s.probability for s in self.scenarios) - 1) > 1e-6:
            raise ValueError("scenario probabilities must add up to 1")
        return self


class ScenarioValueOutput(CalcOutput):
    expected_value: float
    standard_deviation: float
    upside_to_expected: float
    probability_below_price: float
    most_likely: str
    most_likely_value: float
    most_likely_minus_expected: float


@calc("valuation.scenario_value")
def scenario_value(inputs: ScenarioValueInput) -> ScenarioValueOutput:
    """Probability-weighted value across scenarios, its spread, and the chance of ending
    below today's price: a single target hides all three."""
    s = inputs.scenarios
    ev = sum(x.probability * x.value for x in s)
    sd = math.sqrt(sum(x.probability * (x.value - ev) ** 2 for x in s))
    ml = max(s, key=lambda x: x.probability)
    return ScenarioValueOutput(
        expected_value=ev,
        standard_deviation=sd,
        upside_to_expected=ev / inputs.price - 1,
        probability_below_price=sum(x.probability for x in s if x.value < inputs.price),
        most_likely=ml.name,
        most_likely_value=ml.value,
        most_likely_minus_expected=ml.value - ev,
    )


# ======================================================================================
# Flows, sentiment and positioning
# ======================================================================================


class VolTargetInput(CalcInput):
    aum: float = Field(gt=0)
    target_vol: float = Field(gt=0, le=2)
    realized_vol_before: float = Field(gt=0, le=5)
    realized_vol_after: float = Field(gt=0, le=5)
    max_leverage: float = Field(default=2.0, gt=0, le=10)
    adv_dollars: float | None = Field(default=None, gt=0)
    """Average daily dollar volume of what the funds trade, to size the flow."""


class VolTargetOutput(CalcOutput):
    leverage_before: float
    leverage_after: float
    exposure_before: float
    exposure_after: float
    flow: float
    """Exposure after minus before (negative = selling)."""
    flow_share_of_aum: float
    days_of_volume: float | None


@calc("flows.vol_target_rebalance")
def vol_target_rebalance(inputs: VolTargetInput) -> VolTargetOutput:
    """How much volatility-targeting funds must buy or sell when realised volatility moves:
    exposure = assets x min(target vol / realised vol, max leverage)."""
    lb = min(inputs.target_vol / inputs.realized_vol_before, inputs.max_leverage)
    la = min(inputs.target_vol / inputs.realized_vol_after, inputs.max_leverage)
    eb, ea = inputs.aum * lb, inputs.aum * la
    flow = ea - eb
    return VolTargetOutput(
        leverage_before=lb,
        leverage_after=la,
        exposure_before=eb,
        exposure_after=ea,
        flow=flow,
        flow_share_of_aum=flow / inputs.aum,
        days_of_volume=abs(flow) / inputs.adv_dollars if inputs.adv_dollars else None,
        warnings=(
            ["Leverage is capped; the cap, not volatility, sets exposure."]
            if inputs.max_leverage in (lb, la)
            else []
        ),
    )


class TrendSignalInput(CalcInput):
    prices: list[float] = Field(min_length=3, max_length=100_000)
    """Daily closes, oldest first."""
    lookbacks: list[int] = Field(default_factory=lambda: [20, 60, 120, 250], min_length=1)


class TrendRow(CalcRecord):
    lookback: int
    lookback_return: float
    signal: int
    """+1 long, -1 short (sign of the lookback return)."""
    flip_price: float
    """Tomorrow's close at which this lookback's return would be zero."""
    distance_to_flip: float
    """flip_price / last price - 1."""


class TrendSignalOutput(CalcOutput):
    rows: list[TrendRow]
    net_signal: float
    """Mean of the signals, from -1 (all short) to +1 (all long)."""
    nearest_flip_distance: float
    """Smallest |distance_to_flip| across lookbacks."""
    nearest_flip_lookback: int


@calc("flows.trend_signal")
def trend_signal(inputs: TrendSignalInput) -> TrendSignalOutput:
    """Time-series momentum signals (sign of the trailing return) at several lookbacks, and the
    price at which each would flip tomorrow: where trend followers would start selling."""
    p = arr(inputs.prices, "prices", 3)
    if np.any(p <= 0):
        raise CalcError("prices must be positive")
    last = float(p[-1])
    rows = []
    for lb in sorted(set(inputs.lookbacks)):
        if lb < 1 or lb >= p.size:
            raise CalcError(f"lookback {lb} needs more than {lb} prices")
        ret = last / float(p[-1 - lb]) - 1
        # Tomorrow the lookback window starts one day later: compare with p[-lb].
        flip = float(p[-lb])
        rows.append(
            TrendRow(
                lookback=lb,
                lookback_return=ret,
                signal=1 if ret >= 0 else -1,
                flip_price=flip,
                distance_to_flip=flip / last - 1,
            )
        )
    near = min(rows, key=lambda r: abs(r.distance_to_flip))
    return TrendSignalOutput(
        rows=rows,
        net_signal=float(np.mean([r.signal for r in rows])),
        nearest_flip_distance=abs(near.distance_to_flip),
        nearest_flip_lookback=near.lookback,
    )


class RebalanceFlowInput(CalcInput):
    aum: float = Field(gt=0)
    """Fund assets at the last rebalance."""
    target_equity_weight: float = Field(gt=0, lt=1)
    equity_return: float = Field(gt=-1)
    """Since the last rebalance."""
    bond_return: float = Field(gt=-1)
    band: float = Field(default=0.0, ge=0, lt=0.5)
    """Rebalance only when the weight has drifted more than this."""
    equity_adv_dollars: float | None = Field(default=None, gt=0)


class RebalanceFlowOutput(CalcOutput):
    drifted_equity_weight: float
    drift: float
    rebalances: bool
    equity_flow: float
    """Dollars of equity to buy (positive) or sell (negative) to restore the target."""
    flow_share_of_assets: float
    """Flow over the fund's assets now (after the returns since the last rebalance)."""
    days_of_volume: float | None


@calc("flows.rebalance_flow")
def rebalance_flow(inputs: RebalanceFlowInput) -> RebalanceFlowOutput:
    """Month- or quarter-end rebalancing by fixed-weight funds: after stocks outrun bonds the
    funds must sell stocks (and buy after stocks lag), regardless of views."""
    w = inputs.target_equity_weight
    eq = inputs.aum * w * (1 + inputs.equity_return)
    bd = inputs.aum * (1 - w) * (1 + inputs.bond_return)
    total = eq + bd
    drifted = eq / total
    drift = drifted - w
    act = abs(drift) > inputs.band
    flow = (w * total - eq) if act else 0.0
    return RebalanceFlowOutput(
        drifted_equity_weight=drifted,
        drift=drift,
        rebalances=act,
        equity_flow=flow,
        flow_share_of_assets=flow / total,
        days_of_volume=abs(flow) / inputs.equity_adv_dollars if inputs.equity_adv_dollars else None,
    )


class BuybackBlackoutInput(CalcInput):
    fiscal_quarter_end: date
    earnings_date: date
    check_date: date
    blackout_start_days_before_quarter_end: int = Field(default=14, ge=0, le=90)
    blackout_end_days_after_earnings: int = Field(default=2, ge=0, le=30)
    has_10b5_1_plan: bool = False
    """A pre-set trading plan can keep buying through a blackout."""
    remaining_authorization_dollars: float | None = Field(default=None, ge=0)
    average_daily_volume_shares: float | None = Field(default=None, gt=0)
    price: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _order(self) -> BuybackBlackoutInput:
        if self.earnings_date < self.fiscal_quarter_end:
            raise ValueError("earnings are reported after the quarter ends")
        return self


class BuybackBlackoutOutput(CalcOutput):
    blackout_start: date
    blackout_end: date
    blackout_days: int
    in_blackout: bool
    discretionary_buying_paused: bool
    """In the blackout and no pre-set plan to keep buying."""
    days_until_window_reopens: int | None
    max_daily_shares_safe_harbor: float | None
    """25% of average daily volume (Rule 10b-18 volume condition)."""
    days_to_complete_authorization: float | None


@calc("flows.buyback_blackout")
def buyback_blackout(inputs: BuybackBlackoutInput) -> BuybackBlackoutOutput:
    """Whether a date falls in a company's buyback blackout (from a few weeks before quarter
    end until just after earnings), and how fast the remaining authorisation could be spent
    under the Rule 10b-18 volume limit. Blackout lengths are company policy; the defaults are
    common practice, not a rule."""
    start = inputs.fiscal_quarter_end - timedelta(
        days=inputs.blackout_start_days_before_quarter_end
    )
    end = inputs.earnings_date + timedelta(days=inputs.blackout_end_days_after_earnings)
    inside = start <= inputs.check_date <= end
    cap = None
    days = None
    if inputs.average_daily_volume_shares is not None:
        cap = 0.25 * inputs.average_daily_volume_shares
        if inputs.remaining_authorization_dollars is not None and inputs.price is not None:
            days = inputs.remaining_authorization_dollars / inputs.price / cap
    return BuybackBlackoutOutput(
        blackout_start=start,
        blackout_end=end,
        blackout_days=(end - start).days + 1,
        in_blackout=inside,
        discretionary_buying_paused=inside and not inputs.has_10b5_1_plan,
        days_until_window_reopens=(end - inputs.check_date).days + 1 if inside else None,
        max_daily_shares_safe_harbor=cap,
        days_to_complete_authorization=days,
    )


class LevEtfRebalanceInput(CalcInput):
    aum: float = Field(gt=0)
    leverage: float = Field(ge=-5, le=5)
    index_return: float = Field(gt=-1, lt=1)
    adv_dollars: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _levered(self) -> LevEtfRebalanceInput:
        if 0 <= self.leverage <= 1:
            raise ValueError(
                "leverage must be above 1 or negative (0 to 1 is not a leveraged or inverse fund)"
            )
        return self


class LevEtfRebalanceOutput(CalcOutput):
    rebalance_dollars: float
    """aum x (L^2 - L) x index return: positive = buy at the close."""
    same_direction_as_move: bool
    nav_after: float
    days_of_volume: float | None


@calc("flows.leveraged_etf_rebalance")
def leveraged_etf_rebalance(inputs: LevEtfRebalanceInput) -> LevEtfRebalanceOutput:
    """End-of-day hedge rebalancing of leveraged and inverse ETFs (Cheng and Madhavan 2009):
    every such fund trades in the direction of the day's move, so the flow adds to it."""
    a, lev, r = inputs.aum, inputs.leverage, inputs.index_return
    flow = a * (lev * lev - lev) * r
    nav = a * (1 + lev * r)
    if nav <= 0:
        raise CalcError("the move wipes out the fund")
    return LevEtfRebalanceOutput(
        rebalance_dollars=flow,
        same_direction_as_move=(flow > 0) == (r > 0) if r != 0 else True,
        nav_after=nav,
        days_of_volume=abs(flow) / inputs.adv_dollars if inputs.adv_dollars else None,
    )


class PositioningReport(CalcInput):
    name: str = Field(min_length=1, max_length=100)
    as_of: date
    """Date the positions were measured."""
    published: date
    max_age_days: int = Field(default=14, ge=0)


class ReportLagInput(CalcInput):
    reports: list[PositioningReport] = Field(min_length=1, max_length=1000)
    decision_date: date


class ReportLagRow(CalcRecord):
    name: str
    publication_lag_days: int
    age_at_decision_days: int
    used_before_published: bool
    stale: bool


class ReportLagOutput(CalcOutput):
    rows: list[ReportLagRow]
    used_before_published: int
    stale: int
    oldest_age_days: int


@calc("flows.report_lag")
def report_lag(inputs: ReportLagInput) -> ReportLagOutput:
    """How old positioning data (futures positioning, short interest, fund holdings) is by the
    time it is used, and whether a backtest used it before it was published."""
    rows = []
    for r in inputs.reports:
        if r.published < r.as_of:
            raise CalcError(f"{r.name}: published before its as-of date")
        age = (inputs.decision_date - r.as_of).days
        rows.append(
            ReportLagRow(
                name=r.name,
                publication_lag_days=(r.published - r.as_of).days,
                age_at_decision_days=age,
                used_before_published=inputs.decision_date < r.published,
                stale=age > r.max_age_days,
            )
        )
    return ReportLagOutput(
        rows=rows,
        used_before_published=sum(r.used_before_published for r in rows),
        stale=sum(r.stale for r in rows),
        oldest_age_days=max(r.age_at_decision_days for r in rows),
    )


# ======================================================================================
# Sector and industry dynamics
# ======================================================================================


class ConcentrationItem(CalcInput):
    name: str = Field(min_length=1, max_length=100)
    value: float = Field(ge=0)


class ConcentrationInput(CalcInput):
    items: list[ConcentrationItem] = Field(min_length=1, max_length=10_000)
    total: float | None = Field(default=None, gt=0)
    """Total the items are part of (revenue, spend). Defaults to their sum."""
    threshold: float = Field(default=0.10, gt=0, lt=1)
    """Share at or above which an item is material (10% is the line at which ASC 280 requires
    a company to disclose revenue from a single customer)."""


class ConcentrationOutput(CalcOutput):
    shares: dict[str, float]
    top1: str
    top1_share: float
    top3_share: float
    hhi: float
    """Sum of squared shares of the named items (0-1; a lower bound when 'other' is unnamed)."""
    effective_number: float
    """1 / HHI."""
    above_threshold: int
    unnamed_share: float


@calc("sector.concentration")
def concentration(inputs: ConcentrationInput) -> ConcentrationOutput:
    """How concentrated revenue (or supply, or segments) is: top shares, the
    Herfindahl-Hirschman index and the effective number of customers."""
    s = sum(i.value for i in inputs.items)
    total = inputs.total if inputs.total is not None else s
    if total <= 0:
        raise CalcError("total is zero")
    if s > total * (1 + 1e-9):
        raise CalcError("items add up to more than the total")
    names = [i.name for i in inputs.items]
    if len(set(names)) != len(names):
        raise CalcError("item names must be unique; add up repeated names first")
    shares = {i.name: i.value / total for i in inputs.items}
    ordered = sorted(shares.values(), reverse=True)
    hhi = sum(v * v for v in ordered)
    if hhi == 0:
        raise CalcError("every item is zero")
    top = max(shares, key=lambda k: shares[k])
    return ConcentrationOutput(
        shares=shares,
        top1=top,
        top1_share=ordered[0],
        top3_share=sum(ordered[:3]),
        hhi=hhi,
        effective_number=1 / hhi,
        above_threshold=sum(v >= inputs.threshold for v in ordered),
        unnamed_share=1 - s / total,
    )


class RevenueAtRiskInput(CalcInput):
    revenue: float = Field(gt=0)
    operating_income: float
    lost_revenue: float = Field(ge=0)
    contribution_margin: float = Field(ge=0, le=1)
    """Share of the lost revenue that was profit after variable costs."""
    cost_savings: float = Field(default=0.0, ge=0)


class RevenueAtRiskOutput(CalcOutput):
    revenue_after: float
    revenue_change: float
    operating_income_after: float
    operating_income_change: float | None
    """Relative change (None when operating income was zero)."""
    margin_before: float
    margin_after: float | None


@calc("sector.revenue_at_risk")
def revenue_at_risk(inputs: RevenueAtRiskInput) -> RevenueAtRiskOutput:
    """What losing a customer, supplier or product line does to revenue and to operating
    income: the profit lost is the lost revenue's contribution margin, so income falls
    faster than revenue when fixed costs stay."""
    if inputs.lost_revenue > inputs.revenue:
        raise CalcError("lost revenue exceeds revenue")
    ra = inputs.revenue - inputs.lost_revenue
    oi = inputs.operating_income
    oia = oi - inputs.lost_revenue * inputs.contribution_margin + inputs.cost_savings
    return RevenueAtRiskOutput(
        revenue_after=ra,
        revenue_change=-inputs.lost_revenue / inputs.revenue,
        operating_income_after=oia,
        operating_income_change=(oia - oi) / abs(oi) if oi != 0 else None,
        margin_before=oi / inputs.revenue,
        margin_after=oia / ra if ra > 0 else None,
    )


class OperatingLeverageInput(CalcInput):
    revenue: float = Field(gt=0)
    variable_costs: float = Field(ge=0)
    fixed_costs: float = Field(ge=0)
    revenue_change: float = Field(gt=-1, le=10)


class OperatingLeverageOutput(CalcOutput):
    operating_income: float
    contribution_margin_ratio: float
    degree_of_operating_leverage: float | None
    """Contribution / operating income (None when operating income is zero)."""
    operating_income_after: float
    operating_income_change: float | None
    breakeven_revenue: float | None
    margin_of_safety: float | None
    """1 - breakeven revenue / revenue."""


@calc("sector.operating_leverage")
def operating_leverage(inputs: OperatingLeverageInput) -> OperatingLeverageOutput:
    """Degree of operating leverage: how much operating income moves for a move in revenue
    when part of the cost base is fixed."""
    rev, vc, fc = inputs.revenue, inputs.variable_costs, inputs.fixed_costs
    if vc > rev:
        raise CalcError("variable costs exceed revenue (negative contribution)")
    contrib = rev - vc
    oi = contrib - fc
    cmr = contrib / rev
    rev2 = rev * (1 + inputs.revenue_change)
    oi2 = rev2 * cmr - fc
    be = fc / cmr if cmr > 0 else None
    return OperatingLeverageOutput(
        operating_income=oi,
        contribution_margin_ratio=cmr,
        degree_of_operating_leverage=contrib / oi if oi != 0 else None,
        operating_income_after=oi2,
        operating_income_change=(oi2 - oi) / abs(oi) if oi != 0 else None,
        breakeven_revenue=be,
        margin_of_safety=1 - be / rev if be is not None else None,
        warnings=["Operating income is negative; leverage works in reverse."] if oi < 0 else [],
    )


class MarginCycleInput(CalcInput):
    margins: list[float] = Field(min_length=3, max_length=1000)
    """Past margins, oldest first; the last is the current one."""
    current_revenue: float = Field(gt=0)


class MarginCycleOutput(CalcOutput):
    current_margin: float
    mean_margin: float
    median_margin: float
    percentile: float
    """Share of past margins (excluding the current) at or below the current one."""
    at_peak: bool
    """Current margin at or above the 90th percentile of history."""
    current_earnings: float
    normalized_earnings: float
    """current revenue x mean margin."""
    earnings_at_risk: float | None
    """1 - normalized / current earnings (None when current earnings are not positive)."""


@calc("sector.margin_cycle")
def margin_cycle(inputs: MarginCycleInput) -> MarginCycleOutput:
    """Where today's margin sits in its own history, and what earnings would be at an average
    margin: a cyclical business valued on peak margins is valued on its best year."""
    m = arr(inputs.margins, "margins", 3)
    cur = float(m[-1])
    hist = m[:-1]
    mean = float(hist.mean())
    pct = float((hist <= cur).mean())
    ce = inputs.current_revenue * cur
    ne = inputs.current_revenue * mean
    return MarginCycleOutput(
        current_margin=cur,
        mean_margin=mean,
        median_margin=float(np.median(hist)),
        percentile=pct,
        at_peak=pct >= 0.9,
        current_earnings=ce,
        normalized_earnings=ne,
        earnings_at_risk=1 - ne / ce if ce > 0 else None,
        warnings=(
            [
                f"Only {hist.size} past periods: probably less than a full cycle, so the "
                "average margin may not be a normal one."
            ]
            if hist.size < 8
            else []
        ),
    )


class InputCostInput(CalcInput):
    revenue: float = Field(gt=0)
    operating_income: float
    input_spend: float = Field(ge=0)
    """Annual spend on the input (a commodity, a component, energy)."""
    input_price_change: float = Field(gt=-1, le=10)
    pass_through: float = Field(default=0.0, ge=0, le=1)
    """Share of the cost change passed on in prices."""
    hedged_share: float = Field(default=0.0, ge=0, le=1)


class InputCostOutput(CalcOutput):
    cost_change: float
    price_recovery: float
    operating_income_change: float
    operating_income_change_share: float | None
    margin_before: float
    margin_after: float | None
    """None when revenue after price changes is not positive."""


@calc("sector.input_cost_sensitivity")
def input_cost_sensitivity(inputs: InputCostInput) -> InputCostOutput:
    """What a move in an input's price does to operating income after hedges and the share
    passed on to customers."""
    cost = inputs.input_spend * inputs.input_price_change * (1 - inputs.hedged_share)
    rec = cost * inputs.pass_through
    d = rec - cost
    oi = inputs.operating_income
    rev2 = inputs.revenue + rec
    return InputCostOutput(
        cost_change=cost,
        price_recovery=rec,
        operating_income_change=d,
        operating_income_change_share=d / abs(oi) if oi != 0 else None,
        margin_before=oi / inputs.revenue,
        margin_after=(oi + d) / rev2 if rev2 > 0 else None,
    )


class SegmentMix(CalcInput):
    name: str = Field(min_length=1, max_length=100)
    mix: dict[str, float] = Field(min_length=1)
    """Revenue share by segment (shares add up to 1)."""

    @model_validator(mode="after")
    def _shares(self) -> SegmentMix:
        if any(v < 0 for v in self.mix.values()) or abs(sum(self.mix.values()) - 1) > 1e-6:
            raise ValueError(f"{self.name}: segment shares must be >= 0 and add up to 1")
        return self


class SegmentOverlapInput(CalcInput):
    company: SegmentMix
    peers: list[SegmentMix] = Field(min_length=1, max_length=200)
    threshold: float = Field(default=0.5, gt=0, le=1)


class SegmentOverlapRow(CalcRecord):
    name: str
    overlap: float
    """Sum over segments of min(company share, peer share): 1 = same mix, 0 = none shared."""


class SegmentOverlapOutput(CalcOutput):
    rows: list[SegmentOverlapRow]
    closest_peer: str
    weakest_peer: str
    peers_below_threshold: int
    mean_overlap: float


@calc("sector.segment_overlap")
def segment_overlap(inputs: SegmentOverlapInput) -> SegmentOverlapOutput:
    """How much of a company's revenue mix each 'peer' actually shares."""
    c = inputs.company.mix
    rows = [
        SegmentOverlapRow(name=p.name, overlap=sum(min(c.get(k, 0.0), v) for k, v in p.mix.items()))
        for p in inputs.peers
    ]
    return SegmentOverlapOutput(
        rows=rows,
        closest_peer=max(rows, key=lambda r: r.overlap).name,
        weakest_peer=min(rows, key=lambda r: r.overlap).name,
        peers_below_threshold=sum(r.overlap < inputs.threshold for r in rows),
        mean_overlap=float(np.mean([r.overlap for r in rows])),
    )


# ======================================================================================
# International and currency
# ======================================================================================

FxQuote = Literal["home_per_foreign", "foreign_per_home"]


class FxReturnInput(CalcInput):
    price_start_local: float = Field(gt=0)
    price_end_local: float = Field(gt=0)
    fx_start: float = Field(gt=0)
    fx_end: float = Field(gt=0)
    fx_quote: FxQuote = "home_per_foreign"
    """How the rates are quoted: home currency per unit of the foreign one (USD per EUR for a
    US investor), or the reverse."""


class FxReturnOutput(CalcOutput):
    local_return: float
    currency_return: float
    """Change in the home value of one unit of the foreign currency."""
    home_return: float
    """(1 + local) x (1 + currency) - 1."""
    currency_contribution: float
    """home return - local return."""
    cross_term: float


@calc("fx.return_decomposition")
def fx_return_decomposition(inputs: FxReturnInput) -> FxReturnOutput:
    """Split a foreign holding's return in the investor's home currency into the local price
    move and the currency move."""
    local = inputs.price_end_local / inputs.price_start_local - 1
    if inputs.fx_quote == "home_per_foreign":
        fx = inputs.fx_end / inputs.fx_start - 1
    else:
        fx = inputs.fx_start / inputs.fx_end - 1
    home = (1 + local) * (1 + fx) - 1
    return FxReturnOutput(
        local_return=local,
        currency_return=fx,
        home_return=home,
        currency_contribution=home - local,
        cross_term=local * fx,
    )


class FxHedgeInput(CalcInput):
    spot: float = Field(gt=0)
    """Home currency per unit of foreign currency."""
    home_rate: float = Field(gt=-0.1, lt=1)
    foreign_rate: float = Field(gt=-0.1, lt=1)
    tenor_years: float = Field(gt=0, le=10)
    market_forward: float | None = Field(default=None, gt=0)


class FxHedgeOutput(CalcOutput):
    forward: float
    """Covered interest parity: spot x (1 + home rate T) / (1 + foreign rate T)."""
    forward_points: float
    hedge_return: float
    """Return from selling the foreign currency forward and buying it back at spot:
    forward / spot - 1 (positive = the hedge earns carry)."""
    hedge_return_annualized: float
    implied_foreign_depreciation: float
    """How far the forward prices the foreign currency below spot (negative = above)."""
    cip_basis: float | None
    """Market forward / parity forward - 1."""


@calc("fx.hedge_cost")
def fx_hedge_cost(inputs: FxHedgeInput) -> FxHedgeOutput:
    """Cost or carry of hedging a foreign-currency holding with a forward, from covered
    interest parity (simple money-market interest)."""
    t = inputs.tenor_years
    f = inputs.spot * (1 + inputs.home_rate * t) / (1 + inputs.foreign_rate * t)
    hr = f / inputs.spot - 1
    return FxHedgeOutput(
        forward=f,
        forward_points=f - inputs.spot,
        hedge_return=hr,
        hedge_return_annualized=hr / t,
        implied_foreign_depreciation=1 - f / inputs.spot,
        cip_basis=inputs.market_forward / f - 1 if inputs.market_forward else None,
    )


class AdrParityInput(CalcInput):
    adr_price: float = Field(gt=0)
    """Home-currency price of one depositary receipt."""
    ordinary_price: float = Field(gt=0)
    """Local-currency price of one ordinary share."""
    ordinary_per_adr: float = Field(gt=0)
    """Ordinary shares one receipt represents."""
    fx: float = Field(gt=0)
    """Home currency per unit of local currency."""
    fee_per_adr: float = Field(default=0.0, ge=0)


class AdrParityOutput(CalcOutput):
    parity_price: float
    premium: float
    """adr price / parity - 1 (positive = the receipt trades rich)."""
    premium_after_fees: float


@calc("fx.adr_parity")
def adr_parity(inputs: AdrParityInput) -> AdrParityOutput:
    """A depositary receipt against the ordinary shares behind it at today's exchange rate."""
    par = inputs.ordinary_price * inputs.ordinary_per_adr * inputs.fx
    return AdrParityOutput(
        parity_price=par,
        premium=inputs.adr_price / par - 1,
        premium_after_fees=(inputs.adr_price + inputs.fee_per_adr) / par - 1,
    )


class CurrencyLine(CalcInput):
    currency: str = Field(min_length=3, max_length=3)
    revenue: float = Field(ge=0)
    costs: float = Field(ge=0)
    """Both in reporting currency at today's rates."""


class CurrencyExposureInput(CalcInput):
    reporting_currency: str = Field(min_length=3, max_length=3)
    lines: list[CurrencyLine] = Field(min_length=1, max_length=200)
    reporting_currency_move: float = Field(gt=-0.9, lt=5)
    """Change in the reporting currency against every other one (+0.1 = 10% stronger)."""


class CurrencyExposureOutput(CalcOutput):
    operating_income_before: float
    operating_income_after: float
    operating_income_change: float | None
    foreign_revenue_share: float
    foreign_net_exposure: float
    """Foreign revenue minus foreign costs (what translation actually moves)."""
    natural_hedge_share: float | None
    """1 - |foreign net| / foreign revenue: how much costs in the same currencies offset."""


@calc("fx.currency_exposure")
def currency_exposure(inputs: CurrencyExposureInput) -> CurrencyExposureOutput:
    """How a stronger or weaker reporting currency moves operating income when revenue and
    costs sit in different currencies."""
    k = 1 / (1 + inputs.reporting_currency_move)
    rep = inputs.reporting_currency.upper()
    rev = cost = rev2 = cost2 = frev = fcost = 0.0
    for ln in inputs.lines:
        f = ln.currency.upper() != rep
        mult = k if f else 1.0
        rev += ln.revenue
        cost += ln.costs
        rev2 += ln.revenue * mult
        cost2 += ln.costs * mult
        if f:
            frev += ln.revenue
            fcost += ln.costs
    oi, oi2 = rev - cost, rev2 - cost2
    if rev <= 0:
        raise CalcError("no revenue")
    return CurrencyExposureOutput(
        operating_income_before=oi,
        operating_income_after=oi2,
        operating_income_change=(oi2 - oi) / abs(oi) if oi != 0 else None,
        foreign_revenue_share=frev / rev,
        foreign_net_exposure=frev - fcost,
        natural_hedge_share=1 - abs(frev - fcost) / frev if frev > 0 else None,
    )


class ShareClass(CalcInput):
    name: str = Field(min_length=1, max_length=50)
    shares: float = Field(gt=0)
    votes_per_share: float = Field(ge=0)
    insider_shares: float = Field(default=0.0, ge=0)


class OwnershipInput(CalcInput):
    classes: list[ShareClass] = Field(min_length=1, max_length=20)
    contract_revenue_share: float = Field(default=0.0, ge=0, le=1)
    """Share of revenue earned through contracts rather than owned subsidiaries (a variable
    interest entity), where listed holders own a claim, not the operating company."""


class OwnershipOutput(CalcOutput):
    insider_economic_share: float
    insider_voting_share: float
    control_wedge: float
    """Voting share minus economic share."""
    insiders_control: bool
    """Insiders hold more than half the votes."""
    outside_economic_share: float
    outside_voting_share: float
    contract_revenue_share: float


@calc("fx.ownership_structure")
def ownership_structure(inputs: OwnershipInput) -> OwnershipOutput:
    """Who controls the company against who owns it: dual-class voting wedges, and how much
    revenue sits behind contractual (VIE-style) arrangements rather than ownership."""
    total = sum(c.shares for c in inputs.classes)
    votes = sum(c.shares * c.votes_per_share for c in inputs.classes)
    if votes <= 0:
        raise CalcError("no class carries votes")
    for c in inputs.classes:
        if c.insider_shares > c.shares:
            raise CalcError(f"{c.name}: insider shares exceed shares")
    ie = sum(c.insider_shares for c in inputs.classes) / total
    iv = sum(c.insider_shares * c.votes_per_share for c in inputs.classes) / votes
    return OwnershipOutput(
        insider_economic_share=ie,
        insider_voting_share=iv,
        control_wedge=iv - ie,
        insiders_control=iv > 0.5,
        outside_economic_share=1 - ie,
        outside_voting_share=1 - iv,
        contract_revenue_share=inputs.contract_revenue_share,
    )


class WithholdingInput(CalcInput):
    gross_yield: float = Field(ge=0, le=1)
    withholding_rate: float = Field(ge=0, lt=1)
    """Rate the paying country withholds at source."""
    reclaimable_to_rate: float | None = Field(default=None, ge=0, lt=1)
    """Treaty rate the excess can be reclaimed down to, if the holder files."""
    reclaim_filed: bool = True
    """Whether the excess over the treaty rate is reclaimed (only matters with a treaty rate)."""
    adr_fee_per_share: float = Field(default=0.0, ge=0)
    price: float | None = Field(default=None, gt=0)
    tax_advantaged_account: bool = False
    """Foreign tax credits cannot be used in a tax-advantaged account."""
    credit_holding_period_met: bool = True
    """US credit needs the shares held over 15 days in the 31 days starting 15 days before
    the ex-date (IRC 901(k)); a shorter hold gets no credit."""


class WithholdingOutput(CalcOutput):
    effective_withholding: float
    net_yield: float
    """Cash yield received: after withholding and fees, before any US credit."""
    yield_lost: float
    share_of_yield_lost: float | None
    credit_usable: bool
    yield_lost_after_credit: float
    """Yield lost for good: withholding the account cannot credit (all of it in a
    tax-advantaged account, anything above the treaty rate elsewhere) plus fees."""
    share_of_yield_lost_after_credit: float | None


@calc("fx.dividend_withholding")
def dividend_withholding(inputs: WithholdingInput) -> WithholdingOutput:
    """Dividend yield after foreign withholding tax and depositary fees."""
    rate = inputs.withholding_rate
    treaty = inputs.reclaimable_to_rate
    if treaty is not None and inputs.reclaim_filed:
        rate = min(rate, treaty)
    # Only tax up to the treaty rate is creditable: an amount the holder could reclaim is
    # not a tax paid (Treas. Reg. 1.901-2(e)(2)).
    usable = not inputs.tax_advantaged_account and inputs.credit_holding_period_met
    creditable = (min(rate, treaty) if treaty is not None else rate) if usable else 0.0
    fee_yield = 0.0
    if inputs.adr_fee_per_share:
        if inputs.price is None:
            raise CalcError("a per-share fee needs the price")
        fee_yield = inputs.adr_fee_per_share / inputs.price
    net = inputs.gross_yield * (1 - rate) - fee_yield
    lost = inputs.gross_yield - net
    lost_after = inputs.gross_yield * (rate - creditable) + fee_yield
    warnings = []
    if treaty is not None and inputs.reclaim_filed and inputs.withholding_rate > treaty:
        warnings.append("The reclaim needs paperwork with the paying country and can take years.")
    if usable and creditable > 0:
        warnings.append(
            "The credit assumes enough US tax on foreign income to absorb it (the IRC 904 "
            "limit); a holder with little US tax may not use it all."
        )
    g = inputs.gross_yield
    return WithholdingOutput(
        effective_withholding=rate,
        net_yield=net,
        yield_lost=lost,
        share_of_yield_lost=lost / g if g > 0 else None,
        credit_usable=usable and rate > 0,
        yield_lost_after_credit=lost_after,
        share_of_yield_lost_after_credit=lost_after / g if g > 0 else None,
        warnings=warnings,
    )


class Session(CalcInput):
    name: str = Field(min_length=1, max_length=50)
    timezone: str
    open: str = Field(pattern=r"^\d{2}:\d{2}$")
    close: str = Field(pattern=r"^\d{2}:\d{2}$")
    closed_dates: list[date] = Field(default_factory=list, max_length=1000)
    """Holidays on which the market does not open."""
    weekend_days: list[int] = Field(default_factory=lambda: [5, 6], max_length=7)
    """Weekdays the market is shut (Monday = 0). Some markets close Friday and Saturday."""


class SessionOverlapInput(CalcInput):
    home: Session
    foreign: Session
    on: date


class SessionOverlapOutput(CalcOutput):
    home_open_utc: datetime | None
    home_close_utc: datetime | None
    foreign_open_utc: datetime | None
    foreign_close_utc: datetime | None
    overlap_minutes: float
    home_minutes: float
    share_of_home_session_with_foreign_closed: float | None
    """Share of the home session in which the foreign market is shut, so the home price
    moves with no live price behind it."""


def _session_utc(s: Session, on: date) -> tuple[datetime, datetime] | None:
    if on in s.closed_dates or on.weekday() in s.weekend_days:
        return None
    try:
        tz = ZoneInfo(s.timezone)
    except Exception as exc:
        raise CalcError(f"unknown time zone {s.timezone!r}") from exc
    oh, om = (int(x) for x in s.open.split(":"))
    ch, cm = (int(x) for x in s.close.split(":"))
    o = datetime(on.year, on.month, on.day, oh, om, tzinfo=tz).astimezone(ZoneInfo("UTC"))
    c = datetime(on.year, on.month, on.day, ch, cm, tzinfo=tz).astimezone(ZoneInfo("UTC"))
    if c <= o:
        raise CalcError(f"{s.name}: close must be after open")
    return o, c


@calc("fx.session_overlap")
def session_overlap(inputs: SessionOverlapInput) -> SessionOverlapOutput:
    """How long two markets are open at the same time on a date, in UTC, with daylight saving
    and holidays: a receipt that trades while its home market is shut trades on stale prices.
    """
    h = _session_utc(inputs.home, inputs.on)
    f = _session_utc(inputs.foreign, inputs.on)
    hm = (h[1] - h[0]).total_seconds() / 60 if h else 0.0
    ov = 0.0
    if h and f:
        start, end = max(h[0], f[0]), min(h[1], f[1])
        ov = max((end - start).total_seconds() / 60, 0.0)
    return SessionOverlapOutput(
        home_open_utc=h[0] if h else None,
        home_close_utc=h[1] if h else None,
        foreign_open_utc=f[0] if f else None,
        foreign_close_utc=f[1] if f else None,
        overlap_minutes=ov,
        home_minutes=hm,
        share_of_home_session_with_foreign_closed=1 - ov / hm if hm > 0 else None,
        warnings=(["The home market is closed on this date."] if not h else []),
    )
