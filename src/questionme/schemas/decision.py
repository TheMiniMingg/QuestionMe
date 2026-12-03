"""Decisions: something a person decided, which QuestionMe questions and later checks."""

from __future__ import annotations

from enum import StrEnum
from typing import ClassVar

from pydantic import AwareDatetime, Field

from questionme.schemas.common import Actor, JSONValue, Record, RecordId, SourceRef, utcnow


class DecisionKind(StrEnum):
    TRADE_OPEN = "trade_open"
    TRADE_CLOSE = "trade_close"
    TRADE_ADJUST = "trade_adjust"
    RULE_CHANGE = "rule_change"
    RESEARCH_CALL = "research_call"
    """A forward-looking market call, such as a journal entry."""
    PROCESS_CHANGE = "process_change"
    OTHER = "other"


class Decision(Record):
    kind_name: ClassVar[str] = "decision"

    target_id: RecordId | None = None
    kind: DecisionKind
    summary: str = Field(min_length=1, max_length=4000)
    rationale: str | None = Field(default=None, max_length=8000)
    decided_by: Actor
    decided_at: AwareDatetime = Field(default_factory=utcnow)
    instrument: str | None = Field(default=None, max_length=200)
    """Ticker or contract, such as ``NVDA`` or ``NVDA 2027-01-15 150C``."""
    expected_outcome: str | None = Field(default=None, max_length=4000)
    horizon_end: AwareDatetime | None = None
    attributes: dict[str, JSONValue] = Field(default_factory=dict)
    sources: list[SourceRef] = Field(default_factory=list)
