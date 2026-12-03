"""Calculation contracts: tested functions, and the sandbox that runs them.

Code computes every number; the model only reasons. Workstream W5 implements the functions
(``calc/``) and the runner (``sandbox/``). Rules:

* A :class:`CalcFunction` is pure: typed inputs in, typed outputs out, no I/O, deterministic
  for a given input (randomness takes an explicit seed).
* Every number shown in a question comes from a :class:`CalcResult` and is cited by its
  :attr:`CalcResult.ref` (``calc:<run id>``) in :class:`~questionme.schemas.Figure`.
* The runner executes in a separate process with no network and writes only to a scratch
  folder. Model-written code (step 6) runs only there and is labelled ``model_written``.
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum
from typing import Any, ClassVar, Protocol, runtime_checkable

from pydantic import AwareDatetime, BaseModel, Field

from questionme.schemas import JSONValue, QMModel, new_id, utcnow

CALC_NAME_PATTERN = r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$"


class CodeOrigin(StrEnum):
    TESTED = "tested"
    """A function from ``calc/`` with reference tests."""
    MODEL_WRITTEN = "model_written"
    """Code the model wrote; only ever run in the sandbox and labelled as such."""


@runtime_checkable
class CalcFunction(Protocol):
    """A tested calculation, such as ``options.black_scholes`` or ``stats.bootstrap_ci``."""

    name: ClassVar[str]
    """Dotted name, ``<area>.<function>``."""
    version: ClassVar[str]
    input_model: ClassVar[type[BaseModel]]
    output_model: ClassVar[type[BaseModel]]

    def __call__(self, inputs: Any) -> BaseModel:
        """Compute. ``inputs`` is an instance of ``input_model``; returns ``output_model``."""
        ...


class CalcRequest(QMModel):
    function: str = Field(pattern=CALC_NAME_PATTERN)
    inputs: dict[str, JSONValue]
    origin: CodeOrigin = CodeOrigin.TESTED
    code: str | None = None
    """Source for model-written code only; must be ``None`` for tested functions."""
    timeout_s: float = Field(default=30, gt=0, le=600)


class CalcResult(QMModel):
    run_id: str = Field(default_factory=lambda: new_id("calc")[5:])
    function: str
    function_version: str | None = None
    origin: CodeOrigin
    inputs: dict[str, JSONValue]
    outputs: dict[str, JSONValue] | None = None
    ok: bool
    error: str | None = None
    sandboxed: bool
    """True when run in the isolated runner; False only for in-process tested functions."""
    started_at: AwareDatetime = Field(default_factory=utcnow)
    duration_ms: int | None = Field(default=None, ge=0)

    @property
    def ref(self) -> str:
        """Citation used by :class:`~questionme.schemas.Figure.calc_ref`."""
        return f"calc:{self.run_id}"


class SandboxError(RuntimeError):
    pass


@runtime_checkable
class SandboxRunner(Protocol):
    """Runs calculations in an isolated process (no network, scratch-only writes)."""

    def run(self, request: CalcRequest) -> CalcResult: ...


class CalcRegistry:
    """Name -> tested function. W5 registers its functions; the pipeline looks them up."""

    def __init__(self, functions: Iterable[CalcFunction] = ()) -> None:
        self._functions: dict[str, CalcFunction] = {}
        for fn in functions:
            self.register(fn)

    def register(self, fn: CalcFunction) -> CalcFunction:
        if fn.name in self._functions:
            raise ValueError(f"calculation {fn.name!r} already registered")
        self._functions[fn.name] = fn
        return fn

    def get(self, name: str) -> CalcFunction:
        try:
            return self._functions[name]
        except KeyError:
            raise KeyError(f"no calculation named {name!r}") from None

    def names(self) -> list[str]:
        return sorted(self._functions)

    def __contains__(self, name: object) -> bool:
        return name in self._functions
