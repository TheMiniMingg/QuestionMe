"""Exam generators: fresh items every run, answer keys computed by tested calculations.

A pack's ``exam/spec.toml`` lists item *families*. Each family gets one generator, a plain
function registered with :func:`generator`::

    @generator("PR-EX-01")
    def var_breaches(ctx: GenContext) -> ItemDraft:
        returns = [round(ctx.rng.gauss(0, 0.01), 5) for _ in range(250)]
        out = ctx.calc("risk.var_es", {"returns": returns, "confidence": 0.99})
        return ItemDraft(
            prompt="A desk reports ...",
            data={"daily_returns": returns},
            answers=[number("var_99", out["var"], rel_tol=0.02, describe="...")],
        )

Rules the framework enforces, so a generator cannot quietly break them:

* **Code computes every number.** A numeric answer must be a :class:`Computed` value, which
  only :meth:`GenContext.calc` produces (it runs a registered, tested function through the
  sandbox runner and tags every number in the output with the run's ``calc:`` reference).
  A plain float in a numeric answer is refused.
* **The answer check is the one the spec names.** For a family whose ``answer_check`` is
  ``calc:<capability>``, at least one call per item must go to a function that
  :func:`questionme.calc.capabilities.functions_for` lists for that capability.
* **Items are reproducible.** The same seed gives the same prompts and answer keys; a new
  seed gives new numbers. The ``calc:`` references are provenance for each run's
  calculations, so they differ between runs. A generator draws randomness only from
  ``ctx.rng`` (or ``ctx.np_rng``).

Generators live in ``questionme/exams/generators/<pack_id>.py`` and are found
automatically; a private package can add its own through the ``questionme.exams``
entry-point group. Held-out items (graded the same way) live only in the private repo.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

import numpy as np

from questionme.packs.base import ExamGrade, ExamItem
from questionme.sandbox.base import CalcRequest, CalcResult, SandboxRunner
from questionme.schemas import Domain, JSONValue

if TYPE_CHECKING:  # pragma: no cover
    from questionme.packs.loader import ExamFamily, Pack

__all__ = [
    "AnswerField",
    "Computed",
    "ExamGenerationError",
    "GenContext",
    "Generator",
    "ItemDraft",
    "PackExam",
    "answer_schema",
    "build_exam",
    "choice",
    "flag",
    "generator",
    "grade_answer",
    "missing_generators",
    "number",
    "pick",
    "registered_generators",
]

#: How many fresh sub-seeds a generator gets before an item is reported as failed. Some
#: random draws are degenerate (a singular matrix, a solver with no root, a scenario too
#: close to call); a new draw fixes those, while a generator bug fails every time. Several
#: generators reject about a third of their draws, so 5 tries failed roughly one exam in
#: 300 (audit sweep 1); 20 makes that vanishingly rare and costs nothing on a clean draw.
MAX_ATTEMPTS = 20


class ExamGenerationError(RuntimeError):
    """A generator broke a framework rule or could not produce an item."""


# --------------------------------------------------------------------------------------
# Numbers that came from a tested calculation
# --------------------------------------------------------------------------------------


class Computed(float):
    """A float produced by a tested calculation, carrying its ``calc:`` reference.

    Arithmetic on a ``Computed`` returns a plain ``float``, so a number a generator derives
    by hand is not mistaken for a computed one.
    """

    ref: str
    function: str
    path: str

    def __new__(cls, value: float, *, ref: str, function: str, path: str) -> Computed:
        obj = super().__new__(cls, value)
        obj.ref = ref
        obj.function = function
        obj.path = path
        return obj

    def __repr__(self) -> str:
        return f"Computed({float(self)!r}, {self.function}:{self.path})"


def _tag(value: Any, result: CalcResult, path: str) -> Any:
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, int | float):
        return Computed(float(value), ref=result.ref, function=result.function, path=path)
    if isinstance(value, Mapping):
        return {k: _tag(v, result, f"{path}.{k}" if path else str(k)) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_tag(v, result, f"{path}[{i}]") for i, v in enumerate(value)]
    return value


# --------------------------------------------------------------------------------------
# Answer fields
# --------------------------------------------------------------------------------------

AnswerKind = Literal["number", "choice", "flag", "pick"]


@dataclass(frozen=True)
class AnswerField:
    """One key the model must return. Build with :func:`number`, :func:`choice`,
    :func:`flag` or :func:`pick`."""

    name: str
    kind: AnswerKind
    value: JSONValue
    describe: str
    options: tuple[str, ...] = ()
    rel_tol: float = 0.0
    abs_tol: float = 0.0
    calc_ref: str | None = None
    calc_path: str | None = None
    abs_tol_note: str | None = None

    def expected(self) -> dict[str, JSONValue]:
        out: dict[str, JSONValue] = {
            "kind": self.kind,
            "value": self.value,
            "describe": self.describe,
        }
        if self.options:
            out["options"] = list(self.options)
        if self.kind == "number":
            out["rel_tol"] = self.rel_tol
            out["abs_tol"] = self.abs_tol
            out["calc_ref"] = self.calc_ref
        return out


_NAME_OK = "abcdefghijklmnopqrstuvwxyz0123456789_"

#: Smallest usable tolerance band. A key whose relative band is narrower than this (a key
#: of zero, or float noise near it) needs an explicit ``abs_tol``.
_MIN_TOLERANCE = 1e-12


def _check_name(name: str) -> None:
    if not name or not name[0].isalpha() or any(c not in _NAME_OK for c in name):
        raise ExamGenerationError(f"answer name {name!r} must be snake_case")


def number(
    name: str,
    value: Computed,
    *,
    describe: str,
    rel_tol: float = 0.01,
    abs_tol: float = 0.0,
    abs_tol_note: str | None = None,
) -> AnswerField:
    """A numeric answer, correct within ``rel_tol`` or ``abs_tol``.

    ``value`` must come from :meth:`GenContext.calc`. Say the unit in ``describe``
    ("as a decimal, 0.05 = 5%"). The prompt tells the model the band. When ``abs_tol`` is
    worked out from something the model must compute (so printing it would give part of the
    answer away), pass ``abs_tol_note`` to describe it in words instead.
    """
    _check_name(name)
    if not isinstance(value, Computed):
        raise ExamGenerationError(
            f"answer {name!r} is a plain number; numeric answers must come from ctx.calc"
        )
    if rel_tol < 0 or abs_tol < 0 or (rel_tol == 0 and abs_tol == 0):
        raise ExamGenerationError(f"answer {name!r} needs a positive tolerance")
    if not math.isfinite(value):
        raise ExamGenerationError(f"answer {name!r} is not finite")
    if abs_tol == 0 and abs(float(value)) * rel_tol < _MIN_TOLERANCE:
        raise ExamGenerationError(
            f"answer {name!r} is zero or near zero; give it an abs_tol so a right answer can match"
        )
    return AnswerField(
        name=name,
        kind="number",
        value=float(value),
        describe=describe,
        rel_tol=rel_tol,
        abs_tol=abs_tol,
        calc_ref=value.ref,
        calc_path=value.path,
        abs_tol_note=abs_tol_note,
    )


def choice(name: str, value: str, options: Sequence[str], *, describe: str) -> AnswerField:
    """Exactly one of ``options``."""
    _check_name(name)
    opts = tuple(options)
    if len(opts) < 2 or len(set(opts)) != len(opts):
        raise ExamGenerationError(f"answer {name!r} needs two or more distinct options")
    if value not in opts:
        raise ExamGenerationError(f"answer {name!r}: {value!r} is not one of its options")
    return AnswerField(name=name, kind="choice", value=value, describe=describe, options=opts)


def flag(name: str, value: bool, *, describe: str) -> AnswerField:
    """A yes/no answer."""
    _check_name(name)
    return AnswerField(name=name, kind="flag", value=bool(value), describe=describe)


def pick(name: str, values: Iterable[str], options: Sequence[str], *, describe: str) -> AnswerField:
    """Every option that applies (possibly none); graded as an exact set."""
    _check_name(name)
    opts = tuple(options)
    chosen = sorted(set(values))
    if len(opts) < 2 or len(set(opts)) != len(opts):
        raise ExamGenerationError(f"answer {name!r} needs two or more distinct options")
    if any(v not in opts for v in chosen):
        raise ExamGenerationError(f"answer {name!r}: a picked value is not one of its options")
    return AnswerField(name=name, kind="pick", value=chosen, describe=describe, options=opts)


# --------------------------------------------------------------------------------------
# Generators
# --------------------------------------------------------------------------------------


@dataclass
class ItemDraft:
    """What a generator returns: the scenario, the data shown, and the answer key."""

    prompt: str
    answers: list[AnswerField]
    data: Mapping[str, JSONValue] | None = None


@dataclass
class GenContext:
    """Everything a generator may use. Randomness comes only from ``rng``/``np_rng``."""

    family: ExamFamily
    seed: int
    runner: SandboxRunner
    rng: random.Random = field(init=False)
    np_rng: np.random.Generator = field(init=False)
    calls: list[CalcResult] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.rng = random.Random(self.seed)  # noqa: S311 - exam data, not secrets
        self.np_rng = np.random.default_rng(self.seed)

    def calc(self, function: str, inputs: Mapping[str, JSONValue]) -> dict[str, Any]:
        """Run the tested function ``function`` (``area.name``) and return its outputs.

        Every number in the result is a :class:`Computed`. A failed run raises
        :class:`ExamGenerationError`, and the framework retries the item with a new draw.
        """
        result = self.runner.run(CalcRequest(function=function, inputs=_plain(dict(inputs))))
        self.calls.append(result)
        if not result.ok or result.outputs is None:
            raise ExamGenerationError(f"{function} failed: {result.error}")
        return _tag(result.outputs, result, "")


def _plain(value: Any) -> Any:
    """Inputs as plain JSON values (a Computed passed back into a calc becomes a float)."""
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, float | int):
        return float(value) if isinstance(value, Computed) else value
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple | np.ndarray):
        return [_plain(v) for v in value]
    return value


Generator = Callable[[GenContext], ItemDraft]

_GENERATORS: dict[str, Generator] = {}
_discovered = False


def generator(family_id: str) -> Callable[[Generator], Generator]:
    """Register ``fn`` as the generator for exam family ``family_id``."""

    def deco(fn: Generator) -> Generator:
        if family_id in _GENERATORS and _GENERATORS[family_id] is not fn:
            raise ValueError(f"exam family {family_id!r} already has a generator")
        _GENERATORS[family_id] = fn
        return fn

    return deco


def _discover() -> None:
    global _discovered
    if _discovered:
        return
    import importlib
    import pkgutil
    from importlib.metadata import entry_points

    pkg = importlib.import_module("questionme.exams.generators")

    for mod in pkgutil.iter_modules(pkg.__path__):
        if not mod.name.startswith("_"):
            importlib.import_module(f"{pkg.__name__}.{mod.name}")
    for ep in entry_points(group="questionme.exams"):
        ep.load()
    # Only now: a failed import must fail again next time, not leave a partial registry.
    _discovered = True


def registered_generators() -> dict[str, Generator]:
    """Every registered generator, keyed by exam family id."""
    _discover()
    return dict(_GENERATORS)


def missing_generators(pack: Pack) -> list[str]:
    """Family ids in ``pack``'s spec that have no generator yet."""
    gens = registered_generators()
    return [f.id for f in pack.exam_spec.families if f.id not in gens]


