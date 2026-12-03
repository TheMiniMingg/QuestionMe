"""Pack, check and exam contracts.

A pack is per-domain knowledge, checks and an exam (Roadmap v3, "Packs"). Workstream W7 owns
the on-disk format and the loader (``packs/loader.py``) and trigger evaluator
(``packs/triggers.py``); this module only fixes the shapes the pipeline relies on.

On disk (W7's format)::

    src/questionme/packs/<pack_id>/
      pack.toml          id, name, version (semver), domain (roadmap number), wave, depends_on
      sources.toml       one entry per cited public source
      knowledge/*.md     paraphrased notes, each claim tagged with a citation key
      checks/<ID>.toml   one check per file, in the policy format (see CheckSpec)
      exam/spec.toml     item families for the exam generator

Checks are evaluated with three-valued logic: a fact that is missing gives
``insufficient_context``, never a silent false or zero.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Protocol, runtime_checkable

from pydantic import Field

from questionme.schemas import Domain, JSONValue, QMModel, QuestionCategory, Severity

SEMVER_PATTERN = r"^\d+\.\d+\.\d+([\-+][0-9A-Za-z.\-]+)?$"
PACK_ID_PATTERN = r"^[a-z0-9_\-]+$"


def pack_ref(pack_id: str, version: str) -> str:
    """``pack_id@version``, the form stored on questions and exam results."""
    return f"{pack_id}@{version}"


# --------------------------------------------------------------------------------------
# Check evaluation
# --------------------------------------------------------------------------------------


class CheckOutcome(StrEnum):
    TRIGGERED = "triggered"
    CLEAR = "clear"
    INSUFFICIENT_CONTEXT = "insufficient_context"


class CheckResult(QMModel):
    check_id: str
    check_version: str
    outcome: CheckOutcome
    missing_facts: list[str] = Field(default_factory=list)
    """Facts the trigger needed but did not get (set when outcome is insufficient_context)."""
    detail: str | None = None


# --------------------------------------------------------------------------------------
# Optional data models for the policy format. A loader may use these or its own classes,
# as long as the objects it returns satisfy the protocols below.
# --------------------------------------------------------------------------------------


class Citation(QMModel):
    key: str = Field(min_length=1, max_length=100)
    title: str
    authors: list[str] = Field(default_factory=list)
    year: int | None = None
    publisher: str | None = None
    url: str | None = None
    kind: str | None = None
    """``regulator``, ``exchange``, ``textbook``, ``paper``..."""


class FactSpec(QMModel):
    name: str = Field(pattern=r"^[a-z_][a-z0-9_]*$")
    description: str


class ReopenRule(QMModel):
    """How big a change reopens a resolved question (so a normal price move does not)."""

    fact: str
    absolute: float | None = None
    relative: float | None = None


class CheckSpec(QMModel):
    """One check in the roadmap's policy format, e.g. ``FIN-BT-001``."""

    id: str = Field(min_length=1, max_length=100)
    title: str
    version: str = Field(pattern=SEMVER_PATTERN)
    severity: Severity = Severity.MEDIUM
    categories: list[QuestionCategory] = Field(default_factory=list)
    applies_when: str
    context_needed: list[FactSpec] = Field(default_factory=list)
    investigate: list[str] = Field(default_factory=list)
    calc_functions: list[str] = Field(default_factory=list)
    """Names of calculation functions the investigation uses (see sandbox/base.py)."""
    trigger: str
    """Whitelisted boolean expression over the named facts (evaluated by packs/triggers.py)."""
    question_pattern: str
    resolving_evidence: str
    reopen: list[ReopenRule] = Field(default_factory=list)
    knowledge_refs: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    """Citation keys."""
    fixtures: list[dict[str, JSONValue]] = Field(default_factory=list)
    """Regression fixtures: facts and the expected outcome."""


class PackManifest(QMModel):
    id: str = Field(pattern=PACK_ID_PATTERN)
    name: str
    version: str = Field(pattern=SEMVER_PATTERN)
    domain: Domain
    wave: int = Field(ge=1, le=3)
    summary: str = ""
    depends_on: list[str] = Field(default_factory=list)

    @property
    def ref(self) -> str:
        return pack_ref(self.id, self.version)


class KnowledgeDoc(QMModel):
    path: str
    """Relative path inside the pack, such as ``knowledge/early-exercise.md``."""
    text: str
    citation_keys: list[str] = Field(default_factory=list)


class ExamItem(QMModel):
    id: str
    family: str
    prompt: str
    expected: dict[str, JSONValue]
    """The answer key, computed by calculation functions, never by a model."""
    calc_refs: list[str] = Field(default_factory=list)
    held_out: bool = False


class ExamGrade(QMModel):
    item_id: str
    correct: bool
    detail: str | None = None


# --------------------------------------------------------------------------------------
# Protocols
# --------------------------------------------------------------------------------------


@runtime_checkable
class Check(Protocol):
    @property
    def id(self) -> str: ...

    @property
    def version(self) -> str: ...

    def evaluate(self, facts: Mapping[str, object]) -> CheckResult:
        """Evaluate the trigger against named facts. Missing facts give insufficient_context."""
        ...


@runtime_checkable
class Exam(Protocol):
    """A domain exam. Items use fresh numbers on every run so they cannot be memorised."""

    @property
    def domain(self) -> Domain: ...

    @property
    def version(self) -> str: ...

    @property
    def pass_threshold(self) -> float: ...

    def generate(self, seed: int, n: int) -> Sequence[ExamItem]: ...

    def grade(self, item: ExamItem, answer: Mapping[str, object]) -> ExamGrade: ...


@runtime_checkable
class Pack(Protocol):
    @property
    def id(self) -> str: ...

    @property
    def version(self) -> str: ...

    @property
    def domain(self) -> Domain: ...

    def checks(self) -> Sequence[Check]: ...

    def knowledge(self) -> Sequence[KnowledgeDoc]: ...

    def exam(self) -> Exam | None: ...
