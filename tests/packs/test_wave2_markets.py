"""Wave 2 market packs: coverage, exams and generator robustness.

The general pack contract (format, citations, fixtures) is in test_pack_content.py and the
exam contract in tests/exams. These tests pin what the markets slice must ship.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from questionme.exams import build_exam, grade_answer
from questionme.packs.loader import Pack, builtin_pack_dirs, load_packs

PACKS = {p.id: p for p in load_packs(builtin_pack_dirs())}

MARKET_PACKS = {
    "portfolio_risk": (5, "FIN-PR"),
    "own_process": (6, "FIN-OP"),
    "earnings_events": (7, "FIN-EE"),
    "options_flow": (8, "FIN-OF"),
    "game_theory_behavior": (11, "FIN-GB"),
}
DOCS = Path(__file__).resolve().parents[2] / "docs" / "packs-wave2-markets.md"


def _pack(pid: str) -> Pack:
    return PACKS[pid]


@pytest.mark.parametrize("pid", sorted(MARKET_PACKS))
def test_market_pack_covers_its_domain(pid: str) -> None:
    from questionme.schemas.common import DOMAIN_INFO

    number, prefix = MARKET_PACKS[pid]
    p = _pack(pid)
    assert p.wave == 2
    assert p.check_prefix == prefix
    assert DOMAIN_INFO[p.domain].number == number
    assert DOMAIN_INFO[p.domain].title == p.name
    assert any(str(number) in line and f"`{pid}@" in line for line in DOCS.read_text().splitlines())
    assert len(p.checks()) >= 8
    assert all(c.id.startswith(prefix + "-") for c in p.checks())
    assert all(c.calcs for c in p.checks()), "every check names a calculation"


@pytest.mark.parametrize("pid", sorted(MARKET_PACKS))
def test_market_pack_exam_has_planted_flaws_and_calc_keys(pid: str) -> None:
    spec = _pack(pid).exam_spec
    assert any(f.planted_flaw for f in spec.families)
    assert all(f.answer_check.startswith("calc:") for f in spec.families)


@pytest.mark.parametrize("pid", sorted(MARKET_PACKS))
def test_market_generators_hold_up_across_seeds(pid: str) -> None:
    """Thirty seeds per pack: every family generates, keys grade correct, and the
    data differ between seeds (items are generated fresh, not fixed)."""
    p = _pack(pid)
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


def test_no_market_pack_names_a_private_system() -> None:
    banned = ("mingstreet", "webull", "lilsean", "stonks")
    root = Path(__file__).resolve().parents[2] / "src" / "questionme"
    files = [f for pid in MARKET_PACKS for f in (root / "packs" / pid).rglob("*") if f.is_file()]
    files += [root / "exams" / "generators" / f"{pid}.py" for pid in MARKET_PACKS]
    files.append(root / "calc" / "markets.py")
    for f in files:
        text = f.read_text(encoding="utf-8").lower()
        for word in banned:
            assert word not in text, f"{f} mentions {word!r}"