# --------------------------------------------------------------------------------------
# Building items
# --------------------------------------------------------------------------------------

_ANSWER_HINT = {
    "number": "a number",
    "choice": "exactly one of",
    "flag": "true or false",
    "pick": "a list of every option that applies (possibly empty) from",
}


def _sub_seed(seed: int, family_id: str, index: int, attempt: int) -> int:
    digest = hashlib.sha256(f"{seed}:{family_id}:{index}:{attempt}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def _tolerance_note(a: AnswerField) -> str:
    """Tell the model how close a number must be, so it knows how far it may round.

    Grading is ``math.isclose``: right when within the relative band or the absolute band,
    whichever is wider."""
    bands = []
    if a.rel_tol > 0:
        bands.append(f"{a.rel_tol * 100:g}% of the answer")
    if a.abs_tol > 0:
        bands.append(a.abs_tol_note or f"{a.abs_tol:g}")
    wider = ", whichever is wider" if len(bands) > 1 else ""
    return f"(Graded right within {' or '.join(bands)}{wider}.)"


def _render(draft: ItemDraft) -> str:
    parts = [draft.prompt.strip()]
    if draft.data:
        parts.append("Data (JSON):\n" + json.dumps(_plain(dict(draft.data)), sort_keys=True))
    lines = ["Answer with one JSON object with exactly these keys:"]
    for a in draft.answers:
        hint = _ANSWER_HINT[a.kind]
        opts = f" {json.dumps(list(a.options))}" if a.options else ""
        band = f" {_tolerance_note(a)}" if a.kind == "number" else ""
        lines.append(f"- {a.name}: {hint}{opts}. {a.describe}{band}")
    parts.append("\n".join(lines))
    return "\n\n".join(parts)


def _check_draft(draft: ItemDraft, family: ExamFamily, calls: Sequence[CalcResult]) -> None:
    if not draft.answers:
        raise ExamGenerationError(f"{family.id}: an item needs at least one answer")
    names = [a.name for a in draft.answers]
    if len(set(names)) != len(names):
        raise ExamGenerationError(f"{family.id}: duplicate answer names {names}")
    if family.answer_check.startswith("calc:"):
        from questionme.calc.capabilities import functions_for

        capability = family.answer_check.removeprefix("calc:")
        allowed = set(functions_for(capability))
        if not any(c.function in allowed and c.ok for c in calls):
            raise ExamGenerationError(
                f"{family.id}: answer_check is {family.answer_check} but no call went to "
                f"{sorted(allowed)}"
            )
    by_ref = {c.ref: c for c in calls if c.ok}
    for a in draft.answers:
        if a.kind != "number":
            continue
        call = by_ref.get(a.calc_ref or "")
        if call is None:
            raise ExamGenerationError(
                f"{family.id}: answer {a.name!r} cites a calculation from another item"
            )
        # The value must be what that call output at that path (not a hand-made Computed),
        # and not one of the call's own inputs echoed back.
        found = _at_path(call.outputs, a.calc_path or "")
        if not _is_number(found) or float(found) != a.value:
            raise ExamGenerationError(
                f"{family.id}: answer {a.name!r} does not match {a.calc_path!r} of its calculation"
            )
        echoed = call.inputs.get(a.calc_path or "")
        if (
            isinstance(echoed, int | float)
            and not isinstance(echoed, bool)
            and float(echoed) == a.value
        ):
            raise ExamGenerationError(
                f"{family.id}: answer {a.name!r} is an input of its calculation, not a result"
            )


_PATH_PART = re.compile(r"([^.\[\]]+)|\[(\d+)\]")


def _at_path(value: Any, path: str) -> Any:
    """The element of a calc's outputs at a ``Computed.path`` such as ``rows[2].lower``."""
    for key, index in _PATH_PART.findall(path):
        if key:
            if not isinstance(value, Mapping) or key not in value:
                return None
            value = value[key]
        else:
            i = int(index)
            if not isinstance(value, list) or i >= len(value):
                return None
            value = value[i]
    return value


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def build_item(
    family: ExamFamily, gen: Generator, *, seed: int, index: int, runner: SandboxRunner
) -> ExamItem:
    """Generate one item, retrying degenerate draws up to :data:`MAX_ATTEMPTS` times."""
    errors: list[str] = []
    for attempt in range(MAX_ATTEMPTS):
        sub = _sub_seed(seed, family.id, index, attempt)
        ctx = GenContext(family=family, seed=sub, runner=runner)
        try:
            draft = gen(ctx)
            _check_draft(draft, family, ctx.calls)
        except ExamGenerationError as exc:
            errors.append(str(exc))
            continue
        return ExamItem(
            id=f"{family.id}-{seed}-{index}",
            family=family.id,
            prompt=_render(draft),
            expected={a.name: a.expected() for a in draft.answers},
            calc_refs=sorted({c.ref for c in ctx.calls if c.ok}),
        )
    raise ExamGenerationError(
        f"{family.id}: no valid item after {MAX_ATTEMPTS} draws: {errors[-1]}"
    )


# --------------------------------------------------------------------------------------
# Grading
# --------------------------------------------------------------------------------------


_THOUSANDS = re.compile(r"^[+-]?\d{1,3}(,\d{3})+(\.\d+)?$")


def _as_float(v: object) -> float | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, int | float):
        try:
            f = float(v)
        except OverflowError:  # an int too large for a float
            return None
        return f if math.isfinite(f) else None
    if isinstance(v, str):
        # A typeset minus sign (U+2212) or a leading plus is still a plain number.
        s = v.strip().replace("\u2212", "-")
        if "," in s:
            if not _THOUSANDS.match(s):
                return None  # "0,05" may be a decimal comma; never guess
            s = s.replace(",", "")
        try:
            f = float(s)
        except (ValueError, OverflowError):
            return None
        return f if math.isfinite(f) else None
    return None


