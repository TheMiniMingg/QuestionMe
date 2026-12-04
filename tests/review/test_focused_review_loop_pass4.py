"""Regressions from pass 4 of the focused audit of the review loop and question pipeline.

A model step that fails (refuses, fills its context window, never validates) used to be only
logged: a review whose concern-proposing step failed finished "done" with every domain
"checked, nothing material", and one whose question-writing step failed finished "done" with
no questions and no word why, which a schedule then suppressed as nothing new.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Any

from questionme.models.base import CONTEXT_FULL, ModelRequest, ModelResponse, Usage
from questionme.review.base import ReviewContext
from questionme.review.budget import BudgetExhaustedError
from questionme.review.engine import build_engine
from questionme.review.llm import StepError
from questionme.review.loop import ASK_RETRIES, ReviewEngine, ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.schedule.delivery import NullNotifier, flush_pending
from questionme.schemas import (
    Actor,
    BudgetUsage,
    Delivery,
    DeliveryKind,
    DeliveryStatus,
    Domain,
    Hypothesis,
    Question,
    Review,
    ReviewBudget,
    ReviewStatus,
    TargetKind,
    utcnow,
)
from questionme.store import Store
from review.test_loop import StubFramer, StubGenerator, engine_with, hyp, question_for
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_config, tracker_handlers
from schedule.test_delivery_digest import NO_QUIET, target
from schedule_fakes import finished_review

ME = Actor.user()


def run_loop(store: Store, engine: ReviewEngine) -> tuple[Review, ReviewLoop]:
    t = resolve_target(store, "fake/engine", kind=TargetKind.ENGINE)
    review = create_review(store, t, requested_by=ME)
    loop = ReviewLoop(store, engine)
    return asyncio.run(loop.run(review.id)), loop


class FailingGenerator:
    async def propose(self, ctx: ReviewContext) -> list[Hypothesis]:
        raise StepError("hypothesize: the model declined to answer (refusal)")


class ScriptedAsker:
    """Refuses any batch holding a poisoned concern, and can skip one concern once."""

    def __init__(self, *, poison: str = "", skip_once: str = "", always_fail: bool = False):
        self.poison, self.skip_once, self.always_fail = poison, skip_once, always_fail
        self.batches: list[list[str]] = []
        self.unanswerable: dict[str, str] = {}

    async def ask(self, ctx: ReviewContext, hypotheses: Sequence[Hypothesis]) -> list[Question]:
        self.batches.append([h.statement for h in hypotheses])
        if self.always_fail or any(h.statement == self.poison for h in hypotheses):
            raise StepError("ask: the model declined to answer (refusal)")
        out = []
        for h in hypotheses:
            if h.statement == self.skip_once:
                self.skip_once = ""
                continue
            out.append(question_for(ctx, h))
        return out


def three(t):  # type: ignore[no-untyped-def]
    return [hyp(t, "FAKE: A"), hyp(t, "FAKE: poisoned"), hyp(t, "FAKE: B")]


# -- a failed step is never "checked, nothing material" ------------------------------------


def test_a_review_whose_concerns_could_not_be_proposed_fails_and_says_why() -> None:
    with Store.open() as store:
        done, loop = run_loop(store, engine_with(generators=[FailingGenerator()]))
        assert done.status is ReviewStatus.FAILED
        assert "proposing concerns failed" in (done.error or "")
        assert "refusal" in (done.error or "")
        assert done.coverage is not None
        assert done.coverage.checked_clear == []
        assert Domain.CORE_REASONING in done.coverage.not_inspected
        assert loop.report is not None
        assert loop.report.step_failures


def test_one_failed_generator_leaves_its_domains_unfinished_not_clear() -> None:
    gen = StubGenerator([lambda t: [hyp(t, "FAKE: A")]])
    framer = StubFramer(domains=[Domain.CORE_REASONING, Domain.DERIVATIVES])
    with Store.open() as store:
        done, _ = run_loop(store, engine_with(framer=framer, generators=[gen, FailingGenerator()]))
        # The question it could write is shown; the result still says a step failed.
        assert done.status is ReviewStatus.DONE
        assert len(done.question_ids) == 1
        assert (done.error or "").startswith("Incomplete: proposing concerns failed")
        assert done.coverage is not None
        assert Domain.DERIVATIVES in done.coverage.not_inspected
        assert done.coverage.checked_clear == []


# -- one bad answer does not lose every question --------------------------------------------


def test_a_refused_ask_is_tried_again_in_halves() -> None:
    asker = ScriptedAsker(poison="FAKE: poisoned")
    with Store.open() as store:
        done, loop = run_loop(store, engine_with(generators=[StubGenerator([three])], asker=asker))
        texts = [store.questions.require(i).text for i in done.question_ids]
        assert any("FAKE: A" in t for t in texts)
        assert any("FAKE: B" in t for t in texts)
        assert done.status is ReviewStatus.DONE
        # The concern no question could be written for is named, not dropped silently.
        assert "FAKE: poisoned" in (done.error or "")
        assert loop.report is not None
        assert list(loop.report.unwritten.values()) == [
            "ask: the model declined to answer (refusal)"
        ]
        assert len(asker.batches) <= 1 + ASK_RETRIES


def test_a_concern_the_model_skipped_is_asked_again_on_its_own() -> None:
    asker = ScriptedAsker(skip_once="FAKE: B")
    gen = StubGenerator([lambda t: [hyp(t, "FAKE: A"), hyp(t, "FAKE: B")]])
    with Store.open() as store:
        done, loop = run_loop(store, engine_with(generators=[gen], asker=asker))
        assert asker.batches[-1] == ["FAKE: B"]
        assert len(done.question_ids) == 2
        assert done.status is ReviewStatus.DONE
        assert done.error is None
        assert loop.report is not None
        assert loop.report.unwritten == {}


def test_when_no_question_can_be_written_the_review_fails_and_names_the_concerns() -> None:
    asker = ScriptedAsker(always_fail=True)
    with Store.open() as store:
        done, loop = run_loop(store, engine_with(generators=[StubGenerator([three])], asker=asker))
        assert done.status is ReviewStatus.FAILED
        assert done.question_ids == []
        error = done.error or ""
        assert "3 concern(s) it found have no question" in error
        assert all(s in error for s in ("FAKE: A", "FAKE: poisoned", "FAKE: B"))
        assert len(asker.batches) == 1 + ASK_RETRIES
        assert loop.report is not None
        assert len(loop.report.unwritten) == 3


def test_a_budget_spent_before_asking_is_named_too() -> None:
    class Spent:
        def __init__(self) -> None:
            self.unanswerable: dict[str, str] = {}

        async def ask(self, ctx: ReviewContext, hs: Sequence[Hypothesis]) -> list[Question]:
            raise BudgetExhaustedError(
                BudgetUsage(cost_usd=Decimal("2.5")), ReviewBudget(max_cost_usd=Decimal(2))
            )

    gen = StubGenerator([lambda t: [hyp(t, "FAKE: A")]])
    with Store.open() as store:
        done, loop = run_loop(store, engine_with(generators=[gen], asker=Spent()))
        assert done.status is ReviewStatus.FAILED
        assert "FAKE: A" in (done.error or "")
        assert "budget" in (done.error or "")
        assert loop.report is not None
        assert loop.report.unwritten
        assert "budget ran out" in next(iter(loop.report.unwritten.values()))


# -- the real engine: an answer too long for one call is split ------------------------------

HYP_ID = re.compile(r"hyp_[0-9a-f]{20,64}")


class OneAtATime(ScriptedProvider):
    """The model's context fills whenever it is asked to write more than one question."""

    def __init__(self) -> None:
        handlers = tracker_handlers()
        tracker_ask = handlers["ask"]
        written = iter(range(26))

        def ask(r: ModelRequest) -> Mapping[str, Any]:
            out = dict(tracker_ask(r))
            for q in out["questions"]:  # each call writes one, so name them apart
                q["text"] = f"What do you know about point {chr(65 + next(written))} here?"
            return out

        super().__init__({**handlers, "ask": ask})

    async def complete(self, request: ModelRequest) -> ModelResponse:
        if request.purpose == "ask":
            body = request.messages[0].content.split("Hypotheses to ask about:", 1)[-1]
            body = body.split("Calculation results available", 1)[0]
            if len(set(HYP_ID.findall(body))) > 1:
                self.requests.append(request)
                return ModelResponse(
                    provider="mock",
                    model="mock-1-20261203",
                    text="",
                    usage=Usage(input_tokens=10, output_tokens=0),
                    stop_reason=CONTEXT_FULL,
                )
        return await super().complete(request)


