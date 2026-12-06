"""Reviews, exam results and cost records."""

from __future__ import annotations

from decimal import Decimal
from enum import StrEnum
from typing import ClassVar, Self

from pydantic import AwareDatetime, ConfigDict, Field, field_validator, model_validator

from questionme.schemas.common import (
    Actor,
    Domain,
    JSONValue,
    QMModel,
    Record,
    RecordId,
    Severity,
    utcnow,
)


class ReviewStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StopReason(StrEnum):
    """Why the review loop stopped iterating."""

    BUDGET = "budget"
    """A tool-call, time, spend or iteration limit was reached (the loop stops at
    ``max_iterations`` with this reason too)."""
    NO_MATERIAL_CHANGE = "no_material_change"
    """An iteration changed nothing material."""
    USER_CANCELLED = "user_cancelled"
    NEEDS_CONTEXT = "needs_context"
    """The understanding gate held the loop: intent or a key fact is missing and no tool can
    find it, so the review asked a clarifying question instead of guessing."""


class ReviewDepth(StrEnum):
    QUICK = "quick"
    """3 to 5 questions."""
    STANDARD = "standard"
    """5 to 8 questions (the default)."""
    DEEP = "deep"
    """Batched by topic."""


#: Default number of questions shown per depth (min, max), from Roadmap v3.
DEPTH_QUESTION_RANGE: dict[ReviewDepth, tuple[int, int]] = {
    ReviewDepth.QUICK: (3, 5),
    ReviewDepth.STANDARD: (5, 8),
    ReviewDepth.DEEP: (8, 30),
}


class ReviewBudget(QMModel):
    """Hard limits enforced by code, not by instructions to the model."""

    max_tool_calls: int = Field(default=200, ge=0)
    max_seconds: int = Field(default=1800, ge=1)
    max_cost_usd: Decimal = Field(default=Decimal("2.00"), ge=0)


class BudgetUsage(QMModel):
    """What has been spent so far, compared against a :class:`ReviewBudget`."""

    tool_calls: int = Field(default=0, ge=0)
    seconds: float = Field(default=0, ge=0)
    cost_usd: Decimal = Field(default=Decimal(0), ge=0)

    def exceeds(self, budget: ReviewBudget) -> bool:
        return (
            self.tool_calls >= budget.max_tool_calls
            or self.seconds >= budget.max_seconds
            or self.cost_usd >= budget.max_cost_usd
        )

    def __add__(self, other: BudgetUsage) -> BudgetUsage:
        return BudgetUsage(
            tool_calls=self.tool_calls + other.tool_calls,
            seconds=self.seconds + other.seconds,
            cost_usd=self.cost_usd + other.cost_usd,
        )


class Coverage(QMModel):
    """The line every review ends with."""

    questioned: list[Domain] = Field(default_factory=list)
    checked_clear: list[Domain] = Field(default_factory=list)
    """Checked with nothing material found."""
    nothing_to_check: list[Domain] = Field(default_factory=list)
    """Relevant, but no check or concern applied to the target, so nothing was tested (not
    the same as checked and clear)."""
    not_inspected: list[Domain] = Field(default_factory=list)
    """Relevant but skipped, for example because the model has not passed that exam."""
    not_examined: list[Domain] = Field(default_factory=list)
    """The part of ``not_inspected`` skipped because the review model has not passed that
    domain's exam yet (``questionme exams run`` switches them on)."""
    left_out: list[Domain] = Field(default_factory=list)
    """Relevant domains left out because the user asked (the review's scope or the
    ``review.skip_domains`` setting). Never questioned, and not counted as not inspected."""


#: Most patterns a scope may hold in each list.
MAX_SCOPE_PATTERNS = 50


