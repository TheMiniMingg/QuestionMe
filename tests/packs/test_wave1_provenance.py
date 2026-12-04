"""Wave 1 packs: every claim and every trigger threshold says where it comes from.

QuestionMe has to understand a domain correctly before it questions anyone else's
work, so the audited wave 1 packs are held to checkable, corroborated sources.
"""

from __future__ import annotations

import re

import pytest

from questionme.packs.loader import DESIGN_CHOICE, Pack, load_packs, under_corroborated

PACKS = [p for p in load_packs() if p.wave == 1]
CHECKS = [(p, c) for p in PACKS for c in p.checks()]
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?:e-?\d+)?(?![\w.])")

#: Claims that only one primary source can state (a statute, a rule or an official
#: specification), each with the reason. Keep this empty unless that is truly so.
SINGLE_SOURCE_ALLOWED: set[str] = set()


def test_wave_1_has_its_seven_packs() -> None:
    assert {p.id for p in PACKS} == {
        "core_reasoning",
        "probability",
        "derivatives",
        "backtesting",
        "data_integrity",
        "execution",
        "math_numerical",
    }


def test_every_knowledge_claim_has_two_independent_sources() -> None:
    gaps = [
        f"{pid}/{path}: {text[:100]}"
        for pid, path, text in under_corroborated(PACKS)
        if text not in SINGLE_SOURCE_ALLOWED
    ]
    assert gaps == []


@pytest.mark.parametrize(("pack", "check"), CHECKS, ids=lambda x: getattr(x, "id", ""))
def test_every_trigger_states_its_basis(pack: Pack, check) -> None:  # type: ignore[no-untyped-def]
    assert check.trigger_basis, f"{check.id} has no trigger basis"


@pytest.mark.parametrize(("pack", "check"), CHECKS, ids=lambda x: getattr(x, "id", ""))
def test_every_threshold_in_a_trigger_is_explained(pack: Pack, check) -> None:  # type: ignore[no-untyped-def]
    """Each number in the trigger (other than 0 and 1) appears in its basis, so a
    reader can see whether it is a published figure or a stated design choice."""
    unexplained = [
        n
        for n in NUMBER.findall(check.trigger.source)
        if n not in {"0", "1"} and n not in check.trigger_basis
    ]
    assert unexplained == [], f"{check.id}: thresholds {unexplained} are not in its basis"


@pytest.mark.parametrize(("pack", "check"), CHECKS, ids=lambda x: getattr(x, "id", ""))
def test_basis_sources_are_listed_on_the_check(pack: Pack, check) -> None:  # type: ignore[no-untyped-def]
    assert check.basis_citations <= set(check.sources), check.id


def test_design_choices_are_labelled() -> None:
    """A basis without any citation must say it is a design choice."""
    for _p, c in CHECKS:
        if not c.basis_citations:
            assert c.trigger_basis.startswith(DESIGN_CHOICE), c.id
