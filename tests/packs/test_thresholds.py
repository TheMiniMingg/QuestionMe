"""Trigger thresholds: found in every pack, listed in docs/thresholds.md, and changeable.

The list is generated from the packs, so the first test fails whenever a pack edit changes a
threshold, its basis or its fixtures without regenerating it.
"""

from __future__ import annotations

import ast
import logging
import math
from collections.abc import Sequence
from pathlib import Path

import pytest
from pydantic import ValidationError

from questionme.config.settings import Settings, load_settings, save_settings
from questionme.packs.loader import load_packs
from questionme.packs.thresholds import (
    DOC_COMMAND,
    DOC_PATH,
    EXPLAINED,
    JUDGEMENT,
    KEY,
    SOURCED,
    ThresholdError,
    all_thresholds,
    apply_to_check,
    basis_excerpt,
    classify,
    override_problems,
    render_markdown,
    threshold_keys,
    thresholds_for,
    with_overrides,
)
from questionme.packs.triggers import Outcome, parse

ROOT = Path(__file__).resolve().parents[2]
PACKS = load_packs()
CHECKS = {c.id: (p, c) for p in PACKS for c in p.checks()}
ITEMS = all_thresholds(PACKS)


def test_the_threshold_list_matches_the_packs() -> None:
    doc = (ROOT / DOC_PATH).read_text(encoding="utf-8")
    assert doc == render_markdown(PACKS), (
        f"{DOC_PATH} is out of date with the packs. Regenerate it with `{DOC_COMMAND}` "
        "and commit the result."
    )


def test_every_pack_is_covered_and_every_key_is_unique_and_well_formed() -> None:
    assert len(ITEMS) > 200
    assert {t.wave for t in ITEMS} == {1, 2, 3}
    for _pack, check in CHECKS.values():
        keys = threshold_keys(check.trigger)
        assert len(keys) == len(set(keys)), check.id
        for key in keys:
            assert KEY.match(key), (check.id, key)
    for t in ITEMS:
        assert t.kind in (JUDGEMENT, SOURCED, EXPLAINED)
        assert not math.isnan(t.value)
        assert t.value not in (0.0, 1.0, -1.0)
        # The literal is the number as written in the trigger.
        assert float(t.literal) == t.value, (t.check_id, t.literal)
        assert t.literal in t.condition, (t.check_id, t.condition)


def test_most_thresholds_have_an_example_that_fires_with_that_comparison_true() -> None:
    with_example = [t for t in ITEMS if t.example]
    assert len(with_example) > 0.9 * len(ITEMS)
    for t in with_example:
        _pack, check = CHECKS[t.check_id]
        assert t.example is not None
        name = t.example.split('"')[1]
        fixture = next(fx for fx in check.fixtures if fx.name == name)
        assert fixture.expect is Outcome.TRIGGERED


@pytest.mark.parametrize(
    ("expr", "keys"),
    [
        ("buyback_share_of_fcf > 0.2 and not share_count_fell", ["buyback_share_of_fcf"]),
        ("vol_ratio > 1.5 or vol_ratio < 0.67", ["vol_ratio_above", "vol_ratio_below"]),
        ("x > 2 and x > 3", ["x_above", "x_above_2"]),
        ("p95 > 0.8 * deadline_minutes", ["p95_over_deadline_minutes"]),
        ("drop > -1.5 * vol", ["drop_over_vol"]),
        ("2 * se > abs(estimate - decision)", ["estimate_minus_decision_over_se"]),
        ("abs(reported - organic) > 0.01", ["reported_minus_organic"]),
        ("0.05 > p_value", ["p_value"]),
        ("m_score > -1.78", ["m_score"]),
        ("a > 0 and b >= 1 and c < -1 and d", []),
    ],
)
def test_keys_name_what_the_number_is_compared_with(expr: str, keys: list[str]) -> None:
    assert threshold_keys(parse(expr)) == keys