class ReviewScope(QMModel):
    """What the user asked one review to cover or leave out (Roadmap v3 operator controls,
    "Scope: domains or files to include or skip"). Empty lists mean no limit.

    Path patterns are shell-style (``tests/*``, ``*.ipynb``, ``data/raw/*``) and are matched
    against a file's path inside the target, with ``/`` separators; ``*`` also crosses
    folders. They apply to folders, git repositories and GitHub; other targets have no paths.
    """

    domains: list[Domain] = Field(default_factory=list, max_length=40)
    """Only these topics (empty: every relevant one whose exam the model has passed)."""
    skip_domains: list[Domain] = Field(default_factory=list, max_length=40)
    """Never these topics."""
    paths: list[str] = Field(default_factory=list, max_length=MAX_SCOPE_PATTERNS)
    """Only files matching one of these patterns (empty: every file)."""
    skip_paths: list[str] = Field(default_factory=list, max_length=MAX_SCOPE_PATTERNS)
    """Never files matching one of these patterns."""

    @field_validator("paths", "skip_paths")
    @classmethod
    def _clean_patterns(cls, values: list[str]) -> list[str]:
        out: list[str] = []
        for v in values:
            pattern = v.strip().replace("\\", "/").removeprefix("./")
            if not 1 <= len(pattern) <= 200:
                raise ValueError(f"path pattern {v!r} must be 1 to 200 characters")
            if pattern not in out:
                out.append(pattern)
        return out

    @field_validator("domains", "skip_domains")
    @classmethod
    def _unique_domains(cls, values: list[Domain]) -> list[Domain]:
        return list(dict.fromkeys(values))

    @property
    def empty(self) -> bool:
        return not (self.domains or self.skip_domains or self.paths or self.skip_paths)

    def merged(self, other: ReviewScope) -> ReviewScope:
        """This scope with ``other``'s limits added (used for the user's standing defaults).
        Skips add up; an "only" list from this scope wins over ``other``'s."""
        return ReviewScope(
            domains=self.domains or other.domains,
            skip_domains=[*self.skip_domains, *other.skip_domains],
            paths=self.paths or other.paths,
            skip_paths=[*self.skip_paths, *other.skip_paths],
        )


class SourceIssue(StrEnum):
    """Why a source a review needed could not be used (the source check,
    ``questionme.review.sources``)."""

    UNREADABLE = "unreadable"
    """It could not be reached, answered with an error, or what it pointed at is gone."""
    STALE = "stale"
    """It answered with data older than it should be, or said itself that it is stale."""
    BLOCKED = "blocked"
    """QuestionMe may not read it: not set up, not allowed in settings, or a source policy
    keeps it from the review's model."""
    KEY = "key"
    """A key, token or sign-in is missing, expired or refused (or is for another
    environment, such as a paper trading key used on a live server)."""


#: Most source problems a review keeps.
MAX_SOURCE_PROBLEMS = 30


class SourceProblem(QMModel):
    """One source a review needed and could not use as it should, found by the source check
    without any model call. Each is raised as a question shown before the others."""

    issue: SourceIssue
    source: str = Field(min_length=1, max_length=200)
    """The source as a stable key: a connector name (``mcp:<server>``, ``fred``, ``files``)
    or ``trades:<trade source>``."""
    label: str = Field(min_length=1, max_length=200)
    """The source as a reader knows it (``FRED``, ``your files``)."""
    locators: list[str] = Field(default_factory=list, max_length=12)
    """The reads that failed or came back stale."""
    reason: str = Field(default="", max_length=200)
    """Why, in a few words, as the English text the check uses (``it could not be
    reached``); shown translated."""
    detail: str = Field(min_length=1, max_length=1000)
    """What happened: the error, or how old the data was, as the connector said it."""
    unchecked: str = Field(min_length=1, max_length=1000)
    """What went unchecked because of it."""
    fix: str = Field(min_length=1, max_length=2000)
    """What to do about it."""
    severity: Severity = Severity.MEDIUM
    whole_target: bool = False
    """Nothing of the target itself could be read, so no model was asked anything."""
    question_id: RecordId | None = None
    """The question that raises it: a new one, or an earlier one still open. ``None`` when
    it was answered before and the source has not read fine since (it is not asked again
    until it does and breaks again)."""


