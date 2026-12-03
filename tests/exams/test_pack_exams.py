"""Every shipped pack whose families all have generators gets a working exam.

Wave 2 and later packs must ship a generator for every family. For each exam: items come
out for two seeds and cover every family, each item's computed key grades as correct,
and an empty answer grades as wrong.
"""

from __future__ import annotations

import pytest

from questionme.calc.capabilities import CAPABILITIES
from questionme.exams import build_exam, grade_answer, missing_generators
from questionme.exams.framework import registered_generators
from questionme.packs.loader import Pack, builtin_pack_dirs, load_packs

PACKS = load_packs(builtin_pack_dirs())
FAMILIES = {f.id for p in PACKS for f in p.exam_spec.families}
WITH_EXAMS = [p for p in PACKS if not missing_generators(p)]


def test_every_generator_belongs_to_a_shipped_family() -> None:
    orphans = sorted(
        fid for fid in registered_generators() if fid not in FAMILIES and not fid.startswith("ZZ-")
    )
    assert orphans == []


@pytest.mark.parametrize("pack", PACKS, ids=lambda p: p.id)
def test_every_named_capability_has_a_calculation(pack: Pack) -> None:
    named = {c for check in pack.checks() for c in check.calcs}
    named |= {
        f.answer_check.removeprefix("calc:")
        for f in pack.exam_spec.families
        if f.answer_check.startswith("calc:")
    }
    assert sorted(named - set(CAPABILITIES)) == []


@pytest.mark.parametrize("pack", [p for p in PACKS if p.wave >= 2], ids=lambda p: p.id)
def test_wave_2_packs_have_every_generator(pack: Pack) -> None:
    assert missing_generators(pack) == []


@pytest.mark.parametrize("pack", WITH_EXAMS, ids=lambda p: p.id)
@pytest.mark.parametrize("seed", [11, 20261203])
def test_pack_exam_generates_and_grades(pack: Pack, seed: int) -> None:
    exam = build_exam(pack)
    assert exam is not None
    n = len(pack.exam_spec.families)
    items = exam.generate(seed, n)
    assert {i.family for i in items} == {f.id for f in pack.exam_spec.families}
    for item in items:
        key = {k: v["value"] for k, v in item.expected.items()}
        assert grade_answer(item, key).correct, item.id
        assert not grade_answer(item, {}).correct
        assert item.calc_refs or all(v["kind"] != "number" for v in item.expected.values())
