"""How a tested calculation is declared.

A calculation is a plain function from one Pydantic input model to one output model::

    @calc("stats.wilson_interval")
    def wilson_interval(inputs: WilsonInput) -> WilsonOutput: ...

The decorator wraps it in a :class:`TestedCalc` (which satisfies
:class:`~questionme.sandbox.base.CalcFunction`) and adds it to the module-level list that
:func:`questionme.calc.registry` builds from. Rules every calculation follows:

* Pure and deterministic. Randomness takes an explicit ``seed``.
* Inputs are validated (no NaN or infinity, unknown fields refused).
* Outputs are JSON-safe: an undefined number is ``None``, never NaN or infinity.
* Domain problems (too few observations, a matrix that is not square) raise
  :class:`CalcError` with a message a person can act on.
* Anything the reader should weigh (a small sample, an assumption the data contradict)
  goes in ``warnings`` rather than being silently absorbed.
"""

from __future__ import annotations

import inspect
import json
import math
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any, ClassVar, cast, get_type_hints

from pydantic import BaseModel, ConfigDict, Field

from questionme.sandbox.base import CALC_NAME_PATTERN

__all__ = [
    "CalcError",
    "CalcInput",
    "CalcOutput",
    "CalcRecord",
    "TestedCalc",
    "all_calcs",
    "calc",
    "clean",
    "finite",
]

_NAME_RE = re.compile(CALC_NAME_PATTERN)


class CalcError(ValueError):
    """The inputs are valid JSON but the calculation cannot be done on them."""


class CalcInput(BaseModel):
    """Base for calculation inputs: strict about unknown fields, no NaN or infinity."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, frozen=True)


class CalcOutput(BaseModel):
    """Base for calculation outputs."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    warnings: list[str] = Field(default_factory=list)
    """Things the reader should weigh: small samples, violated assumptions, edge cases."""


class CalcRecord(BaseModel):
    """Base for rows nested inside an output (no ``warnings`` of their own)."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class TestedCalc[InT: CalcInput, OutT: CalcOutput]:
    """A registered calculation. Call it with an input model instance or a plain dict."""

    __test__ = False  # not a pytest test class, despite the name

    name: ClassVar[str]
    version: ClassVar[str]
    summary: ClassVar[str]
    input_model: ClassVar[type[BaseModel]]
    output_model: ClassVar[type[BaseModel]]
    _fn: ClassVar[Callable[[Any], BaseModel]]

    def __call__(self, inputs: InT | Mapping[str, Any]) -> OutT:
        model = (
            inputs
            if isinstance(inputs, self.input_model)
            else self.input_model.model_validate(inputs)
        )
        out = type(self)._fn(model)
        if not isinstance(out, self.output_model):
            raise TypeError(f"{self.name} returned {type(out).__name__}")
        _check_json_safe(out, self.name)
        return cast(OutT, out)

    def describe(self) -> dict[str, Any]:
        """Name, version, summary and JSON schemas, for tool listings."""
        return {
            "name": self.name,
            "version": self.version,
            "summary": self.summary,
            "input_schema": self.input_model.model_json_schema(),
            "output_schema": self.output_model.model_json_schema(),
        }

    def __repr__(self) -> str:
        return f"<calc {self.name} v{self.version}>"


_ALL: list[TestedCalc[Any, Any]] = []


def calc[InT: CalcInput, OutT: CalcOutput](
    name: str, version: str = "1"
) -> Callable[[Callable[[InT], OutT]], TestedCalc[InT, OutT]]:
    """Register ``fn`` as the tested calculation ``name``.

    The input and output models are read from the function's type hints. The returned
    :class:`TestedCalc` is callable with an input model or a plain dict.
    """
    if not _NAME_RE.match(name):
        raise ValueError(f"calculation name {name!r} must look like 'area.function'")

    def deco(fn: Callable[[InT], OutT]) -> TestedCalc[InT, OutT]:
        hints = get_type_hints(fn)
        params = list(inspect.signature(fn).parameters)
        if len(params) != 1:
            raise TypeError(f"{name}: a calculation takes exactly one input model")
        in_model = hints[params[0]]
        out_model = hints["return"]
        if not (isinstance(in_model, type) and issubclass(in_model, CalcInput)):
            raise TypeError(f"{name}: input must be a CalcInput subclass")
        if not (isinstance(out_model, type) and issubclass(out_model, CalcOutput)):
            raise TypeError(f"{name}: output must be a CalcOutput subclass")
        if any(c.name == name for c in _ALL):
            raise ValueError(f"calculation {name!r} declared twice")
        doc = inspect.getdoc(fn) or ""
        cls = type(
            "Calc_" + name.replace(".", "_"),
            (TestedCalc,),
            {
                "name": name,
                "version": version,
                "summary": doc.split("\n\n", 1)[0].replace("\n", " "),
                "input_model": in_model,
                "output_model": out_model,
                "_fn": staticmethod(fn),
                "__doc__": doc,
            },
        )
        instance: TestedCalc[InT, OutT] = cls()
        _ALL.append(instance)
        return instance

    return deco


def all_calcs() -> list[TestedCalc[Any, Any]]:
    return list(_ALL)


# --------------------------------------------------------------------------------------
# Helpers for JSON-safe numbers
# --------------------------------------------------------------------------------------


def finite(x: Any) -> float | None:
    """``float(x)``, or ``None`` when it is NaN or infinite."""
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def clean(values: Sequence[Any]) -> list[float | None]:
    return [finite(v) for v in values]


def _check_json_safe(out: BaseModel, name: str) -> None:
    try:
        json.dumps(out.model_dump(mode="json"), allow_nan=False)
    except ValueError as exc:
        raise CalcError(f"{name} produced a non-finite number: {exc}") from exc
