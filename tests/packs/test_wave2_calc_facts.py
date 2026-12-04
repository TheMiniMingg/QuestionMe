"""Wave 2 packs: facts read straight from a calculation's output match its field names.

The review loop fills a check's fact from any calculation result whose top-level output key
has the same name (``_facts_from_calcs``), so a fact meant to come from a calculation must
be named exactly as the calculation names it, and the check must list that calculation.
A fact renamed on one side and not the other would silently stop being filled, and the
check would end in "insufficient context" every time. The calculation's meaning also wins
over the fact's description, so each pairing below was read against the calculation's
docstring in the wave 2 pack audit (docs/audits/packs-wave2.md, pass 4).
"""

from __future__ import annotations

from questionme.calc import functions_for
from questionme.calc._framework import all_calcs
from questionme.packs.loader import builtin_pack_dirs, load_packs

WAVE2 = (
    "portfolio_risk",
    "own_process",
    "earnings_events",
    "options_flow",
    "fixed_income",
    "macro",
    "game_theory_behavior",
    "politics_policy",
    "market_regimes",
    "software_security",
    "ai_llm_engineering",
    "data_engineering",
    "system_design",
    "ml_data_science",
    "modeling_model_risk",
)
PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}
OUTPUT_FIELDS = {
    c.name: set(c.output_model.model_fields) | set(c.output_model.model_computed_fields)
    for c in all_calcs()
}

#: Facts these checks read straight from one of their own calculations' outputs.
CALC_FACTS = {
    "FIN-PR-001": ["same_bet_underlyings", "largest_underlying_share"],
    "FIN-PR-002": ["book_decay_share_per_day"],
    "FIN-PR-003": ["decay_vs_target"],
    "FIN-PR-005": ["max_drawdown"],
    "FIN-PR-007": ["worst_pnl"],
    "FIN-PR-008": ["max_risk_share", "capital_share_of_max_risk"],
    "FIN-PR-009": ["max_days_to_exit"],
    "FIN-PR-010": ["gross_exposure_multiple", "beta_adjusted_net_share"],
    "FIN-PR-011": ["opposite_bet_underlyings"],
    "FIN-OP-001": ["overrides_total", "override_rate_ratio", "overrides_only_after_losses"],
    "FIN-OP-002": ["overrides_total", "overrides_with_counterfactual"],
    "FIN-OP-003": ["overrides_with_counterfactual", "value_added_upper"],
    "FIN-OP-004": ["reviews_disagreeing", "reviews_following_outcome_share"],
    "FIN-OP-008": ["n_needed"],
    "FIN-OP-009": ["turnover_change_ratio", "cost_share_of_gross"],
    "FIN-OP-011": ["n", "base_rate", "upper"],
    "FIN-EE-001": ["events_before_exit", "unacknowledged_events"],
    "FIN-EE-002": ["unconfirmed_events_relied_on"],
    "FIN-EE-003": ["implied_to_historical_ratio", "n"],
    "FIN-EE-005": ["days_of_volume"],
    "FIN-EE-006": ["shock_share_of_float"],
    "FIN-OF-001": ["share_classified"],
    "FIN-OF-002": ["could_all_be_closing"],
    "FIN-FI-001": ["worst_twist_loss_share"],
    "FIN-FI-002": ["has_embedded_option", "effective_convexity"],
    "FIN-FI-003": ["implied_to_historical_ratio"],
    "FIN-FI-005": ["debt_due_24m", "liquidity_sources_24m"],
    "FIN-FI-006": ["coupon_gap_bp", "coverage_after_refinancing"],
    "FIN-FI-007": ["ebitda_decline_to_breach", "stress_ebitda_decline"],
    "FIN-FI-008": ["pledged_share_of_float", "days_of_volume_to_sell"],
    "FIN-FI-009": ["distance_to_default"],
    "FIN-FI-010": ["value_error_share"],
    "FIN-FI-011": ["breakeven_yield_rise_bp", "yield_move_1sd_bp"],
    "FIN-FI-014": ["implied_rating_gap_notches"],
    "FIN-FI-015": ["recovery_assumed", "historical_recovery_for_seniority", "loss_change_share"],
    "FIN-MA-001": ["sign_change_share"],
    "FIN-MA-002": ["standardized_surprise"],
    "FIN-MA-003": ["headline_surprise", "net_prior_revision"],
    "FIN-MA-004": ["reserve_change_share"],
    "FIN-MA-006": ["view_vs_market_bp"],
    "FIN-MA-007": ["base_effect_share"],
    "FIN-MA-008": ["seasonal_share_of_change"],
    "FIN-MA-009": ["inflation"],
    "FIN-MA-012": ["prescription_range_bp"],
    "FIN-GB-002": ["days_to_cover"],
    "FIN-GB-003": ["realizations_counted", "disposition_z"],
    "FIN-GB-004": ["levels_total", "share_at_entry"],
    "FIN-GB-006": ["trades_in_drawdown", "risk_ratio_in_drawdown"],
    "FIN-GB-008": ["risk_ratio_after_gains"],
    "FIN-GB-009": ["share_at_round_numbers", "expected_share_by_chance"],
    "FIN-PP-001": ["policy_exposed_revenue_share"],
    "FIN-PP-002": ["outcome_probability", "loss_if_wrong_share"],
    "FIN-PP-004": ["pre_announcement_move_share", "post_entry_abnormal_return"],
    "FIN-PP-005": ["affected_import_share_of_cogs", "tariff_rate"],
    "FIN-PP-007": ["implied_completion_probability"],
    "FIN-MR-001": ["regimes_in_sample"],
    "FIN-MR-002": ["top_regime_pnl_share"],
    "FIN-MR-003": ["max_rolling_correlation"],
    "FIN-MR-004": ["days_to_exit_stressed"],
    "FIN-MR-005": ["recent_to_longrun_vol"],
    "FIN-MR-006": ["break_p_value", "sup_f_p_value"],
    "FIN-MR-007": ["label_disagreement_share"],
    "FIN-MR-009": ["post_publication_edge_ratio"],
    "FIN-MR-011": ["worst_gap_through_stop"],
    "FIN-AI-012": ["n", "expected_calibration_error"],
    "FIN-ML-007": ["expected_calibration_error", "n"],
}


def _checks() -> dict:
    return {c.id: c for pid in WAVE2 for c in PACKS[pid].checks()}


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
