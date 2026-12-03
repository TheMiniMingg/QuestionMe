"""Monte Carlo pricing and simulation (seeded, so every number is reproducible).

References: Glasserman, *Monte Carlo Methods in Financial Engineering* (2003) for antithetic
and control variates; Hull for delta hedging.
"""

from __future__ import annotations

import math
from typing import Literal

import numpy as np
from pydantic import Field

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, calc
from questionme.calc._util import rng
from questionme.calc.options import Leg, OptionType, bsm, bsm_vec, leg_value_vec


class MCOptionInput(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=30)
    rate: float = Field(ge=-0.5, le=1.0)
    vol: float = Field(gt=0, le=10)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    option_type: OptionType
    paths: int = Field(default=100_000, ge=1000, le=5_000_000)
    seed: int = Field(default=0, ge=0)
    antithetic: bool = True
    control_variate: bool = True
    """Use the discounted terminal stock price (known mean) as a control."""


class MCOptionOutput(CalcOutput):
    price: float
    standard_error: float
    lower_95: float
    upper_95: float
    closed_form: float
    """Black-Scholes, for checking the simulation."""
    paths: int


@calc("montecarlo.european_option")
def european_option(inputs: MCOptionInput) -> MCOptionOutput:
    """European option by Monte Carlo under GBM, with antithetic and control variates."""
    i = inputs
    g = rng(i.seed)
    half = i.paths // 2 if i.antithetic else i.paths
    z = g.standard_normal(half)
    if i.antithetic:
        z = np.concatenate([z, -z])
    t = i.time_to_expiry
    drift = (i.rate - i.dividend_yield - 0.5 * i.vol**2) * t
    st_ = i.spot * np.exp(drift + i.vol * math.sqrt(t) * z)
    disc = math.exp(-i.rate * t)
    pay = disc * (
        np.maximum(st_ - i.strike, 0) if i.option_type == "call" else np.maximum(i.strike - st_, 0)
    )
    if i.control_variate:
        ctrl = disc * st_
        mean_ctrl = i.spot * math.exp(-i.dividend_yield * t)
        c = np.cov(pay, ctrl)
        b = c[0, 1] / c[1, 1] if c[1, 1] > 0 else 0.0
        pay = pay - b * (ctrl - mean_ctrl)
    if i.antithetic:
        pairs = 0.5 * (pay[:half] + pay[half:])
        price, se = float(pairs.mean()), float(pairs.std(ddof=1) / math.sqrt(half))
    else:
        price, se = float(pay.mean()), float(pay.std(ddof=1) / math.sqrt(pay.size))
    cf = bsm(i.spot, i.strike, t, i.rate, i.rate - i.dividend_yield, i.vol, i.option_type)["price"]
    return MCOptionOutput(
        price=price,
        standard_error=se,
        lower_95=price - 1.96 * se,
        upper_95=price + 1.96 * se,
        closed_form=cf,
        paths=int(z.size),
    )


class PositionMCInput(CalcInput):
    spot: float = Field(gt=0)
    legs: list[Leg] = Field(min_length=1, max_length=20)
    horizon_days: float = Field(gt=0, le=3650)
    vol: float = Field(gt=0, le=10, description="Vol used to simulate the underlying")
    drift: float = Field(default=0.0, ge=-2, le=2, description="Annual expected return")
    rate: float = Field(default=0.0, ge=-0.5, le=1.0)
    dividend_yield: float = Field(default=0.0, ge=-0.5, le=1.0)
    paths: int = Field(default=20_000, ge=1000, le=1_000_000)
    seed: int = Field(default=0, ge=0)
    bootstrap_returns: list[float] | None = Field(
        default=None, min_length=20, description="Daily returns to resample instead of GBM"
    )


class PositionMCOutput(CalcOutput):
    expected_pnl: float
    std_pnl: float
    prob_profit: float
    quantiles: dict[str, float]
    """P/L at the 1st, 5th, 25th, 50th, 75th, 95th and 99th percentiles."""
    expected_shortfall_5pct: float
    """Average P/L in the worst 5% of paths."""
    method: str


