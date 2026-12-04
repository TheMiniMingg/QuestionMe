"""Wave 2 packs: where thresholds and calc-fed facts come from (docs/audits/packs-wave2.md).

Every trigger says where its numbers come from, and facts a check's own calculation outputs
are named exactly as the calculation names them, so the review takes them from the tested
calculation instead of asking a model to read them out of evidence text.
"""

from __future__ import annotations

import re

import pytest

from questionme.calc import functions_for
from questionme.calc._framework import all_calcs
from questionme.packs.loader import DESIGN_CHOICE, Check, Pack, builtin_pack_dirs, load_packs

PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}
WAVE2 = sorted(p.id for p in PACKS.values() if p.wave == 2)
OUTPUT_FIELDS = {
    c.name: set(c.output_model.model_fields) | set(c.output_model.model_computed_fields)
    for c in all_calcs()
}

#: Facts the market and engineering checks read straight from one of their own calculations.
#: (The fixed income, macro, policy and regime packs have theirs in
#: test_wave2_fixed_income_macro.py.)
CALC_FACTS = {
    "FIN-AI-012": ["n", "expected_calibration_error"],
    "FIN-EE-001": ["events_before_exit", "unacknowledged_events"],
    "FIN-EE-002": ["unconfirmed_events_relied_on"],
    "FIN-EE-003": ["implied_to_historical_ratio", "n"],
    "FIN-EE-005": ["days_of_volume"],
    "FIN-EE-006": ["shock_share_of_float"],
    "FIN-GB-002": ["days_to_cover"],
    "FIN-GB-003": ["realizations_counted", "disposition_z"],
    "FIN-GB-004": ["levels_total", "share_at_entry"],
    "FIN-GB-006": ["trades_in_drawdown", "risk_ratio_in_drawdown"],
    "FIN-GB-008": ["risk_ratio_after_gains"],
    "FIN-GB-009": ["share_at_round_numbers", "expected_share_by_chance"],
    "FIN-ML-007": ["expected_calibration_error", "n"],
    "FIN-OF-001": ["share_classified"],
    "FIN-OF-002": ["could_all_be_closing"],
    "FIN-OP-001": ["overrides_total", "override_rate_ratio", "overrides_only_after_losses"],
    "FIN-OP-002": ["overrides_total", "overrides_with_counterfactual"],
    "FIN-OP-003": ["overrides_with_counterfactual", "value_added_upper"],
    "FIN-OP-004": ["reviews_disagreeing", "reviews_following_outcome_share"],
    "FIN-OP-008": ["n_needed"],
    "FIN-OP-009": ["turnover_change_ratio", "cost_share_of_gross"],
    "FIN-OP-011": ["n", "base_rate", "upper"],
    "FIN-PR-001": ["same_bet_underlyings", "largest_underlying_share"],
    "FIN-PR-002": ["book_decay_share_per_day"],
    "FIN-PR-003": ["decay_vs_target"],
    "FIN-PR-005": ["max_drawdown"],
    "FIN-PR-007": ["worst_pnl"],
    "FIN-PR-008": ["max_risk_share", "capital_share_of_max_risk"],
    "FIN-PR-009": ["max_days_to_exit"],
    "FIN-PR-010": ["gross_exposure_multiple", "beta_adjusted_net_share"],
    "FIN-PR-011": ["opposite_bet_underlyings"],
}


def _checks() -> dict[str, Check]:
    return {c.id: c for pid in WAVE2 for c in PACKS[pid].checks()}


def test_wave2_is_the_fifteen_audited_packs() -> None:
    assert len(WAVE2) == 15


@pytest.mark.parametrize("pid", WAVE2)
def test_every_trigger_says_where_its_thresholds_come_from(pid: str) -> None:
    pack: Pack = PACKS[pid]
    for check in pack.checks():
        basis = check.trigger_basis
        assert basis, f"{check.id} has no trigger basis"
        assert basis.startswith(DESIGN_CHOICE) or check.basis_citations, check.id


NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?:e-?\d+)?(?![\w.])")


@pytest.mark.parametrize("pid", WAVE2)
def test_every_trigger_number_appears_in_its_basis(pid: str) -> None:
    """Each number in a trigger (other than 0 and 1) is written in its basis as it is in the
    trigger, so a reader can match each threshold to its reason (the wave 1 rule)."""
    for check in PACKS[pid].checks():
        unexplained = [
            n
            for n in NUMBER.findall(check.trigger.source)
            if n not in {"0", "1"} and n not in check.trigger_basis
        ]
        assert unexplained == [], f"{check.id}: thresholds {unexplained} are not in its basis"


@pytest.mark.parametrize("pid", WAVE2)
def test_basis_citations_are_listed_on_the_check(pid: str) -> None:
    for check in PACKS[pid].checks():
        assert check.basis_citations <= set(check.sources), check.id


def test_calc_facts_come_from_the_checks_own_calculations() -> None:
    checks = _checks()
    for cid, facts in CALC_FACTS.items():
        check = checks[cid]
        needed = {f.name for f in check.context_needed}
        fields = set().union(
            *(OUTPUT_FIELDS[fn] for cap in check.calcs for fn in functions_for(cap))
        )
        for fact in facts:
            assert fact in needed, f"{cid} does not ask for {fact}"
            assert fact in fields, f"{cid}: no calculation it names outputs {fact}"
