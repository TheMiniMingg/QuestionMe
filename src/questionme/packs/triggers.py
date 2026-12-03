"""Safe, three-valued evaluation of pack check expressions.

A check's trigger is a small boolean expression over named facts, for example
``n_hypotheses_tested > 1 and not correction_applied``. Expressions use a
whitelisted subset of Python syntax: literals, names, comparisons,
``and``/``or``/``not``, arithmetic and the functions ``abs``, ``min`` and
``max``. Attribute access, subscripts, lambdas and every other call are
rejected when the expression is parsed, so pack text can never run code.

Missing facts are never filled in. A fact that is absent, ``None`` or NaN is
UNKNOWN, and UNKNOWN propagates with Kleene logic: ``False and UNKNOWN`` is
False, ``True or UNKNOWN`` is True, anything else touching UNKNOWN is UNKNOWN.
An expression that ends UNKNOWN gives ``insufficient_context``, never
``clear``. This is the rule from the data integrity pack applied to ourselves:
a missing input is not a zero.
"""

from __future__ import annotations

import ast
import math
import operator
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Outcome(str, Enum):
    """Result of evaluating a check against a set of facts."""

    TRIGGERED = "triggered"
    CLEAR = "clear"
    INSUFFICIENT_CONTEXT = "insufficient_context"


class _Unknown:
    """Sentinel for a value that cannot be known from the facts given."""

    _instance: _Unknown | None = None

    def __new__(cls) -> _Unknown:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:
        return "UNKNOWN"

    def __bool__(self) -> bool:  # pragma: no cover - guard against misuse
        raise TypeError("UNKNOWN has no truth value; use three-valued helpers")


UNKNOWN = _Unknown()


class ExpressionError(ValueError):
    """Raised when an expression uses syntax outside the allowed subset,
    or when evaluation hits a type error (a pack authoring bug)."""


_ALLOWED_FUNCS: dict[str, Callable[..., Any]] = {"abs": abs, "min": min, "max": max}

_BIN_OPS: dict[type[ast.operator], Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
}

_CMP_OPS: dict[type[ast.cmpop], Callable[[Any, Any], Any]] = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
}


@dataclass(frozen=True)
class Expression:
    """A parsed, validated expression."""

    source: str
    tree: ast.Expression
    names: frozenset[str] = field(default_factory=frozenset)

    def evaluate(self, facts: Mapping[str, object]) -> Any:
        """Return True, False, another value, or UNKNOWN."""
        return _eval(self.tree.body, facts)


def parse(source: str) -> Expression:
    """Parse and validate an expression. Raises ExpressionError."""
    if not isinstance(source, str) or not source.strip():
        raise ExpressionError("expression must be a non-empty string")
    try:
        tree = ast.parse(source.strip(), mode="eval")
    except SyntaxError as exc:
        raise ExpressionError(f"syntax error in {source!r}: {exc.msg}") from exc
    names: set[str] = set()
    _validate(tree.body, names, source)
    return Expression(source=source, tree=tree, names=frozenset(names))


def _validate(node: ast.AST, names: set[str], source: str) -> None:
    if isinstance(node, ast.BoolOp):
        if not isinstance(node.op, (ast.And, ast.Or)):  # pragma: no cover
            raise ExpressionError(f"operator not allowed in {source!r}")
        for v in node.values:
            _validate(v, names, source)
    elif isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, (ast.Not, ast.USub, ast.UAdd)):
            raise ExpressionError(f"unary operator not allowed in {source!r}")
        _validate(node.operand, names, source)
    elif isinstance(node, ast.BinOp):
        if type(node.op) not in _BIN_OPS:
            raise ExpressionError(f"operator {type(node.op).__name__} not allowed in {source!r}")
        _validate(node.left, names, source)
        _validate(node.right, names, source)
    elif isinstance(node, ast.Compare):
        for op in node.ops:
            if type(op) not in _CMP_OPS:
                raise ExpressionError(f"comparison {type(op).__name__} not allowed in {source!r}")
        _validate(node.left, names, source)
        for c in node.comparators:
            _validate(c, names, source)
    elif isinstance(node, ast.Name):
        if node.id in _ALLOWED_FUNCS:
            raise ExpressionError(f"{node.id!r} may only be called in {source!r}")
        if node.id in ("True", "False", "None"):  # pragma: no cover - py<3.8
            return
        names.add(node.id)
    elif isinstance(node, ast.Constant):
        if node.value is None or not isinstance(node.value, (bool, int, float, str)):
            raise ExpressionError(f"literal {node.value!r} not allowed in {source!r}")
    elif isinstance(node, (ast.List, ast.Tuple)):
        for elt in node.elts:
            if not isinstance(elt, ast.Constant):
                raise ExpressionError(f"lists may hold literals only in {source!r}")
            _validate(elt, names, source)
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_FUNCS:
            raise ExpressionError(f"function call not allowed in {source!r}")
        if node.keywords or any(isinstance(a, ast.Starred) for a in node.args):
            raise ExpressionError(f"bad call to {node.func.id!r} in {source!r}")
        n_args = len(node.args)
        if (node.func.id == "abs" and n_args != 1) or (node.func.id != "abs" and n_args < 2):
            wanted = "one argument" if node.func.id == "abs" else "two or more arguments"
            raise ExpressionError(f"{node.func.id}() takes {wanted} in {source!r}")
        for a in node.args:
            _validate(a, names, source)
    else:
        raise ExpressionError(f"syntax {type(node).__name__} not allowed in {source!r}")


