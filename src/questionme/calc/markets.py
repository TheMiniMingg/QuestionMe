# pyright: reportArgumentType=false
"""Calculations for the wave 2 market packs (W12): portfolio, own process, events, options
flow and dealer positioning, game theory and behavioural finance.

References (paraphrased; see each pack's ``sources.toml``): Cheng and Madhavan (2009) and
Avellaneda and Zhang (2010) on leveraged ETF path dependence; Maillard, Roncalli and
Teiletche (2010) and Choueifaty and Coignard (2008) on risk contributions and the
diversification ratio; Lee and Ready (1991) and Ellis, Michaely and O'Hara (2000) on trade
classification; Odean (1998) on the disposition effect; Tversky and Kahneman (1992) on
cumulative prospect theory; Nash (1950) on equilibrium.
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import date
from typing import Literal

import numpy as np
from pydantic import Field, model_validator
from scipy import stats as st

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite
from questionme.calc._util import arr, small_sample_warning, square
from questionme.calc.options import bsm

# ======================================================================================
# Portfolio construction and risk management
# ======================================================================================


class BookPosition(CalcInput):
    name: str = Field(min_length=1, max_length=200)
    engine: str = Field(default="default", min_length=1, max_length=200)
    """The strategy, engine or account that holds it."""
    underlying: str = Field(min_length=1, max_length=50)
    delta_dollars: float
    """Signed dollar delta (shares x price x delta); positive is long the underlying."""
    beta: float = 1.0
    """Beta of the underlying to the market, for the beta-adjusted net exposure."""
    theta_per_day: float = 0.0
    """Signed dollars per day; negative means the position pays time decay."""
    vega_dollars: float = 0.0
    """Dollars per one volatility point."""
    gross_value: float = Field(default=0.0, ge=0)
    """Absolute notional or market value for gross exposure (0 = use |delta_dollars|)."""


class BookExposureInput(CalcInput):
    positions: list[BookPosition] = Field(min_length=1, max_length=10_000)
    equity: float = Field(gt=0)


class UnderlyingExposure(CalcRecord):
    underlying: str
    net_delta_dollars: float
    share_of_abs_delta: float
    engines_long: list[str]
    engines_short: list[str]


class EngineExposure(CalcRecord):
    engine: str
    net_delta_dollars: float
    theta_per_day: float
    positions: int


class BookExposureOutput(CalcOutput):
    positions: int
    net_delta_dollars: float
    beta_adjusted_net_dollars: float
    beta_adjusted_net_share: float
    """Beta-adjusted net exposure as a share of equity (1.0 = 100%)."""
    gross_exposure_multiple: float
    """Gross exposure / equity."""
    book_theta_per_day: float
    book_decay_share_per_day: float
    """Time decay the book pays per day as a share of equity (0 if it collects decay)."""
    book_vega_dollars: float
    by_underlying: list[UnderlyingExposure]
    by_engine: list[EngineExposure]
    same_bet_underlyings: int
    """Underlyings held in the same direction by two or more engines."""
    same_bet_max_engines: int
    opposite_bet_underlyings: int
    """Underlyings held long by one engine and short by another."""
    largest_underlying: str
    largest_underlying_share: float
    """Largest underlying's share of the book's absolute dollar delta."""
    effective_number_of_bets: float
    """1 / sum of squared shares of absolute delta by underlying (ignores correlation)."""


@calc("portfolio.book_exposure")
def book_exposure(inputs: BookExposureInput) -> BookExposureOutput:
    """Aggregate a book across engines: net and beta-adjusted exposure, gross leverage,
    total daily time decay, and the same bet (or opposite bets) held by several engines."""
    eq = inputs.equity
    by_und: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    by_eng: dict[str, list[BookPosition]] = defaultdict(list)
    for p in inputs.positions:
        by_und[p.underlying][p.engine] += p.delta_dollars
        by_eng[p.engine].append(p)
    net = sum(p.delta_dollars for p in inputs.positions)
    beta_net = sum(p.delta_dollars * p.beta for p in inputs.positions)
    gross = sum(p.gross_value or abs(p.delta_dollars) for p in inputs.positions)
    theta = sum(p.theta_per_day for p in inputs.positions)
    vega = sum(p.vega_dollars for p in inputs.positions)
    und_net = {u: sum(e.values()) for u, e in by_und.items()}
    abs_total = sum(abs(v) for v in und_net.values())
    rows: list[UnderlyingExposure] = []
    same = opposite = same_max = 0
    for u, engines in sorted(by_und.items()):
        longs = sorted(e for e, v in engines.items() if v > 0)
        shorts = sorted(e for e, v in engines.items() if v < 0)
        if len(longs) >= 2 or len(shorts) >= 2:
            same += 1
        same_max = max(same_max, len(longs), len(shorts))
        if longs and shorts:
            opposite += 1
        rows.append(
            UnderlyingExposure(
                underlying=u,
                net_delta_dollars=und_net[u],
                share_of_abs_delta=abs(und_net[u]) / abs_total if abs_total else 0.0,
                engines_long=longs,
                engines_short=shorts,
            )
        )
    rows.sort(key=lambda r: -r.share_of_abs_delta)
    shares = [r.share_of_abs_delta for r in rows]
    hhi = sum(s * s for s in shares)
    warnings = []
    if abs_total == 0:
        warnings.append("The book has no net delta in any underlying; shares are zero.")
    return BookExposureOutput(
        positions=len(inputs.positions),
        net_delta_dollars=net,
        beta_adjusted_net_dollars=beta_net,
        beta_adjusted_net_share=beta_net / eq,
        gross_exposure_multiple=gross / eq,
        book_theta_per_day=theta,
        book_decay_share_per_day=max(0.0, -theta) / eq,
        book_vega_dollars=vega,
        by_underlying=rows,
        by_engine=[
            EngineExposure(
                engine=e,
                net_delta_dollars=sum(p.delta_dollars for p in ps),
                theta_per_day=sum(p.theta_per_day for p in ps),
                positions=len(ps),
            )
            for e, ps in sorted(by_eng.items())
        ],
        same_bet_underlyings=same,
        same_bet_max_engines=same_max,
        opposite_bet_underlyings=opposite,
        largest_underlying=rows[0].underlying,
        largest_underlying_share=rows[0].share_of_abs_delta,
        effective_number_of_bets=(1.0 / hhi) if hhi > 0 else 0.0,
        warnings=warnings,
    )


class RiskContributionInput(CalcInput):
    weights: list[float] = Field(min_length=1, max_length=2000)
    """Position weights or dollar amounts (signed)."""
    covariance: list[list[float]]
    names: list[str] | None = None


class RiskContributionRow(CalcRecord):
    name: str
    weight: float
    capital_share: float
    marginal_risk: float
    contribution: float
    risk_share: float


class RiskContributionOutput(CalcOutput):
    portfolio_vol: float
    rows: list[RiskContributionRow]
    max_risk_share: float
    max_risk_name: str
    capital_share_of_max_risk: float
    """Capital share of the position with the largest risk share."""
    risk_to_capital_ratio_max: float
    effective_number_of_bets: float
    """1 / sum of squared risk shares (risk shares can be negative for hedges)."""
    diversification_ratio: float
    """Sum of stand-alone vols / portfolio vol (1 = no diversification)."""


@calc("portfolio.risk_contribution")
def risk_contribution(inputs: RiskContributionInput) -> RiskContributionOutput:
    """Euler risk contributions: how much of the portfolio's volatility each position
    carries, against its share of capital."""
    w = arr(inputs.weights, "weights")
    cov = square(inputs.covariance, "covariance")
    if cov.shape[0] != w.size:
        raise CalcError(
            f"covariance is {cov.shape[0]}x{cov.shape[0]} but there are {w.size} weights"
        )
    names = inputs.names or [f"asset_{i + 1}" for i in range(w.size)]
    if len(names) != w.size:
        raise CalcError("names must match weights")
    var = float(w @ cov @ w)
    if var <= 0:
        raise CalcError("portfolio variance is not positive; check the covariance matrix")
    vol = math.sqrt(var)
    marginal = cov @ w / vol
    contrib = w * marginal
    risk_share = contrib / vol
    gross = float(np.abs(w).sum())
    cap = np.abs(w) / gross
    i = int(np.argmax(risk_share))
    standalone = np.sqrt(np.clip(np.diag(cov), 0, None)) * np.abs(w)
    warnings = []
    if (risk_share < 0).any():
        warnings.append("Some positions reduce portfolio risk (negative contributions): hedges.")
    return RiskContributionOutput(
        portfolio_vol=vol,
        rows=[
            RiskContributionRow(
                name=names[k],
                weight=float(w[k]),
                capital_share=float(cap[k]),
                marginal_risk=float(marginal[k]),
                contribution=float(contrib[k]),
                risk_share=float(risk_share[k]),
            )
            for k in range(w.size)
        ],
        max_risk_share=float(risk_share[i]),
        max_risk_name=names[i],
        capital_share_of_max_risk=float(cap[i]),
        risk_to_capital_ratio_max=float(risk_share[i] / cap[i]) if cap[i] > 0 else 0.0,
        effective_number_of_bets=float(1.0 / np.sum(risk_share**2)),
        diversification_ratio=float(standalone.sum() / vol),
        warnings=warnings,
    )


class LeveragedETFInput(CalcInput):
    underlying_returns: list[float] = Field(min_length=2, max_length=100_000)
    """Daily simple returns of the index the fund tracks."""
    leverage: float = Field(ge=-5, le=5)
    expense_ratio_annual: float = Field(default=0.0, ge=0, le=0.2)
    periods_per_year: int = Field(default=252, ge=1)

    @model_validator(mode="after")
    def _nonzero(self) -> LeveragedETFInput:
        if self.leverage == 0:
            raise ValueError("leverage cannot be 0")
        return self


class LeveragedETFOutput(CalcOutput):
    holding_periods: int
    underlying_return: float
    target_return: float
    """Leverage x the underlying's return over the whole holding period."""
    fund_return: float
    """What a fund that resets to the leverage every day returns, after fees."""
    decay_vs_target: float
    """fund_return - target_return (negative = the fund lagged the multiple)."""
    realised_vol_annualised: float
    volatility_drag_estimate: float
    """-(L^2 - L)/2 x daily variance x periods, the drag in log terms."""


