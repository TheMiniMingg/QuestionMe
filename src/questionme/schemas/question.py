"""Questions: the product. Each names a suspected problem, why it matters, what resolves it."""

from __future__ import annotations

import re
from enum import StrEnum
from typing import ClassVar, Self

from pydantic import AwareDatetime, Field, field_validator, model_validator

from questionme.schemas.common import Actor, Domain, QMModel, Record, RecordId, Severity, utcnow
from questionme.schemas.presentation import Presentation


class QuestionKind(StrEnum):
    CLARIFYING = "clarifying"
    """Asks for missing intent or context before substantive questions (gate not ready)."""
    SUBSTANTIVE = "substantive"
    """Names a suspected problem. Needs evidence or an explicit hypothetical premise."""
    CONSTRUCTIVE = "constructive"
    """An alternative or opportunity, not a defect. Same grounding rule as substantive."""


class QuestionCategory(StrEnum):
    """Labels shown with each question. A question can carry several."""

    EDGE_CASE = "edge_case"
    LOGIC_FLAW = "logic_flaw"
    ASSUMPTION = "assumption"
    DATA_INTEGRITY = "data_integrity"
    TIMING = "timing"
    RISK = "risk"
    EXECUTION = "execution"
    PROCESS = "process"
    MISSING_CONTEXT = "missing_context"
    ALTERNATIVE = "alternative"


class QuestionStatus(StrEnum):
    """Response state. Only the user's own taps move a question out of ``open``."""

    OPEN = "open"
    ADDRESSED_NO_ACTION = "addressed_no_action"
    """Thumbs up."""
    ADDRESSED_NEEDS_WORK = "addressed_needs_work"
    """Thumbs down; opens a follow-up."""
    DEFERRED = "deferred"
    DISMISSED = "dismissed"
    """Bad question, with an optional reason."""


class QualitySignal(StrEnum):
    NONE = "none"
    GOOD = "good"
    """The user tapped "!"."""


class Figure(QMModel):
    """A number shown in a question. It must come from a recorded calculation, never a model."""

    label: str = Field(min_length=1, max_length=200)
    value: str = Field(min_length=1, max_length=100)
    """Display form, such as ``0.42`` or ``-18%``."""
    calc_ref: str = Field(pattern=r"^calc:[A-Za-z0-9_.:\-]+$")
    """``calc:<run id>`` of the sandbox run that produced it."""


class CheckedItem(QMModel):
    """Something QuestionMe checked before deciding it had to ask."""

    what: str = Field(min_length=1, max_length=1000)
    ref: str | None = Field(default=None, max_length=500)
    """Evidence id, ``calc:<run id>``, tool call or source locator, when there is one."""


class QuestionPoint(QMModel):
    """A place a question is about, named by the model as one of the review's own reads
    (and lines in it), then checked and resolved by code: the locator is the read's, never
    model text, and the lines exist in what was read."""

    locator: str = Field(min_length=1, max_length=2000)
    lines: tuple[int, int] | None = None
    """First and last line (1-based) in the text that was read, when the question is about
    specific lines."""
    ref: str | None = Field(default=None, max_length=200)
    """The ``tool:<call id>`` read it came from."""

    @field_validator("lines")
    @classmethod
    def _ordered(cls, v: tuple[int, int] | None) -> tuple[int, int] | None:
        if v is not None and not 1 <= v[0] <= v[1]:
            raise ValueError("lines must be 1-based and in order")
        return v


class QuestionProvenance(QMModel):
    """Enough to explain and reproduce how a question was produced."""

    provider: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=200)
    """The exact model version that returned the output, not an alias."""
    pack_refs: list[str] = Field(default_factory=list)
    """``pack_id@version`` for each pack that contributed."""
    check_id: str | None = Field(default=None, max_length=100)
    """The pack check that triggered it, such as ``FIN-BT-001``, if any."""
    prompt_id: str | None = Field(default=None, max_length=200)
    prompt_hash: str | None = None

    @field_validator("pack_refs")
    @classmethod
    def _pack_ref_format(cls, refs: list[str]) -> list[str]:
        for ref in refs:
            if not re.fullmatch(r"[a-z0-9_\-]+@\d+\.\d+\.\d+([\-+][0-9A-Za-z.\-]+)?", ref):
                raise ValueError(f"pack ref {ref!r} must look like 'pack_id@1.2.3'")
        return refs


