"""Round 4 of the audit of whether QuestionMe understands what it questions: the rule that it
never asks what it could answer itself.

The self-answer check decides whether a candidate question goes to the user or back to
investigation. It was shown the question, its hypothesis, what was checked and the tool
list, but not the evidence the question rests on nor what the review had read, so it could
not tell a question whose answer sits in data the review already holds (a trade's own
expected gain in a record it read) from one only the user can answer.
"""

from __future__ import annotations

import asyncio
from typing import Any

from questionme.models.mock import MockProvider
from questionme.review import prompts
from questionme.review.base import ReviewContext
from questionme.review.budget import BudgetMeter
from questionme.review.llm import ModelClient
from questionme.review.steps import ModelSelfAnswerCheck
from questionme.schemas import (
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    ReviewBudget,
    Severity,
    Snapshot,
    SnapshotItem,
)
from review.test_understanding_audit_r1 import TRADE_LOC, _toolbox

import factories


class _Rec:
    def __init__(self, answer: dict[str, Any]) -> None:
        self.answer = answer
        self.prompts: list[str] = []

    def __call__(self, request: Any) -> dict[str, Any]:
        self.prompts.append(request.messages[-1].content)
        return self.answer


def test_the_self_answer_check_sees_the_evidence_and_what_was_read() -> None:
    rec = _Rec(
        {
            "tools_can_answer": True,
            "plan": "The answer is in the read already: data.results.matches[0].value.eg.ev",
        }
    )
    client = ModelClient(MockProvider(responder=rec), "mock-1", meter=BudgetMeter(ReviewBudget()))

    async def run() -> str | None:
        tb = _toolbox()
        read = await tb.fetch(TRADE_LOC)
        t = factories.target()
        ev = tb.evidence_for(read, target_id=t.id, purpose="the trade", snapshot_id=None)
        hyp = Hypothesis(
            id=Hypothesis.make_id(),
            target_id=t.id,
            kind=HypothesisKind.UNKNOWN,
            statement="Missing: whether the trade's own expected gain was negative at entry",
            stake="The engine may take trades it expects to lose.",
            stake_severity=Severity.HIGH,
            status=HypothesisStatus.UNRESOLVED,
            resolution_note="The evaluator could not settle it.",
            evidence_ids=[ev.id],
        )
        review = factories.review(t)
        snap = Snapshot(
            id=Snapshot.make_id(),
            target_id=t.id,
            items=[SnapshotItem(locator=TRADE_LOC, content_hash=ev.sources[0].content_hash or "")],
        )
        ctx = ReviewContext(review=review, target=t, snapshot=snap, evidence=[ev])
        q = factories.question(t).model_copy(
            update={
                "text": "Was the trade's expected gain negative when it was opened?",
                "evidence_ids": [ev.id],
                "hypothesis_id": hyp.id,
            }
        )
        return await ModelSelfAnswerCheck(client, tb).plan(ctx, hyp, q)

    plan = asyncio.run(run())
    assert plan is not None
    assert "data.results.matches[0].value.eg.ev" in plan
    (prompt,) = rec.prompts
    assert "Evidence the question rests on" in prompt
    assert "What this review has read" in prompt
    assert "eg{ev,evUsd,hurdle,better}" in prompt  # the outline names the field


def test_the_self_answer_check_is_told_evidence_can_already_answer() -> None:
    assert "evidence shown already answers it" in prompts.SELF_ANSWER
    assert "already read" in prompts.SELF_ANSWER
