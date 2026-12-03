"""Wave 3 equity packs: coverage, exams and generator robustness.

The general pack contract (format, citations, fixtures) is in test_pack_content.py and the
exam contract in tests/exams. These tests pin what this slice must ship.
"""

from __future__ import annotations

from pathlib import Path

import pytest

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
