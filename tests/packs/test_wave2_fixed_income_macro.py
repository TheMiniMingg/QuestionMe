"""Wave 2 fixed income, macro, policy and regimes packs: shape, calc-fed facts and docs."""

from __future__ import annotations

from pathlib import Path

import pytest

from questionme.calc import functions_for
from questionme.calc._framework import all_calcs
from questionme.packs.loader import Pack, builtin_pack_dirs, load_packs

ROOT = Path(__file__).resolve().parents[2]
PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}
EXPECTED = {
    "fixed_income": ("FIN-FI", 15, 11),
    "macro": ("FIN-MA", 13, 9),
    "politics_policy": ("FIN-PP", 12, 5),
    "market_regimes": ("FIN-MR", 11, 6),
}
OUTPUT_FIELDS = {
    c.name: set(c.output_model.model_fields) | set(c.output_model.model_computed_fields)
    for c in all_calcs()
}

#: Facts these checks read straight from one of their own calculations' outputs. The review
#: loop takes top-level output keys as facts, so the names must match exactly.
CALC_FACTS = {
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
    "FIN-MA-004": ["reserve_change_share"],
    "FIN-MA-006": ["view_vs_market_bp"],
    "FIN-MA-007": ["base_effect_share"],
    "FIN-MA-008": ["seasonal_share_of_change"],
    "FIN-MA-009": ["inflation"],
    "FIN-MA-012": ["prescription_range_bp"],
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
}


def _pack(pid: str) -> Pack:
    assert pid in PACKS, f"pack {pid} did not load"
    return PACKS[pid]


@pytest.mark.parametrize("pid", sorted(EXPECTED))
def test_pack_shape(pid: str) -> None:
    prefix, n_checks, n_families = EXPECTED[pid]
    pack = _pack(pid)
    assert pack.wave == 2
    assert pack.check_prefix == prefix
    assert len(pack.checks()) == n_checks
    assert len(pack.exam_spec.families) == n_families
    assert all(c.id.startswith(prefix + "-") for c in pack.checks())


def test_calc_facts_come_from_the_checks_own_calculations() -> None:
    checks = {c.id: c for pid in EXPECTED for c in _pack(pid).checks()}
    for cid, facts in CALC_FACTS.items():
        check = checks[cid]
        needed = {f.name for f in check.context_needed}
        fields = set().union(
            *(OUTPUT_FIELDS[fn] for cap in check.calcs for fn in functions_for(cap))
        )
        for fact in facts:
            assert fact in needed, f"{cid} does not ask for {fact}"
            assert fact in fields, f"{cid}: no calculation it names outputs {fact}"


def test_docs_list_every_check_and_family() -> None:
    doc = (ROOT / "docs" / "packs-wave2-fixed-income-macro.md").read_text()
    for pid in EXPECTED:
        pack = _pack(pid)
        for check in pack.checks():
            assert f"| {check.id} |" in doc, check.id
        for fam in pack.exam_spec.families:
            assert f"| {fam.id} |" in doc, fam.id
    assert "packs-wave2-fixed-income-macro.md" in (ROOT / "docs" / "packs.md").read_text()
