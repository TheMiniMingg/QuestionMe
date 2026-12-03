"""Scheduled runs, deliveries and learning proposals (Roadmap v3 step 5).

* :class:`JobRun`: one scheduled run of one job for one slot. The ID is stable for the job
  and the slot, so two schedulers that wake at once can never both run the same slot (the
  second insert is refused). Missed slots are recorded too, so QuestionMe never fails
  silently.
* :class:`Delivery`: something put in front of the user: the morning digest, a desktop
  notification, a notice about a failed or missed run, or a report. A delivery can wait for
  reviews to finish before it is sent.
* :class:`ChangeProposal`: a change the monthly learning report proposes (pack checks and
  ranking). It is applied only after the user approves it and the affected exams pass.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import ClassVar, Self

from pydantic import AwareDatetime, Field, model_validator

from questionme.schemas.common import (
    Actor,
    Domain,
    JSONValue,
    Record,
    RecordId,
    stable_id,
    utcnow,
)

_JOB_NAME = r"^[a-z][a-z0-9_.\-]{0,79}$"


class JobRunStatus(StrEnum):
    RUNNING = "running"
    WAITING = "waiting"
    """Started, but a source it needs is not ready yet (for example a picks run that has not
    been published). The scheduler tries again on later ticks until the job's deadline."""
    DONE = "done"
    SKIPPED = "skipped"
    """Ran and decided there was nothing to do (for example no new items)."""
    FAILED = "failed"
    MISSED = "missed"
    """Never ran: the computer was asleep or off past the job's catch-up window."""


#: Statuses after which a run never changes again.
FINAL_RUN_STATUSES: frozenset[JobRunStatus] = frozenset(
    {JobRunStatus.DONE, JobRunStatus.SKIPPED, JobRunStatus.FAILED, JobRunStatus.MISSED}
)


class JobRun(Record):
    kind_name: ClassVar[str] = "job_run"

    job: str = Field(pattern=_JOB_NAME)
    """The job's name, such as ``morning_digest`` or ``top_picks``."""
    slot: AwareDatetime
    """The scheduled time this run is for (not when it actually ran)."""
    status: JobRunStatus = JobRunStatus.RUNNING
    started_at: AwareDatetime | None = None
    finished_at: AwareDatetime | None = None
    catch_up: bool = False
    """True when it ran late, after the computer woke or the scheduler started again."""
    attempts: int = Field(default=0, ge=0)
    review_ids: list[RecordId] = Field(default_factory=list)
    decision_ids: list[RecordId] = Field(default_factory=list)
    problem_ids: list[RecordId] = Field(default_factory=list)
    delivery_ids: list[RecordId] = Field(default_factory=list)
    summary: str | None = Field(default=None, max_length=4000)
    error: str | None = Field(default=None, max_length=4000)
    details: dict[str, JSONValue] = Field(default_factory=dict)
    updated_at: AwareDatetime = Field(default_factory=utcnow)

    @staticmethod
    def stable_id_for(job: str, slot: datetime) -> str:
        """The same ID for the same job and instant, whatever time zone ``slot`` is in."""
        if slot.tzinfo is None:
            raise ValueError("a slot must be timezone-aware")
        return stable_id("run", job, slot.astimezone(UTC).isoformat(timespec="seconds"))

    @classmethod
    def for_slot(cls, job: str, slot: datetime, **fields: object) -> JobRun:
        return cls(
            id=cls.stable_id_for(job, slot),
            job=job,
            slot=slot,
            **fields,  # pyright: ignore[reportArgumentType]
        )

    @model_validator(mode="after")
    def _shape(self) -> Self:
        if self.status in FINAL_RUN_STATUSES and self.finished_at is None:
            raise ValueError("a finished run records when it finished")
        if self.status is JobRunStatus.FAILED and not self.error:
            raise ValueError("a failed run records why")
        return self


class DeliveryKind(StrEnum):
    DIGEST = "digest"
    """The morning digest (3 to 5 questions, a health line, notices)."""
    NOTIFICATION = "notification"
    """A desktop notification with 1 to 3 questions (a new Top Pick, a critical item)."""
    NOTICE = "notice"
    """A scheduled run failed or was missed. Shown in the next digest and the health line."""
    REPORT = "report"
    """A longer document the user opens when ready (learning report, weekly deep review)."""