@calc("portfolio.leveraged_etf_decay")
def leveraged_etf_decay(inputs: LeveragedETFInput) -> LeveragedETFOutput:
    """Daily-reset leveraged or inverse ETF over a path, against leverage x the index's
    return: the gap is path dependent and grows with volatility and holding time."""
    r = arr(inputs.underlying_returns, "underlying_returns", 2)
    if (r <= -1).any():
        raise CalcError("a daily return of -100% or worse wipes out the index")
    lev = inputs.leverage
    fee = inputs.expense_ratio_annual / inputs.periods_per_year
    daily = 1 + lev * r - fee
    warnings = []
    if (daily <= 0).any():
        warnings.append("A single day's move wiped out the fund (leverage x move <= -100%).")
        fund = -1.0
    else:
        fund = float(np.prod(daily) - 1)
    und = float(np.prod(1 + r) - 1)
    var = float(np.var(r, ddof=1))
    return LeveragedETFOutput(
        holding_periods=int(r.size),
        underlying_return=und,
        target_return=lev * und,
        fund_return=fund,
        decay_vs_target=fund - lev * und,
        realised_vol_annualised=math.sqrt(var * inputs.periods_per_year),
        volatility_drag_estimate=-(lev * lev - lev) / 2 * var * r.size,
        warnings=warnings,
    )


