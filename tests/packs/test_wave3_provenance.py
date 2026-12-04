"""Wave 3 packs: every claim and every trigger threshold says where it comes from.

QuestionMe has to understand a domain correctly before it questions anyone else's
work, so the audited wave 3 packs are held to checkable, corroborated sources
(docs/audits/packs-wave3.md).
"""

from __future__ import annotations

import re

import pytest

from questionme.packs.loader import DESIGN_CHOICE, Pack, load_packs, under_corroborated

ALL = load_packs()
PACKS = [p for p in ALL if p.wave == 3]
CHECKS = [(p, c) for p in PACKS for c in p.checks()]
NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?:e-?\d+)?(?![\w.])")

#: Claims that only one primary source can state (a statute, a rule or an official
#: specification), each with the reason. Keep this empty unless that is truly so.
SINGLE_SOURCE_ALLOWED: set[str] = set()


def test_wave_3_has_its_nine_packs() -> None:
    assert {p.id for p in PACKS} == {
        "fundamentals",
        "valuation",
        "flows_sentiment",
        "sector_industry",
        "international_currency",
        "broker_account_tax",
        "other_markets",
        "infra_operations_cost",
        "ui_quality_of_life",
    }


def test_every_knowledge_claim_has_two_independent_sources() -> None:
    # Claims may cite a dependency's sources, so the dependencies are passed too.
    wave3 = {p.id for p in PACKS}
    gaps = [
        f"{pid}/{path}: {text[:100]}"
        for pid, path, text in under_corroborated(ALL)
        if pid in wave3 and text not in SINGLE_SOURCE_ALLOWED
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
