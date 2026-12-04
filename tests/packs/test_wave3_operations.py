"""Wave 3 operations packs: coverage, exams and generator robustness.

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

OPS_PACKS = {
    "broker_account_tax": (19, "FIN-TX"),
    "other_markets": (20, "FIN-OM"),
    "infra_operations_cost": (24, "FIN-IO"),
    "ui_quality_of_life": (26, "FIN-UI"),
}
ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "packs-wave3-operations.md"


@pytest.mark.parametrize("pid", sorted(OPS_PACKS))
def test_pack_covers_its_domain(pid: str) -> None:
    number, prefix = OPS_PACKS[pid]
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


@pytest.mark.parametrize("pid", sorted(OPS_PACKS))
def test_exam_has_planted_flaws_and_calc_keys(pid: str) -> None:
    spec = PACKS[pid].exam_spec
    assert any(f.planted_flaw for f in spec.families)
    assert all(f.answer_check.startswith("calc:") for f in spec.families)


@pytest.mark.parametrize("pid", sorted(OPS_PACKS))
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
    files = [f for pid in OPS_PACKS for f in (src / "packs" / pid).rglob("*") if f.is_file()]
    files += [src / "exams" / "generators" / f"{pid}.py" for pid in OPS_PACKS]
    files.append(src / "calc" / "operations.py")
    for f in files:
        text = f.read_text(encoding="utf-8").lower()
        for word in banned:
            assert word not in text, f"{f} mentions {word!r}"


# Facts each check takes straight from its own calculations. The review loop reads a fact
# from a calculation only when a top-level output has exactly the fact's name; any other
# name makes the model pull the number out of truncated evidence text.
CALC_FACTS = {
    "FIN-TX-001": ["disallowed_share"],
    "FIN-TX-002": ["days_to_long_term", "breakeven_gain_drop_share"],
    "FIN-TX-003": ["tax_saved_vs_fifo", "sale_tax_fifo"],
    "FIN-TX-005": ["difference"],
    "FIN-TX-006": ["drop_to_call"],
    "FIN-TX-007": ["max_in_five_days"],
    "FIN-TX-008": ["violations_in_last_12_months"],
    "FIN-TX-009": ["coverage"],
    "FIN-TX-010": ["total_requirement"],
    "FIN-OM-002": ["house_edge"],
    "FIN-OM-003": ["pearson"],
    "FIN-OM-004": ["annualized_return"],
    "FIN-OM-005": ["mean_clv", "n"],
    "FIN-OM-006": ["observed_lower", "breakeven_win_rate"],
    "FIN-OM-007": ["full_kelly"],
    "FIN-OM-008": ["annualized_cost_to_side"],
    "FIN-OM-009": ["touch_probability"],
    "FIN-IO-001": ["runs_before_data_ready"],
    "FIN-IO-002": ["runs_on_closed_days"],
    "FIN-IO-003": ["missed_runs"],
    "FIN-IO-004": ["duplicate_runs", "idempotent"],
    "FIN-IO-005": ["month_over_budget_or_beyond", "months_projected"],
    "FIN-IO-006": ["minute_utilization", "day_utilization"],
    "FIN-IO-007": ["worst_case_multiplier"],
    "FIN-IO-008": ["availability"],
    "FIN-IO-009": ["p95"],
    "FIN-IO-010": ["expired", "expiring_soon", "overdue_renewals"],
    "FIN-UI-001": ["lie_factor"],
    "FIN-UI-002": ["max_excess_decimals"],
    "FIN-UI-004": ["ratio"],
    "FIN-UI-005": ["labels_in_collisions"],
    "FIN-UI-007": ["relative_change"],
    "FIN-UI-008": ["off_by"],
    "FIN-UI-009": ["data_age_minutes"],
}
OUTPUT_FIELDS = {
    c.name: set(c.output_model.model_fields) | set(c.output_model.model_computed_fields)
    for c in all_calcs()
}


def test_calc_facts_come_from_the_checks_own_calculations() -> None:
    checks = {c.id: c for pid in OPS_PACKS for c in PACKS[pid].checks()}
    for cid, facts in CALC_FACTS.items():
        check = checks[cid]
        needed = {f.name for f in check.context_needed}
        fields = set().union(
            *(OUTPUT_FIELDS[fn] for cap in check.calcs for fn in functions_for(cap))
        )
        for fact in facts:
            assert fact in needed, f"{cid}: {fact} is not a fact the check asks for"
            assert fact in fields, f"{cid}: no calculation of the check outputs {fact}"