class LiquidityPosition(CalcInput):
    name: str = Field(min_length=1, max_length=200)
    quantity: float = Field(gt=0)
    """Shares or contracts held (absolute)."""
    average_daily_volume: float = Field(gt=0)
    """Average daily volume in the same units (open interest-limited options: use volume)."""


class LiquidationInput(CalcInput):
    positions: list[LiquidityPosition] = Field(min_length=1, max_length=10_000)
    participation_rate: float = Field(default=0.1, gt=0, le=1)
    """Share of daily volume one can trade without moving the price much."""


class LiquidationRow(CalcRecord):
    name: str
    share_of_adv: float
    days_to_exit: float


class LiquidationOutput(CalcOutput):
    rows: list[LiquidationRow]
    max_days_to_exit: float
    positions_over_one_day: int


@calc("portfolio.liquidation_horizon")
def liquidation_horizon(inputs: LiquidationInput) -> LiquidationOutput:
    """Days needed to exit each position at a given share of average daily volume."""
    rows = [
        LiquidationRow(
            name=p.name,
            share_of_adv=p.quantity / p.average_daily_volume,
            days_to_exit=p.quantity / (p.average_daily_volume * inputs.participation_rate),
        )
        for p in inputs.positions
    ]
    rows.sort(key=lambda r: -r.days_to_exit)
    return LiquidationOutput(
        rows=rows,
        max_days_to_exit=rows[0].days_to_exit,
        positions_over_one_day=sum(r.days_to_exit > 1 for r in rows),
    )


# ======================================================================================
# Options flow and dealer positioning
# ======================================================================================


class StrikeOI(CalcInput):
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=10)
    call_open_interest: float = Field(default=0, ge=0)
    put_open_interest: float = Field(default=0, ge=0)
    call_iv: float = Field(gt=0, le=5)
    put_iv: float | None = Field(default=None, gt=0, le=5)


GammaConvention = Literal["dealers_long_calls_short_puts", "dealers_short_calls_long_puts"]


class DealerGammaInput(CalcInput):
    spot: float = Field(gt=0)
    strikes: list[StrikeOI] = Field(min_length=1, max_length=5000)
    rate: float = Field(default=0.0, ge=-0.1, le=0.5)
    dividend_yield: float = Field(default=0.0, ge=0, le=0.5)
    multiplier: float = Field(default=100, gt=0)
    convention: GammaConvention = "dealers_long_calls_short_puts"
    """Who is assumed to hold what. Open interest alone does not say; this is an assumption."""


class StrikeGamma(CalcRecord):
    strike: float
    gamma_exposure_per_1pct: float


class DealerGammaOutput(CalcOutput):
    gamma_exposure_per_1pct: float
    """Dollar delta dealers must trade for a 1% move, under the convention (positive =
    dealers long gamma, hedging against the move; negative = trading with it)."""
    call_part: float
    put_part: float
    gamma_exposure_opposite_convention: float
    """The total if dealers hold the other side of every contract. Open interest cannot tell
    the two apart, so this is always the negative of the total: the sign is an assumption
    unless positioning data by participant supports it."""
    flip_level: float | None
    """Spot level (within +/-30%) where the total crosses zero under the convention."""
    gex_flip_distance_pct: float | None
    """flip_level / spot - 1."""
    by_strike: list[StrikeGamma]
    largest_strike: float
    largest_strike_share: float


def _gex(
    i: DealerGammaInput, spot: float, sign_c: float, sign_p: float
) -> tuple[float, float, list[float]]:
    calls = puts = 0.0
    per: list[float] = []
    carry = i.rate - i.dividend_yield
    for k in i.strikes:
        gc = bsm(spot, k.strike, k.time_to_expiry, i.rate, carry, k.call_iv, "call")["gamma"]
        gp = bsm(spot, k.strike, k.time_to_expiry, i.rate, carry, k.put_iv or k.call_iv, "put")[
            "gamma"
        ]
        scale = i.multiplier * spot * spot * 0.01
        c = sign_c * gc * k.call_open_interest * scale
        p = sign_p * gp * k.put_open_interest * scale
        calls += c
        puts += p
        per.append(c + p)
    return calls, puts, per


@calc("options.dealer_gamma_exposure")
def dealer_gamma_exposure(inputs: DealerGammaInput) -> DealerGammaOutput:
    """Estimated dealer gamma from open interest, with the holder assumption made explicit,
    the total under the opposite assumption, and the spot level where it flips sign."""
    sc, sp = (1.0, -1.0) if inputs.convention == "dealers_long_calls_short_puts" else (-1.0, 1.0)
    calls, puts, per = _gex(inputs, inputs.spot, sc, sp)
    total = calls + puts
    oc, op, _ = _gex(inputs, inputs.spot, -sc, -sp)
    opposite = oc + op
    grid = np.linspace(0.7 * inputs.spot, 1.3 * inputs.spot, 241)
    vals = [sum(_gex(inputs, float(s), sc, sp)[:2]) for s in grid]
    flip = None
    best = math.inf
    for a, b, va, vb in zip(grid[:-1], grid[1:], vals[:-1], vals[1:], strict=True):
        if va == 0 or va * vb < 0:
            x = float(a) if va == 0 else float(a + (b - a) * va / (va - vb))
            if abs(x - inputs.spot) < best:
                best, flip = abs(x - inputs.spot), x
    abs_per = [abs(v) for v in per]
    j = int(np.argmax(abs_per))
    tot_abs = sum(abs_per)
    return DealerGammaOutput(
        gamma_exposure_per_1pct=total,
        call_part=calls,
        put_part=puts,
        gamma_exposure_opposite_convention=opposite,
        flip_level=flip,
        gex_flip_distance_pct=(flip / inputs.spot - 1) if flip is not None else None,
        by_strike=[
            StrikeGamma(strike=k.strike, gamma_exposure_per_1pct=v)
            for k, v in zip(inputs.strikes, per, strict=True)
        ],
        largest_strike=inputs.strikes[j].strike,
        largest_strike_share=abs_per[j] / tot_abs if tot_abs else 0.0,
        warnings=[
            "Open interest does not say who is long or short; the sign rests on the "
            f"assumption '{inputs.convention}'."
        ],
    )


