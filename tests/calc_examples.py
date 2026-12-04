"""One small, valid example input per registered calculation (generated fake data only).

Used to smoke-test every function, to check the sandbox round trip and as documentation.
"""

from __future__ import annotations

import math

import numpy as np

_g = np.random.default_rng(7)
RETURNS = [float(v) for v in _g.normal(0.0005, 0.01, 300)]
RETURNS_B = [float(v) for v in _g.normal(0.0003, 0.012, 300)]
FAT = [float(v) for v in _g.standard_t(3, 600) * 0.01]
PRICES = [float(v) for v in 100 * np.cumprod(1 + np.array(RETURNS))]
_ar = [0.0]
for _e in _g.normal(0, 1, 200):
    _ar.append(0.5 * _ar[-1] + float(_e))
AR = _ar
GARCH_SIM: list[float] = []
_h = 1e-4
_r = 0.0
for _ in range(800):
    _h = 1e-6 + 0.1 * _r**2 + 0.85 * _h
    _r = math.sqrt(_h) * float(_g.standard_normal())
    GARCH_SIM.append(_r)

T0 = "2026-03-02T15:00:00Z"
CALL_LEG = {"kind": "call", "quantity": 1, "strike": 105, "time_to_expiry": 0.25, "vol": 0.3,
            "entry_price": 3.0}  # fmt: skip
SHORT_CALL = {"kind": "call", "quantity": -1, "strike": 110, "time_to_expiry": 0.25, "vol": 0.3,
              "entry_price": 1.5}  # fmt: skip

