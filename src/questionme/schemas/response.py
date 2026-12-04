"""Responses: taps and answers. Immutable; a change is a new response with ``revision_of``.

Every response records its responder. Only responses from the user change a question's
status or quality, or teach QuestionMe. An assistant (Claude through the MCP server) can
record a response, but it is stored as a proposal and changes nothing until the user acts.
"""

from __future__ import annotations

from enum import StrEnum
from typing import ClassVar, Self

from pydantic import ConfigDict, Field, model_validator

from questionme.schemas.common import Actor, Record, RecordId
from questionme.schemas.question import QualitySignal, Question, QuestionKind, QuestionStatus


class ResponseKind(StrEnum):
    THUMBS_UP = "thumbs_up"
    """Addressed, no action needed."""
    THUMBS_DOWN = "thumbs_down"
    """Addressed, needs work."""
    GOOD_QUESTION = "good_question"
    """The "!" tap."""
    DISMISS = "dismiss"
    """Bad question; ``reason`` optional."""
    DEFER = "defer"
    ANSWER = "answer"
    """A written answer or note. It changes no state by itself, except that it addresses an
    open clarifying question (status ``addressed_no_action``)."""
    REOPEN = "reopen"


#: Status a user's response moves a question to. Kinds not listed leave the status alone.
STATUS_EFFECT: dict[ResponseKind, QuestionStatus] = {
    ResponseKind.THUMBS_UP: QuestionStatus.ADDRESSED_NO_ACTION,
    ResponseKind.THUMBS_DOWN: QuestionStatus.ADDRESSED_NEEDS_WORK,
    ResponseKind.DISMISS: QuestionStatus.DISMISSED,
    ResponseKind.DEFER: QuestionStatus.DEFERRED,
    ResponseKind.REOPEN: QuestionStatus.OPEN,
}


class Response(Record):
    kind_name: ClassVar[str] = "response"
    model_config = ConfigDict(frozen=True)

    question_id: RecordId
    kind: ResponseKind
    responder: Actor
    note: str | None = Field(default=None, max_length=8000)
    reason: str | None = Field(default=None, max_length=2000)
    """Why a question was dismissed. Only meaningful for ``dismiss``."""
    tags: list[str] = Field(default_factory=list)
    """Free tags such as ``changed_my_decision``."""
    revision_of: RecordId | None = None

    @property
    def is_proposal(self) -> bool:
        """True when someone other than the user made it; it then changes nothing."""
        return not self.responder.is_user

    @model_validator(mode="after")
    def _shape(self) -> Self:
        if self.reason is not None and self.kind is not ResponseKind.DISMISS:
            raise ValueError("reason is only for dismiss responses")
        if self.kind is ResponseKind.ANSWER and not self.note:
            raise ValueError("an answer needs a note")
        return self


def apply_response(question: Question, response: Response) -> Question:
    """Return ``question`` updated by ``response``.

    Proposals (non-user responders) return the question unchanged. Never touches evidence:
    a tap is not a verification.
    """
    if response.question_id != question.id:
        raise ValueError("response is for a different question")
    if response.is_proposal:
        return question
    update: dict[str, object] = {}
    if response.kind in STATUS_EFFECT:
        update["status"] = STATUS_EFFECT[response.kind]
    elif (
        response.kind is ResponseKind.ANSWER
        and question.kind is QuestionKind.CLARIFYING
        and question.status is QuestionStatus.OPEN
    ):
        # A clarifying question asks for context, so the answer is what addresses it; left
        # open, it would sit in the list as if still unanswered.
        update["status"] = QuestionStatus.ADDRESSED_NO_ACTION
    if response.kind is ResponseKind.GOOD_QUESTION:
        update["quality"] = QualitySignal.GOOD
    if not update:
        return question
    update["updated_at"] = response.created_at
    return question.model_copy(update=update)