def test_the_real_engine_recovers_every_question_when_one_call_cannot_hold_them() -> None:
    with Store.open() as store:
        ready_store(store)
        provider = OneAtATime()
        t = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
        review = create_review(store, t, requested_by=ME)
        engine = build_engine(store, review, tracker_config(provider))
        loop = ReviewLoop(store, engine)
        done = asyncio.run(loop.run(review.id))
        assert done.status is ReviewStatus.DONE, done.error
        assert done.error is None
        assert len(done.question_ids) >= 2
        assert loop.report is not None
        assert loop.report.unwritten == {}


# -- a schedule does not stay silent about it -----------------------------------------------


def test_a_digest_reports_a_review_that_finished_with_a_failed_step() -> None:
    notifier = NullNotifier()
    with Store.open() as store:
        review, _ = finished_review(store, target(), severities=[])
        store.reviews.update(
            review.model_copy(
                update={"error": "Incomplete: proposing concerns failed", "updated_at": utcnow()}
            )
        )
        d = store.deliveries.add(
            Delivery(
                id=Delivery.make_id(),
                kind=DeliveryKind.NOTIFICATION,
                title="FAKE watch",
                review_ids=[review.id],
                max_questions=3,
                due_by=utcnow(),
            )
        )
        flush_pending(store, notifier, NO_QUIET)
        sent = store.deliveries.require(d.id)
        assert sent.status is DeliveryStatus.SENT
        assert "failed step" in (sent.body or "")