EXAMPLES: dict[str, dict] = {
    # options
    "options.black_scholes": {
        "spot": 100,
        "strike": 100,
        "time_to_expiry": 0.5,
        "rate": 0.04,
        "vol": 0.25,
        "option_type": "call",
    },
    "options.black76": {
        "forward": 100,
        "strike": 95,
        "time_to_expiry": 0.5,
        "rate": 0.04,
        "vol": 0.25,
        "option_type": "put",
    },
    "options.binomial_american": {
        "spot": 100,
        "strike": 100,
        "time_to_expiry": 0.5,
        "rate": 0.04,
        "vol": 0.25,
        "option_type": "put",
        "steps": 100,
        "dividends": [{"time": 0.1, "amount": 1.0}],
    },
    "options.implied_volatility": {
        "price": 7.5,
        "spot": 100,
        "strike": 100,
        "time_to_expiry": 0.5,
        "rate": 0.04,
        "option_type": "call",
    },
    "options.iv_bid_ask_range": {
        "bid": 7.0,
        "ask": 8.0,
        "spot": 100,
        "strike": 100,
        "time_to_expiry": 0.5,
        "rate": 0.04,
        "option_type": "call",
    },
    "options.iv_by_strike": {
        "spot": 100,
        "time_to_expiry": 0.25,
        "rate": 0.03,
        "quotes": [
            {"strike": 90, "option_type": "put", "price": 1.9},
            {"strike": 100, "option_type": "call", "price": 5.2},
            {"strike": 110, "option_type": "call", "price": 1.6},
        ],
    },
    "options.expected_move": {
        "spot": 100,
        "time_to_expiry": 0.08,
        "implied_vol": 0.35,
        "strikes": [95, 105],
    },
    "options.implied_event_move": {
        "front_iv": 0.7,
        "front_time": 0.02,
        "back_iv": 0.45,
        "back_time": 0.1,
        "spot": 100,
    },
    "options.time_value": {"option_price": 6.0, "spot": 103, "strike": 100, "option_type": "call"},
    "options.dividend_early_exercise": {
        "spot": 60,
        "strike": 50,
        "time_to_expiry": 0.25,
        "rate": 0.05,
        "vol": 0.25,
        "dividends": [{"time": 0.05, "amount": 1.0}],
    },
    "options.risk_neutral_probability": {
        "spot": 100,
        "strike": 110,
        "time_to_expiry": 0.5,
        "rate": 0.04,
        "vol": 0.3,
    },
    "options.payoff_decomposition": {"spot": 100, "legs": [CALL_LEG, SHORT_CALL]},
    "options.scenario_grid": {"spot": 100, "legs": [CALL_LEG, SHORT_CALL]},
    "options.assignment_scenario": {"spot": 100, "legs": [CALL_LEG, SHORT_CALL], "assigned_leg": 1},
    "options.time_to_expiry": {
        "valuation_time": "2026-03-06T20:00:00Z",
        "expiry_date": "2026-03-13",
    },
    "options.theta_projection": {
        "spot": 100,
        "strike": 100,
        "rate": 0.04,
        "vol": 0.3,
        "option_type": "call",
        "valuation_date": "2026-03-06",
        "expiry_date": "2026-03-20",
        "days": 5,
    },
    "options.jump_diffusion_price": {
        "spot": 100,
        "strike": 90,
        "time_to_expiry": 0.5,
        "rate": 0.03,
        "vol": 0.2,
        "jump_intensity": 1.0,
        "jump_mean": -0.1,
        "jump_vol": 0.15,
        "option_type": "put",
    },
    "options.put_call_parity": {
        "call_price": 7.4,
        "put_price": 5.5,
        "spot": 100,
        "strike": 100,
        "time_to_expiry": 0.5,
        "rate": 0.04,
    },
    # monte carlo
    "montecarlo.european_option": {
        "spot": 100,
        "strike": 100,
        "time_to_expiry": 0.5,
        "rate": 0.04,
        "vol": 0.25,
        "option_type": "call",
        "paths": 20000,
    },
    "montecarlo.position_outcomes": {
        "spot": 100,
        "legs": [CALL_LEG, SHORT_CALL],
        "horizon_days": 30,
        "vol": 0.3,
        "paths": 5000,
    },
    "montecarlo.hedged_pnl_simulation": {
        "spot": 100,
        "strike": 100,
        "time_to_expiry": 0.1,
        "implied_vol": 0.3,
        "realised_vol": 0.3,
        "option_type": "call",
        "paths": 500,
        "rebalances": 10,
    },
    # stats
    "stats.summary_statistics": {"values": RETURNS},
    "stats.moments": {"values": FAT},
    "stats.empirical_tail_frequency": {"values": FAT},
    "stats.wilson_interval": {"successes": 7, "trials": 12},
    "stats.breakeven_win_rate": {"average_win": 1.5, "average_loss": 1.0, "wins": 7, "trials": 12},
    "stats.bootstrap_ci": {"values": RETURNS, "resamples": 500},
    "stats.block_bootstrap": {"values": AR, "resamples": 300},
    "stats.edge_interval": {"values": RETURNS[:40]},
    "stats.newey_west_tstat": {"values": AR},
    "stats.effective_sample_size": {"values": AR},
    "stats.multiple_testing_correction": {"p_values": [0.01, 0.04, 0.03, 0.2], "total_tests": 20},
    "stats.sharpe_standard_error": {"returns": RETURNS},
    "stats.deflated_sharpe_ratio": {
        "returns": RETURNS,
        "trials": 50,
        "trial_sharpe_variance": 0.001,
    },
    "stats.brier_score": {"probabilities": [0.1, 0.8, 0.6, 0.3, 0.9], "outcomes": [0, 1, 0, 0, 1]},
    "stats.calibration_table": {
        "probabilities": [0.1, 0.8, 0.6, 0.3, 0.9],
        "outcomes": [0, 1, 0, 0, 1],
        "bins": 2,
    },
    "stats.conditional_vs_base_rate": {
        "both": 30,
        "condition_only": 20,
        "outcome_only": 100,
        "neither": 150,
    },
    "stats.stratified_comparison": {
        "rows": [
            {"stratum": "small", "arm": "a", "successes": 81, "trials": 87},
            {"stratum": "small", "arm": "b", "successes": 234, "trials": 270},
            {"stratum": "large", "arm": "a", "successes": 192, "trials": 263},
            {"stratum": "large", "arm": "b", "successes": 55, "trials": 80},
        ]
    },
    "stats.contribution_breakdown": {
        "items": [
            {"label": "A", "value": 10},
            {"label": "B", "value": -2},
            {"label": "C", "value": 1},
        ]
    },
    "stats.correlation": {"x": RETURNS[:50], "y": RETURNS_B[:50]},
    "stats.t_test": {"kind": "two_sample", "x": RETURNS[:60], "y": RETURNS_B[:60]},
    "stats.binomial_test": {"successes": 60, "trials": 100},
    "stats.bayes_beta_binomial": {"successes": 7, "trials": 10, "threshold": 0.5},
    "stats.bayes_update": {
        "hypotheses": [
            {"name": "skill", "prior": 0.1, "likelihood": 0.6},
            {"name": "luck", "prior": 0.9, "likelihood": 0.2},
        ]
    },
    "stats.distribution": {
        "family": "normal",
        "params": {"mean": 0, "sd": 1},
        "x": [1.96],
        "probabilities": [0.975],
        "interval": [-1, 1],
    },
    "stats.lie_factor": {"data_start": 100, "data_end": 110, "shown_start": 10, "shown_end": 60},
    "stats.window_sensitivity": {
        "returns": RETURNS,
        "window_lengths": [20, 60],
        "reported_start": 5,
        "reported_length": 20,
    },
    # linear algebra
    "linalg.psd_check": {"matrix": [[1, 0.9, 0.7], [0.9, 1, -0.4], [0.7, -0.4, 1]]},
    "linalg.nearest_correlation": {"matrix": [[1, 1, 0], [1, 1, 1], [0, 1, 1]]},
    "linalg.cholesky": {"matrix": [[4, 2], [2, 3]]},
    "linalg.svd": {"matrix": [[1, 2], [2, 4], [3, 6.1]]},
    "linalg.eigen": {"matrix": [[2, 1], [1, 2]]},
    "linalg.solve": {"matrix": [[3, 1], [1, 2]], "rhs": [9, 8]},
    "linalg.covariance": {
        "returns": [[a, b] for a, b in zip(RETURNS[:60], RETURNS_B[:60], strict=True)],
        "shrinkage": "ledoit_wolf",
    },
    # regression
    "regression.ols": {"y": RETURNS[:100], "x": {"b": RETURNS_B[:100]}},
    "regression.factor_regression": {"returns": RETURNS[:200], "factors": {"mkt": RETURNS_B[:200]}},
    "regression.logistic": {
        "y": [int(v > 0) for v in RETURNS[:120]],
        "x": {"lag": [0.0, *RETURNS[:119]]},
    },
    "regression.mle_fit": {"values": FAT},
    "regression.min_variance_hedge_ratio": {
        "exposure_returns": RETURNS[:100],
        "hedge_returns": RETURNS_B[:100],
    },
    # time series
    "timeseries.stationarity": {"values": AR},
    "timeseries.cointegration": {
        "y": [2 * p + float(e) for p, e in zip(PRICES, _g.normal(0, 1, 300), strict=True)],
        "x": PRICES,
    },
    "timeseries.half_life": {"values": AR},
    "timeseries.arima": {"values": AR, "order": [1, 0, 0], "forecast_steps": 3},
    "timeseries.garch": {"returns": GARCH_SIM, "forecast_steps": 3},
    "timeseries.vol_clustering_test": {"returns": GARCH_SIM},
    "timeseries.ljung_box": {"values": AR},
    "timeseries.jump_test": {"returns": FAT},
    # optimisation, risk, rates
    "optimize.mean_variance": {
        "expected_returns": [0.08, 0.05, 0.03],
        "covariance": [[0.04, 0.006, 0.0], [0.006, 0.02, 0.0], [0.0, 0.0, 0.01]],
    },
    "optimize.kelly_fraction": {"mode": "binary", "win_probability": 0.6, "payoff_ratio": 1.0},
    "risk.var_es": {"returns": FAT},
    "risk.drawdown": {"values": RETURNS},
    "risk.stress_replay": {
        "spot": 100,
        "legs": [SHORT_CALL],
        "path": [{"underlying_return": 0.05, "vol_change": 0.1}, {"underlying_return": 0.08}],
    },
    "rates.time_value_of_money": {"rate": 0.05, "years": 10, "present_value": 100, "payment": 10},
    "rates.bond_analytics": {
        "coupon_rate": 0.05,
        "years_to_maturity": 10,
        "yield_to_maturity": 0.06,
    },
    # backtest
    "backtest.availability_timing_test": {
        "uses": [
            {
                "input": "eps",
                "decision_time": "2026-01-02T15:00:00Z",
                "available_at": "2026-01-03T21:00:00Z",
            },
            {
                "input": "close",
                "decision_time": "2026-01-02T21:30:00Z",
                "available_at": "2026-01-02T21:00:00Z",
            },
        ]
    },
    "backtest.signal_lag_sensitivity": {
        "signal": RETURNS[1:101],
        "forward_returns": RETURNS[1:101],
    },
    "backtest.universe_rebuild": {
        "membership": [
            {"symbol": "ZZA", "start": "2020-01-01", "period_return": 0.3},
            {"symbol": "ZZB", "start": "2020-01-01", "end": "2021-06-30", "period_return": -0.9},
        ],
        "study_universe": ["ZZA"],
        "study_start": "2020-01-01",
        "study_end": "2022-12-31",
    },
    "backtest.purged_split_check": {
        "train_indices": list(range(0, 50)),
        "test_indices": list(range(50, 70)),
        "label_horizon": 5,
        "embargo": 2,
    },
    "backtest.probability_of_backtest_overfitting": {
        "returns": [[float(v) for v in row] for row in _g.normal(0, 0.01, (64, 6))],
        "partitions": 8,
    },
    "backtest.random_entry_baseline": {
        "underlying_returns": RETURNS,
        "holding_periods": [5] * 10,
        "strategy_trade_returns": [0.01] * 10,
        "simulations": 300,
    },
    "backtest.results_by_version": {
        "results": [
            {"version": "v1", "value": 1.0},
            {"version": "v1", "value": 2.0},
            {"version": "v2", "value": -1.0},
            {"version": "v2", "value": -0.5},
        ]
    },
    "backtest.unadjusted_filter_rerun": {
        "adjusted_prices": [4, 4.5, 5.5, 6],
        "unadjusted_prices": [8, 9, 5.5, 6],
        "min_price": 5,
    },
    "backtest.cost_sensitivity": {
        "gross_trade_returns": [0.004, -0.002, 0.003, 0.001],
        "realised_cost_bps": 15,
    },
    # execution
    "trades.compare_to_plan": {
        "filled": {
            "symbol": "FAKE",
            "side": "buy",
            "right": "put",
            "strike": 35,
            "expiry": "2027-01-15",
        },
        "planned": {
            "symbol": "FAKE",
            "side": "buy",
            "right": "put",
            "strike": 40,
            "expiry": "2027-01-15",
        },
        "quantity": 4,
        "average_price": 1.82,
        "multiplier": 100,
        "executed_at": "2026-12-01T16:40:00-05:00",
        "plan_quantity": 2,
        "plan_price_low": 1.5,
        "plan_price_high": 1.7,
        "plan_max_cost": 400,
        "plan_valid_until": "2026-12-01T16:00:00-05:00",
        "signal_at": "2026-11-30T15:30:00-05:00",
    },
    "execution.fill_gap": {
        "trades": [
            {"side": "buy", "model_price": 2.0, "fill_price": 2.1, "model_edge": 0.2},
            {"side": "sell", "model_price": 3.0, "fill_price": 2.9},
        ]
    },
    "execution.model_vs_quote_gap": {
        "marks": [
            {"model_price": 2.0, "bid": 1.8, "ask": 2.2},
            {"model_price": 3.5, "bid": 2.9, "ask": 3.1},
        ]
    },
    "execution.fill_source_breakdown": {
        "trades": [{"source": "real", "pnl": -10}, {"source": "model", "pnl": 30}]
    },
    "execution.filled_only_record": {
        "signals": [
            {"filled": True, "hypothetical_return": -0.01},
            {"filled": False, "hypothetical_return": 0.03},
        ]
    },
    "execution.realised_cost": {
        "trades": [
            {"side": "buy", "decision_price": 100, "fill_price": 100.1, "quantity": 10, "fees": 1}
        ],
        "assumed_cost_bps": 5,
    },
    "execution.spread_stats": {"quotes": [{"bid": 1.0, "ask": 1.2}, {"bid": 2.0, "ask": 2.1}]},
    "execution.intraday_spread_profile": {
        "quotes": [
            {"bid": 1.0, "ask": 1.3, "time": "2026-03-02T14:35:00Z"},
            {"bid": 1.0, "ask": 1.05, "time": "2026-03-02T17:00:00Z"},
        ]
    },
    "execution.implementation_shortfall": {
        "orders": [
            {
                "side": "buy",
                "decision_price": 100,
                "arrival_price": 100.2,
                "intended_quantity": 100,
                "fills": [{"price": 100.3, "quantity": 60}],
                "close_price": 101,
                "fees": 1,
            }
        ]
    },
    "execution.markouts": {
        "fills": [{"side": "buy", "price": 10.0, "mids_after": {"1m": 9.98, "5m": 9.95}}]
    },
    "execution.price_improvement": {
        "fills": [
            {"side": "buy", "price": 10.01, "nbbo_bid": 10.0, "nbbo_ask": 10.02, "venue": "X"}
        ]
    },
    "execution.quote_staleness": {
        "items": [{"decision_time": "2026-03-02T15:00:00Z", "quote_time": "2026-03-02T14:58:00Z"}]
    },
    "execution.book_walk_cost": {
        "side": "buy",
        "quantity": 300,
        "opposite_best": 9.99,
        "levels": [
            {"price": 10.0, "size": 100},
            {"price": 10.05, "size": 100},
            {"price": 10.1, "size": 500},
        ],
    },
    "execution.fill_rule_sensitivity": {
        "orders": [
            {"side": "buy", "limit_price": 10.0, "best_price_reached": 10.0, "exit_price": 10.2},
            {"side": "buy", "limit_price": 10.0, "best_price_reached": 9.9, "exit_price": 9.8},
        ]
    },
    "execution.halt_replay": {
        "actions": [{"time": "2026-03-02T15:05:00Z", "label": "roll"}],
        "halts": [{"start": "2026-03-02T15:00:00Z", "end": "2026-03-02T15:10:00Z"}],
    },
    # data integrity
    "data.duplicate_scan": {
        "rows": [{"id": 1, "v": 5}, {"id": 1, "v": 5}, {"id": 2, "v": 3}],
        "key_fields": ["id"],
        "value_field": "v",
    },
    "data.idempotence_test": {
        "first_run": [{"id": 1, "v": 5}],
        "second_run": [{"id": 1, "v": 5}, {"id": 1, "v": 5}],
        "key_fields": ["id"],
        "value_field": "v",
    },
    "data.missing_rate": {"rows": [{"a": 1, "b": None}, {"a": 0}, {"a": 2, "b": 3}]},
    "data.rerun_with_missing_preserved": {"values": [1.0, None, 3.0, None]},
    "data.jump_detection": {"prices": [100, 101, 50.4, 51]},
    "data.bad_tick_scan": {"prices": [100, 100.1, 99.9, 100.2, 150, 100.1, 100.0, 99.8]},
    "data.carried_value_scan": {"values": [1, 2, 2, 2, 2, 3, 4]},
    "data.unit_range_scan": {
        "fields": {"rate": [0.05, 0.04, 5.0, 0.03]},
        "expected_ranges": {"rate": [0, 1]},
    },
    "data.calendar_replay": {
        "events": [
            {"time": "2026-03-07T15:00:00Z", "label": "sat"},
            {"time": "2026-03-02T22:00:00Z", "label": "late"},
        ],
        "holidays": ["2026-01-19"],
    },
    "data.freshness_history": {
        "update_times": ["2026-03-02T15:00:00Z", "2026-03-02T15:05:00Z", "2026-03-02T15:30:00Z"],
        "expected_interval_seconds": 300,
        "now": "2026-03-02T16:00:00Z",
    },
    "data.vintage_comparison": {
        "periods": ["q1", "q2", "q3"],
        "first_release": [1.0, 2.0, -0.5],
        "latest": [1.4, 2.5, 0.3],
    },
    "data.table_recompute": {"values": [1, 2, 3], "reported_total": 7},
}

