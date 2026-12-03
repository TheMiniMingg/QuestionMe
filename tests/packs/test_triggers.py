import math

import pytest

from questionme.packs.triggers import (
    UNKNOWN,
    ExpressionError,
    Outcome,
    evaluate_trigger,
    parse,
)


def outcome(expr: str, **facts: object) -> Outcome:
    return evaluate_trigger(parse(expr), facts).outcome


def test_names_are_collected_without_functions() -> None:
    e = parse("abs(a - b) > max(c, 1) and not flag")
    assert e.names == {"a", "b", "c", "flag"}


@pytest.mark.parametrize(
    "expr",
    [
        "__import__('os')",
        "a.b > 1",
        "a[0] > 1",
        "(lambda: 1)()",
        "open('x')",
        "a if b else c",
        "[x for x in y]",
        "a ** 2 > 1",
        "a > None",
        "abs",
        "abs(x=1)",
        "f'{a}' == 'b'",
        "a := 1",
        "",
    ],
)
def test_rejects_disallowed_syntax(expr: str) -> None:
    with pytest.raises(ExpressionError):
        parse(expr)


def test_kleene_and_or() -> None:
    assert outcome("a and b", a=False) is Outcome.CLEAR
    assert outcome("a and b", a=True) is Outcome.INSUFFICIENT_CONTEXT
    assert outcome("a or b", a=True) is Outcome.TRIGGERED
    assert outcome("a or b", a=False) is Outcome.INSUFFICIENT_CONTEXT
    assert outcome("not a", a=False) is Outcome.TRIGGERED
    assert outcome("not a") is Outcome.INSUFFICIENT_CONTEXT


def test_missing_none_and_nan_are_unknown_not_zero() -> None:
    for v in (None, math.nan):
        assert outcome("x > 0", x=v) is Outcome.INSUFFICIENT_CONTEXT
        assert outcome("x == 0", x=v) is Outcome.INSUFFICIENT_CONTEXT
    assert parse("x + 1").evaluate({}) is UNKNOWN


def test_missing_facts_are_reported() -> None:
    r = evaluate_trigger(parse("a > 1 and b < 2"), {"a": 5})
    assert r.outcome is Outcome.INSUFFICIENT_CONTEXT
    assert r.missing == ("b",)


def test_zero_denominator_is_insufficient_context() -> None:
    assert outcome("a / b > 1", a=1, b=0) is Outcome.INSUFFICIENT_CONTEXT


def test_chained_comparison_and_membership() -> None:
    assert outcome("0 < x < 1", x=0.5) is Outcome.TRIGGERED
    assert outcome("0 < x < 1", x=2) is Outcome.CLEAR
    assert outcome("k in ['mid', 'last']", k="mid") is Outcome.TRIGGERED
    assert outcome("k not in ['mid', 'last']", k="mid") is Outcome.CLEAR


def test_type_errors_are_authoring_bugs() -> None:
    with pytest.raises(ExpressionError):
        outcome("a > 1", a="text")
    with pytest.raises(ExpressionError):
        outcome("a and b", a=1, b=True)
    with pytest.raises(ExpressionError):
        outcome("a == 1", a=True)
    with pytest.raises(ExpressionError):
        outcome("a + 1 > 0", a="x")
    with pytest.raises(ExpressionError):
        evaluate_trigger(parse("a + 1"), {"a": 1})


def test_bool_is_not_a_number() -> None:
    with pytest.raises(ExpressionError):
        outcome("a > 0", a=True)


@pytest.mark.parametrize("expr", ["max(a) > 1", "min(a) > 1", "abs(a, b) > 1", "abs() > 1"])
def test_function_arity_is_checked_at_parse(expr: str) -> None:
    with pytest.raises(ExpressionError):
        parse(expr)


def test_membership_uses_the_same_type_rules_as_equality() -> None:
    with pytest.raises(ExpressionError):
        outcome("k in ['mid', 'last']", k=3)
    with pytest.raises(ExpressionError):
        outcome("flag in [1]", flag=True)
    assert outcome("n in [1, 2.0]", n=2) is Outcome.TRIGGERED
