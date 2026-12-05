"""Option pricing, Greeks, implied volatility and option-position analytics.

Conventions (stated in every output so the reader never has to guess):

* Time is in years. ``rate`` and ``dividend_yield`` are continuously compounded annual rates.
* ``vol`` is annualised, as a decimal (0.25 is 25%).
* ``vega`` and ``rho`` are per 1.00 change (100 vol or rate points); the ``*_per_point``
  fields are per 0.01. ``theta`` is per year; ``theta_per_day`` divides by 365.
* Positions: ``quantity`` is signed (negative is short), ``multiplier`` is shares per
  contract (100 for US equity options; 1 for stock legs).

References: Black and Scholes (1973); Merton (1973, 1976); Black (1976); Cox, Ross and
Rubinstein (1979); Haug, *The Complete Guide to Option Pricing Formulas* (2007);
Hull, *Options, Futures, and Other Derivatives*.
"""

from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

import numpy as np
from pydantic import AwareDatetime, Field, computed_field, model_validator
from scipy.optimize import brentq
from scipy.special import ndtr

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, CalcRecord, calc, finite

OptionType = Literal["call", "put"]
Style = Literal["european", "american"]

_SQRT_2_OVER_PI = math.sqrt(2.0 / math.pi)
_NY = ZoneInfo("America/New_York")


def _n(x: float) -> float:
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def _N(x: float) -> float:
    return float(ndtr(x))


# --------------------------------------------------------------------------------------
# Core generalized Black-Scholes-Merton (cost of carry b)
# --------------------------------------------------------------------------------------


def bsm(
    spot: float,
    strike: float,
    t: float,
    rate: float,
    carry: float,
    vol: float,
    kind: OptionType,
    futures: bool = False,
) -> dict[str, float]:
    """Price and Greeks under generalized BSM with cost of carry ``carry`` (b).

    b = r - q for a stock with dividend yield q, b = 0 for an option on a future (Black-76),
    b = r - r_f for currency options. Rho is with respect to ``rate`` holding the dividend
    yield (or foreign rate) fixed, so b moves with r. Pass ``futures=True`` for an option on
    a future or forward, where the underlying price does not move with r and rho is
    -t * price. A zero carry alone does not mean a future: a stock whose dividend yield
    equals the rate also has b = 0, and its rho is the stock formula.
    """
    is_call = kind == "call"
    if t <= 0 or vol <= 0:
        fwd = spot * math.exp(carry * max(t, 0.0))
        disc = math.exp(-rate * max(t, 0.0))
        payoff = max(fwd - strike, 0.0) if is_call else max(strike - fwd, 0.0)
        itm = (fwd > strike) if is_call else (fwd < strike)
        delta = (1.0 if itm else 0.0) if is_call else (-1.0 if itm else 0.0)
        return {
            "price": disc * payoff,
            "delta": delta * math.exp((carry - rate) * max(t, 0.0)),
            "gamma": 0.0,
            "vega": 0.0,
            "theta": 0.0,
            "rho": 0.0,
            "vanna": 0.0,
            "vomma": 0.0,
            "d1": float("nan"),
            "d2": float("nan"),
            "prob_itm": 1.0 if itm else 0.0,
        }
    sqrt_t = math.sqrt(t)
    d1 = (math.log(spot / strike) + (carry + 0.5 * vol * vol) * t) / (vol * sqrt_t)
    d2 = d1 - vol * sqrt_t
    carry_disc = math.exp((carry - rate) * t)
    disc = math.exp(-rate * t)
    pdf1 = _n(d1)
    gamma = carry_disc * pdf1 / (spot * vol * sqrt_t)
    vega = spot * carry_disc * pdf1 * sqrt_t
    decay = -spot * carry_disc * pdf1 * vol / (2.0 * sqrt_t)
    if is_call:
        price = spot * carry_disc * _N(d1) - strike * disc * _N(d2)
        delta = carry_disc * _N(d1)
        theta = decay - (carry - rate) * spot * carry_disc * _N(d1) - rate * strike * disc * _N(d2)
        prob_itm = _N(d2)
    else:
        price = strike * disc * _N(-d2) - spot * carry_disc * _N(-d1)
        delta = carry_disc * (_N(d1) - 1.0)
        theta = (
            decay + (carry - rate) * spot * carry_disc * _N(-d1) + rate * strike * disc * _N(-d2)
        )
        prob_itm = _N(-d2)
    if futures:
        rho = -t * price  # futures option: the forward does not move with r
    elif is_call:
        rho = t * strike * disc * _N(d2)
    else:
        rho = -t * strike * disc * _N(-d2)
    vanna = -carry_disc * pdf1 * d2 / vol
    vomma = vega * d1 * d2 / vol
    return {
        "price": price,
        "delta": delta,
        "gamma": gamma,
        "vega": vega,
        "theta": theta,
        "rho": rho,
        "vanna": vanna,
        "vomma": vomma,
        "d1": d1,
        "d2": d2,
        "prob_itm": prob_itm,
    }


def bsm_vec(
    spot: np.ndarray,
    strike: float,
    t: float,
    rate: float,
    carry: float,
    vol: float,
    kind: OptionType,
) -> tuple[np.ndarray, np.ndarray]:
    """Vectorised generalized BSM price and delta over an array of spot prices."""
    s = np.asarray(spot, dtype=float)
    is_call = kind == "call"
    if t <= 0 or vol <= 0:
        fwd = s * math.exp(carry * max(t, 0.0))
        disc = math.exp(-rate * max(t, 0.0))
        itm = fwd > strike if is_call else fwd < strike
        price = disc * (np.maximum(fwd - strike, 0) if is_call else np.maximum(strike - fwd, 0))
        delta = np.where(itm, 1.0 if is_call else -1.0, 0.0) * math.exp((carry - rate) * max(t, 0))
        return price, delta
    sq = math.sqrt(t)
    d1 = (np.log(s / strike) + (carry + 0.5 * vol * vol) * t) / (vol * sq)
    d2 = d1 - vol * sq
    cd = math.exp((carry - rate) * t)
    disc = math.exp(-rate * t)
    if is_call:
        return s * cd * ndtr(d1) - strike * disc * ndtr(d2), cd * ndtr(d1)
    return strike * disc * ndtr(-d2) - s * cd * ndtr(-d1), cd * (ndtr(d1) - 1.0)


def _intrinsic(spot: float, strike: float, kind: OptionType) -> float:
    return max(spot - strike, 0.0) if kind == "call" else max(strike - spot, 0.0)


# --------------------------------------------------------------------------------------
# Black-Scholes and Black-76
# --------------------------------------------------------------------------------------


class GreeksOutput(CalcOutput):
    price: float
    delta: float
    gamma: float
    vega: float
    vega_per_point: float
    theta: float
    theta_per_day: float
    rho: float
    rho_per_point: float
    vanna: float
    vomma: float
    d1: float | None
    d2: float | None
    prob_itm_risk_neutral: float
    """N(d2) for a call, N(-d2) for a put: risk-neutral, not a forecast."""
    intrinsic: float
    time_value: float
    conventions: str = (
        "vol and rates annualised decimals; vega, rho per 1.00 (per_point = per 0.01); "
        "theta per year, theta_per_day = theta/365"
    )


def _greeks_out(g: dict[str, float], spot: float, strike: float, kind: OptionType) -> GreeksOutput:
    intrinsic = _intrinsic(spot, strike, kind)
    warnings: list[str] = []
    if math.isnan(g["d1"]):
        warnings.append("Expired or zero volatility: price is discounted intrinsic, Greeks are 0.")
    return GreeksOutput(
        price=g["price"],
        delta=g["delta"],
        gamma=g["gamma"],
        vega=g["vega"],
        vega_per_point=g["vega"] / 100.0,
        theta=g["theta"],
        theta_per_day=g["theta"] / 365.0,
        rho=g["rho"],
        rho_per_point=g["rho"] / 100.0,
        vanna=g["vanna"],
        vomma=g["vomma"],
        d1=finite(g["d1"]),
        d2=finite(g["d2"]),
        prob_itm_risk_neutral=g["prob_itm"],
        intrinsic=intrinsic,
        time_value=g["price"] - intrinsic,
        warnings=warnings,
    )