_OPT = {"spot": 100, "strike": 100, "time_to_expiry": 0.5, "rate": 0.04, "vol": 0.25}
_QUAD = {"terms": [{"coefficient": 1, "powers": [2, 0]}, {"coefficient": 1, "powers": [0, 2]}]}
# x^4 - 2x^2 + y^2: minima at x = +-1, saddle at the origin
_DOUBLE_WELL = {
    "terms": [
        {"coefficient": 1, "powers": [4, 0]},
        {"coefficient": -2, "powers": [2, 0]},
        {"coefficient": 1, "powers": [0, 2]},
    ]
}
_COV3 = [[0.04, 0.006, 0.004], [0.006, 0.09, 0.012], [0.004, 0.012, 0.0225]]
_RET_MATRIX = [[float(v) for v in row] for row in _g.normal(0, 0.01, (120, 4))]
_MARKET = [float(v) for v in _g.normal(0, 0.01, 120)]
_STRIKES = [80, 85, 90, 95, 100, 105, 110, 115, 120]


def _bs_call(k: float) -> float:
    s, t, r, v = 100.0, 0.5, 0.02, 0.25
    d1 = (math.log(s / k) + (r + v * v / 2) * t) / (v * math.sqrt(t))
    d2 = d1 - v * math.sqrt(t)
    n = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))  # noqa: E731
    return s * n(d1) - k * math.exp(-r * t) * n(d2)