# -- one malformed question does not fail the review ----------------------------------------


def run_scripted(store: Store, provider: ScriptedProvider) -> tuple[Review, ReviewLoop]:
    ready_store(store)
    t = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, t, requested_by=ME)
    loop = ReviewLoop(store, build_engine(store, review, tracker_config(provider)))
    return asyncio.run(loop.run(review.id)), loop


def test_a_question_without_evidence_or_premise_gets_the_concern_as_its_premise() -> None:
    # Nothing could be read, so no concern has evidence, and the model left the premise out:
    # this failed the whole review with a validation error.
    handlers = {
        **tracker_handlers(),
        "investigate": lambda r: {"calls": [], "cannot_investigate_reason": "FAKE: no tool"},
    }
    with Store.open() as store:
        done, _ = run_scripted(store, ScriptedProvider(handlers))
        assert done.status is ReviewStatus.DONE, done.error
        unbacked = [
            q for q in (store.questions.require(i) for i in done.question_ids) if not q.evidence_ids
        ]
        assert unbacked
        assert all((q.hypothetical_premise or "").startswith("If this holds:") for q in unbacked)


def test_a_blank_question_is_asked_for_again() -> None:
    tracker_ask = tracker_handlers()["ask"]
    calls = {"n": 0}

    def ask(r: ModelRequest) -> Mapping[str, Any]:
        calls["n"] += 1
        out = dict(tracker_ask(r))
        if calls["n"] == 1:
            out["questions"] = [{**out["questions"][0], "text": "   "}, *out["questions"][1:]]
        return out

    with Store.open() as store:
        done, loop = run_scripted(store, ScriptedProvider({**tracker_handlers(), "ask": ask}))
        assert done.status is ReviewStatus.DONE, done.error
        assert calls["n"] >= 2
        assert loop.report is not None
        assert loop.report.unwritten == {}
        assert all(store.questions.require(i).text.strip() for i in done.question_ids)