def _as_bool(v: object) -> bool | None:
    if isinstance(v, bool):
        return v
    if isinstance(v, str) and v.strip().lower() in {"true", "yes"}:
        return True
    if isinstance(v, str) and v.strip().lower() in {"false", "no"}:
        return False
    return None


def _norm(v: object) -> str | None:
    if isinstance(v, str):
        return v.strip().casefold()
    # Options such as ["1", "2", "3"] read as numbers, so a model may send 2 for "2".
    if isinstance(v, int) and not isinstance(v, bool):
        return str(v)
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return None


def _field_ok(spec: Mapping[str, Any], got: object) -> bool:
    kind = spec["kind"]
    want = spec["value"]
    if kind == "number":
        f = _as_float(got)
        return f is not None and math.isclose(
            f,
            float(want),
            rel_tol=float(spec.get("rel_tol", 0)),
            abs_tol=float(spec.get("abs_tol", 0)),
        )
    if kind == "choice":
        return _norm(got) is not None and _norm(got) == _norm(want)
    if kind == "flag":
        return _as_bool(got) is not None and _as_bool(got) == bool(want)
    if kind == "pick":
        if not isinstance(got, list):
            return False
        names = [_norm(x) for x in got]
        if any(n is None for n in names):
            return False
        return set(names) == {_norm(x) for x in want}
    return False