_LOGIT_X = [float(v) for v in _g.normal(0, 1, 200)]
_LOGIT_Y = [int(v) for v in (_g.random(200) < 1 / (1 + np.exp(-np.array(_LOGIT_X))))]

EXAMPLES.update(
    {
        # numerical methods
        "numerics.hessian_analysis": {
            "objective": _DOUBLE_WELL,
            "search_lower": -2,
            "search_upper": 2,
        },
        "numerics.multi_start_optimize": {
            "objective": _DOUBLE_WELL,
            "lower": [-2, -2],
            "upper": [2, 2],
        },
        "numerics.optimizer_diagnostics": {
            "solution": [0.5, 0.5],
            "reported_success": True,
            "iterations": 12,
            "max_iterations": 100,
            "constraints": [{"coefficients": [1, 1], "kind": "eq", "rhs": 1}],
            "lower": [0, 0],
            "objective": _QUAD,
        },
        "numerics.solver_audit": {
            "solves": [
                {"returned_value": 0.2, "iterations": 100, "max_iterations": 100},
                {"returned_value": 0.3, "iterations": 5, "max_iterations": 100},
            ],
            "iv_replays": [
                {
                    "option_type": "call",
                    "spot": 100,
                    "strike": 90,
                    "time_to_expiry": 0.5,
                    "rate": 0.02,
                    "price": 9.0,
                    "returned_vol": 0.01,
                },
            ],
        },
        "numerics.extrapolation_scan": {"data_x": [80, 90, 100, 110, 120], "eval_x": [70, 95, 125]},
        "numerics.interpolation_overshoot": {
            "x": [1, 2, 3, 4, 5, 6],
            "y": [0.20, 0.20, 0.20, 0.30, 0.31, 0.31],
        },
        "numerics.density_integral": {
            "x": [float(v) for v in np.linspace(-5, 5, 201)],
            "density": [
                float(v)
                for v in np.exp(-(np.linspace(-5, 5, 201) ** 2) / 2) / math.sqrt(2 * math.pi)
            ],
        },
        "numerics.decimal_reconciliation": {
            "amounts": ["0.10", "0.20", "19.99", "-5.01"] * 50,
            "comparisons": [{"name": "dimes", "amounts": ["0.1", "0.2"], "expected": "0.3"}],
        },
        "numerics.float_comparison_scan": {
            "code": "def ok(total, price):\n    return total / 3 == price\n",
        },
        "numerics.monte_carlo_error": {
            "estimate": 1.02,
            "standard_error": 0.02,
            "n_paths": 10000,
            "decision_threshold": 1.0,
            "target_standard_error": 0.005,
            "option": {**_OPT, "option_type": "call", "paths": 20000},
        },
        # option numerics
        "options.tree_convergence": {
            **_OPT,
            "option_type": "put",
            "step_counts": [25, 50, 100, 200],
            "steps_in_use": 50,
        },
        "options.fd_stability_check": {
            **_OPT,
            "option_type": "put",
            "space_steps": 100,
            "time_steps": 2000,
        },
        "options.finite_difference_greeks": {**_OPT, "option_type": "call", "greek": "gamma"},
        "options.no_arbitrage_bounds": {
            "quotes": [
                {
                    **{k: _OPT[k] for k in ("spot", "time_to_expiry", "rate")},
                    "option_type": "call",
                    "strike": k,
                    "price": _bs_call(k) + (1.0 if k == 100 else 0.0),
                }
                for k in _STRIKES
            ]
        },
        "options.implied_density": {
            "strikes": _STRIKES,
            "call_prices": [_bs_call(k) for k in _STRIKES],
            "time_to_expiry": 0.5,
            "rate": 0.02,
        },
        "options.taylor_vs_full_reval": {"legs": [CALL_LEG, SHORT_CALL], "spot": 100},
        # portfolio, rates and growth
        "optimize.qp_portfolio": {
            "covariance": _COV3,
            "expected_returns": [0.06, 0.09, 0.05],
            "objective": "utility",
            "max_weight": 0.5,
        },
        "optimize.resampled_weights": {
            "covariance": _COV3,
            "expected_returns": [0.06, 0.09, 0.05],
            "n_observations": 60,
            "n_resamples": 30,
        },
        "optimize.log_growth": {
            "outcomes": [{"ret": 1.0, "probability": 0.55}, {"ret": -1.0, "probability": 0.45}],
            "fraction": 0.3,
        },
        "montecarlo.ruin_probability": {
            "outcomes": [{"ret": 1.0, "probability": 0.55}, {"ret": -1.0, "probability": 0.45}],
            "fraction": 0.3,
            "paths": 2000,
            "bets_per_year": 100,
        },
        "linalg.covariance_shrinkage": {"returns": _RET_MATRIX},
        "rates.rate_conversion": {
            "rate": 0.05,
            "quoted": {"compounding": "simple", "day_count": "act/360"},
            "target": {"compounding": "continuous", "day_count": "act/365"},
            "days": 182,
        },
        "rates.curve_bootstrap": {
            "instruments": [
                {"kind": "deposit", "tenor_years": 0.5, "rate": 0.03},
                {"kind": "par_bond", "tenor_years": 1, "rate": 0.032},
                {"kind": "par_bond", "tenor_years": 2, "rate": 0.035},
                {"kind": "par_bond", "tenor_years": 5, "rate": 0.04},
            ]
        },
        # risk and time series
        "risk.var_backtest": {
            "pnl": RETURNS,
            "var_forecasts": [0.023] * len(RETURNS),
            "confidence": 0.99,
        },
        "risk.evt_pot_fit": {"losses": [abs(v) for v in FAT], "n_boot": 60},
        "risk.stress_correlation": {"returns": _RET_MATRIX, "market": _MARKET},
        "timeseries.realised_volatility": {"closes": PRICES, "vol_in_use": 0.2},
        "regression.residual_diagnostics": {"y": RETURNS[1:], "x": {"lag": RETURNS[:-1]}},
        "regression.cross_validation": {"y": _LOGIT_Y, "x": {"signal": _LOGIT_X}},
        # probability
        "stats.clt_approximation_error": {
            "distribution": "lognormal",
            "sigma": 1.0,
            "n": 20,
            "replications": 5000,
        },
        "stats.effect_size_interval": {"sample": RETURNS, "cost_per_trade": 0.0005},
        "stats.power_analysis": {
            "test": "one_sample_t",
            "n": 60,
            "effect_size": 0.2,
            "effect_that_matters": 0.3,
            "observed_p_value": 0.3,
        },
        "stats.prior_sensitivity": {
            "model": "beta_binomial",
            "successes": 12,
            "trials": 20,
            "prior_alpha": 30,
            "prior_beta": 10,
            "decision_threshold": 0.65,
        },
        "stats.scoring_rules": {
            "forecasts": {
                "sharp": [0.9, 0.1, 0.8, 0.2, 0.9, 0.1, 0.7, 0.3, 0.9, 0.2],
                "timid": [0.6, 0.4, 0.55, 0.45, 0.6, 0.4, 0.55, 0.45, 0.6, 0.4],
            },
            "outcomes": [1, 0, 1, 0, 1, 0, 0, 1, 1, 0],
        },
        "stats.markov_chain_stats": {
            "counts": [[90, 10], [6, 4]],
            "state_names": ["calm", "stress"],
        },
        "stats.tail_dependence": {"x": RETURNS, "y": RETURNS_B},
        "stats.gamblers_ruin": {
            "mode": "martingale",
            "win_probability": 0.49,
            "base_stake": 10,
            "capital": 5000,
            "rounds": 500,
        },
        "stats.sizing_sequence_scan": {
            "trades": [
                {"pnl": 10, "size": 1},
                {"pnl": -10, "size": 1},
                {"pnl": -20, "size": 2},
                {"pnl": 40, "size": 4},
                {"pnl": -10, "size": 1},
                {"pnl": 20, "size": 2},
            ],
            "equity": 1000,
        },
    }
)

