"""Every shipped pack loads, cites its sources, and passes its regression fixtures."""

from __future__ import annotations

import pytest

from questionme.packs.loader import NOT_MEASURED, Check, Pack, load_packs
from questionme.packs.triggers import Outcome
from questionme.schemas.common import DOMAIN_INFO

PACKS = load_packs()
CHECKS = [(p, c) for p in PACKS for c in p.checks()]

# Wave 1 of the roadmap: core reasoning (0), probability (1), derivatives (2),
# backtesting (3), data integrity (4), microstructure and execution (17), and
# linear algebra, calculus, optimization and numerical methods (30).
WAVE_1_DOMAINS = {0, 1, 2, 3, 4, 17, 30}


def test_wave_1_domains_are_covered() -> None:
    assert {p.domain_number for p in PACKS if p.wave == 1} >= WAVE_1_DOMAINS


def test_builtin_packs_match_the_roadmap_domain_table() -> None:
    for p in PACKS:
        info = DOMAIN_INFO[p.domain]
        assert p.wave == info.wave, p.id
        assert p.name == info.title, p.id


def test_pack_refs_are_semver_refs() -> None:
    for p in PACKS:
        name, _, version = p.ref.partition("@")
        assert name == p.id
        assert version.count(".") == 2


@pytest.mark.parametrize("pack", PACKS, ids=lambda p: p.id)
def test_pack_has_enough_checks_and_exam_families(pack: Pack) -> None:
    assert len(pack.checks()) >= 4
    assert len(pack.exam_spec.families) >= 3
    assert any(f.planted_flaw for f in pack.exam_spec.families), (
        "exams must include a planted-flaw family"
    )


@pytest.mark.parametrize(
    ("pack", "check", "fixture"),
    [(p, c, f) for p, c in CHECKS for f in c.fixtures],
    ids=lambda x: getattr(x, "id", getattr(x, "name", "")),
)
def test_regression_fixture(pack: Pack, check: Check, fixture) -> None:  # type: ignore[no-untyped-def]
    result = check.evaluate(fixture.facts)
    assert result.outcome is fixture.expect, (
        f"{check.id} fixture {fixture.name!r}: got {result.outcome.value}, "
        f"expected {fixture.expect.value}"
    )
    if result.outcome is Outcome.INSUFFICIENT_CONTEXT:
        assert result.missing_facts, "insufficient_context must name a missing fact"


@pytest.mark.parametrize(("pack", "check"), CHECKS, ids=lambda x: getattr(x, "id", ""))
def test_question_renders_from_a_triggered_fixture(pack: Pack, check: Check) -> None:
    fx = next(f for f in check.fixtures if f.expect is Outcome.TRIGGERED)
    text = check.render_question(fx.facts)
    assert text.endswith("?")


@pytest.mark.parametrize(
    ("pack", "check", "fixture"),
    [(p, c, f) for p, c in CHECKS for f in c.fixtures if f.expect is Outcome.TRIGGERED],
    ids=lambda x: getattr(x, "id", None) or getattr(x, "name", ""),
)
def test_triggered_text_has_no_unfilled_placeholders(pack: Pack, check: Check, fixture) -> None:  # type: ignore[no-untyped-def]
    finding = check.render_finding(fixture.facts)
    question = check.render_question(fixture.facts)
    assert "{" not in finding
    assert "{" not in question
    # The question is the user's judgement; it must not lean on a fact the tools lacked.
    assert NOT_MEASURED not in question


@pytest.mark.parametrize(("pack", "check"), CHECKS, ids=lambda x: getattr(x, "id", ""))
def test_reopen_ignores_unchanged_facts(pack: Pack, check: Check) -> None:
    fx = next(f for f in check.fixtures if f.expect is Outcome.TRIGGERED)
    assert not check.should_reopen(fx.facts, fx.facts)


def test_no_mingstreet_specific_content_in_public_packs() -> None:
    """Mingstreet-specific knowledge belongs in the private repo only."""
    banned = ("mingstreet", "webull", "lilsean", "minime")
    for p in PACKS:
        for f in p.path.rglob("*"):
            if f.is_file() and f.suffix in {".md", ".toml"}:
                text = f.read_text(encoding="utf-8").lower()
                for word in banned:
                    assert word not in text, f"{f} mentions {word!r}"


def test_loaded_objects_satisfy_the_contract_protocols() -> None:
    from questionme.packs import base

    for p in PACKS:
        assert isinstance(p, base.Pack)
        exam = p.exam()
        assert exam is None or isinstance(exam, base.Exam)
        for doc in p.knowledge():
            assert doc.path.startswith("knowledge/")
            assert doc.citation_keys
        for c in p.checks():
            assert isinstance(c, base.Check)
            assert c.categories
            assert c.hypothesis_kind


def test_check_result_matches_the_contract() -> None:
    from questionme.packs.base import CheckOutcome, CheckResult

    check = PACKS[0].checks()[0]
    result = check.evaluate({})
    assert isinstance(result, CheckResult)
    assert result.outcome is CheckOutcome.INSUFFICIENT_CONTEXT
    assert result.check_id == check.id
    assert result.missing_facts


def test_question_patterns_show_no_numbers() -> None:
    """A question may show only numbers a calculation or a cited source produced; the
    numbers gate drops a question that copies a number from its pack pattern."""
    from questionme.review.quality import numbers_in

    offenders = [c.id for _p, c in CHECKS if numbers_in(c.question_pattern)]
    assert offenders == []