class Reopen(QMModel):
    """A closed question put back to ``open`` because what it depends on changed materially.

    Reopening is QuestionMe's own act (never a tap), so it is recorded on the question with
    the reason and the review or snapshot that showed the change.
    """

    at: AwareDatetime = Field(default_factory=utcnow)
    by: Actor = Field(default_factory=Actor.system)
    previous_status: QuestionStatus
    reason: str = Field(min_length=1, max_length=2000)
    review_id: RecordId | None = None
    snapshot_id: RecordId | None = None


class Question(Record):
    kind_name: ClassVar[str] = "question"

    target_id: RecordId
    review_id: RecordId | None = None
    snapshot_id: RecordId | None = None
    hypothesis_id: RecordId | None = None
    """The unresolved hypothesis this asks about. Required except for clarifying questions."""
    kind: QuestionKind = QuestionKind.SUBSTANTIVE
    text: str = Field(min_length=1, max_length=1000)
    why_it_matters: str = Field(min_length=1, max_length=2000)
    what_would_resolve: str = Field(min_length=1, max_length=2000)
    categories: list[QuestionCategory] = Field(default_factory=list)
    domains: list[Domain] = Field(default_factory=list)
    severity: Severity = Severity.MEDIUM
    priorities: list[str] = Field(default_factory=list, max_length=30)
    """Names of the user's priorities this touches (``settings.priorities``); its severity is
    at least theirs, and this says why."""
    hypothetical_premise: str | None = Field(default=None, max_length=2000)
    """Set when the premise could not be verified and the question is shown as a hypothetical."""
    evidence_ids: list[RecordId] = Field(default_factory=list)
    claim_ids: list[RecordId] = Field(default_factory=list)
    figures: list[Figure] = Field(default_factory=list)
    checked: list[CheckedItem] = Field(default_factory=list)
    """What QuestionMe checked itself before asking."""
    why_tools_cannot_answer: str = Field(min_length=1, max_length=2000)
    """Why its own tools could not settle this, so only the user can."""
    provenance: QuestionProvenance
    status: QuestionStatus = QuestionStatus.OPEN
    quality: QualitySignal = QualitySignal.NONE
    follow_up_of: RecordId | None = None
    updated_at: AwareDatetime = Field(default_factory=utcnow)
    fingerprint: str | None = Field(default=None, max_length=200)
    """What it asks about, independent of wording (target, check or hypothesis). Used to
    find the same question asked again in a later review."""
    stale_since: AwareDatetime | None = None
    """Set when evidence or claims it rests on went stale; the next review rechecks it."""
    reopens: list[Reopen] = Field(default_factory=list)
    """Each time QuestionMe put it back to ``open`` after a material change."""
    presentation: Presentation | None = None
    """A chart, table, comparison, timeline, diagram, worked example or code excerpt that
    shows the question better than words alone. ``None`` (plain text) is the default."""
    points: list[QuestionPoint] = Field(default_factory=list, max_length=3)
    """What exactly it is about (a file and lines, a page), when that is narrower than its
    evidence: shown first under "Where to look"."""

    @property
    def is_hypothetical(self) -> bool:
        return self.hypothetical_premise is not None

    @model_validator(mode="after")
    def _grounding(self) -> Self:
        if self.kind is QuestionKind.CLARIFYING:
            return self
        if self.hypothesis_id is None:
            raise ValueError(f"a {self.kind} question must link to an unresolved hypothesis")
        if not self.checked:
            raise ValueError(f"a {self.kind} question must list what QuestionMe checked first")
        if not (self.evidence_ids or self.hypothetical_premise):
            raise ValueError(
                f"a {self.kind} question needs evidence or an explicit hypothetical premise"
            )
        return self
