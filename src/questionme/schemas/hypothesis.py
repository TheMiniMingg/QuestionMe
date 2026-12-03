"""Hypotheses and findings: the working material of the review loop.

A review is an iterative, evidence-driven loop: frame the target, hypothesize what could be
wrong or missing, investigate with tools, test and revise, and stop on budget or when an
iteration changes nothing material. QuestionMe never asks the user anything its own tools
can reliably answer, so:

* a hypothesis QuestionMe settles itself becomes a :class:`Finding` (shown, not asked);
* only a hypothesis left ``unresolved`` after investigation can become a Question.
"""

from __future__ import annotations

from enum import StrEnum
from typing import ClassVar, Self

from pydantic import AwareDatetime, Field, model_validator

from questionme.schemas.common import (
    Domain,
    JSONValue,
    Record,
    RecordId,
    Severity,
    SourceRef,
    utcnow,
)
from questionme.schemas.question import Figure, QuestionProvenance


class HypothesisKind(StrEnum):
    BLIND_SPOT = "blind_spot"
    """Something relevant that was not considered at all."""
    HIDDEN_ASSUMPTION = "hidden_assumption"
    """Something taken for granted that may not hold."""
    CONTRADICTION = "contradiction"
    """Two sources, intents or behaviours that disagree."""
    FAILURE_MODE = "failure_mode"
    """A way it could break or lose money."""
    UNKNOWN = "unknown"
    """A consequential gap in what is known."""


class HypothesisStatus(StrEnum):
    OPEN = "open"
    """Proposed, not yet investigated to a conclusion."""
    SUPPORTED = "supported"
    """Evidence shows the suspected problem is real (settled; becomes a Finding)."""
    REFUTED = "refuted"
    """Evidence shows it is not a problem (settled; becomes a Finding)."""
    UNRESOLVED = "unresolved"
    """Investigated, and the tools could not settle it. Only these may become Questions."""


SETTLED_STATUSES: frozenset[HypothesisStatus] = frozenset(
    {HypothesisStatus.SUPPORTED, HypothesisStatus.REFUTED}
)


class Hypothesis(Record):
    kind_name: ClassVar[str] = "hypothesis"

    target_id: RecordId
    review_id: RecordId | None = None
    iteration: int = Field(default=1, ge=1)
    """Review iteration that proposed it."""
    kind: HypothesisKind
    statement: str = Field(min_length=1, max_length=2000)
    stake: str = Field(min_length=1, max_length=2000)
    """What it would cost if true: the consequence, in plain words."""
    stake_severity: Severity = Severity.MEDIUM
    """Used to investigate the most consequential hypotheses first."""
    domains: list[Domain] = Field(default_factory=list)
    status: HypothesisStatus = HypothesisStatus.OPEN
    evidence_ids: list[RecordId] = Field(default_factory=list)
    claim_ids: list[RecordId] = Field(default_factory=list)
    sources: list[SourceRef] = Field(default_factory=list)
    provenance: QuestionProvenance | None = None
    """Model, packs and check that proposed it (None when a deterministic check did)."""
    resolution_note: str | None = Field(default=None, max_length=4000)
    """Why it was settled, or why the tools could not settle it."""
    updated_at: AwareDatetime = Field(default_factory=utcnow)
    facts: dict[str, JSONValue] = Field(default_factory=dict)
    """Named facts a pack check established (from tested calculations or cited sources).
    Kept so a later review can apply the check's reopen thresholds to the change."""

    @property
    def is_settled(self) -> bool:
        return self.status in SETTLED_STATUSES

    @model_validator(mode="after")
    def _settled_needs_evidence(self) -> Self:
        if self.status in SETTLED_STATUSES and not self.evidence_ids:
            raise ValueError(f"a {self.status} hypothesis must link the evidence that settled it")
        if self.status is HypothesisStatus.UNRESOLVED and not self.resolution_note:
            raise ValueError("an unresolved hypothesis must say why the tools could not settle it")
        return self


class Finding(Record):
    """A hypothesis QuestionMe settled itself with evidence. Reported, never asked."""

    kind_name: ClassVar[str] = "finding"

    target_id: RecordId
    review_id: RecordId | None = None
    hypothesis_id: RecordId
    outcome: HypothesisStatus
    """``supported`` (the problem is real) or ``refuted`` (checked, not a problem)."""
    summary: str = Field(min_length=1, max_length=2000)
    severity: Severity = Severity.MEDIUM
    domains: list[Domain] = Field(default_factory=list)
    evidence_ids: list[RecordId] = Field(min_length=1)
    figures: list[Figure] = Field(default_factory=list)

    @model_validator(mode="after")
    def _settled_outcome(self) -> Self:
        if self.outcome not in SETTLED_STATUSES:
            raise ValueError("a finding's outcome is supported or refuted")
        return self