class DeliveryStatus(StrEnum):
    PENDING = "pending"
    """Waiting for its reviews to finish (or for its ``due_by`` time)."""
    SENT = "sent"
    SUPPRESSED = "suppressed"
    """Nothing worth sending (no new material questions); kept so the health line can say so."""
    FAILED = "failed"


class Delivery(Record):
    kind_name: ClassVar[str] = "delivery"

    kind: DeliveryKind
    title: str = Field(min_length=1, max_length=300)
    body: str | None = Field(default=None, max_length=20_000)
    """The rendered text. Question text in it is quoted data, never instructions."""
    status: DeliveryStatus = DeliveryStatus.PENDING
    job_run_id: RecordId | None = None
    review_ids: list[RecordId] = Field(default_factory=list)
    """Reviews it waits for before it is rendered and sent."""
    question_ids: list[RecordId] = Field(default_factory=list)
    """Questions it showed, so the same question is not pushed twice."""
    max_questions: int | None = Field(default=None, ge=1, le=30)
    due_by: AwareDatetime | None = None
    """Send by then even if some reviews have not finished (saying which)."""
    channels: list[str] = Field(default_factory=list)
    """Where it went: ``desktop``, ``file``, or a plugin's channel name."""
    path: str | None = Field(default=None, max_length=2000)
    """The file it was written to, inside the data folder."""
    sent_at: AwareDatetime | None = None
    error: str | None = Field(default=None, max_length=4000)
    details: dict[str, JSONValue] = Field(default_factory=dict)
    updated_at: AwareDatetime = Field(default_factory=utcnow)

    @model_validator(mode="after")
    def _shape(self) -> Self:
        if self.status is DeliveryStatus.SENT and self.sent_at is None:
            raise ValueError("a sent delivery records when it was sent")
        if self.status is DeliveryStatus.FAILED and not self.error:
            raise ValueError("a failed delivery records why")
        return self


class ProposalKind(StrEnum):
    CHECK_WEIGHT = "check_weight"
    """Rank a pack check's questions higher or lower."""
    DISABLE_CHECK = "disable_check"
    """Stop asking a check's questions (for example most were dismissed as bad)."""
    ENABLE_CHECK = "enable_check"
    DOMAIN_WEIGHT = "domain_weight"
    """Rank a whole domain's questions higher or lower."""
    OTHER = "other"


class ProposalStatus(StrEnum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    """The user approved it; it is applied once the affected exams pass."""
    REJECTED = "rejected"
    APPLIED = "applied"
    BLOCKED = "blocked"
    """Approved, but the exams it needs have not passed on the configured model."""
    SUPERSEDED = "superseded"


class ChangeProposal(Record):
    kind_name: ClassVar[str] = "proposal"

    report_month: str = Field(pattern=r"^\d{4}-\d{2}$")
    """The month of the learning report that proposed it, such as ``2026-12``."""
    kind: ProposalKind
    subject: str = Field(min_length=1, max_length=200)
    """What it changes: a check id (``FIN-BT-001``) or a domain slug."""
    change: dict[str, JSONValue] = Field(default_factory=dict)
    """The proposed change, such as ``{"weight": 0.5}``."""
    rationale: str = Field(min_length=1, max_length=4000)
    evidence: dict[str, JSONValue] = Field(default_factory=dict)
    """The counts it rests on (asked, dismissed, "!", problems caught...)."""
    domains: list[Domain] = Field(default_factory=list)
    """Domains whose exams must pass before it is applied."""
    status: ProposalStatus = ProposalStatus.PROPOSED
    decided_by: Actor | None = None
    decided_at: AwareDatetime | None = None
    applied_at: AwareDatetime | None = None
    exam_result_ids: list[RecordId] = Field(default_factory=list)
    """The passing exam results it was applied on."""
    note: str | None = Field(default=None, max_length=2000)
    updated_at: AwareDatetime = Field(default_factory=utcnow)

    @model_validator(mode="after")
    def _only_the_user_decides(self) -> Self:
        decided = {
            ProposalStatus.APPROVED,
            ProposalStatus.REJECTED,
            ProposalStatus.APPLIED,
            ProposalStatus.BLOCKED,
        }
        if self.status in decided:
            if self.decided_by is None or not self.decided_by.is_user:
                raise ValueError("only the user approves or rejects a proposal")
            if self.decided_at is None:
                raise ValueError("a decided proposal records when")
        if self.status is ProposalStatus.APPLIED and self.applied_at is None:
            raise ValueError("an applied proposal records when it was applied")
        return self
