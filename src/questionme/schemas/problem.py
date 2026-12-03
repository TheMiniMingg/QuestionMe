"""Problems: something that went wrong that the user hit, and which earlier question named it.

A problem is the outcome QuestionMe is judged on. The headline measure, the caught-before
rate, is the share of logged problems that an earlier question had already named; lead time
is the days between that question and the problem. Only the user decides which question (if
any) named a problem: QuestionMe and an assistant may suggest one, but a link counts only
once the user made or accepted it, the same rule as for taps.
"""

from __future__ import annotations

from typing import ClassVar, Self

from pydantic import AwareDatetime, Field, model_validator

from questionme.schemas.common import Actor, Domain, Record, RecordId, Severity, utcnow


class Problem(Record):
    kind_name: ClassVar[str] = "problem"

    title: str = Field(min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=8000)
    target_id: RecordId | None = None
    """The target it happened in, when known."""
    decision_id: RecordId | None = None
    """The decision it came from, when known (a trade, a rule change)."""
    occurred_at: AwareDatetime = Field(default_factory=utcnow)
    """When the problem surfaced for the user. Lead time is measured to this."""
    severity: Severity = Severity.MEDIUM
    domains: list[Domain] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    reported_by: Actor
    earlier_question_id: RecordId | None = None
    """The earlier question that named this problem."""
    linked_by: Actor | None = None
    """Who decided the link (a question, or that none named it). Counts only for the user."""
    no_earlier_question: bool = False
    """The user said no question named it: counted as missed, not as unknown."""
    suggested_question_ids: list[RecordId] = Field(default_factory=list)
    """Earlier questions QuestionMe found that may have named it. Suggestions, not links."""
    updated_at: AwareDatetime = Field(default_factory=utcnow)

    @property
    def link_confirmed(self) -> bool:
        """True when the user made or accepted the link to an earlier question."""
        return (
            self.earlier_question_id is not None
            and self.linked_by is not None
            and self.linked_by.is_user
        )

    @property
    def link_decided(self) -> bool:
        """True when the user has said which question named it, or that none did."""
        return self.linked_by is not None and self.linked_by.is_user

    @model_validator(mode="after")
    def _link_shape(self) -> Self:
        decided = self.earlier_question_id is not None or self.no_earlier_question
        if decided and self.linked_by is None:
            raise ValueError("a link decision records who made it")
        if not decided and self.linked_by is not None:
            raise ValueError("linked_by is only set with a link decision")
        if self.no_earlier_question and self.earlier_question_id is not None:
            raise ValueError("a problem cannot both link a question and say none named it")
        if self.no_earlier_question and not (self.linked_by and self.linked_by.is_user):
            # "nothing named it" lowers the caught-before rate; only the user can say it.
            raise ValueError("only the user can say that no earlier question named a problem")
        return self
