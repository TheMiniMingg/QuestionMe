# pyright: reportArgumentType=false
"""Execution quality: fills against models and quotes, spreads, slippage and markouts.

Sign convention: a positive cost is bad for the trader. ``side`` is ``buy`` or ``sell``.

References: Perold (1988) on implementation shortfall; Harris, *Trading and Exchanges*
(2003); SEC Rule 605 / 606 definitions of price improvement.
"""

from __future__ import annotations

import itertools
import math
from collections import defaultdict
from datetime import datetime, time
from typing import Literal
from zoneinfo import ZoneInfo

import numpy as np
from pydantic import AwareDatetime, Field, computed_field, model_validator
from scipy import stats as st

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc
from questionme.calc._util import SMALL_SAMPLE, small_sample_warning

Side = Literal["buy", "sell"]
_NY = ZoneInfo("America/New_York")


def _sgn(side: Side) -> float:
    return 1.0 if side == "buy" else -1.0


def _mean_t(x: np.ndarray) -> tuple[float, float | None, float | None]:
    m = float(x.mean())
    if x.size < 2:
        return m, None, None
    se = float(x.std(ddof=1) / math.sqrt(x.size))
    if se == 0:
        return m, None, None
    t = m / se
    return m, t, float(2 * st.t.sf(abs(t), x.size - 1))


# --------------------------------------------------------------------------------------
# Model prices versus real fills
# --------------------------------------------------------------------------------------


class FillTrade(CalcInput):
    side: Side
    model_price: float = Field(gt=0, description="Price the model or backtest assumed")
    fill_price: float = Field(gt=0)
    quantity: float = Field(default=1, gt=0)
    multiplier: float = Field(default=1, gt=0)
    model_edge: float | None = Field(
        default=None, description="Expected profit per unit the model saw (same units as price)"
    )


class FillGapInput(CalcInput):
    trades: list[FillTrade] = Field(min_length=1, max_length=1_000_000)


class FillGapOutput(CalcOutput):
    n: int
    mean_slippage_pct: float
    """Average (fill - model) against the trader, as a fraction of model price."""
    median_slippage_pct: float
    t_stat: float | None
    p_value: float | None
    share_worse_than_model: float
    total_slippage_cash: float
    share_of_model_edge_lost: float | None
    """Total slippage over total model edge, where edges are given."""


@calc("execution.fill_gap")
def fill_gap(inputs: FillGapInput) -> FillGapOutput:
    """Gap between the prices a model assumed and the fills actually received."""
    t = inputs.trades
    slip = np.array([_sgn(x.side) * (x.fill_price - x.model_price) for x in t])
    pct = np.array([s / x.model_price for s, x in zip(slip, t, strict=True)])
    cash = float(sum(s * x.quantity * x.multiplier for s, x in zip(slip, t, strict=True)))
    m, tstat, p = _mean_t(pct)
    edges = [(x.model_edge, s, x) for s, x in zip(slip, t, strict=True) if x.model_edge is not None]
    lost = None
    if edges:
        tot_edge = sum(e * x.quantity * x.multiplier for e, _, x in edges)
        tot_slip = sum(s * x.quantity * x.multiplier for _, s, x in edges)
        lost = tot_slip / tot_edge if tot_edge > 0 else None
    warnings = small_sample_warning(len(t), SMALL_SAMPLE, "fills")
    if lost is not None and lost > 0.5:
        warnings.append(f"Slippage takes {lost:.0%} of the edge the model expected.")
    return FillGapOutput(
        n=len(t),
        mean_slippage_pct=m,
        median_slippage_pct=float(np.median(pct)),
        t_stat=tstat,
        p_value=p,
        share_worse_than_model=float((slip > 0).mean()),
        total_slippage_cash=cash,
        share_of_model_edge_lost=lost,
        warnings=warnings,
    )


class ModelQuote(CalcInput):
    model_price: float = Field(gt=0)
    bid: float = Field(ge=0)
    ask: float = Field(gt=0)

    @model_validator(mode="after")
    def _ok(self) -> ModelQuote:
        if self.bid > self.ask:
            raise ValueError("bid above ask")
        return self


class ModelQuoteInput(CalcInput):
    marks: list[ModelQuote] = Field(min_length=1, max_length=1_000_000)


