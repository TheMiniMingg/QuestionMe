"""Example inputs for the wave 2 fixed income, macro, policy and regimes calculations.

Merged into ``calc_examples.EXAMPLES``. Generated fake data only.
"""

from __future__ import annotations

import math
from datetime import date

import numpy as np

_g = np.random.default_rng(1203)

CURVE = {
    "tenors": [0.5, 1, 2, 3, 5, 7, 10, 20, 30],
    "zero_rates": [0.040, 0.041, 0.042, 0.043, 0.045, 0.046, 0.047, 0.049, 0.049],
}

# Event study series: market model with beta 1.2 and a run-up before day 150.
_m = _g.normal(0.0004, 0.01, 200)
_a = 0.0002 + 1.2 * _m + _g.normal(0, 0.008, 200)
_a[140:150] += 0.004
_a[150] += 0.02

# Two-regime returns and labels.
_calm = _g.normal(0.001, 0.008, 150)
_storm = _g.normal(-0.002, 0.025, 50)
REGIME_RETURNS = [float(v) for v in np.concatenate([_calm[:100], _storm, _calm[100:]])]
REGIME_LABELS = ["calm"] * 100 + ["storm"] * 50 + ["calm"] * 50

# Stock and bond returns whose correlation flips sign half-way.
_z = _g.standard_normal((2, 240))
_x = _z[0]
_y = np.concatenate(
    [
        -0.4 * _z[0, :120] + math.sqrt(0.84) * _z[1, :120],
        0.4 * _z[0, 120:] + math.sqrt(0.84) * _z[1, 120:],
    ]
)

# Regression with a slope change at 60 of 120.
_xb = _g.normal(0, 1, 120)
_yb = 0.5 + np.where(np.arange(120) < 60, 1.0, 1.8) * _xb + _g.normal(0, 0.5, 120)

# Daily OHLC with a few gaps down.
_close = [100.0]
_open = [100.0]
for _t in range(1, 120):
    gap = -0.05 if _t in (40, 85) else 0.0
    o = _close[-1] * (1 + gap + float(_g.normal(0, 0.004)))
    _open.append(o)
    _close.append(o * (1 + float(_g.normal(0.0005, 0.012))))
_high = [max(o, c) * 1.004 for o, c in zip(_open, _close, strict=True)]
_low = [min(o, c) * 0.996 for o, c in zip(_open, _close, strict=True)]

# Monthly index with seasonality for the macro examples.
_months = np.arange(60)
CPI = [float(v) for v in 100 * np.exp(0.0025 * _months + 0.002 * np.sin(_months * math.pi / 6))]
CLAIMS = [
    float(200 + 30 * math.cos(2 * math.pi * (m % 12) / 12) + _g.normal(0, 3)) for m in range(48)
]