@calc("montecarlo.position_outcomes")
def position_outcomes(inputs: PositionMCInput) -> PositionMCOutput:
    """Distribution of a position's P/L at a horizon: probability of profit, quantiles, tail loss.

    Option legs are marked with Black-Scholes at their own vol at the horizon.
    """
    i = inputs
    g = rng(i.seed)
    t = i.horizon_days / 365.0
    if i.bootstrap_returns is not None:
        r = np.asarray(i.bootstrap_returns, float)
        days = max(1, round(i.horizon_days * 252 / 365))
        idx = g.integers(0, r.size, size=(i.paths, days))
        st_ = i.spot * np.prod(1 + r[idx], axis=1)
        method = f"bootstrap of {r.size} daily returns over {days} trading days"
    else:
        z = g.standard_normal(i.paths)
        st_ = i.spot * np.exp((i.drift - 0.5 * i.vol**2) * t + i.vol * math.sqrt(t) * z)
        method = "geometric Brownian motion"
    if np.any(st_ <= 0):
        raise CalcError("simulated prices went to zero or below (returns below -100%)")
    pnl = np.zeros(i.paths)
    for leg in i.legs:
        vals = leg_value_vec(leg, st_, t, i.rate, i.dividend_yield)
        pnl += (vals - leg.entry_price) * leg.units
    q = np.quantile(pnl, [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99])
    tail = pnl[pnl <= q[1]]
    warnings = []
    if i.bootstrap_returns is None and i.drift == 0:
        warnings.append("Zero drift assumed: these are not real-world odds unless you set one.")
    return PositionMCOutput(
        expected_pnl=float(pnl.mean()),
        std_pnl=float(pnl.std(ddof=1)),
        prob_profit=float((pnl > 0).mean()),
        quantiles={
            k: float(v)
            for k, v in zip(["p01", "p05", "p25", "p50", "p75", "p95", "p99"], q, strict=True)
        },
        expected_shortfall_5pct=float(tail.mean()) if tail.size else float(q[1]),
        method=method,
        warnings=warnings,
    )


class HedgeSimInput(CalcInput):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    time_to_expiry: float = Field(gt=0, le=5)
    rate: float = Field(default=0.0, ge=-0.5, le=1.0)
    implied_vol: float = Field(
        gt=0, le=5, description="Vol the option was sold/bought at and hedged with"
    )
    realised_vol: float = Field(gt=0, le=5, description="Vol the underlying actually moves with")
    option_type: OptionType
    position: Literal["short", "long"] = "short"
    contracts: float = Field(default=1, gt=0)
    multiplier: float = Field(default=100, gt=0)
    rebalances: int = Field(
        default=20, ge=1, le=2000, description="Hedge adjustments over the life"
    )
    cost_per_share: float = Field(
        default=0.0, ge=0, description="Cost per share traded when hedging"
    )
    jump_probability_per_step: float = Field(default=0.0, ge=0, le=0.5)
    jump_size: float = Field(
        default=0.0, ge=-0.9, le=2.0, description="Fractional gap when a jump hits"
    )
    paths: int = Field(default=5000, ge=200, le=200_000)
    seed: int = Field(default=0, ge=0)


class HedgeSimOutput(CalcOutput):
    mean_pnl: float
    std_pnl: float
    quantiles: dict[str, float]
    mean_hedging_cost: float
    premium: float
    """Option value at inception (implied vol), total for the position."""
    pnl_std_as_share_of_premium: float | None


@calc("montecarlo.hedged_pnl_simulation")
def hedged_pnl_simulation(inputs: HedgeSimInput) -> HedgeSimOutput:
    """P/L of a delta-hedged option with discrete rebalancing, costs and gaps.

    Shows how imperfect a hedge is: the spread of outcomes, not just the average.
    """
    i = inputs
    g = rng(i.seed)
    n = i.rebalances
    dt = i.time_to_expiry / n
    sign = -1.0 if i.position == "short" else 1.0
    units = i.contracts * i.multiplier
    s = np.full(i.paths, i.spot)
    q0 = bsm(i.spot, i.strike, i.time_to_expiry, i.rate, i.rate, i.implied_vol, i.option_type)
    premium = q0["price"]
    cash = -sign * premium * np.ones(i.paths)  # short receives premium
    delta = np.full(i.paths, q0["delta"])
    hedge = -sign * delta  # shares per unit held to offset
    cash -= hedge * s
    costs = np.abs(hedge) * i.cost_per_share
    cash -= costs
    for step in range(1, n + 1):
        z = g.standard_normal(i.paths)
        s = s * np.exp((-0.5 * i.realised_vol**2) * dt + i.realised_vol * math.sqrt(dt) * z)
        if i.jump_probability_per_step > 0:
            hit = g.random(i.paths) < i.jump_probability_per_step
            s = np.where(hit, s * (1 + i.jump_size), s)
        cash *= math.exp(i.rate * dt)
        t_left = i.time_to_expiry - step * dt
        if step < n:
            new_delta = bsm_vec(s, i.strike, t_left, i.rate, i.rate, i.implied_vol, i.option_type)[
                1
            ]
            new_hedge = -sign * new_delta
            trade = new_hedge - hedge
            cash -= trade * s + np.abs(trade) * i.cost_per_share
            costs += np.abs(trade) * i.cost_per_share
            hedge = new_hedge
    payoff = np.maximum(s - i.strike, 0) if i.option_type == "call" else np.maximum(i.strike - s, 0)
    pnl = (cash + hedge * s + sign * payoff) * units
    q = np.quantile(pnl, [0.01, 0.05, 0.5, 0.95, 0.99])
    prem_total = premium * units
    warnings = []
    if i.realised_vol > i.implied_vol and i.position == "short":
        warnings.append("Realised vol above implied: a short, hedged option loses on average.")
    return HedgeSimOutput(
        mean_pnl=float(pnl.mean()),
        std_pnl=float(pnl.std(ddof=1)),
        quantiles={
            k: float(v) for k, v in zip(["p01", "p05", "p50", "p95", "p99"], q, strict=True)
        },
        mean_hedging_cost=float(costs.mean() * units),
        premium=prem_total,
        pnl_std_as_share_of_premium=float(pnl.std(ddof=1) / prem_total) if prem_total > 0 else None,
        warnings=warnings,
    )