class ModelQuoteOutput(CalcOutput):
    n: int
    mean_gap_to_mid_pct: float
    mean_abs_gap_to_mid_pct: float
    share_outside_bid_ask: float
    share_above_ask: float
    share_below_bid: float
    mean_gap_in_half_spreads: float | None
    """Average |model - mid| measured in half-spreads; above 1 means outside the quote."""


@calc("execution.model_vs_quote_gap")
def model_vs_quote_gap(inputs: ModelQuoteInput) -> ModelQuoteOutput:
    """How far model prices sit from the live quote, and how often they fall outside it."""
    mk = inputs.marks
    mid = np.array([(x.bid + x.ask) / 2 for x in mk])
    model = np.array([x.model_price for x in mk])
    half = np.array([(x.ask - x.bid) / 2 for x in mk])
    gap = (model - mid) / mid
    above = model > np.array([x.ask for x in mk])
    below = model < np.array([x.bid for x in mk])
    with np.errstate(divide="ignore", invalid="ignore"):
        hs = np.abs(model - mid) / half
    hs = hs[np.isfinite(hs)]
    return ModelQuoteOutput(
        n=len(mk),
        mean_gap_to_mid_pct=float(gap.mean()),
        mean_abs_gap_to_mid_pct=float(np.abs(gap).mean()),
        share_outside_bid_ask=float((above | below).mean()),
        share_above_ask=float(above.mean()),
        share_below_bid=float(below.mean()),
        mean_gap_in_half_spreads=float(hs.mean()) if hs.size else None,
        warnings=small_sample_warning(len(mk), SMALL_SAMPLE, "marks"),
    )


class SourcedTrade(CalcInput):
    source: str = Field(min_length=1, max_length=100, description="real, model, quote, paper...")
    pnl: float


class FillSourceInput(CalcInput):
    trades: list[SourcedTrade] = Field(min_length=1, max_length=1_000_000)
    real_sources: list[str] = Field(default=["real"], min_length=1)


class SourceRow(CalcRecord):
    source: str
    n: int
    total_pnl: float
    mean_pnl: float
    win_rate: float
    share_of_trades: float
    share_of_total_pnl: float | None


class FillSourceOutput(CalcOutput):
    rows: list[SourceRow]
    real_mean_pnl: float | None
    other_mean_pnl: float | None
    share_not_real: float

    @computed_field
    @property
    def model_priced_fill_share(self) -> float:
        """Share of fills not from a real source (model or assumed prices)."""
        return self.share_not_real


@calc("execution.fill_source_breakdown")
def fill_source_breakdown(inputs: FillSourceInput) -> FillSourceOutput:
    """Split a record by where each fill price came from (real fill, model, quote)."""
    g: dict[str, list[float]] = defaultdict(list)
    for t in inputs.trades:
        g[t.source].append(t.pnl)
    total = sum(t.pnl for t in inputs.trades)
    n = len(inputs.trades)
    rows = [
        SourceRow(
            source=k,
            n=len(v),
            total_pnl=float(sum(v)),
            mean_pnl=float(np.mean(v)),
            win_rate=float(np.mean(np.asarray(v) > 0)),
            share_of_trades=len(v) / n,
            share_of_total_pnl=float(sum(v)) / total if total else None,
        )
        for k, v in sorted(g.items())
    ]
    real = [p for k, v in g.items() if k in inputs.real_sources for p in v]
    other = [p for k, v in g.items() if k not in inputs.real_sources for p in v]
    rm = float(np.mean(real)) if real else None
    om = float(np.mean(other)) if other else None
    warnings = []
    if real and other and om is not None and rm is not None and om > rm:
        warnings.append("Trades priced without a real fill look better than real fills.")
    if not real:
        warnings.append("No real fills in the record.")
    return FillSourceOutput(
        rows=rows,
        real_mean_pnl=rm,
        other_mean_pnl=om,
        share_not_real=len(other) / n,
        warnings=warnings,
    )


class Signal(CalcInput):
    filled: bool
    hypothetical_return: float
    """Return had the signal filled at the intended price."""


class FilledOnlyInput(CalcInput):
    signals: list[Signal] = Field(min_length=1, max_length=1_000_000)