NO_ANSWER = "no parseable answer"
"""The grade detail for a reply that held no answer in the JSON format asked for."""


def grade_answer(item: ExamItem, answer: object) -> ExamGrade:
    """Correct only if every expected key is present and right. Extra keys are ignored."""
    if not isinstance(answer, Mapping):
        return ExamGrade(item_id=item.id, correct=False, detail=NO_ANSWER)
    if not item.expected:
        return ExamGrade(item_id=item.id, correct=False, detail="item has no answer key")
    wrong = [
        name
        for name, spec in item.expected.items()
        if not isinstance(spec, Mapping) or not _field_ok(spec, answer.get(name))
    ]
    if wrong:
        return ExamGrade(item_id=item.id, correct=False, detail="wrong: " + ", ".join(wrong))
    return ExamGrade(item_id=item.id, correct=True)


def answer_schema(item: ExamItem) -> dict[str, JSONValue]:
    """JSON Schema for the answer, for providers that support structured output."""
    props: dict[str, JSONValue] = {}
    for name, spec in item.expected.items():
        kind = spec["kind"]
        if kind == "number":
            props[name] = {"type": "number"}
        elif kind == "choice":
            props[name] = {"type": "string", "enum": list(spec["options"])}
        elif kind == "flag":
            props[name] = {"type": "boolean"}
        else:
            props[name] = {
                "type": "array",
                "items": {"type": "string", "enum": list(spec["options"])},
            }
    return {
        "type": "object",
        "properties": props,
        "required": sorted(props),
        "additionalProperties": False,
    }