EXAMPLES: dict[str, dict] = {
    "rates.key_rate_durations": {
        "curve": CURVE,
        "positions": [
            {"name": "2y", "coupon_rate": 0.04, "years_to_maturity": 2, "quantity": 5_000_000},
            {"name": "10y", "coupon_rate": 0.045, "years_to_maturity": 10, "quantity": -2_000_000},
        ],
    },
    "rates.callable_bond": {
        "curve": CURVE,
        "coupon_rate": 0.06,
        "years_to_maturity": 10,
        "call_price": 100,
        "first_call_years": 3,
    },
    "rates.carry_rolldown": {
        "curve": CURVE,
        "coupon_rate": 0.045,
        "years_to_maturity": 7,
        "horizon_years": 0.5,
        "yield_vol_bp_annual": 90,
    },
    "rates.constant_duration_fund": {
        "starting_yield": 0.04,
        "duration": 6,
        "rate_shock_bp": 150,
        "claimed_recovery_years": 1,
    },
    "credit.spread_implied_default": {
        "spread_bp": 400,
        "recovery": 0.4,
        "historical_default_rate": 0.08,
        "comparison_recovery": 0.25,
    },
    "credit.merton_model": {
        "equity_value": 3,
        "equity_vol": 0.8,
        "debt_face": 10,
        "risk_free_rate": 0.05,
        "horizon_years": 1,
    },
    "credit.spread_rating_gap": {
        "spread_bp": 420,
        "agency_rating": "BBB",
        "rating_table": [
            {"rating": "AA", "median_spread_bp": 60},
            {"rating": "A", "median_spread_bp": 90},
            {"rating": "BBB", "median_spread_bp": 140},
            {"rating": "BB", "median_spread_bp": 250},
            {"rating": "B", "median_spread_bp": 400},
            {"rating": "CCC", "median_spread_bp": 900},
        ],
    },
    "credit.maturity_wall": {
        "tranches": [
            {"years": 1.2, "amount": 400, "coupon_rate": 0.035},
            {"years": 2.5, "amount": 300, "coupon_rate": 0.04},
            {"years": 6, "amount": 500, "coupon_rate": 0.05},
        ],
        "cash": 120,
        "undrawn_committed": 100,
        "annual_free_cash_flow": 60,
        "ebit": 150,
        "market_yield": 0.08,
    },
    "credit.covenant_headroom": {
        "total_debt": 900,
        "cash": 100,
        "ebitda": 250,
        "interest_expense": 55,
        "max_net_leverage": 4.0,
        "min_interest_coverage": 3.0,
        "stress_ebitda_decline": 0.25,
    },
    "credit.pledged_share_risk": {
        "pledged_shares": 6_000_000,
        "share_price": 40,
        "float_shares": 150_000_000,
        "average_daily_volume": 1_200_000,
        "loan_amount": 80_000_000,
        "maintenance_ltv": 0.5,
    },
    "macro.fisher": {
        "nominal_rate": 0.06,
        "inflation": 0.03,
        "cash_flows": [{"years": y, "amount": 100} for y in range(1, 11)],
        "rate_basis": "nominal",
        "cash_flow_basis": "real",
    },
    "macro.release_surprise": {
        "actual": 180,
        "consensus": 150,
        "prior_revisions": [-25, -20],
        "surprise_history": [float(v) for v in _g.normal(0, 60, 40)],
    },
    "macro.net_liquidity": {
        "total_assets": 7000,
        "currency": 2300,
        "treasury_general_account": 750,
        "reverse_repo": 300,
        "other_liabilities": 400,
        "asset_change": -300,
        "tga_change": 100,
    },
    "macro.signal_lead_times": {
        "signal_dates": [date(2000, 4, 1), date(2006, 8, 1), date(2019, 5, 1), date(2022, 7, 1)],
        "event_dates": [date(2001, 3, 1), date(2007, 12, 1), date(2020, 2, 1)],
    },
    "macro.futures_implied_path": {
        "meeting_month_price": 95.42,
        "rate_before_meeting": 0.0458,
        "meeting_day": 18,
        "days_in_month": 30,
        "view_rate": 0.0425,
    },
    "macro.base_effects": {"index_levels": CPI[:30]},
    "macro.seasonal_check": {"values": CLAIMS, "first_month": 1},
    "macro.taylor_rule": {
        "inflation": 0.04,
        "output_gap": 0.01,
        "neutral_rate_range": (0.005, 0.03),
        "output_gap_range": (-0.01, 0.02),
    },
    "policy.exposure_scenario": {
        "segments": [
            {"name": "domestic", "revenue": 600, "operating_margin": 0.18},
            {"name": "china", "revenue": 250, "operating_margin": 0.22},
            {"name": "services", "revenue": 150, "operating_margin": 0.35},
        ],
        "scenarios": [
            {
                "name": "tariffs",
                "hits": [{"segment": "china", "revenue_change": -0.3, "margin_change": -0.05}],
                "probability": 0.4,
            },
            {"name": "no change", "hits": [], "probability": 0.6},
        ],
    },
    "policy.event_scenarios": {
        "outcomes": [
            {"name": "bill passes", "probability": 0.6, "payoff": 12_000},
            {"name": "bill fails", "probability": 0.4, "payoff": -15_000},
        ],
        "account_value": 250_000,
        "assumed_outcome": "bill passes",
    },
    "policy.merger_arb": {
        "offer_value": 50,
        "current_price": 46.5,
        "fallback_price": 36,
        "closing_cases": [
            {"label": "on schedule", "days": 120},
            {"label": "second request", "days": 330},
        ],
    },
    "policy.event_study": {
        "asset_returns": [float(v) for v in _a],
        "market_returns": [float(v) for v in _m],
        "announcement_index": 150,
        "entry_index": 151,
    },
    "policy.tariff_impact": {
        "revenue": 1000,
        "cogs": 650,
        "imported_share_of_cogs": 0.4,
        "tariff_rate": 0.25,
        "pass_through": 0.5,
        "price_elasticity": -1.2,
    },
    "regimes.regime_split": {"returns": REGIME_RETURNS, "labels": REGIME_LABELS},
    "regimes.rolling_correlation": {
        "x": [float(v) for v in _x],
        "y": [float(v) for v in _y],
        "window": 60,
    },
    "regimes.liquidation_horizon": {
        "position_shares": 500_000,
        "price": 25,
        "normal_adv": 1_000_000,
        "stress_volume_factor": 0.3,
        "participation": 0.15,
        "normal_spread_bps": 5,
        "stressed_spread_bps": 40,
    },
    "regimes.chow_test": {
        "y": [float(v) for v in _yb],
        "regressors": [[float(v) for v in _xb]],
        "break_index": 60,
        "search": True,
        "simulations": 199,
    },
    "regimes.markov_switching_filter": {
        "returns": REGIME_RETURNS,
        "means": [0.001, -0.002],
        "vols": [0.008, 0.025],
        "transition": [[0.98, 0.02], [0.05, 0.95]],
    },
    "regimes.stop_gap_scan": {
        "open": _open,
        "high": _high,
        "low": _low,
        "close": _close,
        "stop_pct": 0.04,
    },
}