# Wave 2: fixed income, macro, policy and regimes (kept in their own module).
from calc_examples_wave2_fi_macro import EXAMPLES as _WAVE2_FI_MACRO  # noqa: E402

EXAMPLES.update(_WAVE2_FI_MACRO)
# --- wave 2: markets and decisions (W12) ----------------------------------------------
EXAMPLES.update(
    {
        "portfolio.book_exposure": {
            "positions": [
                {
                    "name": "A1",
                    "engine": "momentum",
                    "underlying": "AAA",
                    "delta_dollars": 5000,
                    "theta_per_day": -40,
                },
                {
                    "name": "A2",
                    "engine": "earnings",
                    "underlying": "AAA",
                    "delta_dollars": 3000,
                    "theta_per_day": -25,
                },
                {
                    "name": "B1",
                    "engine": "momentum",
                    "underlying": "BBB",
                    "delta_dollars": -2000,
                    "beta": 1.3,
                },
                {"name": "B2", "engine": "value", "underlying": "BBB", "delta_dollars": 1500},
            ],
            "equity": 20000,
        },
        "portfolio.risk_contribution": {
            "weights": [0.5, 0.3, 0.2],
            "covariance": [[0.09, 0.02, 0.01], [0.02, 0.04, 0.0], [0.01, 0.0, 0.01]],
            "names": ["x", "y", "z"],
        },
        "portfolio.leveraged_etf_decay": {"underlying_returns": RETURNS[:60], "leverage": 3},
        "portfolio.liquidation_horizon": {
            "positions": [
                {"name": "AAA", "quantity": 50_000, "average_daily_volume": 200_000},
                {"name": "BBB calls", "quantity": 400, "average_daily_volume": 900},
            ]
        },
        "options.dealer_gamma_exposure": {
            "spot": 100,
            "strikes": [
                {
                    "strike": 95,
                    "time_to_expiry": 0.05,
                    "call_open_interest": 2000,
                    "put_open_interest": 6000,
                    "call_iv": 0.3,
                },
                {
                    "strike": 100,
                    "time_to_expiry": 0.05,
                    "call_open_interest": 5000,
                    "put_open_interest": 5000,
                    "call_iv": 0.28,
                },
                {
                    "strike": 105,
                    "time_to_expiry": 0.05,
                    "call_open_interest": 7000,
                    "put_open_interest": 1000,
                    "call_iv": 0.27,
                },
            ],
        },
        "flow.classify_trades": {
            "trades": [
                {"price": 2.10, "size": 500, "bid": 2.00, "ask": 2.10},
                {"price": 2.05, "size": 300, "bid": 2.00, "ask": 2.10, "previous_price": 2.10},
                {"price": 2.00, "size": 200, "bid": 2.00, "ask": 2.10},
            ],
            "open_interest_before": 4000,
            "open_interest_after": 4300,
        },
        "flow.crowding_metrics": {
            "short_interest": 9e6,
            "float_shares": 5e7,
            "average_daily_volume": 1.2e6,
            "position_shares": 30_000,
        },
        "events.event_overlap": {
            "as_of": "2026-03-02",
            "positions": [
                {"name": "AAA Mar calls", "underlying": "AAA", "until": "2026-03-20"},
                {"name": "BBB stock", "underlying": "BBB", "until": "2026-06-30"},
            ],
            "events": [
                {"underlying": "AAA", "on": "2026-03-12", "kind": "earnings", "confirmed": False},
                {
                    "underlying": "*",
                    "on": "2026-03-20",
                    "kind": "option_expiry",
                    "acknowledged": True,
                },
                {"underlying": "BBB", "on": "2026-04-01", "kind": "lockup_expiry"},
            ],
        },
        "events.supply_demand_shock": {
            "float_shares": 8e7,
            "average_daily_volume": 1.5e6,
            "index_weight_change": 0.0004,
            "indexed_assets": 1.2e13,
            "price": 150,
        },
        "events.historical_event_moves": {
            "past_moves": [0.04, -0.07, 0.02, -0.12, 0.05, 0.03, -0.02, 0.09],
            "implied_move": 0.08,
        },
        "process.override_analysis": {
            "decisions": [
                {"pnl": 50, "after_loss": None},
                {"pnl": -80, "overridden": True, "rule_pnl": 20, "after_loss": False},
                {"pnl": -40, "overridden": True, "rule_pnl": -10, "after_loss": True},
                {"pnl": 30, "after_loss": True},
                {"pnl": 60, "overridden": True, "rule_pnl": 40, "after_loss": False},
            ]
        },
        "process.decision_quality": {
            "decisions": [
                {"expected_value": 10, "outcome": -50, "grade": "bad"},
                {"expected_value": -5, "outcome": 80, "grade": "good"},
                {"expected_value": 12, "outcome": 30, "grade": "good"},
                {"expected_value": -8, "outcome": -20},
            ]
        },
        "process.cost_drag": {
            "periods": [
                {"gross_pnl": 1200, "costs": 200, "trades": 20},
                {"gross_pnl": 900, "costs": 260, "trades": 26},
                {"gross_pnl": 700, "costs": 450, "trades": 45},
                {"gross_pnl": 800, "costs": 520, "trades": 52},
            ]
        },
        "behavior.disposition_effect": {
            "realized_gains": 120,
            "paper_gains": 280,
            "realized_losses": 60,
            "paper_losses": 340,
        },
        "behavior.prospect_value": {
            "outcomes": [{"value": 100, "probability": 0.5}, {"value": -100, "probability": 0.5}]
        },
        "behavior.risk_after_outcomes": {
            "trades": [
                {"risk": 100, "pnl": 50},
                {"risk": 150, "pnl": -80},
                {"risk": 200, "pnl": -60},
                {"risk": 250, "pnl": 120},
                {"risk": 120, "pnl": 30},
            ],
            "equity_start": 10_000,
        },
        "behavior.anchor_scan": {
            "levels": [
                {"level": 100.0, "entry_price": 97.3},
                {"level": 52.37, "entry_price": 52.4},
                {"level": 74.9, "reference_high": 75.0},
            ]
        },
        "game.bimatrix_2x2": {
            "row_payoffs": [[3, 0], [5, 1]],
            "col_payoffs": [[3, 5], [0, 1]],
            "row_labels": ["cooperate", "defect"],
            "col_labels": ["cooperate", "defect"],
        },
    }
)

# Wave 3: fundamentals, valuation, flows, sectors and currency (kept in their own module).
from calc_examples_wave3_equities import EXAMPLES as _WAVE3_EQUITIES  # noqa: E402

EXAMPLES.update(_WAVE3_EQUITIES)

# Wave 3: broker and tax, other markets, operations and UI (kept in their own module).
from calc_examples_wave3_ops import EXAMPLES as _WAVE3_OPS  # noqa: E402

EXAMPLES.update(_WAVE3_OPS)