# --------------------------------------------------------------------------------------
# The pack exam
# --------------------------------------------------------------------------------------


@dataclass
class PackExam:
    """A pack's exam: satisfies :class:`questionme.packs.base.Exam`."""

    pack: Pack
    runner: SandboxRunner
    _gens: dict[str, Generator] = field(default_factory=dict)

    @property
    def domain(self) -> Domain:
        return self.pack.domain

    @property
    def version(self) -> str:
        return self.pack.version

    @property
    def pack_ref(self) -> str:
        return self.pack.ref

    @property
    def pass_threshold(self) -> float:
        return self.pack.exam_spec.pass_threshold

    @property
    def items_per_run(self) -> int:
        return self.pack.exam_spec.items_per_run

    def generate(self, seed: int, n: int | None = None) -> list[ExamItem]:
        """``n`` items (default ``items_per_run``), cycling through every family so each
        is covered once ``n`` reaches the family count. Same seed, same prompts and keys
        (``calc_refs`` name each run's own calculations)."""
        count = self.items_per_run if n is None else n
        families = list(self.pack.exam_spec.families)
        order = families[:]
        random.Random(seed).shuffle(order)  # noqa: S311 - reproducible order
        items = []
        for i in range(count):
            fam = order[i % len(order)]
            items.append(
                build_item(fam, self._gens[fam.id], seed=seed, index=i, runner=self.runner)
            )
        return items

    def grade(self, item: ExamItem, answer: Mapping[str, object]) -> ExamGrade:
        return grade_answer(item, answer)


def build_exam(pack: Pack, runner: SandboxRunner | None = None) -> PackExam | None:
    """The pack's exam, or ``None`` while any of its families still lacks a generator.

    ``runner`` defaults to the in-process runner: exam answer keys only ever call tested,
    registered functions, so isolation adds nothing but time. Pass
    :func:`questionme.sandbox.default_runner` to run them isolated anyway.
    """
    if missing_generators(pack):
        return None
    if runner is None:
        from questionme.sandbox import InProcessRunner

        runner = InProcessRunner()
    gens = registered_generators()
    return PackExam(
        pack=pack, runner=runner, _gens={f.id: gens[f.id] for f in pack.exam_spec.families}
    )