class OptionTrade(CalcInput):
    price: float = Field(ge=0)
    size: float = Field(gt=0)
    bid: float = Field(ge=0)
    ask: float = Field(gt=0)
    previous_price: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _quote(self) -> OptionTrade:
        if self.ask < self.bid:
            raise ValueError("ask is below bid")
        return self


class ClassifyTradesInput(CalcInput):
    trades: list[OptionTrade] = Field(min_length=1, max_length=100_000)
    open_interest_before: float | None = Field(default=None, ge=0)
    open_interest_after: float | None = Field(default=None, ge=0)


class ClassifiedTrade(CalcRecord):
    side: Literal["buy", "sell", "unknown"]
    rule: Literal["quote", "tick", "none"]
    at_mid: bool
    inside_spread: bool


class ClassifyTradesOutput(CalcOutput):
    trades: list[ClassifiedTrade]
    volume: float
    buy_volume: float
    sell_volume: float
    unknown_volume: float
    share_classified: float
    share_at_mid: float
    """Share of volume printed at the midpoint, where the quote rule cannot decide."""
    share_inside_spread: float
    net_buy_share: float
    """(buy - sell) / total volume."""
    oi_change: float | None
    opening_volume_lower_bound: float | None
    """At least this much volume opened positions (from the open interest change)."""
    could_all_be_closing: bool | None
    """True when open interest did not rise, so every print could have closed a position."""


@calc("flow.classify_trades")
def classify_trades(inputs: ClassifyTradesInput) -> ClassifyTradesOutput:
    """Lee-Ready side classification (quote rule, tick test at the midpoint) and what the
    open interest change can and cannot say about opening versus closing."""
    out: list[ClassifiedTrade] = []
    buy = sell = unk = mid_v = inside_v = 0.0
    for t in inputs.trades:
        mid = (t.bid + t.ask) / 2
        at_mid = math.isclose(t.price, mid, rel_tol=0, abs_tol=1e-9)
        inside = t.bid < t.price < t.ask
        if t.price > mid and not at_mid:
            side, rule = "buy", "quote"
        elif t.price < mid and not at_mid:
            side, rule = "sell", "quote"
        elif t.previous_price is not None and t.price > t.previous_price:
            side, rule = "buy", "tick"
        elif t.previous_price is not None and t.price < t.previous_price:
            side, rule = "sell", "tick"
        else:
            side, rule = "unknown", "none"
        out.append(ClassifiedTrade(side=side, rule=rule, at_mid=at_mid, inside_spread=inside))
        if side == "buy":
            buy += t.size
        elif side == "sell":
            sell += t.size
        else:
            unk += t.size
        mid_v += t.size if at_mid else 0
        inside_v += t.size if inside else 0
    vol = buy + sell + unk
    d = None
    lower = None
    closing = None
    if inputs.open_interest_before is not None and inputs.open_interest_after is not None:
        d = inputs.open_interest_after - inputs.open_interest_before
        lower = max(0.0, d)
        closing = d <= 0
    warnings = []
    if mid_v / vol > 0.3:
        warnings.append("Much of the volume printed at the midpoint; side is uncertain there.")
    return ClassifyTradesOutput(
        trades=out,
        volume=vol,
        buy_volume=buy,
        sell_volume=sell,
        unknown_volume=unk,
        share_classified=(buy + sell) / vol,
        share_at_mid=mid_v / vol,
        share_inside_spread=inside_v / vol,
        net_buy_share=(buy - sell) / vol,
        oi_change=d,
        opening_volume_lower_bound=lower,
        could_all_be_closing=closing,
        warnings=warnings,
    )


class CrowdingInput(CalcInput):
    short_interest: float = Field(ge=0)
    float_shares: float = Field(gt=0)
    average_daily_volume: float = Field(gt=0)
    position_shares: float = Field(default=0, ge=0)


class CrowdingOutput(CalcOutput):
    days_to_cover: float
    short_interest_share_of_float: float
    position_days_of_volume: float


@calc("flow.crowding_metrics")
def crowding_metrics(inputs: CrowdingInput) -> CrowdingOutput:
    """Short interest as days of volume and share of float, and the position's own size in
    days of volume: how hard it is for the crowd (and you) to get out at once."""
    return CrowdingOutput(
        days_to_cover=inputs.short_interest / inputs.average_daily_volume,
        short_interest_share_of_float=inputs.short_interest / inputs.float_shares,
        position_days_of_volume=inputs.position_shares / inputs.average_daily_volume,
    )


# ======================================================================================
# Earnings and corporate events
# ======================================================================================

EventKind = Literal[
    "earnings", "ex_dividend", "index_rebalance", "lockup_expiry", "option_expiry", "other"
]


class EventPosition(CalcInput):
    name: str = Field(min_length=1, max_length=200)
    underlying: str = Field(min_length=1, max_length=50)
    until: date
    """Option expiry, or the planned exit date for stock."""


class MarketEvent(CalcInput):
    underlying: str = Field(min_length=1, max_length=50)
    """Ticker, or ``*`` for a market-wide event such as a monthly option expiry."""
    on: date
    kind: EventKind
    confirmed: bool = True
    """False when the date is an estimate (for example, earnings not yet announced)."""
    acknowledged: bool = False
    """True when the position's plan names this event."""


class EventOverlapInput(CalcInput):
    as_of: date
    positions: list[EventPosition] = Field(min_length=1, max_length=10_000)
    events: list[MarketEvent] = Field(max_length=100_000)


class EventOverlapRow(CalcRecord):
    position: str
    kind: str
    on: date
    days_from_now: int
    confirmed: bool
    acknowledged: bool


class EventOverlapOutput(CalcOutput):
    rows: list[EventOverlapRow]
    positions_with_event: int
    events_before_exit: int
    unacknowledged_events: int
    unconfirmed_events_relied_on: int
    by_kind: dict[str, int]


