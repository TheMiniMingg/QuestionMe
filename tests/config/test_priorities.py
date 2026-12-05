"""The user's priorities: recognising them, the one-step raise and settings validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from questionme.config.priorities import (
    MAX_PRIORITIES,
    Priority,
    prompt_block,
    raise_one_step,
    touched,
)
from questionme.config.settings import Settings, load_settings, save_settings
from questionme.schemas import Domain, QuestionCategory, Severity

DATA = Priority(
    name="Data",
    about="Data that feeds the engines' decisions.",
    domains=[Domain.DATA_SYSTEMS_INTEGRITY],
    categories=[QuestionCategory.DATA_INTEGRITY],
)
TRADES = Priority(
    name="Trade decisions",
    keywords=["trade", "take-profit", "position size"],
    min_severity=Severity.HIGH,
)
BUDGET = Priority(name="Budget", keywords=["cost"], min_severity=Severity.MEDIUM)


@pytest.mark.parametrize(
    ("text", "hit"),
    [
        ("Which trades used the old rule?", True),
        ("The TAKE-PROFIT rule fires early", True),
        ("Is the position  size capped?", True),
        ("A retrade of the order book", False),
        ("Trade-offs in the design", False),
        ("Nothing relevant here", False),
    ],
)
def test_keywords_match_whole_words_ignoring_case_and_plurals(text: str, hit: bool) -> None:
    assert TRADES.touched_by(texts=[text]) is hit


def test_domains_and_categories_are_recognised() -> None:
    assert DATA.touched_by(domains=[Domain.DATA_SYSTEMS_INTEGRITY])
    assert DATA.touched_by(categories=[QuestionCategory.DATA_INTEGRITY])
    assert not DATA.touched_by(domains=[Domain.CORE_REASONING], texts=["data"])
    assert [p.name for p in touched([DATA, TRADES], texts=["a trade"])] == ["Trade decisions"]


def test_a_priority_raises_one_step_never_lowers_and_leaves_info_alone() -> None:
    """The user's rule (2026-12-05): "Raise by one step only"."""
    assert raise_one_step(Severity.LOW, [TRADES]) is Severity.MEDIUM
    assert raise_one_step(Severity.MEDIUM, [TRADES]) is Severity.HIGH
    assert raise_one_step(Severity.LOW, [BUDGET, TRADES]) is Severity.MEDIUM
    assert raise_one_step(Severity.MEDIUM, [BUDGET]) is Severity.MEDIUM  # its ceiling
    assert raise_one_step(Severity.HIGH, [TRADES]) is Severity.HIGH
    assert raise_one_step(Severity.CRITICAL, [TRADES]) is Severity.CRITICAL
    assert raise_one_step(Severity.INFO, [TRADES]) is Severity.INFO
    assert raise_one_step(Severity.MEDIUM, []) is Severity.MEDIUM


def test_a_priority_never_raises_a_question_to_critical() -> None:
    urgent = Priority(name="Urgent", keywords=["outage"], min_severity=Severity.CRITICAL)
    assert raise_one_step(Severity.HIGH, [urgent]) is Severity.HIGH
    assert raise_one_step(Severity.MEDIUM, [urgent]) is Severity.HIGH
    assert "(up to high)" in prompt_block([urgent])


def test_a_priority_must_be_recognisable_and_matter() -> None:
    with pytest.raises(ValidationError, match="at least one of"):
        Priority(name="Vague")
    with pytest.raises(ValidationError, match="info"):
        Priority(name="Data", keywords=["data"], min_severity=Severity.INFO)
    with pytest.raises(ValidationError, match="2 to 60"):
        Priority(name="Data", keywords=["x"])
    assert Priority(name="D", keywords=["data", "DATA", " data "]).keywords == ["data"]


def test_prompt_block_names_each_priority_and_how_it_is_recognised() -> None:
    assert prompt_block([]) == ""
    block = prompt_block([DATA, TRADES])
    assert "- Data (up to high): Data that feeds the engines' decisions." in block
    assert "data_systems_integrity" in block
    assert "'take-profit'" in block


def test_settings_hold_priorities_and_refuse_duplicates_and_too_many() -> None:
    s = Settings(priorities=[DATA, TRADES])
    assert [p.name for p in s.priorities] == ["Data", "Trade decisions"]
    with pytest.raises(ValidationError, match="listed twice"):
        Settings(priorities=[DATA, DATA.model_copy(update={"name": " data"})])
    many = [Priority(name=f"P{i}", keywords=[f"word{i}"]) for i in range(MAX_PRIORITIES + 1)]
    with pytest.raises(ValidationError, match="at most"):
        Settings(priorities=many)


def test_priorities_round_trip_through_settings_json() -> None:
    save_settings(Settings(priorities=[DATA, TRADES, BUDGET]))
    loaded = load_settings()
    assert loaded.priorities == [DATA, TRADES, BUDGET]
    assert loaded.priorities[1].touched_by(texts=["two trades"])
