"""Evidence: what was checked, and whether it supports or contradicts a premise.

No tap verifies a claim. Evidence only becomes ``supported`` or ``contradicted`` through a
:class:`Verification` that cites the check and its scope, performed by QuestionMe's own
tools, never by a user's tap or an assistant's proposal.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any, ClassVar, Self

from pydantic import AwareDatetime, Field, model_validator

from questionme.schemas.common import (
    Actor,
    ActorKind,
    QMModel,
    Record,
    RecordId,
    SourceRef,
    utcnow,
)


class EvidenceStatus(StrEnum):
    UNCHECKED = "unchecked"
    INSUFFICIENT = "insufficient"
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    STALE = "stale"


class VerificationMethod(StrEnum):
    SANDBOX = "sandbox"
    """Recomputed by a tested calculation function in the sandbox."""
    TOOL = "tool"
    """Checked with a read-only connector or tool call."""
    SOURCE = "source"
    """Checked against a cited source."""


#: Actors allowed to perform a verification. Users and assistants are deliberately absent.
VERIFIER_KINDS: frozenset[ActorKind] = frozenset(
    {ActorKind.SYSTEM, ActorKind.SCHEDULER, ActorKind.CI}
)


class Verification(QMModel):
    method: VerificationMethod
    check_ref: str = Field(min_length=1, max_length=500)
    """What ran: a calc run id (``calc:<run id>``), a check id, a tool call."""
    scope: str = Field(min_length=1, max_length=2000)
    """What exactly it covers, such as "fills from 2026-10-01 to 2026-11-30"."""
    performed_at: AwareDatetime = Field(default_factory=utcnow)
    performed_by: Actor = Field(default_factory=Actor.system)

    @model_validator(mode="after")
    def _no_taps(self) -> Self:
        if self.performed_by.kind not in VERIFIER_KINDS:
            raise ValueError("verification is performed by QuestionMe's checks, never by a tap")
        return self


class Evidence(Record):
    kind_name: ClassVar[str] = "evidence"

    target_id: RecordId
    question_id: RecordId | None = None
    claim_ids: list[RecordId] = Field(default_factory=list)
    snapshot_id: RecordId | None = None
    summary: str = Field(min_length=1, max_length=4000)
    status: EvidenceStatus = EvidenceStatus.UNCHECKED
    sources: list[SourceRef] = Field(default_factory=list)
    verification: Verification | None = None
    updated_at: AwareDatetime = Field(default_factory=utcnow)
    stale_since: AwareDatetime | None = None
    """When something it depends on changed (set together with status ``stale``)."""
    stale_reason: str | None = Field(default=None, max_length=2000)
    status_before_stale: EvidenceStatus | None = None
    """What it showed before it went stale, kept for history; it no longer counts."""

    @model_validator(mode="before")
    @classmethod
    def _legacy_stale(cls, data: Any) -> Any:
        """Evidence stored as ``stale`` before ``stale_since`` existed still loads."""
        if (
            isinstance(data, dict)
            and data.get("status") in (EvidenceStatus.STALE, EvidenceStatus.STALE.value)
            and data.get("stale_since") is None
        ):
            data = {**data, "stale_since": data.get("updated_at") or data.get("created_at")}
        return data

    @model_validator(mode="after")
    def _verified_states_need_verification(self) -> Self:
        if (
            self.status in (EvidenceStatus.SUPPORTED, EvidenceStatus.CONTRADICTED)
            and self.verification is None
        ):
            raise ValueError(f"evidence can only be {self.status} with a verification")
        if (self.status is EvidenceStatus.STALE) != (self.stale_since is not None):
            raise ValueError("stale evidence records stale_since, and only stale evidence does")
        return self