@calc("events.event_overlap")
def event_overlap(inputs: EventOverlapInput) -> EventOverlapOutput:
    """Which positions are still open on an event date (earnings, ex-dividend, index
    rebalance, lockup expiry, option expiry), and which plans do not mention it."""
    rows: list[EventOverlapRow] = []
    for p in inputs.positions:
        for e in inputs.events:
            if e.underlying not in {p.underlying, "*"}:
                continue
            if inputs.as_of <= e.on <= p.until:
                rows.append(
                    EventOverlapRow(
                        position=p.name,
                        kind=e.kind,
                        on=e.on,
                        days_from_now=(e.on - inputs.as_of).days,
                        confirmed=e.confirmed,
                        acknowledged=e.acknowledged,
                    )
                )
    rows.sort(key=lambda r: (r.on, r.position))
    kinds: dict[str, int] = defaultdict(int)
    for r in rows:
        kinds[r.kind] += 1
    return EventOverlapOutput(
        rows=rows,
        positions_with_event=len({r.position for r in rows}),
        events_before_exit=len(rows),
        unacknowledged_events=sum(not r.acknowledged for r in rows),
        unconfirmed_events_relied_on=sum(not r.confirmed for r in rows),
        by_kind=dict(kinds),
    )


class SupplyShockInput(CalcInput):
    float_shares: float = Field(gt=0)
    average_daily_volume: float = Field(gt=0)
    shares: float | None = Field(default=None, ge=0)
    """Shares to be bought or sold (an index change) or newly sellable (a lockup)."""
    index_weight_change: float | None = Field(default=None, ge=-1, le=1)
    indexed_assets: float | None = Field(default=None, gt=0)
    price: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _one_way(self) -> SupplyShockInput:
        derived = (self.index_weight_change, self.indexed_assets, self.price)
        if self.shares is None and any(v is None for v in derived):
            raise ValueError("give shares, or index_weight_change with indexed_assets and price")
        if self.shares is not None and any(v is not None for v in derived):
            raise ValueError("give shares or the index inputs, not both")
        return self


class SupplyShockOutput(CalcOutput):
    shares: float
    shock_share_of_float: float
    days_of_volume: float


@calc("events.supply_demand_shock")
def supply_demand_shock(inputs: SupplyShockInput) -> SupplyShockOutput:
    """Size of an index change or lockup expiry against the float and daily volume.

    Index demand is weight change x assets tracking the index / price."""
    if inputs.shares is not None:
        shares = inputs.shares
    else:
        w, assets, price = inputs.index_weight_change, inputs.indexed_assets, inputs.price
        if w is None or assets is None or price is None:  # pragma: no cover - validated
            raise CalcError("give shares, or index_weight_change with indexed_assets and price")
        shares = abs(w) * assets / price
    return SupplyShockOutput(
        shares=shares,
        shock_share_of_float=shares / inputs.float_shares,
        days_of_volume=shares / inputs.average_daily_volume,
    )


class EventMovesInput(CalcInput):
    past_moves: list[float] = Field(min_length=2, max_length=10_000)
    """Signed returns on past event days (decimals)."""
    implied_move: float = Field(gt=0, le=5)
    """Expected absolute move the options price in now (decimal)."""


class EventMovesOutput(CalcOutput):
    n: int
    mean_abs_move: float
    median_abs_move: float
    p90_abs_move: float
    max_abs_move: float
    implied_to_historical_ratio: float
    """implied_move / mean absolute past move (>1: options price a bigger move than usual)."""
    share_of_moves_above_implied: float
    tail_ratio: float | None
    """Largest past move / median past move (None when the median move is zero)."""


@calc("events.historical_event_moves")
def historical_event_moves(inputs: EventMovesInput) -> EventMovesOutput:
    """Past event-day moves against the move the options imply now."""
    a = np.abs(arr(inputs.past_moves, "past_moves", 2))
    mean = float(a.mean())
    med = float(np.median(a))
    if mean == 0:
        raise CalcError("every past move is zero")
    return EventMovesOutput(
        n=int(a.size),
        mean_abs_move=mean,
        median_abs_move=med,
        p90_abs_move=float(np.quantile(a, 0.9)),
        max_abs_move=float(a.max()),
        implied_to_historical_ratio=inputs.implied_move / mean,
        share_of_moves_above_implied=float((a > inputs.implied_move).mean()),
        tail_ratio=float(a.max() / med) if med > 0 else None,
        warnings=small_sample_warning(int(a.size), 12, "past events")
        + (["The median past move is zero, so the tail ratio is undefined."] if med == 0 else []),
    )


# ======================================================================================
# Your own process
# ======================================================================================


class ProcessDecision(CalcInput):
    pnl: float
    overridden: bool = False
    """True when the rule or model said one thing and you did another."""
    rule_pnl: float | None = None
    """What following the rule would have made (needed to score the override)."""
    after_loss: bool | None = None
    """Whether the previous closed trade lost (None for the first)."""


class OverrideInput(CalcInput):
    decisions: list[ProcessDecision] = Field(min_length=1, max_length=100_000)
    confidence: float = Field(default=0.95, gt=0.5, lt=1)


class OverrideOutput(CalcOutput):
    decisions_total: int
    overrides_total: int
    override_rate_after_losses: float | None
    override_rate_after_wins: float | None
    override_rate_ratio: float | None
    """Override rate after losses / after wins (None when there are no overrides after wins;
    see ``overrides_only_after_losses``)."""
    overrides_only_after_losses: bool
    """True when there are overrides after losses and none after wins: the ratio is
    unbounded."""
    overrides_with_counterfactual: int
    override_value_added: float
    """Sum of (pnl - rule_pnl) over overrides that have a counterfactual."""
    mean_value_added: float | None
    value_added_lower: float | None
    value_added_upper: float | None
    share_overrides_helped: float | None