class Review(Record):
    kind_name: ClassVar[str] = "review"

    target_id: RecordId
    snapshot_id: RecordId | None = None
    requested_by: Actor
    status: ReviewStatus = ReviewStatus.QUEUED
    depth: ReviewDepth = ReviewDepth.STANDARD
    angle: str | None = Field(default=None, max_length=2000)
    """Optional "why" from intake, verbatim."""
    instance: str | None = Field(default=None, max_length=200)
    """The one thing this review is about when its target stands for many over time: a
    trade (``trade:<id>``), a pick, a position's events. A target such as one stock's Top
    Picks is reviewed again for each new trade, and a question about a new trade is a new
    question, while a repeat about the same trade is not (``memory/similarity.py``)."""
    max_questions: int | None = Field(default=None, ge=1, le=100)
    budget: ReviewBudget = Field(default_factory=ReviewBudget)
    scope: ReviewScope = Field(default_factory=ReviewScope)
    """Topics and files the user asked this review to cover or leave out."""
    started_at: AwareDatetime | None = None
    finished_at: AwareDatetime | None = None
    error: str | None = Field(default=None, max_length=4000)
    coverage: Coverage | None = None
    iterations: int = Field(default=0, ge=0)
    budget_used: BudgetUsage = Field(default_factory=BudgetUsage)
    stop_reason: StopReason | None = None
    question_ids: list[RecordId] = Field(default_factory=list)
    finding_ids: list[RecordId] = Field(default_factory=list)
    carried_question_ids: list[RecordId] = Field(default_factory=list)
    """Questions from earlier reviews of this target that are still open (not asked again)."""
    reopened_question_ids: list[RecordId] = Field(default_factory=list)
    """Closed questions this review reopened because what they depend on changed."""
    resumed_from: RecordId | None = None
    """An interrupted review this one picks up from."""
    source_problems: list[SourceProblem] = Field(
        default_factory=list, max_length=MAX_SOURCE_PROBLEMS
    )
    """Sources it needed and could not use as it should (the source check), each raised as
    a question shown first."""
    sources_read: list[str] = Field(default_factory=list, max_length=100)
    """Sources it read something from (connector names, ``trades:<source>``), so a later
    review can tell a source that was fixed and broke again from one that stayed broken."""

    @model_validator(mode="after")
    def _stop_reason_when_done(self) -> Self:
        if self.status is ReviewStatus.DONE and self.stop_reason is None:
            raise ValueError("a finished review records why the loop stopped")
        return self


class ReviewIteration(Record):
    """One pass of the review loop: hypothesize, investigate, test and revise."""

    kind_name: ClassVar[str] = "review_iteration"

    review_id: RecordId
    number: int = Field(ge=1)
    started_at: AwareDatetime = Field(default_factory=utcnow)
    finished_at: AwareDatetime | None = None
    budget_used: BudgetUsage = Field(default_factory=BudgetUsage)
    """Spent during this iteration only."""
    hypotheses_added: list[RecordId] = Field(default_factory=list)
    hypotheses_changed: list[RecordId] = Field(default_factory=list)
    """Hypotheses whose status changed (settled, refuted, left unresolved)."""
    material_change: bool
    """False means this iteration changed nothing material; the loop then stops."""
    summary: str | None = Field(default=None, max_length=4000)
    """What changed, in plain words."""


class ExamAnswer(QMModel):
    """The model's answer to one exam item, and how code graded it."""

    model_config = ConfigDict(frozen=True)

    item_id: str
    """The item's id, as the exam made it (no limits here: a run already paid for must
    never fail to be recorded)."""
    answer: dict[str, JSONValue] | None = None
    """The JSON object the model replied with; ``None`` when no answer could be read."""
    correct: bool
    text: str | None = Field(default=None, max_length=1000)
    """The start of the reply when no answer could be read from it (to see why)."""
    stop_reason: str | None = Field(default=None, max_length=100)
    """Why the model stopped writing (``end_turn``, ``max_tokens`` ...), so an answer cut off
    at the output limit is told apart from a wrong one. ``None`` on runs recorded before it
    was kept."""


