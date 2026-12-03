"""Scheduled runs, deliveries and learning proposals (contracts for roadmap step 5)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from questionme.schemas import (
    Actor,
    ActorKind,
    ChangeProposal,
    Delivery,
    DeliveryKind,
    JobRun,
    JobRunStatus,
    ProposalStatus,
)

import factories

SLOT = datetime(2026, 12, 3, 16, 15, tzinfo=UTC)


def test_a_job_slot_always_gets_the_same_run_id() -> None:
    a = JobRun.for_slot("top_picks", SLOT)
    from zoneinfo import ZoneInfo

    b = JobRun.for_slot("top_picks", SLOT.astimezone(ZoneInfo("America/New_York")))
    assert a.id == b.id
    assert a.id.startswith("run_")
    assert JobRun.for_slot("top_picks", SLOT.replace(minute=16)).id != a.id
    assert JobRun.for_slot("morning_digest", SLOT).id != a.id


def test_job_names_are_slugs() -> None:
    with pytest.raises(ValidationError):
        JobRun.for_slot("Morning Digest", SLOT)


def test_finished_runs_say_when_and_failed_runs_say_why() -> None:
    with pytest.raises(ValidationError, match="when it finished"):
        JobRun.for_slot("x", SLOT, status=JobRunStatus.MISSED)
    with pytest.raises(ValidationError, match="why"):
        JobRun.for_slot("x", SLOT, status=JobRunStatus.FAILED, finished_at=SLOT)
    ok = JobRun.for_slot("x", SLOT, status=JobRunStatus.FAILED, finished_at=SLOT, error="boom")
    assert ok.error == "boom"


def test_sent_deliveries_say_when_and_failed_ones_say_why() -> None:
    base = factories.delivery()
    with pytest.raises(ValidationError, match="when it was sent"):
        Delivery.model_validate({**base.model_dump(), "status": "sent"})
    with pytest.raises(ValidationError, match="why"):
        Delivery.model_validate({**base.model_dump(), "status": "failed"})
    sent = Delivery.model_validate({**base.model_dump(), "status": "sent", "sent_at": SLOT})
    assert sent.kind is DeliveryKind.DIGEST


@pytest.mark.parametrize("kind", [ActorKind.ASSISTANT, ActorKind.SYSTEM, ActorKind.SCHEDULER])
def test_only_the_user_approves_a_proposal(kind: ActorKind) -> None:
    p = factories.proposal()
    with pytest.raises(ValidationError, match="only the user"):
        ChangeProposal.model_validate(
            {
                **p.model_dump(),
                "status": "approved",
                "decided_by": Actor(kind=kind),
                "decided_at": SLOT,
            }
        )
    with pytest.raises(ValidationError, match="only the user"):
        ChangeProposal.model_validate({**p.model_dump(), "status": "approved"})


def test_an_applied_proposal_records_when() -> None:
    p = factories.proposal()
    fields = {**p.model_dump(), "decided_by": Actor.user(), "decided_at": SLOT}
    with pytest.raises(ValidationError, match="applied"):
        ChangeProposal.model_validate({**fields, "status": "applied"})
    applied = ChangeProposal.model_validate({**fields, "status": "applied", "applied_at": SLOT})
    assert applied.status is ProposalStatus.APPLIED


def test_report_month_format() -> None:
    p = factories.proposal()
    with pytest.raises(ValidationError):
        ChangeProposal.model_validate({**p.model_dump(), "report_month": "Dec 2026"})
