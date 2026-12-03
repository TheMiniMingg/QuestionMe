"""Claims: the sourced statements that make up QuestionMe's understanding of a target.

Understanding is a set of sourced claims, not a confidence score. Declared, documented and
inferred intent and observed behaviour are separate kinds, so a contradiction between them
shows instead of being smoothed over.
"""

from __future__ import annotations

from enum import StrEnum
from typing import ClassVar, Self

from pydantic import Field, model_validator

from questionme.schemas.common import Actor, Record, RecordId, SourceRef


class ClaimKind(StrEnum):
    DECLARED_INTENT = "declared_intent"
    """What the user says it is for."""
    DOCUMENTED_INTENT = "documented_intent"
    """What its docs, comments or README say it is for."""
    INFERRED_INTENT = "inferred_intent"
    """What QuestionMe infers it is for."""
    OBSERVED_BEHAVIOUR = "observed_behaviour"
    """What it actually does, from code, data or outputs."""
    FACT = "fact"
    ASSUMPTION = "assumption"


class ClaimProvenance(StrEnum):
    SOURCED = "sourced"
    """Cites at least one source."""
    INFERRED = "inferred"
    """Reasoned by QuestionMe; may cite the sources it reasoned from."""
    CONFIRMED = "confirmed"
    """Confirmed by the user directly."""


class ClaimStatus(StrEnum):
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    DISPUTED = "disputed"
    STALE = "stale"


class Claim(Record):
    kind_name: ClassVar[str] = "claim"

    target_id: RecordId
    snapshot_id: RecordId | None = None
    statement: str = Field(min_length=1, max_length=4000)
    kind: ClaimKind
    provenance: ClaimProvenance
    sources: list[SourceRef] = Field(default_factory=list)
    confirmed_by: Actor | None = None
    status: ClaimStatus = ClaimStatus.ACTIVE
    supersedes: RecordId | None = None

    @model_validator(mode="after")
    def _provenance_rules(self) -> Self:
        if self.provenance is ClaimProvenance.SOURCED and not self.sources:
            raise ValueError("a sourced claim must cite at least one source")
        if self.provenance is ClaimProvenance.CONFIRMED:
            if self.confirmed_by is None or not self.confirmed_by.is_user:
                raise ValueError("only the user can confirm a claim")
        elif self.confirmed_by is not None:
            raise ValueError("confirmed_by is only set on confirmed claims")
        if self.kind is ClaimKind.DECLARED_INTENT and self.provenance is ClaimProvenance.INFERRED:
            raise ValueError("declared intent comes from the user; inferred intent is its own kind")
        return self