class ExamResult(Record):
    """One exam run for one domain on one exact model version. Append-only.

    ``passed`` is this run's own outcome. Whether a topic is switched on pools every
    full-length run on the current exam (``questionme.exams.standing``)."""

    kind_name: ClassVar[str] = "exam_result"
    model_config = ConfigDict(frozen=True)

    domain: Domain
    pack_ref: str = Field(pattern=r"^[a-z0-9_\-]+@\d+\.\d+\.\d+([\-+][0-9A-Za-z.\-]+)?$")
    provider: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=200)
    """Exact model version; a provider changing the model behind a name triggers a re-exam."""
    seed: int
    items_total: int = Field(ge=0)
    items_correct: int = Field(ge=0)
    pass_threshold: float = Field(ge=0, le=1)
    passed: bool
    held_out: bool = False
    """True when run on held-out items from the private repo."""
    items_required: int | None = Field(default=None, ge=1)
    """The exam's full length when it was run. A generated run with fewer items is a try-out
    and cannot pass. ``None`` on results recorded before this rule."""
    exam_version: str | None = Field(default=None, pattern=r"^[0-9a-f]{16}$")
    """Fingerprint of the exam this run was taken on (``questionme.exams.standing``). A run
    counts toward its topic only while the pack's exam still has this fingerprint; ``None``
    on results recorded before exams had one, which no longer count."""
    cost_record_ids: list[RecordId] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=4000)
    endpoint: str | None = Field(default=None, max_length=500)
    """The server the run's calls went to (``base_url``, or the provider's own address), as
    ``questionme.exams.published.endpoint_for`` writes it; ``None`` when not known (runs
    before it was kept, and runs not made by ``questionme exams run``). Only runs that name
    their server can be published."""
    answers: list[ExamAnswer] = Field(default_factory=list)
    """Every item's answer and grade, in the order asked, so the run can be re-graded from
    its seed (``questionme exams verify``). Empty on runs recorded before answers were kept
    (QuestionMe 0.2.0 and earlier)."""

    @property
    def score(self) -> float:
        return self.items_correct / self.items_total if self.items_total else 0.0

    @property
    def full_length(self) -> bool:
        """Whether this run was long enough to pass (see ``items_required``)."""
        return (
            self.held_out or self.items_required is None or self.items_total >= self.items_required
        )

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.items_correct > self.items_total:
            raise ValueError("items_correct cannot exceed items_total")
        expected = self.items_total > 0 and self.score >= self.pass_threshold and self.full_length
        if self.passed != expected:
            raise ValueError("passed must equal score >= pass_threshold on a full-length run")
        if self.answers and (
            len(self.answers) != self.items_total
            or sum(a.correct for a in self.answers) != self.items_correct
        ):
            raise ValueError("answers must hold one graded answer per item, matching the score")
        return self


class CostRecord(Record):
    """Tokens and dollars for one model call. Every model call writes exactly one."""

    kind_name: ClassVar[str] = "cost_record"
    model_config = ConfigDict(frozen=True)

    provider: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=200)
    """Exact model version as returned by the provider."""
    purpose: str = Field(min_length=1, max_length=100)
    """Pipeline step or job, such as ``map``, ``generate``, ``exam:derivatives``."""
    review_id: RecordId | None = None
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    """Uncached input tokens (see ``models.base.Usage`` for how providers normalise)."""
    cached_input_tokens: int = Field(default=0, ge=0)
    cache_write_input_tokens: int = Field(default=0, ge=0)
    cost_usd: Decimal = Field(ge=0)
    cost_is_estimate: bool = False
    """True when the price table had no exact entry for this model."""
    latency_ms: int | None = Field(default=None, ge=0)
