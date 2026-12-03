"""Every calculation is registered, documented, mapped to a capability and runs on an example."""

from __future__ import annotations

import json

import pytest

from calc_examples import EXAMPLES
from questionme.calc import CAPABILITIES, describe, functions_for, registry
from questionme.calc._framework import CalcError, CalcInput, CalcOutput, calc
from questionme.sandbox.base import CALC_NAME_PATTERN, CalcFunction

REG = registry(plugins=False)

#: Every capability the wave 1 packs name (docs/packs.md on the W7 branch, 132 names). Kept
#: here so a missing calculation fails loudly even before the packs land on main.
WAVE1_CAPABILITIES = (
    "adf_test",
    "arch_lm_test",
    "assignment_scenario",
    "availability_timing_test",
    "bad_tick_scan",
    "bayes_posterior",
    "bayesian_update",
    "binomial_american",
    "black_scholes",
    "block_bootstrap",
    "bond_risk",
    "book_walk_cost",
    "breakeven_win_rate",
    "brier_score",
    "calendar_replay",
    "calibration_table",
    "carried_value_scan",
    "clt_approximation_error",
    "conditional_vs_base_rate",
    "contribution_breakdown",
    "correlation",
    "cost_sensitivity",
    "covariance_shrinkage",
    "cross_validation",
    "curve_bootstrap",
    "decimal_reconciliation",
    "deflated_sharpe_ratio",
    "density_integral",
    "distance_in_expected_moves",
    "dividend_schedule",
    "duplicate_scan",
    "edge_interval",
    "effect_size_interval",
    "effective_sample_size",
    "eigen_decomposition",
    "empirical_tail_frequency",
    "engle_granger_test",
    "evt_pot_fit",
    "ex_event_iv",
    "expected_move",
    "extrapolation_scan",
    "factor_regression",
    "fd_stability_check",
    "fill_gap",
    "fill_rule_sensitivity",
    "fill_source_breakdown",
    "filled_only_record",
    "finite_difference_greeks",
    "float_comparison_scan",
    "freshness_history",
    "gamblers_ruin",
    "garch_forecast",
    "greeks",
    "half_life",
    "halt_replay",
    "hedged_pnl_simulation",
    "hessian_analysis",
    "idempotence_test",
    "implementation_shortfall",
    "implied_density",
    "implied_event_move",
    "implied_volatility",
    "interpolation_overshoot",
    "intraday_spread_profile",
    "iv_bid_ask_range",
    "iv_by_strike",
    "jump_detection",
    "jump_diffusion_price",
    "jump_test",
    "kelly_fraction",
    "lie_factor",
    "log_growth",
    "logistic_fit",
    "markouts",
    "markov_chain_stats",
    "min_variance_hedge_ratio",
    "missing_rate",
    "model_vs_quote_gap",
    "moments",
    "monte_carlo_error",
    "multi_start_optimize",
    "multiple_testing_correction",
    "nearest_correlation",
    "newey_west_tstat",
    "no_arbitrage_bounds",
    "ols_regression",
    "optimizer_diagnostics",
    "option_price",
    "payoff_decomposition",
    "power_analysis",
    "price_improvement",
    "prior_sensitivity",
    "probability_of_backtest_overfitting",
    "purged_split_check",
    "qp_portfolio",
    "quote_staleness",
    "random_entry_baseline",
    "rate_conversion",
    "realised_cost",
    "realised_volatility",
    "rerun_with_missing_preserved",
    "resampled_weights",
    "residual_diagnostics",
    "results_by_version",
    "risk_neutral_probability",
    "ruin_probability",
    "scenario_grid",
    "scoring_rules",
    "sharpe_standard_error",
    "sizing_sequence_scan",
    "solver_audit",
    "spread_stats",
    "stratified_comparison",
    "stress_correlation",
    "stress_replay",
    "summary_statistics",
    "table_recompute",
    "tail_dependence",
    "taylor_vs_full_reval",
    "theta_projection",
    "time_to_expiry",
    "time_value",
    "tree_convergence",
    "unadjusted_filter_rerun",
    "unit_range_scan",
    "universe_rebuild",
    "var_backtest",
    "var_es",
    "vintage_comparison",
    "vol_clustering_test",
    "wilson_interval",
    "window_sensitivity",
)


def test_wave1_capabilities_all_provided() -> None:
    assert len(WAVE1_CAPABILITIES) == 132
    missing = [c for c in WAVE1_CAPABILITIES if c not in CAPABILITIES]
    assert missing == []


def test_every_capability_target_is_registered() -> None:
    for cap, fns in CAPABILITIES.items():
        assert fns, cap
        for fn in fns:
            assert fn in REG, f"{cap} -> {fn} is not registered"


def test_every_function_is_reachable_from_a_capability() -> None:
    targets = {fn for fns in CAPABILITIES.values() for fn in fns}
    assert set(REG.names()) - targets == set()


def test_functions_for_unknown_capability() -> None:
    with pytest.raises(KeyError):
        functions_for("no_such_capability")


def test_every_function_has_an_example() -> None:
    assert sorted(set(REG.names()) - set(EXAMPLES)) == []
    assert sorted(set(EXAMPLES) - set(REG.names())) == []


@pytest.mark.parametrize("name", sorted(EXAMPLES))
def test_example_runs_and_is_json_safe(name: str) -> None:
    fn = REG.get(name)
    assert isinstance(fn, CalcFunction)
    out = fn(EXAMPLES[name])
    assert isinstance(out, fn.output_model)
    payload = out.model_dump(mode="json")
    json.dumps(payload, allow_nan=False)
    assert isinstance(payload["warnings"], list)
    # deterministic: the same input gives the same output
    assert fn(EXAMPLES[name]).model_dump(mode="json") == payload


def test_describe_lists_schemas_and_summaries() -> None:
    items = describe()
    assert len(items) == len(REG.names())
    import re

    for item in items:
        assert re.match(CALC_NAME_PATTERN, item["name"])
        assert item["summary"], f"{item['name']} has no docstring summary"
        assert item["input_schema"]["type"] == "object"
        json.dumps(item)


def test_inputs_reject_unknown_fields_and_nan() -> None:
    fn = REG.get("options.black_scholes")
    good = dict(EXAMPLES["options.black_scholes"])
    with pytest.raises(ValueError, match="extra"):
        fn({**good, "surprise": 1})
    with pytest.raises(ValueError, match="finite"):
        fn({**good, "vol": float("nan")})


class _In(CalcInput):
    x: float


class _Out(CalcOutput):
    y: float | None


def test_decorator_rules() -> None:
    with pytest.raises(ValueError, match=r"area\.function"):
        calc("NoDot")

    @calc("testonly.half")
    def half(inputs: _In) -> _Out:
        """Half of x."""
        return _Out(y=inputs.x / 2)

    try:
        assert half({"x": 3}).y == 1.5
        with pytest.raises(ValueError, match="declared twice"):

            @calc("testonly.half")
            def again(inputs: _In) -> _Out:
                return _Out(y=None)

        @calc("testonly.bad_output")
        def bad(inputs: _In) -> _Out:
            """Returns a non-finite number through a loophole."""
            o = _Out(y=0.0)
            object.__setattr__(o, "y", float("inf"))
            return o

        with pytest.raises(CalcError, match="non-finite"):
            bad({"x": 1})
    finally:
        from questionme.calc import _framework

        _framework._ALL[:] = [c for c in _framework._ALL if not c.name.startswith("testonly.")]