@calc("process.override_analysis")
def override_analysis(inputs: OverrideInput) -> OverrideOutput:
    """How often rules are overridden after losses versus wins, and whether overrides
    beat the rule they replaced."""
    ds = inputs.decisions
    ov = [d for d in ds if d.overridden]
    al = [d for d in ds if d.after_loss is True]
    aw = [d for d in ds if d.after_loss is False]
    r_l = sum(d.overridden for d in al) / len(al) if al else None
    r_w = sum(d.overridden for d in aw) / len(aw) if aw else None
    ratio = (r_l / r_w) if (r_l is not None and r_w) else None
    va = np.array([d.pnl - d.rule_pnl for d in ov if d.rule_pnl is not None], dtype=float)
    mean = lo = hi = helped = None
    if va.size:
        mean = float(va.mean())
        helped = float((va > 0).mean())
        if va.size >= 2 and va.std(ddof=1) > 0:
            se = float(va.std(ddof=1) / math.sqrt(va.size))
            t = float(st.t.ppf(0.5 + inputs.confidence / 2, va.size - 1))
            lo, hi = mean - t * se, mean + t * se
    warnings = small_sample_warning(len(ov), 20, "overrides") if ov else []
    return OverrideOutput(
        decisions_total=len(ds),
        overrides_total=len(ov),
        override_rate_after_losses=r_l,
        override_rate_after_wins=r_w,
        override_rate_ratio=ratio,
        overrides_only_after_losses=bool(r_l) and r_w == 0,
        overrides_with_counterfactual=int(va.size),
        override_value_added=float(va.sum()),
        mean_value_added=mean,
        value_added_lower=lo,
        value_added_upper=hi,
        share_overrides_helped=helped,
        warnings=warnings,
    )


class GradedDecision(CalcInput):
    expected_value: float
    """The decision's expected value as written down before the outcome."""
    outcome: float
    grade: Literal["good", "bad"] | None = None
    """How the later review graded the call, if it did."""


class DecisionQualityInput(CalcInput):
    decisions: list[GradedDecision] = Field(min_length=1, max_length=100_000)


class DecisionQualityOutput(CalcOutput):
    good_process_good_outcome: int
    good_process_bad_outcome: int
    bad_process_good_outcome: int
    bad_process_bad_outcome: int
    share_outcome_disagrees_with_process: float
    reviews_total: int
    reviews_matching_outcome: int
    reviews_matching_process: int
    reviews_disagreeing: int
    """Graded calls whose expected value and outcome have opposite signs (zeros left out):
    the count ``reviews_following_outcome_share`` is a share of."""
    reviews_following_outcome_share: float | None
    """Among graded calls whose expected value and outcome have opposite signs (zeros left
    out), the share graded by outcome."""


@calc("process.decision_quality")
def decision_quality(inputs: DecisionQualityInput) -> DecisionQualityOutput:
    """Separate the quality of a decision (its expected value when made) from its outcome,
    and measure how often reviews graded calls by outcome instead (outcome bias)."""
    gg = gb = bg = bb = 0
    rev = m_out = m_proc = 0
    disagree_graded = disagree_by_outcome = 0
    for d in inputs.decisions:
        good_p = d.expected_value > 0
        good_o = d.outcome > 0
        if good_p and good_o:
            gg += 1
        elif good_p:
            gb += 1
        elif good_o:
            bg += 1
        else:
            bb += 1
        if d.grade is not None:
            rev += 1
            g = d.grade == "good"
            m_out += g == good_o
            m_proc += g == good_p
            # A zero expected value or outcome has no sign, so it cannot disagree.
            if good_p != good_o and d.expected_value != 0 and d.outcome != 0:
                disagree_graded += 1
                disagree_by_outcome += g == good_o
    n = len(inputs.decisions)
    return DecisionQualityOutput(
        good_process_good_outcome=gg,
        good_process_bad_outcome=gb,
        bad_process_good_outcome=bg,
        bad_process_bad_outcome=bb,
        share_outcome_disagrees_with_process=(gb + bg) / n,
        reviews_total=rev,
        reviews_matching_outcome=m_out,
        reviews_matching_process=m_proc,
        reviews_disagreeing=disagree_graded,
        reviews_following_outcome_share=(
            disagree_by_outcome / disagree_graded if disagree_graded else None
        ),
    )


class CostPeriod(CalcInput):
    gross_pnl: float
    costs: float = Field(ge=0)
    """Commissions, fees and spread paid, as a positive number."""
    trades: int = Field(ge=0)


class CostDragInput(CalcInput):
    periods: list[CostPeriod] = Field(min_length=2, max_length=10_000)


class CostDragOutput(CalcOutput):
    total_gross_pnl: float
    total_costs: float
    cost_share_of_gross: float | None
    """Costs / gross profit (None when gross profit is not positive)."""
    turnover_change_ratio: float | None
    """Trades in the second half of the periods / trades in the first half (with an odd
    number of periods the middle one is left out, so the halves are the same length)."""
    net_pnl_first_half: float
    net_pnl_second_half: float


@calc("process.cost_drag")
def cost_drag(inputs: CostDragInput) -> CostDragOutput:
    """How much of gross trading profit costs take, and whether trading has sped up
    without better net results."""
    ps = inputs.periods
    half = len(ps) // 2
    first, second = ps[:half], ps[len(ps) - half :]
    gross = sum(p.gross_pnl for p in ps)
    costs = sum(p.costs for p in ps)
    t1 = sum(p.trades for p in first)
    t2 = sum(p.trades for p in second)
    return CostDragOutput(
        total_gross_pnl=gross,
        total_costs=costs,
        cost_share_of_gross=costs / gross if gross > 0 else None,
        turnover_change_ratio=t2 / t1 if t1 else None,
        net_pnl_first_half=sum(p.gross_pnl - p.costs for p in first),
        net_pnl_second_half=sum(p.gross_pnl - p.costs for p in second),
    )