@pytest.mark.parametrize(
    ("literal", "basis", "kind"),
    [
        ("0.2", "Design choice: buybacks above 20% (0.2) of free cash flow.", JUDGEMENT),
        ("0.3", "Design choice: over 30% of the budget.", JUDGEMENT),
        ("0.03", "Design choice: a gap under 3 points between rate and growth.", JUDGEMENT),
        ("0.02", "Five days and a 2-point gap are design choices.", JUDGEMENT),
        ("-1.78", "The cut-off of -1.78 is Beneish's own [@beneish-1999].", SOURCED),
        ("1000", "Distressed means a spread of 1,000bp or more [@altman-jha-2003].", SOURCED),
        ("4.5", "The 4.5:1 minimum is WCAG 2.2's [@wcag-22].", SOURCED),
        # A design clause in a cited sentence covers its own clause only.
        ("12", "12 months is the horizon [@fasb]; anything shorter is a design choice.", SOURCED),
        ("1.5", "Long lags [@x]. A distance under 1.5 is a design choice.", JUDGEMENT),
        # The design segment ends at the next sentence that cites a source.
        ("5", "Design choice: a short lag. Studies find 5 years [@y].", SOURCED),
        # Not spelled out: a judgement call when the basis is a design choice or cites nothing.
        ("0.8", "Design choice: more than a fifth unsigned is too much.", JUDGEMENT),
        ("7", "Sizes this large are rare.", JUDGEMENT),
        ("7", "Sizes this large are rare [@z].", EXPLAINED),
    ],
)
def test_kind_comes_from_where_the_basis_states_the_number(
    literal: str, basis: str, kind: str
) -> None:
    assert classify(literal, float(literal), basis) == kind


def test_basis_excerpt_keeps_the_sentences_that_state_the_number() -> None:
    basis = "Capping growth is from [@a]. Design choice: a gap under 3 points (0.03) is thin."
    excerpt = "Design choice: a gap under 3 points (0.03) is thin."
    assert basis_excerpt("0.03", 0.03, basis) == excerpt
    assert basis_excerpt("9", 9.0, basis) == basis


@pytest.mark.parametrize("check_id", sorted({t.check_id for t in ITEMS}))
def test_overriding_with_the_defaults_changes_nothing(check_id: str) -> None:
    _pack, check = CHECKS[check_id]
    defaults = {t.key: t.value for t in ITEMS if t.check_id == check_id}
    same = apply_to_check(check, defaults)
    assert same.trigger_text == check.trigger_text
    assert same.finding_pattern == check.finding_pattern
    for fx in check.fixtures:
        assert same.evaluate_trigger(fx.facts).outcome is fx.expect, (check_id, fx.name)


@pytest.mark.parametrize("check_id", sorted({t.check_id for t in ITEMS}))
def test_each_key_replaces_exactly_its_own_number(check_id: str) -> None:
    _pack, check = CHECKS[check_id]
    mine = [t for t in ITEMS if t.check_id == check_id]
    for t in mine:
        changed = apply_to_check(check, {t.key: 98765.4321})
        tree = ast.parse(changed.trigger.source, mode="eval")
        values = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)]
        assert values.count(98765.4321) == 1, (check_id, t.key, changed.trigger.source)
        after = {x.key: x.value for x in thresholds_for(changed, _pack)}
        assert after[t.key] == 98765.4321
        for other in mine:
            if other.key != t.key:
                assert after[other.key] == other.value
        assert changed.trigger.names == check.trigger.names
        assert "98765.4" in changed.trigger_text
        assert "instead of" in changed.question_pattern


def test_an_override_moves_where_the_check_fires() -> None:
    _pack, check = CHECKS["FIN-FA-002"]
    fx = next(f for f in check.fixtures if f.expect is Outcome.TRIGGERED)
    share = float(fx.facts["buyback_share_of_fcf"])  # type: ignore[arg-type]
    stricter = apply_to_check(check, {"buyback_share_of_fcf": share + 0.1})
    assert stricter.evaluate_trigger(fx.facts).outcome is Outcome.CLEAR
    assert stricter.trigger_text.endswith(
        f"(Your threshold: buyback_share_of_fcf {share + 0.1:g} instead of 0.2.)"
    )
    # The pack's own check is untouched.
    assert check.evaluate_trigger(fx.facts).outcome is Outcome.TRIGGERED
    assert "Your threshold" not in check.trigger_text

    # A negative default, and a number that multiplies a fact.
    _p, beneish = CHECKS["FIN-FA-008"]
    stricter = apply_to_check(beneish, {"m_score": -2.22})
    assert stricter.trigger.evaluate({**_facts_true(beneish), "m_score": -2.0}) is True
    assert beneish.trigger.evaluate({**_facts_true(beneish), "m_score": -2.0}) is False
    _p, latency = CHECKS["FIN-IO-009"]
    looser = apply_to_check(latency, {"p95_over_deadline_minutes": 0.95})
    assert "0.95 * deadline_minutes" in looser.trigger.source


