"""Replay cases: what the review may see, kept apart from the answer key.

A :class:`ReplayCase` has two halves. :class:`ReplayInput` is everything the review is
allowed to see: the moment, the target, the decision and context facts. :class:`AnswerKey`
is what happened later and what a good review would have asked. The runner only ever takes a
``ReplayInput``, so the answer key cannot reach a prompt; the scorer takes both.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import Field, field_validator

from questionme.replay.pointintime import as_utc, is_after, zone
from questionme.schemas import QMModel

CaseKind = Literal["replay", "live", "control"]
Label = Literal["confirmed", "rejected", "unlabelled", "dropped"]
"""``confirmed``: the user agrees the problem was real (a positive). ``rejected``: the user
says it was fine, so the case becomes an extra control. ``unlabelled``: not judged yet, so its
results are provisional. ``dropped``: left out of scoring."""


def _moment(value: datetime | date | str) -> datetime:
    if isinstance(value, str):
        text = value.strip()
        if len(text) == 10:
            return as_utc(date.fromisoformat(text))
        return as_utc(datetime.fromisoformat(text.replace("Z", "+00:00")))
    return as_utc(value)


class ContextFact(QMModel):
    fact: str = Field(min_length=1, max_length=4000)
    source: str = Field(min_length=1, max_length=500)
    as_of: datetime
    """When this fact was known. A fact read later about an earlier state is dated by when it
    was read, so it is held back (the point-in-time reads must rebuild it instead)."""
    has_time: bool = True

    @classmethod
    def at(cls, fact: str, source: str, as_of: datetime | date | str) -> ContextFact:
        bare = isinstance(as_of, date) and not isinstance(as_of, datetime)
        bare = bare or (isinstance(as_of, str) and len(as_of.strip()) == 10)
        return cls(fact=fact, source=source, as_of=_moment(as_of), has_time=not bare)


class ReplayInput(QMModel):
    """What the replayed review may see. Nothing here may come from after ``as_of``."""

    case_id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=500)
    as_of: datetime
    """The moment the review pretends it is (timezone-aware)."""
    target_name: str = Field(min_length=1, max_length=500)
    decision: str = Field(min_length=1, max_length=4000)
    """The decision or claim under review, as it stood at ``as_of``."""
    context: list[ContextFact] = Field(default_factory=list)
    starting_reads: list[str] = Field(default_factory=list)
    """Locators the review reads first (answered as of ``as_of`` like every other read).
    The review can read more as its hypotheses need, under the same rules."""
    day_tz: str = "UTC"
    """The time zone the sources' bare dates are days of (``America/New_York`` for a US
    market source). An evening moment in New York is already the next day in UTC; without
    the right zone, that next day's rows would pass as the moment's own day."""

    @field_validator("as_of")
    @classmethod
    def _aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("as_of must be timezone-aware")
        return as_utc(value)

    @field_validator("day_tz")
    @classmethod
    def _zone(cls, value: str) -> str:
        zone(value)
        return value

    def _after(self, fact: ContextFact) -> bool:
        if fact.has_time:
            return is_after(fact.as_of, True, self.as_of)
        # A bare date is a day in the case's zone (stored as that day's UTC midnight).
        return fact.as_of.date() > self.as_of.astimezone(zone(self.day_tz)).date()

    def visible_context(self) -> list[ContextFact]:
        return [f for f in self.context if not self._after(f)]

    def held_back_context(self) -> list[ContextFact]:
        return [f for f in self.context if self._after(f)]


class ExpectedProblem(QMModel):
    problem: str = Field(min_length=3, max_length=2000)
    """The problem a good review names (the drafter's question). Matched on the problem,
    not the wording."""
    severity: str = "medium"
    match_terms: list[str] = Field(default_factory=list)
    """Phrases that, found in a question, mark it as naming this problem (automatic matching
    only; the user's judgement overrides it)."""


class AnswerKey(QMModel):
    """What the review must never see: what happened and what it should have asked."""

    kind: CaseKind
    label: Label = "unlabelled"
    expected: list[ExpectedProblem] = Field(default_factory=list)
    should_not_ask: list[str] = Field(default_factory=list)
    surfaced: datetime | None = None
    """When the problem became known without QuestionMe (replay cases). A bare date counts
    from the start of its day, so a same-day catch is only credited with a time."""
    what_happened: str = ""

    @field_validator("surfaced", mode="before")
    @classmethod
    def _surfaced(cls, value: object) -> object:
        if value in (None, ""):
            return None
        if isinstance(value, (str, date)):
            return _moment(value)
        return value

    @field_validator("surfaced")
    @classmethod
    def _aware(cls, value: datetime | None) -> datetime | None:
        return as_utc(value) if value is not None else None


class ReplayCase(QMModel):
    input: ReplayInput
    key: AnswerKey

    @property
    def id(self) -> str:
        return self.input.case_id