# ======================================================================================
# Game theory and behavioural finance
# ======================================================================================


class DispositionInput(CalcInput):
    realized_gains: int = Field(ge=0)
    paper_gains: int = Field(ge=0)
    realized_losses: int = Field(ge=0)
    paper_losses: int = Field(ge=0)


class DispositionOutput(CalcOutput):
    pgr: float
    """Proportion of gains realized."""
    plr: float
    """Proportion of losses realized."""
    disposition_spread: float
    disposition_z: float | None
    p_value: float | None
    realizations_counted: int


@calc("behavior.disposition_effect")
def disposition_effect(inputs: DispositionInput) -> DispositionOutput:
    """Odean's (1998) measure: are gains sold more readily than losses?

    Counted on days with a sale: each position in the account is a realized or paper gain
    or loss that day."""
    g = inputs.realized_gains + inputs.paper_gains
    lo = inputs.realized_losses + inputs.paper_losses
    if g == 0 or lo == 0:
        raise CalcError("needs at least one gain and one loss position on sale days")
    pgr = inputs.realized_gains / g
    plr = inputs.realized_losses / lo
    se = math.sqrt(pgr * (1 - pgr) / g + plr * (1 - plr) / lo)
    z = (pgr - plr) / se if se > 0 else None
    p = float(2 * st.norm.sf(abs(z))) if z is not None else None
    real = inputs.realized_gains + inputs.realized_losses
    return DispositionOutput(
        pgr=pgr,
        plr=plr,
        disposition_spread=pgr - plr,
        disposition_z=z,
        p_value=p,
        realizations_counted=real,
        warnings=small_sample_warning(real, 30, "realizations"),
    )


class Prospect(CalcInput):
    value: float
    probability: float = Field(ge=0, le=1)


class ProspectInput(CalcInput):
    outcomes: list[Prospect] = Field(min_length=1, max_length=100)
    reference_point: float = 0.0
    alpha: float = Field(default=0.88, gt=0, le=1)
    beta: float = Field(default=0.88, gt=0, le=1)
    loss_aversion: float = Field(default=2.25, gt=0, le=10)
    gamma_gains: float = Field(default=0.61, gt=0.2, le=1)
    gamma_losses: float = Field(default=0.69, gt=0.2, le=1)

    @model_validator(mode="after")
    def _probs(self) -> ProspectInput:
        if not math.isclose(sum(o.probability for o in self.outcomes), 1.0, abs_tol=1e-6):
            raise ValueError("probabilities must add up to 1")
        return self


class ProspectOutput(CalcOutput):
    expected_value: float
    prospect_value: float
    certainty_equivalent: float
    """Sure amount (relative to the reference point) with the same prospect value."""
    accepts: bool
    """True when the prospect value is above zero (better than the reference point)."""
    ev_positive: bool


def _w(p: float, g: float) -> float:
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return p**g / (p**g + (1 - p) ** g) ** (1 / g)


@calc("behavior.prospect_value")
def prospect_value(inputs: ProspectInput) -> ProspectOutput:
    """Cumulative prospect theory value (Tversky and Kahneman 1992): gains and losses from
    a reference point, loss aversion, and rank-dependent probability weighting."""
    a, b, lam = inputs.alpha, inputs.beta, inputs.loss_aversion
    xs = [(o.value - inputs.reference_point, o.probability) for o in inputs.outcomes]
    gains = sorted([x for x in xs if x[0] > 0], key=lambda x: -x[0])
    losses = sorted([x for x in xs if x[0] < 0], key=lambda x: x[0])
    v = 0.0
    cum = 0.0
    for x, p in gains:  # best first
        w = _w(cum + p, inputs.gamma_gains) - _w(cum, inputs.gamma_gains)
        cum += p
        v += w * x**a
    cum = 0.0
    for x, p in losses:  # worst first
        w = _w(cum + p, inputs.gamma_losses) - _w(cum, inputs.gamma_losses)
        cum += p
        v += w * (-lam * (-x) ** b)
    ce = v ** (1 / a) if v >= 0 else -((-v / lam) ** (1 / b))
    ev = sum(o.value * o.probability for o in inputs.outcomes)
    return ProspectOutput(
        expected_value=ev,
        prospect_value=v,
        certainty_equivalent=ce,
        accepts=v > 0,
        ev_positive=ev - inputs.reference_point > 0,
    )


class SizedTrade(CalcInput):
    risk: float = Field(gt=0)
    """Size or amount at risk on the trade."""
    pnl: float


class RiskAfterOutcomesInput(CalcInput):
    trades: list[SizedTrade] = Field(min_length=3, max_length=100_000)
    equity_start: float = Field(gt=0)


class RiskAfterOutcomesOutput(CalcOutput):
    mean_risk_after_gains: float | None
    mean_risk_after_losses: float | None
    mean_risk_in_drawdown: float | None
    mean_risk_at_high: float | None
    risk_ratio_after_gains: float | None
    """Mean risk after a winning trade / after a losing trade (house money if well above 1)."""
    risk_ratio_in_drawdown: float | None
    """Mean risk while below the equity peak / at the peak (break-even effect if above 1)."""
    trades_in_drawdown: int


@calc("behavior.risk_after_outcomes")
def risk_after_outcomes(inputs: RiskAfterOutcomesInput) -> RiskAfterOutcomesOutput:
    """Does risk rise after gains (house money) or while under water (trying to break
    even)? Compares risk taken by the state the account was in before each trade."""
    eq = peak = inputs.equity_start
    after_g: list[float] = []
    after_l: list[float] = []
    in_dd: list[float] = []
    at_hi: list[float] = []
    prev = None
    for t in inputs.trades:
        if prev is not None and prev != 0:  # a scratch trade is neither a win nor a loss
            (after_g if prev > 0 else after_l).append(t.risk)
        (in_dd if eq < peak else at_hi).append(t.risk)
        eq += t.pnl
        peak = max(peak, eq)
        prev = t.pnl

    def mean(xs: list[float]) -> float | None:
        return float(np.mean(xs)) if xs else None

    mg, ml, md, mh = mean(after_g), mean(after_l), mean(in_dd), mean(at_hi)
    return RiskAfterOutcomesOutput(
        mean_risk_after_gains=mg,
        mean_risk_after_losses=ml,
        mean_risk_in_drawdown=md,
        mean_risk_at_high=mh,
        risk_ratio_after_gains=mg / ml if (mg is not None and ml) else None,
        risk_ratio_in_drawdown=md / mh if (md is not None and mh) else None,
        trades_in_drawdown=len(in_dd),
        warnings=small_sample_warning(len(inputs.trades), 30, "trades"),
    )


