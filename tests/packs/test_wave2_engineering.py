"""Wave 2 engineering, ML and modeling packs: coverage, wiring and calculation names."""

from __future__ import annotations

import pytest

from questionme.calc.capabilities import CAPABILITIES
from questionme.exams import build_exam
from questionme.packs.loader import Pack, load_packs
from questionme.schemas.common import DOMAIN_INFO

PACKS = {p.id: p for p in load_packs()}

# Roadmap v3 wave 2 engineering slice: system design (21), software engineering and
# security (22), AI and LLM engineering (23), data engineering (25), machine learning and
# data science (28), and modeling, model risk and computational methods (29).
SLICE = {
    "system_design": (21, "FIN-SD"),
    "software_security": (22, "FIN-SW"),
    "ai_llm_engineering": (23, "FIN-AI"),
    "data_engineering": (25, "FIN-DE"),
    "ml_data_science": (28, "FIN-ML"),
    "modeling_model_risk": (29, "FIN-MO"),
}
SLICE_PACKS = [PACKS[pid] for pid in SLICE]


def test_slice_covers_its_roadmap_domains() -> None:
    assert {p.domain_number for p in SLICE_PACKS} == {n for n, _ in SLICE.values()}
    for p in SLICE_PACKS:
        assert p.wave == 2 == DOMAIN_INFO[p.domain].wave


@pytest.mark.parametrize("pack", SLICE_PACKS, ids=lambda p: p.id)
def test_prefix_and_size(pack: Pack) -> None:
    _, prefix = SLICE[pack.id]
    assert pack.check_prefix == prefix
    assert len(pack.checks()) >= 10
    assert len(pack.exam_spec.families) >= 5


@pytest.mark.parametrize("pack", SLICE_PACKS, ids=lambda p: p.id)
def test_named_calculations_exist(pack: Pack) -> None:
    """Checks and exams name capabilities the calculation registry provides."""
    for c in pack.checks():
        for cap in c.calcs:
            assert cap in CAPABILITIES, f"{c.id} names unknown capability {cap!r}"
    for f in pack.exam_spec.families:
        if f.answer_check.startswith("calc:"):
            cap = f.answer_check.removeprefix("calc:")
            assert cap in CAPABILITIES, f"{f.id} names unknown capability {cap!r}"


@pytest.mark.parametrize("pack", SLICE_PACKS, ids=lambda p: p.id)
def test_exam_items_vary_by_seed(pack: Pack) -> None:
    """Fresh numbers every run: two seeds give different prompts for every family."""
    exam = build_exam(pack)
    assert exam is not None
    n = len(pack.exam_spec.families)
    a = {i.family: i.prompt for i in exam.generate(1, n)}
    b = {i.family: i.prompt for i in exam.generate(2, n)}
    assert all(a[f] != b[f] for f in a), [f for f in a if a[f] == b[f]]


@pytest.mark.parametrize("pack", SLICE_PACKS, ids=lambda p: p.id)
def test_every_check_has_a_tool_fact(pack: Pack) -> None:
    """The tools establish at least one fact of every check before anything is asked."""
    for c in pack.checks():
        assert any(f.source == "tool" for f in c.context_needed), c.id