def _is_missing(value: object) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value))


def _eval(node: ast.AST, facts: Mapping[str, object]) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in facts:
            return UNKNOWN
        value = facts[node.id]
        return UNKNOWN if _is_missing(value) else value
    if isinstance(node, (ast.List, ast.Tuple)):
        return tuple(_eval(e, facts) for e in node.elts)
    if isinstance(node, ast.BoolOp):
        return _eval_boolop(node, facts)
    if isinstance(node, ast.UnaryOp):
        operand = _eval(node.operand, facts)
        if operand is UNKNOWN:
            return UNKNOWN
        if isinstance(node.op, ast.Not):
            return not _as_bool(operand, node)
        if not _is_number(operand):
            raise ExpressionError(f"unary minus on non-number {operand!r}")
        return -operand if isinstance(node.op, ast.USub) else +operand
    if isinstance(node, ast.BinOp):
        left = _eval(node.left, facts)
        right = _eval(node.right, facts)
        if left is UNKNOWN or right is UNKNOWN:
            return UNKNOWN
        if not (_is_number(left) and _is_number(right)):
            raise ExpressionError(f"arithmetic needs numbers, got {left!r} and {right!r}")
        try:
            result = _BIN_OPS[type(node.op)](left, right)
        except ZeroDivisionError:
            # A ratio with a zero denominator cannot be judged: say so.
            return UNKNOWN
        return UNKNOWN if _is_missing(result) else result
    if isinstance(node, ast.Compare):
        return _eval_compare(node, facts)
    if isinstance(node, ast.Call):
        assert isinstance(node.func, ast.Name)
        args = [_eval(a, facts) for a in node.args]
        if any(a is UNKNOWN for a in args):
            return UNKNOWN
        if not all(_is_number(a) for a in args):
            raise ExpressionError(f"{node.func.id}() needs numbers, got {args!r}")
        return _ALLOWED_FUNCS[node.func.id](*args)
    raise ExpressionError(f"cannot evaluate {type(node).__name__}")  # pragma: no cover


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _as_bool(value: object, node: ast.AST) -> bool:
    if isinstance(value, bool):
        return value
    raise ExpressionError(f"expected a true/false fact in {ast.unparse(node)!r}, got {value!r}")


def _eval_boolop(node: ast.BoolOp, facts: Mapping[str, object]) -> Any:
    is_and = isinstance(node.op, ast.And)
    saw_unknown = False
    for v in node.values:
        r = _eval(v, facts)
        if r is UNKNOWN:
            saw_unknown = True
            continue
        b = _as_bool(r, v)
        if is_and and not b:
            return False
        if not is_and and b:
            return True
    if saw_unknown:
        return UNKNOWN
    return is_and


def _eval_compare(node: ast.Compare, facts: Mapping[str, object]) -> Any:
    left = _eval(node.left, facts)
    saw_unknown = False
    for op, comp in zip(node.ops, node.comparators, strict=True):
        right = _eval(comp, facts)
        if left is UNKNOWN or right is UNKNOWN:
            saw_unknown = True
        else:
            _check_comparable(left, right, op)
            if not _CMP_OPS[type(op)](left, right):
                return False
        left = right
    return UNKNOWN if saw_unknown else True


def _check_comparable(left: object, right: object, op: ast.cmpop) -> None:
    if isinstance(op, (ast.In, ast.NotIn)):
        if not isinstance(right, tuple):
            raise ExpressionError(f"'in' needs a literal list, got {right!r}")
        for element in right:
            _check_equality_types(left, element)
        return
    if isinstance(op, (ast.Eq, ast.NotEq)):
        _check_equality_types(left, right)
        return
    if not (_is_number(left) and _is_number(right)):
        raise ExpressionError(f"ordering needs numbers, got {left!r} and {right!r}")


def _check_equality_types(left: object, right: object) -> None:
    """Equality only between like kinds: bool with bool, str with str, number with number."""
    if type(left) is bool or type(right) is bool:
        if type(left) is not type(right):
            raise ExpressionError(f"cannot compare {left!r} with {right!r}")
        return
    if isinstance(left, str) != isinstance(right, str):
        raise ExpressionError(f"cannot compare {left!r} with {right!r}")


@dataclass(frozen=True)
class TriggerResult:
    """Outcome plus the facts the expression needed but did not get."""

    outcome: Outcome
    missing: tuple[str, ...] = ()


def evaluate_trigger(expr: Expression, facts: Mapping[str, object]) -> TriggerResult:
    """Evaluate a trigger expression to triggered, clear or insufficient_context."""
    value = expr.evaluate(facts)
    missing = tuple(sorted(n for n in expr.names if _is_missing(facts.get(n))))
    if value is UNKNOWN:
        return TriggerResult(Outcome.INSUFFICIENT_CONTEXT, missing)
    if not isinstance(value, bool):
        raise ExpressionError(f"trigger {expr.source!r} must be true/false, got {value!r}")
    return TriggerResult(Outcome.TRIGGERED if value else Outcome.CLEAR, missing)