class RuinOutcome(CalcInput):
    ret: float = Field(ge=-1e6, description="Return per unit staked")
    probability: float = Field(gt=0, le=1)


class RuinInput(CalcInput):
    outcomes: list[RuinOutcome] | None = Field(default=None, min_length=2, max_length=10_000)
    sample_returns: list[float] | None = Field(default=None, min_length=2, max_length=1_000_000)
    fraction: float = Field(gt=0, le=100, description="Stake per bet as a share of capital")
    bets_per_year: int = Field(default=250, ge=1, le=100_000)
    years: float = Field(default=1.0, gt=0, le=50)
    loss_limit: float = Field(
        default=0.5, gt=0, lt=1, description="Breach when capital falls below this share of start"
    )
    paths: int = Field(default=20_000, ge=1000, le=1_000_000)
    seed: int = Field(default=0, ge=0)


class RuinOutput(CalcOutput):
    prob_breach_loss_limit: float
    """Share of simulated paths whose capital falls below the loss limit at any point."""
    prob_ruin: float
    """Share of paths whose capital reaches zero or below."""
    prob_end_below_start: float
    median_terminal_capital: float
    mean_terminal_capital: float
    bets: int


@calc("montecarlo.ruin_probability")
def ruin_probability(inputs: RuinInput) -> RuinOutput:
    """Simulate repeated bets at a fixed fraction of capital and count paths that breach a
    loss limit (or are ruined) within the horizon."""
    i = inputs
    if (i.outcomes is None) == (i.sample_returns is None):
        raise CalcError("give outcomes or sample_returns, not both")
    if i.outcomes is not None:
        r = np.array([o.ret for o in i.outcomes], float)
        p = np.array([o.probability for o in i.outcomes], float)
        if abs(p.sum() - 1) > 1e-6:
            raise CalcError(f"outcome probabilities sum to {p.sum()}, not 1")
    else:
        r = np.asarray(i.sample_returns, float)
        p = np.full(r.size, 1 / r.size)
    bets = max(1, round(i.bets_per_year * i.years))
    if bets * i.paths > 200_000_000:
        raise CalcError("bets x paths over 200 million; reduce paths or horizon")
    g = rng(i.seed)
    log_cap = np.zeros(i.paths)
    min_log = np.zeros(i.paths)
    ruined = np.zeros(i.paths, dtype=bool)
    chunk = max(1, 20_000_000 // i.paths)
    done = 0
    while done < bets:
        k = min(chunk, bets - done)
        draws = r[g.choice(r.size, size=(k, i.paths), p=p)]
        growth = 1 + i.fraction * draws
        bad = growth <= 0
        ruined |= bad.any(axis=0)
        steps = np.log(np.where(bad, 1e-300, growth))
        path = log_cap + np.cumsum(steps, axis=0)
        min_log = np.minimum(min_log, path.min(axis=0))
        log_cap = path[-1]
        done += k
    limit = math.log(i.loss_limit)
    breach = ruined | (min_log < limit)
    terminal = np.where(ruined, 0.0, np.exp(np.clip(log_cap, -700, 700)))
    warnings = []
    pb = float(breach.mean())
    if pb > 0.05:
        warnings.append(
            f"{pb:.0%} of paths breach the loss limit within {i.years:g} year(s) at this size."
        )
    return RuinOutput(
        prob_breach_loss_limit=pb,
        prob_ruin=float(ruined.mean()),
        prob_end_below_start=float((terminal < 1).mean()),
        median_terminal_capital=float(np.median(terminal)),
        mean_terminal_capital=float(terminal.mean()),
        bets=bets,
        warnings=warnings,
    )
