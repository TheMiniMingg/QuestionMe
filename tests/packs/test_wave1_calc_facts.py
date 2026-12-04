"""Wave 1 packs: facts read straight from a calculation's output match its field names.

The review loop fills a check's fact from any calculation result whose top-level output key
has the same name (``_facts_from_calcs``), so a fact meant to come from a calculation must
be named exactly as the calculation names it, and the check must list that calculation.
A fact renamed on one side and not the other would silently stop being filled, and the
check would end in "insufficient context" every time.
"""

from __future__ import annotations

from questionme.calc import functions_for
from questionme.calc._framework import all_calcs
from questionme.packs.loader import builtin_pack_dirs, load_packs

WAVE1 = (
    "core_reasoning",
    "probability",
    "derivatives",
    "backtesting",
    "data_integrity",
    "execution",
    "math_numerical",
)
PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}
OUTPUT_FIELDS = {
    c.name: set(c.output_model.model_fields) | set(c.output_model.model_computed_fields)
    for c in all_calcs()
}

#: Facts these checks read straight from one of their own calculations' outputs.
CALC_FACTS = {
    "FIN-PS-001": ["hypotheses_tested"],
    "FIN-PS-002": ["interval_includes_breakeven"],
    "FIN-PS-004": ["variants_tried"],
    "FIN-PS-005": ["excess_kurtosis", "skewness"],
    "FIN-PS-006": ["resolved_forecasts"],
    "FIN-PS-008": ["edge_lower_bound"],
    "FIN-PS-009": ["mean_value", "median_value", "top_share_of_total"],
    "FIN-PS-010": ["lie_factor"],
    "FIN-PS-011": ["subgroups_checked", "subgroups_reversed"],
    "FIN-PS-012": ["residual_adf_pvalue", "r_squared"],
    "FIN-PS-013": ["coint_pvalue_recent", "half_life_days"],
    "FIN-PS-014": ["arch_lm_pvalue", "recent_to_longrun_vol"],
    "FIN-PS-015": ["naive_tstat", "robust_tstat", "ljung_box_pvalue", "breusch_pagan_pvalue"],
    "FIN-PS-016": ["events", "predictors"],
    "FIN-PS-017": ["prior_share_of_posterior", "decision_flips_with_weak_prior"],
    "FIN-PS-018": ["p_value", "effect_per_trade", "cost_per_trade"],
    "FIN-PS-019": ["min_transitions_observed", "transition_ci_width"],
    "FIN-PS-020": ["es_to_var_ratio"],
    "FIN-PS-021": ["exceedances", "expected_exceedances", "kupiec_pvalue"],
    "FIN-PS-022": ["full_sample_corr", "stress_corr"],
    "FIN-PS-023": ["tail_observations", "tail_estimate_ci_ratio"],
    "FIN-PS-024": [
        "expected_value",
        "expected_log_growth",
        "wipes_out_capital",
        "prob_breach_loss_limit",
    ],
    "FIN-PS-025": ["size_up_after_loss", "max_loss_streak_cost"],
    "FIN-DV-001": ["any_exercise_optimal"],
    "FIN-DV-002": ["distance_in_expected_moves"],
    "FIN-DV-004": ["non_trading_days_in_hold"],
    "FIN-DV-007": ["net_short_gamma"],
    "FIN-DV-008": ["spread_pct_of_mid"],
    "FIN-DV-011": ["legs_or_embedded_options", "short_option_components"],
    "FIN-DV-012": ["return_correlation"],
    "FIN-DV-013": ["max_strike_offset_pct", "skew_iv_gap"],
    "FIN-DV-014": ["jumps_or_vol_clustering_found"],
    "FIN-BT-001": [
        "inputs_checked",
        "inputs_without_availability_time",
        "inputs_available_after_decision",
    ],
    "FIN-BT-003": ["model_priced_fill_share"],
    "FIN-BT-004": ["rule_versions_in_period"],
    "FIN-BT-009": ["alpha_t_stat"],
    "FIN-DI-001": ["data_age_minutes"],
    "FIN-DI-002": ["missing_rate"],
    "FIN-DI-006": ["duplicate_key_rate", "ingest_idempotent"],
    "FIN-DI-007": ["series_revised"],
    "FIN-DI-009": ["carried_value_share"],
    "FIN-DI-010": ["outliers_found"],
    "FIN-DI-011": ["unit_mismatches_found"],
    "FIN-EX-001": ["median_spread_pct_of_mid"],
    "FIN-EX-004": ["opening_vs_rest_ratio"],
    "FIN-EX-008": ["signals_in_record", "signals_never_filled"],
    "FIN-EX-011": ["quote_to_order_seconds"],
    "FIN-MN-001": ["min_eigenvalue"],
    "FIN-MN-002": ["n_assets", "n_observations", "condition_number"],
    "FIN-MN-003": ["weight_change_under_noise"],
    "FIN-MN-004": ["converged", "max_constraint_violation", "objective_spread_across_starts"],
    "FIN-MN-005": ["mc_estimate", "mc_standard_error", "decision_threshold"],
    "FIN-MN-006": ["price_change_on_doubling", "tolerance", "explicit_scheme_unstable"],
    "FIN-MN-007": ["greek_bump_spread", "same_random_numbers"],
    "FIN-MN-008": ["float_equality_comparisons", "reconciliation_error_cents"],
    "FIN-MN-009": ["inputs_outside_bounds", "nonconverged_returned"],
    "FIN-MN-010": ["points_outside_range", "fit_overshoot"],
    "FIN-MN-011": ["quoted_convention", "formula_convention", "value_gap_bps"],
    "FIN-MN-012": ["approximation_error_share"],
    "FIN-MN-013": ["density_integral", "min_density_ratio"],
}


def _checks() -> dict:
    return {c.id: c for pid in WAVE1 for c in PACKS[pid].checks()}


def _fields(check) -> set[str]:
    return set().union(
        set(), *(OUTPUT_FIELDS[fn] for cap in check.calcs for fn in functions_for(cap))
    )


def test_calc_facts_come_from_the_checks_own_calculations() -> None:
    checks = _checks()
    for cid, facts in CALC_FACTS.items():
        check = checks[cid]
        needed = {f.name for f in check.context_needed}
        fields = _fields(check)
        for fact in facts:
            assert fact in needed, f"{cid} does not ask for {fact}"
            assert fact in fields, f"{cid}: no calculation it names outputs {fact}"


def test_every_calc_filled_fact_is_listed() -> None:
    """A new fact that a named calculation fills must be listed here, so a later rename on
    either side is caught by the test above."""
    found = {}
    for cid, check in _checks().items():
        fields = _fields(check)
        hit = [f.name for f in check.context_needed if f.name in fields]
        if hit:
            found[cid] = hit
    assert found == CALC_FACTS