class BlackScholesInput(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(ge=0, le=100, description="Years")
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(ge=0, le=10)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    option_type: OptionType


@calc("options.black_scholes")
def black_scholes(inputs: BlackScholesInput) -> GreeksOutput:
    """European option price and Greeks (Black-Scholes-Merton with a dividend yield).

    For American options on dividend payers, compare with ``options.binomial_american``.
    """
    i = inputs
    g = bsm(
        i.spot, i.strike, i.time_to_expiry, i.rate, i.rate - i.dividend_yield, i.vol, i.option_type
    )
    return _greeks_out(g, i.spot, i.strike, i.option_type)


class Black76Input(CalcInput):
    forward: float = Field(gt=0, description="Futures or forward price")
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(ge=0, le=100)
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(ge=0, le=10)
    option_type: OptionType


@calc("options.black76")
def black76(inputs: Black76Input) -> GreeksOutput:
    """European option on a future or forward (Black 1976). Delta is per unit of forward."""
    i = inputs
    g = bsm(i.forward, i.strike, i.time_to_expiry, i.rate, 0.0, i.vol, i.option_type, futures=True)
    return _greeks_out(g, i.forward, i.strike, i.option_type)


# --------------------------------------------------------------------------------------
# Binomial American (Cox-Ross-Rubinstein) with discrete cash dividends
# --------------------------------------------------------------------------------------


class CashDividend(CalcInput):
    time: float = Field(ge=0, description="Years from now to the ex-dividend date")
    amount: float = Field(ge=0)


def _crr(
    spot: float,
    strike: float,
    t: float,
    rate: float,
    q: float,
    vol: float,
    kind: OptionType,
    steps: int,
    dividends: list[CashDividend],
    american: bool,
) -> tuple[float, float, float, bool]:
    """CRR tree on the escrowed price S* = S - PV(dividends before expiry).

    Returns (price, delta, gamma, early exercise optimal at t=0).
    """
    dt = t / steps
    divs = [(d.time, d.amount) for d in dividends if 0 < d.time < t]
    pv_divs = sum(a * math.exp(-rate * s) for s, a in divs)
    s_star = spot - pv_divs
    if s_star <= 0:
        raise CalcError("dividends worth more than the stock price")
    u = math.exp(vol * math.sqrt(dt))
    d = 1.0 / u
    growth = math.exp((rate - q) * dt)
    p = (growth - d) / (u - d)
    if not 0.0 < p < 1.0:
        raise CalcError("too few steps for these inputs (risk-neutral probability outside 0-1)")
    disc = math.exp(-rate * dt)
    sign = 1.0 if kind == "call" else -1.0

    def pv_remaining(step: int) -> float:
        now = step * dt
        return sum(a * math.exp(-rate * (s - now)) for s, a in divs if s > now + 1e-12)

    j = np.arange(steps + 1)
    st = s_star * u ** (steps - 2 * j)
    values = np.maximum(sign * (st - strike), 0.0)
    level1 = level2 = None
    for step in range(steps - 1, -1, -1):
        jj = np.arange(step + 1)
        values = disc * (p * values[:-1] + (1 - p) * values[1:])
        if american:
            s_nodes = s_star * u ** (step - 2 * jj) + pv_remaining(step)
            values = np.maximum(values, sign * (s_nodes - strike))
        if step == 2:
            level2 = values.copy()
        if step == 1:
            level1 = values.copy()
    price = float(values[0])
    exercise_now = (
        american
        and sign * (spot - strike) > 0
        and abs(price - sign * (spot - strike)) < 1e-12 * max(1.0, price)
    )
    delta = gamma = float("nan")
    if level1 is not None and level2 is not None:
        s_up = s_star * u + pv_remaining(1)
        s_dn = s_star * d + pv_remaining(1)
        delta = float((level1[0] - level1[1]) / (s_up - s_dn))
        s_uu, s_mid, s_dd = (s_star * u**2, s_star, s_star * d**2)
        pv2 = pv_remaining(2)
        d_up = (level2[0] - level2[1]) / ((s_uu + pv2) - (s_mid + pv2))
        d_dn = (level2[1] - level2[2]) / ((s_mid + pv2) - (s_dd + pv2))
        gamma = float((d_up - d_dn) / (0.5 * ((s_uu + pv2) - (s_dd + pv2))))
    return price, delta, gamma, exercise_now


class BinomialInput(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(gt=0, le=10)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    dividends: list[CashDividend] = Field(default_factory=list, max_length=200)
    option_type: OptionType
    steps: int = Field(default=500, ge=10, le=5000)


class BinomialOutput(CalcOutput):
    american_price: float
    european_price: float
    """Same tree without early exercise."""
    early_exercise_premium: float
    black_scholes_price: float
    """Closed-form European on the escrowed price (dividends removed at present value)."""
    delta: float | None
    gamma: float | None
    exercise_now_optimal: bool
    steps: int
    method: str = "Cox-Ross-Rubinstein tree, escrowed cash dividends, average of n and n+1 steps"


@calc("options.binomial_american")
def binomial_american(inputs: BinomialInput) -> BinomialOutput:
    """American option price by a binomial tree, with cash dividends and early exercise premium."""
    i = inputs
    args = (i.spot, i.strike, i.time_to_expiry, i.rate, i.dividend_yield, i.vol, i.option_type)
    am = [_crr(*args, n, i.dividends, True) for n in (i.steps, i.steps + 1)]
    eu = [_crr(*args, n, i.dividends, False) for n in (i.steps, i.steps + 1)]
    am_price = 0.5 * (am[0][0] + am[1][0])
    eu_price = 0.5 * (eu[0][0] + eu[1][0])
    pv_divs = sum(
        d.amount * math.exp(-i.rate * d.time) for d in i.dividends if 0 < d.time < i.time_to_expiry
    )
    bs = bsm(
        i.spot - pv_divs,
        i.strike,
        i.time_to_expiry,
        i.rate,
        i.rate - i.dividend_yield,
        i.vol,
        i.option_type,
    )["price"]
    warnings: list[str] = []
    late = [d for d in i.dividends if d.time >= i.time_to_expiry]
    if late:
        warnings.append(f"{len(late)} dividend(s) fall after expiry and were ignored.")
    if am_price - eu_price > 0.01 * max(am_price, 1e-9):
        warnings.append(
            "Early exercise is worth more than 1% of the price: a European formula "
            "understates this option."
        )
    return BinomialOutput(
        american_price=am_price,
        european_price=eu_price,
        early_exercise_premium=max(am_price - eu_price, 0.0),
        black_scholes_price=bs,
        delta=finite(0.5 * (am[0][1] + am[1][1])),
        gamma=finite(0.5 * (am[0][2] + am[1][2])),
        exercise_now_optimal=am[0][3] and am[1][3],
        steps=i.steps,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Implied volatility
# --------------------------------------------------------------------------------------


class IVInput(CalcInput):
    price: float = Field(ge=0)
    spot: float = Field(gt=0, description="Spot, or the forward for model='black76'")
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    option_type: OptionType
    model: Literal["black_scholes", "black76", "american"] = "black_scholes"
    steps: int = Field(default=200, ge=25, le=2000, description="Tree steps for american")


class IVOutput(CalcOutput):
    implied_vol: float | None
    """None when no volatility reproduces the price (see ``reason``)."""
    reason: str | None = None
    lower_bound: float
    upper_bound: float
    model: str


def _price_fn(i: IVInput):
    carry = 0.0 if i.model == "black76" else i.rate - i.dividend_yield
    if i.model == "american":

        def f(v: float) -> float:
            return _crr(
                i.spot,
                i.strike,
                i.time_to_expiry,
                i.rate,
                i.dividend_yield,
                v,
                i.option_type,
                i.steps,
                [],
                True,
            )[0]

        return f

    def g(v: float) -> float:
        return bsm(i.spot, i.strike, i.time_to_expiry, i.rate, carry, v, i.option_type)["price"]

    return g


def _iv(i: IVInput) -> IVOutput:
    price_at = _price_fn(i)
    lo_v, hi_v = 1e-4, 8.0
    if i.model == "american":
        # the tree needs vol * sqrt(dt) > |r - q| * dt for valid probabilities
        dt = i.time_to_expiry / i.steps
        lo_v = max(lo_v, 2 * abs(i.rate - i.dividend_yield) * math.sqrt(dt) + 1e-4)
    lower = price_at(lo_v)
    upper = price_at(hi_v)
    base = {"lower_bound": lower, "upper_bound": upper, "model": i.model}
    if i.price < lower - 1e-10:
        return IVOutput(
            implied_vol=None,
            reason="price is below the no-arbitrage minimum (intrinsic / discounted forward)",
            **base,
        )
    if i.price > upper:
        return IVOutput(implied_vol=None, reason="price is above any reasonable volatility", **base)
    if i.price - lower < 1e-10:
        return IVOutput(
            implied_vol=None,
            reason="price equals the minimum, so volatility is not identified",
            **base,
        )
    v = float(brentq(lambda s: price_at(s) - i.price, lo_v, hi_v, xtol=1e-10, maxiter=200))  # type: ignore[arg-type]
    warnings = []
    vega = bsm(
        i.spot,
        i.strike,
        i.time_to_expiry,
        i.rate,
        0.0 if i.model == "black76" else i.rate - i.dividend_yield,
        v,
        i.option_type,
    )["vega"]
    if vega < 1e-3 * i.spot * math.sqrt(i.time_to_expiry):
        warnings.append("Very low vega: a small price change moves this implied vol a lot.")
    return IVOutput(implied_vol=float(v), warnings=warnings, **base)


@calc("options.implied_volatility")
def implied_volatility(inputs: IVInput) -> IVOutput:
    """Implied volatility from an option price (Brent's method), with no-arbitrage bounds."""
    return _iv(inputs)


class IVBidAskInput(CalcInput):
    bid: float = Field(ge=0)
    ask: float = Field(gt=0)
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    option_type: OptionType
    model: Literal["black_scholes", "american"] = "black_scholes"
    quote_age_seconds: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _bid_le_ask(self) -> IVBidAskInput:
        if self.bid > self.ask:
            raise ValueError("bid is above ask (crossed quote)")
        return self


class IVBidAskOutput(CalcOutput):
    iv_bid: float | None
    iv_mid: float | None
    iv_ask: float | None
    iv_width_points: float | None
    """Ask IV minus bid IV, in vol points (0.05 = 5 points)."""
    spread: float
    spread_pct_of_mid: float


@calc("options.iv_bid_ask_range")
def iv_bid_ask_range(inputs: IVBidAskInput) -> IVBidAskOutput:
    """Implied vol at the bid, mid and ask: how much the quote alone leaves IV undetermined."""
    i = inputs
    common = i.model_dump(exclude={"bid", "ask", "quote_age_seconds"})
    ivs = [_iv(IVInput(price=p, **common)).implied_vol for p in (i.bid, (i.bid + i.ask) / 2, i.ask)]
    mid = (i.bid + i.ask) / 2
    warnings: list[str] = []
    if i.bid == 0:
        warnings.append("Zero bid: there is no firm price to sell at; the bid IV is undefined.")
    if mid > 0 and (i.ask - i.bid) / mid > 0.10:
        warnings.append("Spread is over 10% of mid: an IV from the mid is soft.")
    if i.quote_age_seconds is not None and i.quote_age_seconds > 60:
        warnings.append(f"Quote is {i.quote_age_seconds:.0f}s old: IV may be stale.")
    width = ivs[2] - ivs[0] if ivs[0] is not None and ivs[2] is not None else None
    return IVBidAskOutput(
        iv_bid=ivs[0],
        iv_mid=ivs[1],
        iv_ask=ivs[2],
        iv_width_points=width,
        spread=i.ask - i.bid,
        spread_pct_of_mid=(i.ask - i.bid) / mid if mid > 0 else 0.0,
        warnings=warnings,
    )


class StrikeQuote(CalcInput):
    strike: float = Field(gt=0)
    option_type: OptionType
    price: float | None = Field(default=None, ge=0, description="Mid or trade price")
    bid: float | None = Field(default=None, ge=0)
    ask: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _has_price(self) -> StrikeQuote:
        if self.price is None and (self.bid is None or self.ask is None):
            raise ValueError("give a price, or both bid and ask")
        return self


class IVByStrikeInput(CalcInput):
    spot: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    quotes: list[StrikeQuote] = Field(min_length=2, max_length=500)


class StrikeIV(CalcRecord):
    strike: float
    option_type: OptionType
    moneyness: float
    """ln(K / F)."""
    price: float
    implied_vol: float | None
    flat_vol_price: float | None
    """Price using the at-the-money vol for every strike."""
    flat_vol_error: float | None
    """flat_vol_price - price: what a single volatility gets wrong at this strike."""


class IVByStrikeOutput(CalcOutput):
    atm_vol: float | None
    smile: list[StrikeIV]
    skew_per_10pct: float | None
    """Slope of IV against ln(K/F), times 0.1: IV change for a 10% higher strike."""
    max_abs_flat_vol_error: float | None

    @computed_field
    @property
    def max_strike_offset_pct(self) -> float | None:
        """Largest |K/F - 1| among the strikes priced."""
        if not self.smile:
            return None
        return max(abs(math.exp(s.moneyness) - 1) for s in self.smile)

    @computed_field
    @property
    def skew_iv_gap(self) -> float | None:
        """IV at the farthest strike minus at-the-money IV."""
        with_iv = [s for s in self.smile if s.implied_vol is not None]
        if not with_iv or self.atm_vol is None:
            return None
        far = max(with_iv, key=lambda s: abs(s.moneyness))
        return far.implied_vol - self.atm_vol  # type: ignore[operator]


@calc("options.iv_by_strike")
def iv_by_strike(inputs: IVByStrikeInput) -> IVByStrikeOutput:
    """The volatility smile for one expiry, and the error of pricing every strike at one vol."""
    i = inputs
    fwd = i.spot * math.exp((i.rate - i.dividend_yield) * i.time_to_expiry)
    rows: list[tuple[StrikeQuote, float, float | None]] = []
    for q in i.quotes:
        px = q.price if q.price is not None else (q.bid + q.ask) / 2  # type: ignore[operator]
        iv = _iv(
            IVInput(
                price=px,
                spot=i.spot,
                strike=q.strike,
                time_to_expiry=i.time_to_expiry,
                rate=i.rate,
                dividend_yield=i.dividend_yield,
                option_type=q.option_type,
            )
        ).implied_vol
        rows.append((q, px, iv))
    valid = [(q, px, iv) for q, px, iv in rows if iv is not None]
    warnings: list[str] = []
    if len(valid) < len(rows):
        warnings.append(f"{len(rows) - len(valid)} quote(s) had no implied vol (outside bounds).")
    atm = None
    slope = None
    if valid:
        atm_q = min(valid, key=lambda r: abs(math.log(r[0].strike / fwd)))
        atm = atm_q[2]
    if len(valid) >= 2:
        x = np.array([math.log(q.strike / fwd) for q, _, _ in valid])
        y = np.array([iv for _, _, iv in valid], dtype=float)
        if np.ptp(x) > 0:
            slope = float(np.polyfit(x, y, 1)[0]) * 0.1
    smile = []
    for q, px, iv in rows:
        flat = None
        if atm is not None:
            flat = bsm(
                i.spot,
                q.strike,
                i.time_to_expiry,
                i.rate,
                i.rate - i.dividend_yield,
                atm,
                q.option_type,
            )["price"]
        smile.append(
            StrikeIV(
                strike=q.strike,
                option_type=q.option_type,
                moneyness=math.log(q.strike / fwd),
                price=px,
                implied_vol=iv,
                flat_vol_price=flat,
                flat_vol_error=None if flat is None else flat - px,
            )
        )
    errs = [abs(s.flat_vol_error) for s in smile if s.flat_vol_error is not None]
    return IVByStrikeOutput(
        atm_vol=atm,
        smile=smile,
        skew_per_10pct=slope,
        max_abs_flat_vol_error=max(errs) if errs else None,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Expected move, distance to strikes, event moves
# --------------------------------------------------------------------------------------


class ExpectedMoveInput(CalcInput):
    spot: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    implied_vol: float | None = Field(default=None, gt=0, le=10)
    straddle_price: float | None = Field(default=None, gt=0)
    strikes: list[float] = Field(default_factory=list, max_length=200)

    @model_validator(mode="after")
    def _source(self) -> ExpectedMoveInput:
        if self.implied_vol is None and self.straddle_price is None:
            raise ValueError("give implied_vol or straddle_price")
        return self


class StrikeDistance(CalcRecord):
    strike: float
    distance: float
    distance_in_expected_moves: float
    prob_finish_beyond: float
    """Lognormal (zero drift) probability the price finishes beyond the strike."""


class ExpectedMoveOutput(CalcOutput):
    one_sd_move: float
    """spot * vol * sqrt(t): one standard deviation, in price."""
    one_sd_move_pct: float
    lower_1sd: float
    upper_1sd: float
    expected_abs_move: float
    """Mean absolute move under a normal approximation: one_sd_move * sqrt(2/pi)."""
    vol_used: float
    source: Literal["implied_vol", "straddle"]
    strikes: list[StrikeDistance]

    @computed_field
    @property
    def distance_in_expected_moves(self) -> float | None:
        """Nearest strike's distance from spot, in expected moves."""
        if not self.strikes:
            return None
        return min(abs(s.distance_in_expected_moves) for s in self.strikes)


def _expected_move(i: ExpectedMoveInput) -> ExpectedMoveOutput:
    t = i.time_to_expiry
    if i.implied_vol is not None:
        vol = i.implied_vol
        source: Literal["implied_vol", "straddle"] = "implied_vol"
    else:
        # ATM straddle ~ spot * vol * sqrt(t) * sqrt(2/pi)
        vol = i.straddle_price / (i.spot * math.sqrt(t) * _SQRT_2_OVER_PI)  # type: ignore[operator]
        source = "straddle"
    sd = i.spot * vol * math.sqrt(t)
    sig = vol * math.sqrt(t)
    dists = []
    if any(k <= 0 for k in i.strikes):
        raise CalcError("strikes must be positive")
    for k in i.strikes:
        z = (math.log(k / i.spot) + 0.5 * sig * sig) / sig
        beyond = 1 - _N(z) if k >= i.spot else _N(z)
        dists.append(
            StrikeDistance(
                strike=k,
                distance=k - i.spot,
                distance_in_expected_moves=(k - i.spot) / sd,
                prob_finish_beyond=beyond,
            )
        )
    warnings = []
    if t < 2 / 365:
        warnings.append("Under two days to expiry: gamma and pin risk dominate a smooth estimate.")
    return ExpectedMoveOutput(
        one_sd_move=sd,
        one_sd_move_pct=sd / i.spot,
        lower_1sd=i.spot - sd,
        upper_1sd=i.spot + sd,
        expected_abs_move=sd * _SQRT_2_OVER_PI,
        vol_used=vol,
        source=source,
        strikes=dists,
        warnings=warnings,
    )


@calc("options.expected_move")
def expected_move(inputs: ExpectedMoveInput) -> ExpectedMoveOutput:
    """Expected move from implied vol or an ATM straddle, and each strike's distance in moves."""
    return _expected_move(inputs)


class EventMoveInput(CalcInput):
    front_iv: float = Field(gt=0, le=10, description="IV of the expiry that includes the event")
    front_time: float = Field(gt=0, le=5)
    back_iv: float = Field(gt=0, le=10, description="IV of a later expiry")
    back_time: float = Field(gt=0, le=10)
    spot: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _order(self) -> EventMoveInput:
        if self.back_time <= self.front_time:
            raise ValueError("back_time must be after front_time")
        return self


class EventMoveOutput(CalcOutput):
    event_move_sd: float | None
    """Standard deviation of the one-day event move (log return)."""
    event_move_expected_abs: float | None
    event_move_price: float | None
    ex_event_vol: float | None
    """Diffusive vol left once the event passes: roughly where front IV drops to."""
    front_iv_after_event: float | None
    vol_crush_points: float | None


@calc("options.implied_event_move")
def implied_event_move(inputs: EventMoveInput) -> EventMoveOutput:
    """Split two expiries' implied variance into a one-off event move and ordinary diffusion.

    Assumes constant diffusive vol across both expiries and one event inside the front one:
    total variance = diffusive * t + event^2.
    """
    i = inputs
    w1 = i.front_iv**2 * i.front_time
    w2 = i.back_iv**2 * i.back_time
    diff_var = (w2 - w1) / (i.back_time - i.front_time)
    warnings: list[str] = []
    if diff_var <= 0:
        warnings.append(
            "Back-month variance is too low for the split: the term structure does not imply "
            "an event (or the event is in both expiries)."
        )
        return EventMoveOutput(
            event_move_sd=None,
            event_move_expected_abs=None,
            event_move_price=None,
            ex_event_vol=None,
            front_iv_after_event=None,
            vol_crush_points=None,
            warnings=warnings,
        )
    ev_var = w1 - diff_var * i.front_time
    if ev_var <= 0:
        warnings.append("Front variance is fully explained by diffusion: no event premium.")
        ev_var = 0.0
    sd = math.sqrt(ev_var)
    ex_vol = math.sqrt(diff_var)
    return EventMoveOutput(
        event_move_sd=sd,
        event_move_expected_abs=sd * _SQRT_2_OVER_PI,
        event_move_price=None if i.spot is None else i.spot * sd * _SQRT_2_OVER_PI,
        ex_event_vol=ex_vol,
        front_iv_after_event=ex_vol,
        vol_crush_points=i.front_iv - ex_vol,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Time value, dividends and early exercise
# --------------------------------------------------------------------------------------


class TimeValueInput(CalcInput):
    option_price: float = Field(ge=0)
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    option_type: OptionType


class TimeValueOutput(CalcOutput):
    intrinsic: float
    time_value: float
    time_value_pct_of_price: float | None

    @computed_field
    @property
    def short_call_time_value(self) -> float:
        """The time value, under the name the dividend-assignment check reads."""
        return self.time_value


@calc("options.time_value")
def time_value(inputs: TimeValueInput) -> TimeValueOutput:
    """Intrinsic and extrinsic (time) value of an option price."""
    i = inputs
    intr = _intrinsic(i.spot, i.strike, i.option_type)
    tv = i.option_price - intr
    warnings = []
    if tv < -1e-9:
        warnings.append("Price below intrinsic: stale quote, or an American option mispriced.")
    return TimeValueOutput(
        intrinsic=intr,
        time_value=tv,
        time_value_pct_of_price=tv / i.option_price if i.option_price > 0 else None,
        warnings=warnings,
    )


class DividendEarlyExerciseInput(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(gt=0, le=10)
    dividends: list[CashDividend] = Field(min_length=1, max_length=50)


class ExDateCheck(CalcRecord):
    ex_time: float
    dividend: float
    call_value_after_ex: float
    """Value of the call just after the stock goes ex (spot unchanged before the drop)."""
    intrinsic_before_ex: float
    exercise_optimal: bool
    """True if exercising just before ex beats holding (intrinsic > value after ex)."""
    margin: float
    """intrinsic_before_ex - call_value_after_ex; positive means assignment is likely."""
    hull_bound: float
    """K * (1 - exp(-r * (next ex or expiry - ex))): exercise is never optimal if the dividend
    is below this."""


class DividendEarlyExerciseOutput(CalcOutput):
    checks: list[ExDateCheck]
    any_exercise_optimal: bool


@calc("options.dividend_early_exercise")
def dividend_early_exercise(inputs: DividendEarlyExerciseInput) -> DividendEarlyExerciseOutput:
    """For an American call: whether exercise (assignment, if short) is optimal before each ex-date.

    Assumes the spot is unchanged until the ex-date, so it answers "if the price stays here".
    """
    i = inputs
    divs = sorted((d for d in i.dividends if d.time < i.time_to_expiry), key=lambda d: d.time)
    checks = []
    for n, d in enumerate(divs):
        later = divs[n + 1 :]
        remaining = i.time_to_expiry - d.time
        s_after = (
            i.spot - d.amount - sum(x.amount * math.exp(-i.rate * (x.time - d.time)) for x in later)
        )
        if s_after <= 0:
            raise CalcError("dividends exceed the stock price")
        # value after ex: European on escrowed price (later dividends removed)
        after = bsm(s_after, i.strike, remaining, i.rate, i.rate, i.vol, "call")["price"]
        intr = max(i.spot - i.strike, 0.0)
        nxt = later[0].time if later else i.time_to_expiry
        checks.append(
            ExDateCheck(
                ex_time=d.time,
                dividend=d.amount,
                call_value_after_ex=after,
                intrinsic_before_ex=intr,
                exercise_optimal=intr > after,
                margin=intr - after,
                hull_bound=i.strike * (1 - math.exp(-i.rate * (nxt - d.time))),
            )
        )
    warnings = []
    if len(divs) < len(i.dividends):
        warnings.append("Dividends on or after expiry were ignored.")
    return DividendEarlyExerciseOutput(
        checks=checks,
        any_exercise_optimal=any(c.exercise_optimal for c in checks),
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Probabilities
# --------------------------------------------------------------------------------------


class RiskNeutralInput(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(gt=0, le=10)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    real_world_drift: float | None = Field(
        default=None, ge=-2, le=2, description="Annual expected return, to compare with"
    )
    call_spread_prices: tuple[float, float] | None = Field(
        default=None,
        description="Market call prices at strike and strike_2, for a market-implied digital",
    )
    strike_2: float | None = Field(default=None, gt=0)


class RiskNeutralOutput(CalcOutput):
    prob_above_risk_neutral: float
    prob_below_risk_neutral: float
    prob_touch_risk_neutral: float
    """Probability the price touches the strike before expiry (continuous monitoring)."""
    prob_above_real_world: float | None
    market_implied_prob_above: float | None
    """From the call spread: (C(K1) - C(K2)) / ((K2 - K1) * exp(-r t))."""
    note: str = "Risk-neutral probabilities price risk; they are not forecasts of outcomes."


def _touch_prob(s: float, k: float, t: float, mu: float, vol: float) -> float:
    """P(GBM with log drift nu touches k before t), reflection principle."""
    if math.isclose(s, k):
        return 1.0
    from scipy.special import log_ndtr

    nu = mu - 0.5 * vol * vol
    b = math.log(k / s)
    sig = vol * math.sqrt(t)
    # The second term is a huge exponential times a tiny normal tail when vol is small; add
    # them in logs (the sum of the exponents is never positive) so neither overflows.
    if b > 0:
        tail = 2 * nu * b / vol**2 + float(log_ndtr((-b - nu * t) / sig))
        return float(_N((-b + nu * t) / sig) + math.exp(tail))
    b = -b
    tail = -2 * nu * b / vol**2 + float(log_ndtr((-b + nu * t) / sig))
    return float(_N((-b - nu * t) / sig) + math.exp(tail))


@calc("options.risk_neutral_probability")
def risk_neutral_probability(inputs: RiskNeutralInput) -> RiskNeutralOutput:
    """Probability of finishing above or touching a strike (risk-neutral; real-world if given)."""
    i = inputs
    t, sig = i.time_to_expiry, i.vol * math.sqrt(i.time_to_expiry)
    carry = i.rate - i.dividend_yield
    d2 = (math.log(i.spot / i.strike) + (carry - 0.5 * i.vol**2) * t) / sig
    above = _N(d2)
    real = None
    if i.real_world_drift is not None:
        d2p = (math.log(i.spot / i.strike) + (i.real_world_drift - 0.5 * i.vol**2) * t) / sig
        real = _N(d2p)
    market = None
    warnings: list[str] = []
    if i.call_spread_prices is not None:
        if i.strike_2 is None or i.strike_2 <= i.strike:
            raise CalcError("strike_2 must be above strike for a call spread")
        c1, c2 = i.call_spread_prices
        market = (c1 - c2) / ((i.strike_2 - i.strike) * math.exp(-i.rate * t))
        if not 0 <= market <= 1:
            warnings.append("Call spread implies a probability outside 0-1: quotes inconsistent.")
            market = min(max(market, 0.0), 1.0)
    return RiskNeutralOutput(
        prob_above_risk_neutral=above,
        prob_below_risk_neutral=1 - above,
        prob_touch_risk_neutral=min(1.0, _touch_prob(i.spot, i.strike, t, carry, i.vol)),
        prob_above_real_world=real,
        market_implied_prob_above=market,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Positions: legs, payoff, scenario grid
# --------------------------------------------------------------------------------------


class Leg(CalcInput):
    kind: Literal["call", "put", "stock"]
    quantity: float = Field(description="Signed: positive long, negative short")
    strike: float | None = Field(default=None, gt=0)
    time_to_expiry: float | None = Field(default=None, ge=0, le=30)
    vol: float | None = Field(default=None, gt=0, le=10)
    entry_price: float = Field(ge=0, description="Per share / per unit price paid or received")
    multiplier: float | None = Field(
        default=None, gt=0, description="Units per contract; default 100 for options, 1 for stock"
    )

    @model_validator(mode="after")
    def _option_fields(self) -> Leg:
        if self.kind != "stock" and (self.strike is None or self.time_to_expiry is None):
            raise ValueError("option legs need strike and time_to_expiry")
        return self

    @property
    def units(self) -> float:
        """Signed number of underlying units: quantity times multiplier."""
        mult = (
            self.multiplier
            if self.multiplier is not None
            else (1.0 if self.kind == "stock" else 100.0)
        )
        return self.quantity * mult


def leg_value(
    leg: Leg,
    spot: float,
    elapsed: float,
    rate: float,
    q: float,
    vol_shift: float = 0.0,
    default_vol: float | None = None,
) -> float:
    """Mark-to-model value of one unit of the leg (per share) after ``elapsed`` years."""
    if leg.kind == "stock":
        return spot
    t = max((leg.time_to_expiry or 0.0) - elapsed, 0.0)
    vol = leg.vol if leg.vol is not None else default_vol
    if vol is None:
        raise CalcError("option legs need a vol (or give a default vol)")
    return bsm(spot, leg.strike, t, rate, rate - q, max(vol + vol_shift, 1e-6), leg.kind)["price"]  # type: ignore[arg-type]


def leg_value_vec(
    leg: Leg, spot: np.ndarray, elapsed: float, rate: float, q: float, vol_shift: float = 0.0
) -> np.ndarray:
    """:func:`leg_value` over an array of spot prices."""
    if leg.kind == "stock":
        return np.asarray(spot, dtype=float)
    if leg.vol is None:
        raise CalcError("option legs need a vol")
    t = max((leg.time_to_expiry or 0.0) - elapsed, 0.0)
    vol = max(leg.vol + vol_shift, 1e-6)
    return bsm_vec(spot, float(leg.strike), t, rate, rate - q, vol, leg.kind)[0]  # type: ignore[arg-type]


def leg_greeks(leg: Leg, spot: float, rate: float, q: float) -> dict[str, float]:
    if leg.kind == "stock":
        return {"delta": 1.0, "gamma": 0.0, "vega": 0.0, "theta": 0.0}
    g = bsm(spot, leg.strike, leg.time_to_expiry, rate, rate - q, leg.vol or 1e-6, leg.kind)  # type: ignore[arg-type]
    return {k: g[k] for k in ("delta", "gamma", "vega", "theta")}


def position_pnl(
    legs: list[Leg], spot: float, elapsed: float, rate: float, q: float, vol_shift: float = 0.0
) -> float:
    return sum(
        (leg_value(leg, spot, elapsed, rate, q, vol_shift) - leg.entry_price) * leg.units
        for leg in legs
    )


class PositionGreeks(CalcRecord):
    delta_shares: float
    """Position delta in share-equivalents."""
    gamma_shares: float
    vega_per_point: float
    """Dollars per 1 vol point."""
    theta_per_day: float
    """Dollars per calendar day."""


def _position_greeks(legs: list[Leg], spot: float, rate: float, q: float) -> PositionGreeks:
    tot = {"delta": 0.0, "gamma": 0.0, "vega": 0.0, "theta": 0.0}
    for leg in legs:
        g = leg_greeks(leg, spot, rate, q)
        for k in tot:
            tot[k] += g[k] * leg.units
    return PositionGreeks(
        delta_shares=tot["delta"],
        gamma_shares=tot["gamma"],
        vega_per_point=tot["vega"] / 100,
        theta_per_day=tot["theta"] / 365,
    )


class PayoffInput(CalcInput):
    spot: float = Field(gt=0)
    legs: list[Leg] = Field(min_length=1, max_length=20)
    rate: float = Field(default=0.0, ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    price_points: int = Field(default=201, ge=11, le=2001)
    price_range: tuple[float, float] | None = Field(
        default=None, description="Low and high underlying price for the grid"
    )


class PayoffPoint(CalcRecord):
    price: float
    pnl: float


class LegSummary(CalcRecord):
    kind: str
    strike: float | None
    quantity: float
    premium_cashflow: float
    """Negative when paid."""
    delta_shares: float | None


class PayoffOutput(CalcOutput):
    net_premium: float
    """Total cash at entry (negative = debit)."""
    breakevens: list[float]
    max_profit: float | None
    """None when unbounded."""
    max_loss: float | None
    """None when unbounded (as a negative number otherwise)."""
    profit_unbounded_up: bool
    loss_unbounded_up: bool
    payoff_at_expiry: list[PayoffPoint]
    legs: list[LegSummary]
    greeks_now: PositionGreeks | None
    """Needs a vol on every option leg."""

    @computed_field
    @property
    def legs_or_embedded_options(self) -> int:
        return sum(1 for leg in self.legs if leg.kind != "stock")

    @computed_field
    @property
    def short_option_components(self) -> int:
        return sum(1 for leg in self.legs if leg.kind != "stock" and leg.quantity < 0)


def _expiry_value(leg: Leg, s: np.ndarray) -> np.ndarray:
    if leg.kind == "stock":
        return s
    k = float(leg.strike)  # type: ignore[arg-type]
    return np.maximum(s - k, 0.0) if leg.kind == "call" else np.maximum(k - s, 0.0)


@calc("options.payoff_decomposition")
def payoff_decomposition(inputs: PayoffInput) -> PayoffOutput:
    """Break a multi-leg position into legs: expiry payoff, breakevens, max profit and loss, Greeks.

    Expiry payoff treats every leg as expiring together (the nearest expiry for calendars is
    an approximation; use ``options.scenario_grid`` for mixed expiries).
    """
    i = inputs
    strikes = [leg.strike for leg in i.legs if leg.strike is not None]
    if i.price_range:
        lo, hi = i.price_range
    else:
        lo = 0.0
        hi = max([i.spot, *strikes]) * 2.0
    grid = np.linspace(lo, hi, i.price_points)
    grid = np.unique(np.concatenate([grid, np.array([*strikes, i.spot])]))
    pnl = np.zeros_like(grid)
    for leg in i.legs:
        pnl += (_expiry_value(leg, grid) - leg.entry_price) * leg.units
    # slope beyond the top strike: options with calls/stock keep a linear slope
    slope_up = sum(leg.units for leg in i.legs if leg.kind in ("call", "stock"))
    breakevens = []
    for a, b, pa, pb in zip(grid[:-1], grid[1:], pnl[:-1], pnl[1:], strict=True):
        if pa == 0:
            breakevens.append(float(a))
        elif pa * pb < 0:
            breakevens.append(float(a - pa * (b - a) / (pb - pa)))
    if pnl[-1] == 0 and slope_up != 0:
        breakevens.append(float(grid[-1]))
    max_profit = None if slope_up > 1e-12 else float(pnl.max())
    max_loss = None if slope_up < -1e-12 else float(pnl.min())
    greeks = None
    if all(leg.kind == "stock" or leg.vol is not None for leg in i.legs):
        greeks = _position_greeks(i.legs, i.spot, i.rate, i.dividend_yield)
    legs_out = []
    for leg in i.legs:
        d = None
        if leg.kind == "stock" or leg.vol is not None:
            d = leg_greeks(leg, i.spot, i.rate, i.dividend_yield)["delta"] * leg.units
        legs_out.append(
            LegSummary(
                kind=leg.kind,
                strike=leg.strike,
                quantity=leg.quantity,
                premium_cashflow=-leg.entry_price * leg.units,
                delta_shares=d,
            )
        )
    step = max(1, len(grid) // 200)
    return PayoffOutput(
        net_premium=sum(lg.premium_cashflow for lg in legs_out if lg.kind != "stock"),
        breakevens=sorted(set(round(b, 10) for b in breakevens)),
        max_profit=max_profit,
        max_loss=max_loss,
        profit_unbounded_up=slope_up > 1e-12,
        loss_unbounded_up=slope_up < -1e-12,
        payoff_at_expiry=[
            PayoffPoint(price=float(p), pnl=float(v))
            for p, v in zip(grid[::step], pnl[::step], strict=True)
        ],
        legs=legs_out,
        greeks_now=greeks,
    )


class ScenarioGridInput(CalcInput):
    spot: float = Field(gt=0)
    legs: list[Leg] = Field(min_length=1, max_length=20)
    rate: float = Field(default=0.0, ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    price_moves: list[float] = Field(
        default=[-0.10, -0.05, -0.02, 0.0, 0.02, 0.05, 0.10],
        min_length=1,
        max_length=101,
        description="Fractional moves of the underlying (0.05 = +5%)",
    )
    days_forward: list[float] = Field(default=[0, 1, 7], min_length=1, max_length=60)
    vol_shift: float = Field(default=0.0, ge=-5, le=5, description="Added to every leg's vol")


class ScenarioRow(CalcRecord):
    days_forward: float
    pnl: list[float]
    """One value per price move, same order as ``price_moves``."""


class ScenarioGridOutput(CalcOutput):
    price_moves: list[float]
    prices: list[float]
    rows: list[ScenarioRow]
    worst: float
    best: float
    greeks_now: PositionGreeks

    @computed_field
    @property
    def net_short_gamma(self) -> bool | None:
        return None if self.greeks_now is None else self.greeks_now.gamma_shares < 0


@calc("options.scenario_grid")
def scenario_grid(inputs: ScenarioGridInput) -> ScenarioGridOutput:
    """P/L grid of a position across underlying moves and dates (Black-Scholes marks)."""
    i = inputs
    if any(leg.kind != "stock" and leg.vol is None for leg in i.legs):
        raise CalcError("every option leg needs a vol for the scenario grid")
    prices = [i.spot * (1 + m) for m in i.price_moves]
    if any(p <= 0 for p in prices):
        raise CalcError("a price move takes the underlying to zero or below")
    rows = []
    warnings: list[str] = []
    for days in i.days_forward:
        elapsed = days / 365.0
        if any(leg.kind != "stock" and elapsed >= (leg.time_to_expiry or 0) for leg in i.legs):
            warnings.append(
                f"At {days:g} days some legs have expired; they are marked at intrinsic."
            )
        rows.append(
            ScenarioRow(
                days_forward=days,
                pnl=[
                    position_pnl(i.legs, p, elapsed, i.rate, i.dividend_yield, i.vol_shift)
                    for p in prices
                ],
            )
        )
    allv = [v for r in rows for v in r.pnl]
    return ScenarioGridOutput(
        price_moves=list(i.price_moves),
        prices=prices,
        rows=rows,
        worst=min(allv),
        best=max(allv),
        greeks_now=_position_greeks(i.legs, i.spot, i.rate, i.dividend_yield),
        warnings=sorted(set(warnings)),
    )


class AssignmentInput(CalcInput):
    spot: float = Field(gt=0)
    legs: list[Leg] = Field(min_length=2, max_length=20)
    assigned_leg: int = Field(ge=0, description="Index of the short option leg assigned")
    rate: float = Field(default=0.0, ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    gap_moves: list[float] = Field(
        default=[-0.10, -0.05, 0.0, 0.05, 0.10],
        min_length=1,
        max_length=51,
        description="Overnight moves before the position can be adjusted",
    )


class AssignmentOutput(CalcOutput):
    shares_after_assignment: float
    """Stock position created by the assignment (negative = short shares)."""
    cash_from_assignment: float
    pnl_intact: list[float]
    """P/L per gap move if the spread had stayed together."""
    pnl_after_assignment: list[float]
    """P/L per gap move with the assigned leg replaced by stock."""
    change_after_assignment_worst: float
    """The smallest (after - intact) across the gap moves. Usually positive: whoever
    exercises early gives up the short leg's time value."""
    extra_loss_worst: float
    """The most assignment adds to the loss across the gap moves, as a positive number; 0
    when it never costs more than keeping the spread."""
    stock_value_after_assignment: float
    """Value of the shares the assignment creates, at today's price: what must be paid for,
    borrowed or margined until the position is closed."""


@calc("options.assignment_scenario")
def assignment_scenario(inputs: AssignmentInput) -> AssignmentOutput:
    """What happens to a spread when its short leg is assigned and the price gaps before you act."""
    i = inputs
    if i.assigned_leg >= len(i.legs):
        raise CalcError("assigned_leg is out of range")
    leg = i.legs[i.assigned_leg]
    if leg.kind == "stock" or leg.quantity >= 0:
        raise CalcError("the assigned leg must be a short option")
    shares = -leg.units * (-1 if leg.kind == "call" else 1)
    k = float(leg.strike)  # type: ignore[arg-type]
    cash = -shares * k  # short call: sell shares at K (cash in); short put: buy at K (cash out)
    others = [x for n, x in enumerate(i.legs) if n != i.assigned_leg]
    intact, after = [], []
    premium = leg.entry_price * -leg.units
    for m in i.gap_moves:
        s = i.spot * (1 + m)
        intact.append(position_pnl(i.legs, s, 0.0, i.rate, i.dividend_yield))
        rest = position_pnl(others, s, 0.0, i.rate, i.dividend_yield) if others else 0.0
        after.append(rest + premium + cash + shares * s)
    diffs = [a - b for a, b in zip(after, intact, strict=True)]
    stock_value = abs(shares) * i.spot
    warnings = [
        f"Assignment creates {shares:+g} shares (about {stock_value:,.0f} at today's price) "
        "that must be paid for, borrowed or margined until the position is closed."
    ]
    if min(diffs) < 0:
        warnings.append(
            "Assignment leaves a stock position that a gap can hurt more than the spread "
            "would have."
        )
    covers = [x for x in others if x.kind == leg.kind and x.quantity > 0]
    if covers and all((x.time_to_expiry or 0.0) < (leg.time_to_expiry or 0.0) for x in covers):
        warnings.append(
            "The long leg expires before the short one: after it expires the short leg is "
            "uncovered, and an assignment then leaves stock with nothing against it."
        )
    if leg.kind == "call" and i.dividend_yield > 0 and i.spot > k:
        time_value = leg_value(leg, i.spot, 0.0, i.rate, i.dividend_yield) - (i.spot - k)
        warnings.append(
            f"The short call is in the money with {max(time_value, 0.0):.2f} a share of time "
            "value: it is often exercised early, the day before an ex-dividend date, when the "
            "dividend is larger than that."
        )
    return AssignmentOutput(
        shares_after_assignment=shares,
        cash_from_assignment=cash,
        pnl_intact=intact,
        pnl_after_assignment=after,
        change_after_assignment_worst=min(diffs),
        extra_loss_worst=max(0.0, -min(diffs)),
        stock_value_after_assignment=stock_value,
        warnings=warnings,
    )


# --------------------------------------------------------------------------------------
# Calendar vs trading time
# --------------------------------------------------------------------------------------


def _trading_days(start: date, end: date, holidays: set[date]) -> int:
    """Trading sessions strictly after ``start`` up to and including ``end``."""
    if end <= start:
        return 0
    n = 0
    d = start + timedelta(days=1)
    while d <= end:
        if d.weekday() < 5 and d not in holidays:
            n += 1
        d += timedelta(days=1)
    return n


def _closed_day(day: date, holidays: set[date]) -> str | None:
    """Why the US equity market is closed on ``day`` (a weekend, a holiday passed in, or an
    NYSE holiday), or ``None`` on a trading day."""
    from questionme.schedule.calendar import MarketCalendar

    if day.weekday() >= 5:
        return day.strftime("%A")
    if day in holidays:
        return "a holiday in the inputs"
    return MarketCalendar().holiday_name(day)


class TimeToExpiryInput(CalcInput):
    valuation_time: AwareDatetime
    expiry_date: date
    expiry_close: time = Field(default=time(16, 0), description="Expiry time, New York")
    holidays: list[date] = Field(default_factory=list, max_length=2000)
    trading_days_per_year: float = Field(default=252, gt=0)


class TimeToExpiryOutput(CalcOutput):
    calendar_days: float
    calendar_years: float
    """calendar days / 365."""
    trading_days: int
    """Whole sessions left, counting expiry day, after the valuation day."""
    trading_years: float
    non_trading_days: int
    ratio_trading_to_calendar: float | None

    @computed_field
    @property
    def non_trading_days_in_hold(self) -> int:
        return self.non_trading_days


@calc("options.time_to_expiry")
def time_to_expiry(inputs: TimeToExpiryInput) -> TimeToExpiryOutput:
    """Time to expiry in calendar and trading time, and how far apart the two conventions are.

    Holidays are an input because exchange calendars change; pass the ones for the period.
    """
    i = inputs
    exp_dt = datetime.combine(i.expiry_date, i.expiry_close, tzinfo=_NY)
    secs = (exp_dt - i.valuation_time).total_seconds()
    if secs <= 0:
        raise CalcError("valuation time is at or after expiry")
    cal_days = secs / 86400
    val_local = i.valuation_time.astimezone(_NY)
    td = _trading_days(val_local.date(), i.expiry_date, set(i.holidays))
    # Today's remaining session counts as a fraction if before the close
    close_today = datetime.combine(val_local.date(), time(16, 0), tzinfo=_NY)
    open_today = datetime.combine(val_local.date(), time(9, 30), tzinfo=_NY)
    frac_today = 0.0
    if (
        val_local.weekday() < 5
        and val_local.date() not in set(i.holidays)
        and val_local < close_today
    ):
        frac_today = min(1.0, (close_today - max(val_local, open_today)).total_seconds() / 23400)
    if i.expiry_date == val_local.date():
        td = 0
        frac_today = (exp_dt - max(val_local, open_today)).total_seconds() / 23400
    trading = td + max(frac_today, 0.0)
    calendar_span = (i.expiry_date - val_local.date()).days
    non_trading = max(calendar_span - td, 0)
    cal_years = cal_days / 365.0
    trd_years = trading / i.trading_days_per_year
    warnings = []
    if cal_years > 0 and abs(trd_years / cal_years - 1) > 0.15:
        warnings.append(
            "Calendar and trading time differ by more than 15%: theta and IV depend on which "
            "convention the source used."
        )
    closed = _closed_day(i.expiry_date, set(i.holidays))
    if closed:
        warnings.append(
            f"The expiry date {i.expiry_date.isoformat()} is not a trading day ({closed}): "
            "listed options expire on a trading day, usually the session before, so the "
            "date or the time left may be off by a day or more."
        )
    return TimeToExpiryOutput(
        calendar_days=cal_days,
        calendar_years=cal_years,
        trading_days=td,
        trading_years=trd_years,
        non_trading_days=non_trading,
        ratio_trading_to_calendar=trd_years / cal_years if cal_years > 0 else None,
        warnings=warnings,
    )


class ThetaProjectionInput(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(gt=0, le=10)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    option_type: OptionType
    valuation_date: date
    expiry_date: date
    holidays: list[date] = Field(default_factory=list, max_length=2000)
    days: int = Field(default=10, ge=1, le=366)


class ThetaDay(CalcRecord):
    date: date
    is_trading_day: bool
    price_calendar_time: float
    price_trading_time: float


class ThetaProjectionOutput(CalcOutput):
    path: list[ThetaDay]
    decay_calendar_time: float
    decay_trading_time: float
    difference: float
    """decay_calendar_time - decay_trading_time over the window."""


@calc("options.theta_projection")
def theta_projection(inputs: ThetaProjectionInput) -> ThetaProjectionOutput:
    """Projected option value day by day, in calendar time (/365) and trading time (/252).

    Spot and vol held constant; the gap between the two paths is how much the time
    convention alone changes projected decay, mostly across weekends and holidays.
    """
    i = inputs
    if i.expiry_date <= i.valuation_date:
        raise CalcError("expiry must be after the valuation date")
    hol = set(i.holidays)
    carry = i.rate - i.dividend_yield
    path = []
    d = i.valuation_date
    last = min(i.expiry_date, i.valuation_date + timedelta(days=i.days))
    while d <= last:
        t_cal = (i.expiry_date - d).days / 365.0
        t_trd = _trading_days(d, i.expiry_date, hol) / 252.0
        path.append(
            ThetaDay(
                date=d,
                is_trading_day=d.weekday() < 5 and d not in hol,
                price_calendar_time=bsm(
                    i.spot, i.strike, t_cal, i.rate, carry, i.vol, i.option_type
                )["price"],
                price_trading_time=bsm(
                    i.spot, i.strike, t_trd, i.rate, carry, i.vol, i.option_type
                )["price"],
            )
        )
        d += timedelta(days=1)
    dc = path[0].price_calendar_time - path[-1].price_calendar_time
    dt_ = path[0].price_trading_time - path[-1].price_trading_time
    return ThetaProjectionOutput(
        path=path, decay_calendar_time=dc, decay_trading_time=dt_, difference=dc - dt_
    )


# --------------------------------------------------------------------------------------
# Merton jump diffusion
# --------------------------------------------------------------------------------------


class JumpDiffusionInput(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(gt=0, le=10, description="Diffusive vol, excluding jumps")
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    jump_intensity: float = Field(ge=0, le=100, description="Expected jumps per year")
    jump_mean: float = Field(ge=-3, le=3, description="Mean of log jump size")
    jump_vol: float = Field(ge=0, le=3, description="Std dev of log jump size")
    option_type: OptionType
    terms: int = Field(default=60, ge=5, le=400)


class JumpDiffusionOutput(CalcOutput):
    price: float
    black_scholes_price: float
    """Same diffusive vol, no jumps."""
    jump_premium: float
    black_scholes_equivalent_vol: float | None
    """The single BS vol that reproduces the jump-diffusion price."""


@calc("options.jump_diffusion_price")
def jump_diffusion_price(inputs: JumpDiffusionInput) -> JumpDiffusionOutput:
    """Merton (1976) jump-diffusion price, and how much jumps add over Black-Scholes."""
    i = inputs
    k = math.exp(i.jump_mean + 0.5 * i.jump_vol**2) - 1
    lam_p = i.jump_intensity * (1 + k)
    t = i.time_to_expiry
    total = 0.0
    log_fact = 0.0
    for n in range(i.terms):
        if n > 0:
            log_fact += math.log(n)
        w = (
            math.exp(-lam_p * t + n * math.log(lam_p * t) - log_fact)
            if lam_p > 0
            else (1.0 if n == 0 else 0.0)
        )
        if w < 1e-16 and n > lam_p * t:
            break
        sig_n = math.sqrt(i.vol**2 + n * i.jump_vol**2 / t)
        r_n = i.rate - i.jump_intensity * k + n * math.log(1 + k) / t
        total += (
            w * bsm(i.spot, i.strike, t, r_n, r_n - i.dividend_yield, sig_n, i.option_type)["price"]
        )
    bs = bsm(i.spot, i.strike, t, i.rate, i.rate - i.dividend_yield, i.vol, i.option_type)["price"]
    eq = _iv(
        IVInput(
            price=total,
            spot=i.spot,
            strike=i.strike,
            time_to_expiry=t,
            rate=i.rate,
            dividend_yield=i.dividend_yield,
            option_type=i.option_type,
        )
    ).implied_vol
    return JumpDiffusionOutput(
        price=total,
        black_scholes_price=bs,
        jump_premium=total - bs,
        black_scholes_equivalent_vol=eq,
    )


# --------------------------------------------------------------------------------------
# Put-call parity
# --------------------------------------------------------------------------------------


class ParityInput(CalcInput):
    call_price: float = Field(ge=0)
    put_price: float = Field(ge=0)
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(ge=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)


class ParityOutput(CalcOutput):
    parity_gap: float
    """C - P - (S e^{-qT} - K e^{-rT}); near 0 for European options."""
    implied_forward: float
    implied_dividend_yield: float | None


@calc("options.put_call_parity")
def put_call_parity(inputs: ParityInput) -> ParityOutput:
    """Put-call parity gap for one strike, and the forward and dividend yield the prices imply."""
    i = inputs
    t = i.time_to_expiry
    disc = math.exp(-i.rate * t)
    gap = i.call_price - i.put_price - (i.spot * math.exp(-i.dividend_yield * t) - i.strike * disc)
    fwd = (i.call_price - i.put_price) / disc + i.strike
    q_impl = None
    if t > 0 and fwd > 0:
        q_impl = i.rate - math.log(fwd / i.spot) / t
    warnings = []
    if abs(gap) > 0.01 * i.spot:
        warnings.append(
            "Parity gap over 1% of spot: stale or wide quotes, a dividend or borrow cost not in "
            "the inputs, or early exercise value (American options)."
        )
    return ParityOutput(
        parity_gap=gap, implied_forward=fwd, implied_dividend_yield=q_impl, warnings=warnings
    )
