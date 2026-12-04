"""Wave 3 equity packs: coverage, exams and generator robustness.

The general pack contract (format, citations, fixtures) is in test_pack_content.py and the
exam contract in tests/exams. These tests pin what this slice must ship.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from questionme.calc import all_calcs
from questionme.calc.capabilities import functions_for
from questionme.exams import build_exam, grade_answer
from questionme.packs.loader import builtin_pack_dirs, load_packs
from questionme.schemas.common import DOMAIN_INFO

PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}

EQUITY_PACKS = {
    "fundamentals": (12, "FIN-FA"),
    "valuation": (13, "FIN-VA"),
    "flows_sentiment": (14, "FIN-FS"),
    "sector_industry": (16, "FIN-SI"),
    "international_currency": (18, "FIN-IC"),
}
ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "packs-wave3-equities.md"


@pytest.mark.parametrize("pid", sorted(EQUITY_PACKS))
def test_pack_covers_its_domain(pid: str) -> None:
    number, prefix = EQUITY_PACKS[pid]
    p = PACKS[pid]
    assert p.wave == 3
    assert p.check_prefix == prefix
    assert DOMAIN_INFO[p.domain].number == number
    assert DOMAIN_INFO[p.domain].title == p.name
    assert any(
        f"`{pid}@" in line and f"| {number} |" in line for line in DOCS.read_text().splitlines()
    )
    assert len(p.checks()) >= 8
    assert all(c.id.startswith(prefix + "-") for c in p.checks())
    assert all(c.calcs for c in p.checks()), "every check names a calculation"


@pytest.mark.parametrize("pid", sorted(EQUITY_PACKS))
def test_exam_has_planted_flaws_and_calc_keys(pid: str) -> None:
    spec = PACKS[pid].exam_spec
    assert any(f.planted_flaw for f in spec.families)
    assert all(f.answer_check.startswith("calc:") for f in spec.families)


@pytest.mark.parametrize("pid", sorted(EQUITY_PACKS))
def test_generators_hold_up_across_seeds(pid: str) -> None:
    """Thirty seeds per pack: every family generates, keys grade correct, and the items
    differ between seeds (generated fresh, not fixed)."""
    p = PACKS[pid]
    exam = build_exam(p)
    assert exam is not None
    n = len(p.exam_spec.families)
    seen: dict[str, set[str]] = {}
    for seed in range(30):
        for item in exam.generate(seed, n):
            key = {k: v["value"] for k, v in item.expected.items()}
            assert grade_answer(item, key).correct, (seed, item.id)
            seen.setdefault(item.family, set()).add(item.prompt)
    assert set(seen) == {f.id for f in p.exam_spec.families}
    assert all(len(prompts) > 10 for prompts in seen.values()), "items vary between seeds"


def test_no_pack_names_a_private_system() -> None:
    banned = ("mingstreet", "webull", "lilsean", "stonks")
    src = ROOT / "src" / "questionme"
    files = [f for pid in EQUITY_PACKS for f in (src / "packs" / pid).rglob("*") if f.is_file()]
    files += [src / "exams" / "generators" / f"{pid}.py" for pid in EQUITY_PACKS]
    files.append(src / "calc" / "equities.py")
    for f in files:
        text = f.read_text(encoding="utf-8").lower()
        for word in banned:
            assert word not in text, f"{f} mentions {word!r}"


# Facts each check takes straight from its own calculations. The review loop reads a fact
# from a calculation only when a top-level output has exactly the fact's name; any other
# name makes the model pull the number out of truncated evidence text.
CALC_FACTS = {
    "FIN-FA-001": ["sbc_share_of_fcf", "net_dilution_per_year"],
    "FIN-FA-002": ["buyback_share_of_fcf", "share_count_change", "buyback_total", "sbc_total"],
    "FIN-FA-003": ["gap_share_total"],
    "FIN-FA-004": ["recurring_category_count", "recurring_adjustment_share"],
    "FIN-FA-005": ["latest_accruals_ratio", "latest_cash_conversion"],
    "FIN-FA-006": ["receivables_minus_revenue_growth", "inventory_minus_cogs_growth"],
    "FIN-FA-007": ["reported_growth", "organic_growth", "organic_share_of_growth"],
    "FIN-FA-008": ["m_score"],
    "FIN-FA-009": ["average_burn", "months_of_runway"],
    "FIN-VA-001": ["terminal_share"],
    "FIN-VA-011": ["growth_paid_for"],
    "FIN-VA-003": ["change_rate_up"],
    "FIN-VA-006": ["dilution_effect"],
    "FIN-VA-007": ["implied_growth"],
    "FIN-VA-009": ["book_minus_market"],
    "FIN-FS-001": ["recent_to_longrun_vol", "days_of_volume"],
    "FIN-FS-002": ["net_signal", "nearest_flip_distance"],
    "FIN-FS-003": ["days_of_volume"],
    "FIN-FS-004": ["in_blackout"],
    "FIN-FS-005": ["days_of_volume"],
    "FIN-FS-006": ["used_before_published", "stale"],
    "FIN-FS-007": ["n_condition", "difference_lower"],
    "FIN-SI-001": ["top1_share", "above_threshold"],
    "FIN-SI-003": ["degree_of_operating_leverage"],
    "FIN-SI-004": ["percentile"],
    "FIN-SI-005": ["operating_income_change_share"],
    "FIN-SI-006": ["mean_overlap", "peers_below_threshold"],
    "FIN-SI-007": ["r_squared"],
    "FIN-SI-008": ["inventory_minus_cogs_growth"],
    "FIN-SI-009": ["operating_income_change"],
    "FIN-IC-001": ["currency_contribution"],
    "FIN-IC-002": ["hedge_return_annualized"],
    "FIN-IC-003": ["premium"],
    "FIN-IC-004": ["operating_income_change"],
    "FIN-IC-005": ["contract_revenue_share"],
    "FIN-IC-006": ["insiders_control", "control_wedge"],
    "FIN-IC-007": ["share_of_home_session_with_foreign_closed"],
    "FIN-IC-008": ["implied_foreign_depreciation"],
    "FIN-IC-009": ["share_of_yield_lost_after_credit"],
}
OUTPUT_FIELDS = {
    c.name: set(c.output_model.model_fields) | set(c.output_model.model_computed_fields)
    for c in all_calcs()
}


def test_calc_facts_come_from_the_checks_own_calculations() -> None:
    checks = {c.id: c for pid in EQUITY_PACKS for c in PACKS[pid].checks()}
    for cid, facts in CALC_FACTS.items():
        check = checks[cid]
        needed = {f.name for f in check.context_needed}
        fields = set().union(
            *(OUTPUT_FIELDS[fn] for cap in check.calcs for fn in functions_for(cap))
        )
        for fact in facts:
            assert fact in needed, f"{cid}: {fact} is not a fact the check asks for"
            assert fact in fields, f"{cid}: no calculation of the check outputs {fact}"