def _facts_true(check: object) -> dict[str, object]:
    """Facts from the check's first firing fixture."""
    fixtures = check.fixtures  # type: ignore[attr-defined]
    return dict(next(f for f in fixtures if f.expect is Outcome.TRIGGERED).facts)


def test_bad_overrides_are_reported_skipped_or_refused() -> None:
    overrides = {
        "FIN-FA-002": {"buyback_share_of_fcf": 0.3, "nope": 0.1},
        "FIN-ZZ-999": {"x": 1.0},
    }
    problems = override_problems(PACKS, overrides)
    assert any("FIN-ZZ-999: no check has this id" in p for p in problems)
    nope = next(p for p in problems if p.startswith("FIN-FA-002 nope: not a threshold"))
    assert "it has: buyback_share_of_fcf" in nope
    packs, skipped = with_overrides(PACKS, overrides)
    assert skipped == problems
    fa = {c.id: c for p in packs for c in p.checks()}["FIN-FA-002"]
    assert "0.3" in fa.trigger.source
    assert {c.id: c for p in packs for c in p.checks()}["FIN-FA-001"] is CHECKS["FIN-FA-001"][1]
    # A pack's lookup by id sees the changed check too.
    fundamentals = next(p for p in packs if p.id == "fundamentals")
    assert fundamentals.check("FIN-FA-002") is fa
    with pytest.raises(ThresholdError, match="FIN-ZZ-999"):
        with_overrides(PACKS, overrides, strict=True)
    with pytest.raises(ThresholdError):
        apply_to_check(CHECKS["FIN-FA-002"][1], {"nope": 1.0})
    assert override_problems(PACKS, {"FIN-FA-002": {"buyback_share_of_fcf": True}})  # type: ignore[dict-item]


def test_settings_hold_thresholds_and_refuse_malformed_ones() -> None:
    s = Settings(thresholds={"FIN-FA-002": {"buyback_share_of_fcf": 0.3}, "FIN-FA-006": {}})
    assert s.thresholds == {"FIN-FA-002": {"buyback_share_of_fcf": 0.3}}
    save_settings(s)
    assert load_settings().thresholds == {"FIN-FA-002": {"buyback_share_of_fcf": 0.3}}
    for bad in (
        {"fin-fa-002": {"buyback_share_of_fcf": 0.3}},
        {"FIN-FA-002": {"Buyback": 0.3}},
        {"FIN-FA-002": {"buyback_share_of_fcf": math.nan}},
        {"FIN-FA-002": {"buyback_share_of_fcf": math.inf}},
        {"FIN-FA-002": {"buyback_share_of_fcf": True}},
        {"FIN-FA-002": {"buyback_share_of_fcf": "0.3"}},
    ):
        with pytest.raises(ValidationError, match="thresholds"):
            Settings(thresholds=bad)  # type: ignore[arg-type]


def test_reviews_use_the_users_thresholds_and_skip_unknown_ones(
    caplog: pytest.LogCaptureFixture,
) -> None:
    from questionme.review.engine import _optional_packs

    with caplog.at_level(logging.WARNING):
        packs = _optional_packs({"FIN-FA-002": {"buyback_share_of_fcf": 0.45, "gone": 2.0}})
    assert "0.45" in sources(packs)["FIN-FA-002"]
    assert "threshold setting skipped: FIN-FA-002 gone" in caplog.text
    plain = sources(_optional_packs())
    assert plain == sources(_optional_packs({}))
    assert "0.45" not in plain["FIN-FA-002"]


def sources(packs: Sequence[object]) -> dict[str, str]:
    """Each check's trigger as written (the loader's packs, typed as the review's protocol)."""
    return {
        c.id: c.trigger.source  # pyright: ignore[reportAttributeAccessIssue]
        for p in packs
        for c in p.checks()  # pyright: ignore[reportAttributeAccessIssue]
    }
