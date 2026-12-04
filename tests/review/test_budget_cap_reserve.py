"""A review on a small budget, priced like Claude Opus 5.5, still asks its questions.

Every model call is checked against the review's cap at its worst case (prompt plus the
full ``max_tokens`` of output), which on Opus 5.5 is about $0.17 to $0.30 a step. A small
review (the private repo's PR check has $1) keeps 20% for asking, which can be less than
one ask's worst case: the ask was refused and the review ended with no questions.
"""

from __future__ import annotations

import asyncio
from decimal import Decimal

import pytest

from questionme.config.settings import ModelChoice, PriceOverride, ProviderKind, Settings
from questionme.models import ModelClient as Gateway
from questionme.models.base import ModelRequest, ModelResponse, Usage
from questionme.models.client import REVIEW_SCOPE, SpendCapError
from questionme.review.budget import BudgetExhaustedError, BudgetMeter
from questionme.review.engine import build_engine
from questionme.review.llm import ModelClient
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.steps import ClarifyOut
from questionme.schemas import Actor, ReviewBudget, ReviewStatus, TargetKind
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_config, tracker_handlers

MOCK = ModelChoice(provider=ProviderKind.MOCK, model="mock-1")
OPUS_PRICE = PriceOverride(
    provider=ProviderKind.MOCK,
    model="mock-1",
    input_per_mtok=Decimal(4),
    output_per_mtok=Decimal(20),
)


class Thinking(ScriptedProvider):
    """Each call bills like a real thinking model: a sizeable prompt and a few thousand
    output tokens of thinking plus the answer."""

    async def complete(self, request: ModelRequest) -> ModelResponse:
        response = await super().complete(request)
        return response.model_copy(
            update={"usage": Usage(input_tokens=12_000, output_tokens=3_000)}
        )


def run(budget_usd: str) -> tuple[object, Thinking]:
    provider = Thinking(tracker_handlers())
    settings = Settings(default_model=MOCK, prices=[OPUS_PRICE])
    with Store.open() as store:
        ready_store(store)
        gateway = Gateway(store, settings, {ProviderKind.MOCK: provider})
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest"])
        review = create_review(
            store,
            target,
            requested_by=Actor.user(),
            budget=ReviewBudget(max_cost_usd=Decimal(budget_usd)),
        )
        engine = build_engine(
            store,
            review,
            tracker_config(provider, gateway=gateway, provider_kind=ProviderKind.MOCK),
        )
        done = asyncio.run(ReviewLoop(store, engine).run(review.id))
    return done, provider


def test_a_small_review_still_asks_when_the_asks_worst_case_is_above_the_reserve() -> None:
    # $0.80: investigating stops at $0.64, leaving $0.16, below the ask's worst case
    # (about $0.19 here, more with a real diff). The ask gets the room that is left.
    done, provider = run("0.80")
    purposes = [r.purpose for r in provider.requests]
    assert done.status is ReviewStatus.DONE, done.error  # type: ignore[attr-defined]
    assert "ask" in purposes, purposes
    assert done.question_ids  # type: ignore[attr-defined]


def test_the_reviews_own_cap_ends_investigating_but_not_asking() -> None:
    meter = BudgetMeter(ReviewBudget(max_cost_usd=Decimal(1)))

    class Refusing:
        def fit_to_review_budget(self, request: object, **_: object) -> object:
            return request

        async def complete(self, *_: object, **__: object) -> object:
            raise SpendCapError(REVIEW_SCOPE, Decimal(1), Decimal("0.9"), Decimal("0.2"))

    client = ModelClient(Thinking(), "mock-1", meter=meter, gateway=Refusing())  # type: ignore[arg-type]
    with pytest.raises(BudgetExhaustedError):
        asyncio.run(client.structured("investigate", system="s", prompt="p", output=ClarifyOut))
    assert meter.loop_exhausted
    assert meter.halted is None
    meter.ensure_model_available()  # asking may still go ahead