class AnchorLevel(CalcInput):
    level: float = Field(gt=0)
    """A stop, target or exit price."""
    entry_price: float | None = Field(default=None, gt=0)
    reference_high: float | None = Field(default=None, gt=0)
    """A salient past price, such as the 52-week high."""


class AnchorScanInput(CalcInput):
    levels: list[AnchorLevel] = Field(min_length=1, max_length=100_000)
    tolerance: float = Field(default=0.005, ge=0, le=0.1)
    """Relative distance that counts as 'at' an anchor."""
    round_step: float = Field(default=5.0, gt=0)
    """Prices that are multiples of this count as round numbers."""


class AnchorScanOutput(CalcOutput):
    levels_total: int
    levels_at_round_numbers: int
    share_at_round_numbers: float
    expected_share_by_chance: float
    """Share of prices that would land within tolerance of a round number by chance."""
    levels_at_entry: int
    share_at_entry: float
    levels_at_reference_high: int


@calc("behavior.anchor_scan")
def anchor_scan(inputs: AnchorScanInput) -> AnchorScanOutput:
    """How many stops, targets or exits sit on round numbers, on the entry price or on a
    salient past high, against what chance would give."""
    tol = inputs.tolerance
    step = inputs.round_step
    rnd = ent = hi = 0
    chance: list[float] = []
    for lv in inputs.levels:
        x = lv.level
        nearest = round(x / step) * step
        if nearest > 0 and abs(x - nearest) <= tol * x:
            rnd += 1
        chance.append(min(1.0, 2 * tol * x / step))
        if lv.entry_price is not None and abs(x - lv.entry_price) <= tol * lv.entry_price:
            ent += 1
        if lv.reference_high is not None and abs(x - lv.reference_high) <= tol * lv.reference_high:
            hi += 1
    n = len(inputs.levels)
    return AnchorScanOutput(
        levels_total=n,
        levels_at_round_numbers=rnd,
        share_at_round_numbers=rnd / n,
        expected_share_by_chance=float(np.mean(chance)),
        levels_at_entry=ent,
        share_at_entry=ent / n,
        levels_at_reference_high=hi,
    )


class BimatrixInput(CalcInput):
    row_payoffs: list[list[float]] = Field(min_length=2, max_length=2)
    """Row player's payoffs, [[top-left, top-right], [bottom-left, bottom-right]]."""
    col_payoffs: list[list[float]] = Field(min_length=2, max_length=2)
    row_labels: list[str] = Field(default=["top", "bottom"], min_length=2, max_length=2)
    col_labels: list[str] = Field(default=["left", "right"], min_length=2, max_length=2)

    @model_validator(mode="after")
    def _shape(self) -> BimatrixInput:
        for m in (self.row_payoffs, self.col_payoffs):
            if any(len(r) != 2 for r in m):
                raise ValueError("payoff matrices must be 2x2")
        return self


class PureEquilibrium(CalcRecord):
    row: str
    col: str
    row_payoff: float
    col_payoff: float


class BimatrixOutput(CalcOutput):
    pure_equilibria: list[PureEquilibrium]
    pure_equilibrium_count: int
    mixed_row_first_prob: float | None
    """In the fully mixed equilibrium, the probability the row player plays the first row."""
    mixed_col_first_prob: float | None
    row_dominant: str | None
    col_dominant: str | None


@calc("game.bimatrix_2x2")
def bimatrix_2x2(inputs: BimatrixInput) -> BimatrixOutput:
    """Nash equilibria of a two-player, two-action game: pure, fully mixed, and dominant
    strategies."""
    a = np.array(inputs.row_payoffs, dtype=float)
    b = np.array(inputs.col_payoffs, dtype=float)
    rl, cl = inputs.row_labels, inputs.col_labels
    pure = []
    for i in range(2):
        for j in range(2):
            if a[i, j] >= a[1 - i, j] and b[i, j] >= b[i, 1 - j]:
                pure.append(
                    PureEquilibrium(
                        row=rl[i], col=cl[j], row_payoff=float(a[i, j]), col_payoff=float(b[i, j])
                    )
                )
    # Column mixes q on its first action to make the row player indifferent, and vice versa.
    da = a[0, 0] - a[0, 1] - a[1, 0] + a[1, 1]
    db = b[0, 0] - b[0, 1] - b[1, 0] + b[1, 1]
    q = (a[1, 1] - a[0, 1]) / da if da != 0 else None
    p = (b[1, 1] - b[1, 0]) / db if db != 0 else None
    mixed = p is not None and q is not None and 0 < p < 1 and 0 < q < 1
    row_dom = None
    if (a[0] > a[1]).all():
        row_dom = rl[0]
    elif (a[1] > a[0]).all():
        row_dom = rl[1]
    col_dom = None
    if (b[:, 0] > b[:, 1]).all():
        col_dom = cl[0]
    elif (b[:, 1] > b[:, 0]).all():
        col_dom = cl[1]
    return BimatrixOutput(
        pure_equilibria=pure,
        pure_equilibrium_count=len(pure),
        mixed_row_first_prob=finite(p) if mixed else None,
        mixed_col_first_prob=finite(q) if mixed else None,
        row_dominant=row_dom,
        col_dominant=col_dom,
    )