class FilledOnlyOutput(CalcOutput):
    signals: int
    fill_rate: float
    mean_all_signals: float
    mean_filled: float | None
    mean_unfilled: float | None
    selection_effect: float | None
    """mean_filled - mean_all_signals: how much counting only fills flatters (or hurts)."""

    @computed_field
    @property
    def signals_in_record(self) -> int:
        return self.signals

    @computed_field
    @property
    def signals_never_filled(self) -> int:
        return round(self.signals * (1 - self.fill_rate))


@calc("execution.filled_only_record")
def filled_only_record(inputs: FilledOnlyInput) -> FilledOnlyOutput:
    """Signals versus fills: does the record count unfilled signals, and do fills differ?"""
    s = inputs.signals
    allr = np.array([x.hypothetical_return for x in s])
    f = np.array([x.filled for x in s])
    mf = float(allr[f].mean()) if f.any() else None
    mu = float(allr[~f].mean()) if (~f).any() else None
    warnings = []
    if mf is not None and mu is not None and mu > mf:
        warnings.append(
            "Unfilled signals did better than filled ones: fills are adversely "
            "selected (you get filled when the price moves against you)."
        )
    return FilledOnlyOutput(
        signals=len(s),
        fill_rate=float(f.mean()),
        mean_all_signals=float(allr.mean()),
        mean_filled=mf,
        mean_unfilled=mu,
        selection_effect=None if mf is None else mf - float(allr.mean()),
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Costs
# --------------------------------------------------------------------------------------


class CostTrade(CalcInput):
    side: Side
    decision_price: float = Field(gt=0, description="Price when the decision was made")
    fill_price: float = Field(gt=0)
    quantity: float = Field(gt=0)
    multiplier: float = Field(default=1, gt=0)
    fees: float = Field(default=0.0, ge=0)


class RealisedCostInput(CalcInput):
    trades: list[CostTrade] = Field(min_length=1, max_length=1_000_000)
    assumed_cost_bps: float | None = Field(default=None, ge=0, description="Per side, as modelled")


class RealisedCostOutput(CalcOutput):
    mean_cost_bps: float
    """Average per-side cost (price move from decision plus fees), in basis points."""
    median_cost_bps: float
    total_cost: float
    fees_share: float | None
    ratio_to_assumed: float | None


@calc("execution.realised_cost")
def realised_cost(inputs: RealisedCostInput) -> RealisedCostOutput:
    """Per-trade cost actually paid (slippage from decision price plus fees) against the model."""
    t = inputs.trades
    notional = np.array([x.decision_price * x.quantity * x.multiplier for x in t])
    slip = np.array(
        [_sgn(x.side) * (x.fill_price - x.decision_price) * x.quantity * x.multiplier for x in t]
    )
    fees = np.array([x.fees for x in t])
    bps = (slip + fees) / notional * 1e4
    total = float((slip + fees).sum())
    ratio = None
    if inputs.assumed_cost_bps:
        ratio = float(bps.mean() / inputs.assumed_cost_bps)
    warnings = small_sample_warning(len(t), SMALL_SAMPLE, "trades")
    if ratio is not None and ratio > 1.5:
        warnings.append(f"Real costs are {ratio:.1f}x the modelled cost.")
    return RealisedCostOutput(
        mean_cost_bps=float(bps.mean()),
        median_cost_bps=float(np.median(bps)),
        total_cost=total,
        fees_share=float(fees.sum() / total) if total > 0 else None,
        ratio_to_assumed=ratio,
        warnings=warnings,
    )


class Quote(CalcInput):
    bid: float = Field(ge=0)
    ask: float = Field(gt=0)
    time: AwareDatetime | None = None

    @model_validator(mode="after")
    def _ok(self) -> Quote:
        if self.bid > self.ask:
            raise ValueError("bid above ask")
        return self


class SpreadInput(CalcInput):
    quotes: list[Quote] = Field(min_length=1, max_length=1_000_000)
    wide_threshold_pct: float = Field(default=0.10, gt=0, le=2)


class SpreadOutput(CalcOutput):
    n: int
    mean_spread: float
    median_spread_pct: float
    """Spread over mid."""
    p90_spread_pct: float
    share_wide: float
    """Share of quotes wider than wide_threshold_pct of mid."""
    zero_bid_count: int
    market_order_cost_pct: float
    """Median half-spread over mid: what crossing the spread costs per side."""

    @computed_field
    @property
    def median_spread_pct_of_mid(self) -> float:
        return self.median_spread_pct


@calc("execution.spread_stats")
def spread_stats(inputs: SpreadInput) -> SpreadOutput:
    """Bid-ask spread statistics: how wide quotes are and what a market order pays."""
    b = np.array([q.bid for q in inputs.quotes])
    a = np.array([q.ask for q in inputs.quotes])
    mid = (a + b) / 2
    sp = a - b
    pct = np.where(mid > 0, sp / mid, np.nan)
    pct = pct[np.isfinite(pct)]
    warnings = []
    wide = float((pct > inputs.wide_threshold_pct).mean()) if pct.size else 0.0
    if wide > 0.25:
        warnings.append(
            f"{wide:.0%} of quotes are wider than {inputs.wide_threshold_pct:.0%} of mid."
        )
    return SpreadOutput(
        n=len(inputs.quotes),
        mean_spread=float(sp.mean()),
        median_spread_pct=float(np.median(pct)) if pct.size else 0.0,
        p90_spread_pct=float(np.quantile(pct, 0.9)) if pct.size else 0.0,
        share_wide=wide,
        zero_bid_count=int((b == 0).sum()),
        market_order_cost_pct=float(np.median(pct) / 2) if pct.size else 0.0,
        warnings=warnings,
    )


class SpreadProfileInput(CalcInput):
    quotes: list[Quote] = Field(min_length=2, max_length=1_000_000)
    bucket_minutes: int = Field(default=15, ge=1, le=120)


class ProfileRow(CalcRecord):
    minutes_after_open: int
    count: int
    median_spread_pct: float


class SpreadProfileOutput(CalcOutput):
    rows: list[ProfileRow]
    opening_vs_rest_ratio: float | None
    """Median spread in the first bucket over the median of the rest of the session."""
    outside_session: int


@calc("execution.intraday_spread_profile")
def intraday_spread_profile(inputs: SpreadProfileInput) -> SpreadProfileOutput:
    """Median spread by time of day (New York session): is the open more expensive?"""
    buckets: dict[int, list[float]] = defaultdict(list)
    outside = 0
    for q in inputs.quotes:
        if q.time is None:
            raise CalcError("every quote needs a time")
        loc = q.time.astimezone(_NY)
        open_ = datetime.combine(loc.date(), time(9, 30), tzinfo=_NY)
        mins = (loc - open_).total_seconds() / 60
        if mins < 0 or mins >= 390:
            outside += 1
            continue
        mid = (q.bid + q.ask) / 2
        if mid > 0:
            buckets[int(mins // inputs.bucket_minutes) * inputs.bucket_minutes].append(
                (q.ask - q.bid) / mid
            )
    rows = [
        ProfileRow(minutes_after_open=k, count=len(v), median_spread_pct=float(np.median(v)))
        for k, v in sorted(buckets.items())
    ]
    ratio = None
    if len(rows) > 1 and rows[0].minutes_after_open == 0:
        rest = np.median([x for k, v in buckets.items() if k != 0 for x in v])
        ratio = float(rows[0].median_spread_pct / rest) if rest > 0 else None
    warnings = []
    if ratio is not None and ratio > 1.5:
        warnings.append(
            f"Spreads in the first {inputs.bucket_minutes} minutes are {ratio:.1f}x "
            "the rest of the day."
        )
    return SpreadProfileOutput(
        rows=rows, opening_vs_rest_ratio=ratio, outside_session=outside, warnings=warnings
    )


class PartialFill(CalcInput):
    price: float = Field(gt=0)
    quantity: float = Field(gt=0)


class ShortfallOrder(CalcInput):
    side: Side
    decision_price: float = Field(gt=0)
    arrival_price: float | None = Field(
        default=None, gt=0, description="Price when the order reached the market"
    )
    intended_quantity: float = Field(gt=0)
    fills: list[PartialFill] = Field(default_factory=list)
    close_price: float = Field(gt=0, description="Price used to value the unfilled part")
    fees: float = Field(default=0.0, ge=0)
    multiplier: float = Field(default=1, gt=0)


class ShortfallInput(CalcInput):
    orders: list[ShortfallOrder] = Field(min_length=1, max_length=100_000)


class ShortfallOutput(CalcOutput):
    total_bps: float
    """Implementation shortfall over paper notional, in basis points."""
    delay_bps: float
    execution_bps: float
    opportunity_bps: float
    fees_bps: float
    fill_rate: float


@calc("execution.implementation_shortfall")
def implementation_shortfall(inputs: ShortfallInput) -> ShortfallOutput:
    """Paper portfolio versus what was traded: delay, execution, missed-trade and fee costs."""
    paper = delay = execu = opp = fees = 0.0
    filled_q = intended_q = 0.0
    for o in inputs.orders:
        s = _sgn(o.side)
        m = o.multiplier
        arrival = o.arrival_price or o.decision_price
        fq = sum(f.quantity for f in o.fills)
        if fq > o.intended_quantity * (1 + 1e-9):
            raise CalcError("fills exceed the intended quantity")
        paper += o.decision_price * o.intended_quantity * m
        delay += s * (arrival - o.decision_price) * fq * m
        execu += s * sum((f.price - arrival) * f.quantity for f in o.fills) * m
        opp += s * (o.close_price - o.decision_price) * (o.intended_quantity - fq) * m
        fees += o.fees
        filled_q += fq
        intended_q += o.intended_quantity
    k = 1e4 / paper
    return ShortfallOutput(
        total_bps=(delay + execu + opp + fees) * k,
        delay_bps=delay * k,
        execution_bps=execu * k,
        opportunity_bps=opp * k,
        fees_bps=fees * k,
        fill_rate=filled_q / intended_q,
    )


class MarkoutFill(CalcInput):
    side: Side
    price: float = Field(gt=0)
    mids_after: dict[str, float] = Field(
        min_length=1, description="Horizon label -> mid price then"
    )


class MarkoutInput(CalcInput):
    fills: list[MarkoutFill] = Field(min_length=1, max_length=1_000_000)


class MarkoutRow(CalcRecord):
    horizon: str
    n: int
    mean_bps: float
    """Average (mid later - fill) in the trader's favour, in bps. Negative: adverse selection."""
    t_stat: float | None


class MarkoutOutput(CalcOutput):
    rows: list[MarkoutRow]


@calc("execution.markouts")
def markouts(inputs: MarkoutInput) -> MarkoutOutput:
    """Where the price went after each fill: negative markouts mean adversely selected fills."""
    by: dict[str, list[float]] = defaultdict(list)
    for f in inputs.fills:
        for h, mid in f.mids_after.items():
            by[h].append(_sgn(f.side) * (mid - f.price) / f.price * 1e4)
    rows = []
    for h, v in by.items():
        m, t, _ = _mean_t(np.asarray(v))
        rows.append(MarkoutRow(horizon=h, n=len(v), mean_bps=m, t_stat=t))
    warnings = []
    if any(r.mean_bps < 0 and r.t_stat is not None and r.t_stat < -2 for r in rows):
        warnings.append(
            "Significantly negative markouts: passive fills come when the price is "
            "about to move against you."
        )
    return MarkoutOutput(rows=rows, warnings=warnings)


class NBBOFill(CalcInput):
    side: Side
    price: float = Field(gt=0)
    nbbo_bid: float = Field(ge=0)
    nbbo_ask: float = Field(gt=0)
    venue: str | None = None


class ImprovementInput(CalcInput):
    fills: list[NBBOFill] = Field(min_length=1, max_length=1_000_000)


class VenueRow(CalcRecord):
    venue: str
    n: int
    share_improved: float
    share_at_quote: float
    share_outside: float
    mean_improvement_pct_of_spread: float


class ImprovementOutput(CalcOutput):
    overall: VenueRow
    by_venue: list[VenueRow]


def _improve_row(name: str, fills: list[NBBOFill]) -> VenueRow:
    imp, spr = [], []
    for f in fills:
        ref = f.nbbo_ask if f.side == "buy" else f.nbbo_bid
        imp.append(_sgn(f.side) * (ref - f.price))
        spr.append(f.nbbo_ask - f.nbbo_bid)
    a = np.asarray(imp)
    s = np.asarray(spr)
    eps = 1e-9
    with np.errstate(divide="ignore", invalid="ignore"):
        rel = np.where(s > 0, a / s, 0.0)
    return VenueRow(
        venue=name,
        n=len(fills),
        share_improved=float((a > eps).mean()),
        share_at_quote=float((np.abs(a) <= eps).mean()),
        share_outside=float((a < -eps).mean()),
        mean_improvement_pct_of_spread=float(rel.mean()),
    )


@calc("execution.price_improvement")
def price_improvement(inputs: ImprovementInput) -> ImprovementOutput:
    """Fills against the national best bid and offer: improved, at the quote, or worse."""
    by: dict[str, list[NBBOFill]] = defaultdict(list)
    for f in inputs.fills:
        by[f.venue or "unknown"].append(f)
    overall = _improve_row("all", inputs.fills)
    warnings = []
    if overall.share_outside > 0.05:
        warnings.append(f"{overall.share_outside:.0%} of fills were worse than the NBBO.")
    return ImprovementOutput(
        overall=overall,
        by_venue=[_improve_row(k, v) for k, v in sorted(by.items())],
        warnings=warnings,
    )


class StalenessItem(CalcInput):
    decision_time: AwareDatetime
    quote_time: AwareDatetime


class StalenessInput(CalcInput):
    items: list[StalenessItem] = Field(min_length=1, max_length=1_000_000)
    stale_after_seconds: float = Field(default=60, gt=0)


class StalenessOutput(CalcOutput):
    median_age_seconds: float
    p95_age_seconds: float
    max_age_seconds: float
    share_stale: float
    future_quotes: int
    """Quotes timestamped after the decision: a clock or look-ahead problem."""

    @computed_field
    @property
    def quote_to_order_seconds(self) -> float | None:
        """Median quote age when the order was priced."""
        return self.median_age_seconds


@calc("execution.quote_staleness")
def quote_staleness(inputs: StalenessInput) -> StalenessOutput:
    """Age of the quote each decision used: are orders acting on old prices?"""
    ages = np.array([(x.decision_time - x.quote_time).total_seconds() for x in inputs.items])
    fut = int((ages < 0).sum())
    pos = np.maximum(ages, 0)
    warnings = []
    if fut:
        warnings.append(f"{fut} quotes are timestamped after the decision that used them.")
    share = float((pos > inputs.stale_after_seconds).mean())
    if share > 0.1:
        warnings.append(
            f"{share:.0%} of decisions used quotes older than {inputs.stale_after_seconds:g}s."
        )
    return StalenessOutput(
        median_age_seconds=float(np.median(pos)),
        p95_age_seconds=float(np.quantile(pos, 0.95)),
        max_age_seconds=float(pos.max()),
        share_stale=share,
        future_quotes=fut,
        warnings=warnings,
    )


class BookLevel(CalcInput):
    price: float = Field(gt=0)
    size: float = Field(gt=0)


class BookWalkInput(CalcInput):
    side: Side
    quantity: float = Field(gt=0)
    levels: list[BookLevel] = Field(min_length=1, max_length=10_000, description="Best first")
    opposite_best: float | None = Field(
        default=None, gt=0, description="Best price on the other side, for the mid"
    )


class BookWalkOutput(CalcOutput):
    filled_quantity: float
    unfilled_quantity: float
    average_price: float | None
    levels_used: int
    cost_vs_top_bps: float | None
    cost_vs_mid_bps: float | None
    share_of_displayed: float


@calc("execution.book_walk_cost")
def book_walk_cost(inputs: BookWalkInput) -> BookWalkOutput:
    """Cost of an order that walks the displayed book: average price and slippage from the top."""
    lv = inputs.levels
    s = _sgn(inputs.side)
    prices = [x.price for x in lv]
    if any(s * (b - a) < 0 for a, b in itertools.pairwise(prices)):
        raise CalcError("levels must be ordered best first")
    left = inputs.quantity
    cost = 0.0
    used = 0
    for x in lv:
        if left <= 0:
            break
        take = min(left, x.size)
        cost += take * x.price
        left -= take
        used += 1
    filled = inputs.quantity - left
    avg = cost / filled if filled > 0 else None
    top = lv[0].price
    mid = (top + inputs.opposite_best) / 2 if inputs.opposite_best else None
    displayed = sum(x.size for x in lv)
    warnings = []
    if left > 0:
        warnings.append("The order is larger than all displayed liquidity.")
    if inputs.quantity / displayed > 0.2:
        warnings.append("The order is over 20% of displayed size: expect impact beyond the book.")
    return BookWalkOutput(
        filled_quantity=filled,
        unfilled_quantity=left,
        average_price=avg,
        levels_used=used,
        cost_vs_top_bps=None if avg is None else s * (avg - top) / top * 1e4,
        cost_vs_mid_bps=None if avg is None or mid is None else s * (avg - mid) / mid * 1e4,
        share_of_displayed=inputs.quantity / displayed,
        warnings=warnings,
    )


class RestingOrder(CalcInput):
    side: Side
    limit_price: float = Field(gt=0)
    best_price_reached: float = Field(
        gt=0, description="Lowest traded price while resting (buy) or highest (sell)"
    )
    exit_price: float = Field(gt=0, description="Price the position is marked or closed at")
    quantity: float = Field(default=1, gt=0)


class FillRuleInput(CalcInput):
    orders: list[RestingOrder] = Field(min_length=1, max_length=1_000_000)
    tick: float = Field(default=0.01, gt=0)


class FillRuleRow(CalcRecord):
    rule: str
    fills: int
    total_pnl: float
    mean_pnl: float | None


class FillRuleOutput(CalcOutput):
    rows: list[FillRuleRow]
    fills_lost: int
    """Orders filled on touch that would not fill without a trade through the limit."""
    pnl_difference: float


@calc("execution.fill_rule_sensitivity")
def fill_rule_sensitivity(inputs: FillRuleInput) -> FillRuleOutput:
    """Backtest fills on touch versus only on a trade through the limit (queue position matters)."""
    touch_pnl, through_pnl = [], []
    for o in inputs.orders:
        s = _sgn(o.side)
        pnl = s * (o.exit_price - o.limit_price) * o.quantity
        touched = s * (o.limit_price - o.best_price_reached) >= -1e-12
        through = s * (o.limit_price - o.best_price_reached) >= inputs.tick - 1e-12
        if touched:
            touch_pnl.append(pnl)
        if through:
            through_pnl.append(pnl)
    rows = [
        FillRuleRow(
            rule="fill_on_touch",
            fills=len(touch_pnl),
            total_pnl=float(sum(touch_pnl)),
            mean_pnl=float(np.mean(touch_pnl)) if touch_pnl else None,
        ),
        FillRuleRow(
            rule="fill_on_trade_through",
            fills=len(through_pnl),
            total_pnl=float(sum(through_pnl)),
            mean_pnl=float(np.mean(through_pnl)) if through_pnl else None,
        ),
    ]
    diff = rows[0].total_pnl - rows[1].total_pnl
    warnings = []
    if diff > 0 and rows[0].fills:
        warnings.append("The record depends on touch fills, which a real queue may not give.")
    return FillRuleOutput(
        rows=rows,
        fills_lost=len(touch_pnl) - len(through_pnl),
        pnl_difference=diff,
        warnings=warnings,
    )


class TimedAction(CalcInput):
    time: AwareDatetime
    label: str = Field(default="", max_length=200)


class Halt(CalcInput):
    start: AwareDatetime
    end: AwareDatetime


class HaltInput(CalcInput):
    actions: list[TimedAction] = Field(min_length=1, max_length=1_000_000)
    halts: list[Halt] = Field(min_length=1, max_length=100_000)


class HaltConflict(CalcRecord):
    action_time: AwareDatetime
    label: str
    halt_start: AwareDatetime
    halt_end: AwareDatetime
    wait_seconds: float


class HaltOutput(CalcOutput):
    conflicts: list[HaltConflict]
    share_affected: float


@calc("execution.halt_replay")
def halt_replay(inputs: HaltInput) -> HaltOutput:
    """Replay scheduled actions against halts and closures: which would hit a halted market?"""
    hs = sorted(inputs.halts, key=lambda h: h.start)
    out = []
    for a in inputs.actions:
        for h in hs:
            if h.start <= a.time < h.end:
                out.append(
                    HaltConflict(
                        action_time=a.time,
                        label=a.label,
                        halt_start=h.start,
                        halt_end=h.end,
                        wait_seconds=(h.end - a.time).total_seconds(),
                    )
                )
                break
    warnings = []
    if out:
        warnings.append(
            f"{len(out)} actions would fire during a halt; check how the automation "
            "handles rejects and queued orders."
        )
    return HaltOutput(
        conflicts=out, share_affected=len(out) / len(inputs.actions), warnings=warnings
    )
