"""The review loop calls models through the model layer: caps, source policies, costs."""

from __future__ import annotations

import asyncio
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from questionme.config.settings import (
    ModelChoice,
    ProviderKind,
    Settings,
    SourcePolicy,
    SpendCaps,
    save_settings,
)
from questionme.models import ModelClient as Gateway
from questionme.models.base import ModelRequest, ModelResponse
from questionme.models.client import SpendCapError
from questionme.review import service
from questionme.review.budget import BudgetExhaustedError
from questionme.review.engine import (
    build_engine,
    default_engine_factory,
    policy_sources,
    sources_read,
)
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.schemas import Actor, ReviewStatus, StopReason, TargetKind
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_config, tracker_handlers

MOCK = ModelChoice(provider=ProviderKind.MOCK, model="mock-1")


def run(
    store: Store, provider: ScriptedProvider, settings: Settings, gateway: Gateway | None = None
):
    gateway = gateway or Gateway(store, settings, {ProviderKind.MOCK: provider})
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=Actor.user())
    engine = build_engine(
        store,
        review,
        tracker_config(provider, gateway=gateway, provider_kind=ProviderKind.MOCK),
    )
    done = asyncio.run(ReviewLoop(store, engine).run(review.id))
    return done, engine, gateway


def test_each_review_call_writes_exactly_one_cost_record() -> None:
    provider = ScriptedProvider(tracker_handlers())
    with Store.open() as store:
        ready_store(store)
        done, engine, _ = run(store, provider, Settings(default_model=MOCK))
        assert done.status is ReviewStatus.DONE, done.error
        records = list(store.cost_records.iter_all())
        assert len(records) == len(provider.requests) > 0
        assert all(r.review_id == done.id for r in records)
        total = sum((r.cost_usd for r in records), Decimal(0))
        assert engine.meter.cost_usd == total


class _RetriedOnce(ScriptedProvider):
    """Every answer came after one try that failed part-way (a dropped stream)."""

    async def complete(self, request: ModelRequest) -> ModelResponse:
        response = await super().complete(request)
        return response.model_copy(update={"failed_attempts": 1})


def test_a_retried_try_is_recorded_and_counts_against_the_review_budget() -> None:
    provider = _RetriedOnce(tracker_handlers())
    with Store.open() as store:
        ready_store(store)
        done, engine, _ = run(store, provider, Settings(default_model=MOCK))
        assert done.status is ReviewStatus.DONE, done.error
        records = list(store.cost_records.iter_all())
        assert len(records) == 2 * len(provider.requests) > 0
        assert sum(r.cost_is_estimate for r in records) == len(provider.requests)
        total = sum((r.cost_usd for r in records), Decimal(0))
        assert engine.meter.cost_usd == total


def test_prompts_name_the_sources_they_carry() -> None:
    provider = ScriptedProvider(tracker_handlers())
    seen: list[list[str]] = []
    with Store.open() as store:
        ready_store(store)
        gateway = Gateway(store, Settings(default_model=MOCK), {ProviderKind.MOCK: provider})
        complete = gateway.complete

        async def spy(request: Any, *, provider: Any = None, sources: Any = (), **rest: Any) -> Any:
            seen.append(list(sources))
            return await complete(request, provider=provider, sources=sources, **rest)

        gateway.complete = spy  # type: ignore[method-assign]
        done, engine, _ = run(store, provider, Settings(default_model=MOCK), gateway)
        assert done.status is ReviewStatus.DONE, done.error
        assert engine.toolbox is not None
        assert any("mcp:fakestreet" in s for s in seen)
        assert any(any(x.startswith(f"{TRACKER}/") for x in s) for s in seen)
        assert all("?" not in x for s in seen for x in s)


def test_a_never_policy_keeps_that_content_away_from_every_model() -> None:
    """The target itself is forbidden: nothing is read and the review fails clearly before
    any model call."""
    provider = ScriptedProvider(tracker_handlers())
    settings = Settings(default_model=MOCK, source_policies={"mcp:fakestreet": SourcePolicy.NEVER})
    with Store.open() as store:
        ready_store(store)
        done, engine, _ = run(store, provider, settings)
        assert engine.toolbox is not None
        assert not any(c.ok and c.connector == "mcp:fakestreet" for c in engine.toolbox.calls)
        assert provider.requests == []
        assert store.cost_records.count() == 0
        assert done.status is ReviewStatus.FAILED
        # The source check finds the target refused before the framer, so the review stops
        # with that reason and asks how to fix it as its first question.
        assert "source policy keeps it from this model" in (done.error or "")
        assert done.source_problems
        assert done.source_problems[0].question_id
        assert done.question_ids[:1] == [done.source_problems[0].question_id]


def test_a_user_spend_cap_stops_the_review_like_its_budget() -> None:
    provider = ScriptedProvider(tracker_handlers())
    settings = Settings(default_model=MOCK, spend=SpendCaps(monthly_usd=Decimal(50)))
    with Store.open() as store:
        ready_store(store)
        gateway = Gateway(store, settings, {ProviderKind.MOCK: provider})
        check = gateway._check_and_reserve
        calls = {"n": 0}

        def capped(review_id: Any, worst: Decimal, **kwargs: Any) -> int:
            calls["n"] += 1
            if calls["n"] > 3:  # the frame and first hypotheses pass, then the cap is hit
                raise SpendCapError("this month's", Decimal(50), Decimal(50), worst)
            return check(review_id, worst, **kwargs)

        gateway._check_and_reserve = capped  # type: ignore[method-assign]
        done, _, _ = run(store, provider, settings, gateway)
        assert done.status is ReviewStatus.DONE, done.error
        assert done.stop_reason is StopReason.BUDGET


def test_sources_read_lists_connectors_and_locators_of_successful_calls() -> None:
    from questionme.review.tools import ToolCall, ToolKind

    box = SimpleNamespace(
        calls=[
            ToolCall(kind=ToolKind.FETCH, connector="mcp:x", locator="mcp:x/tool?a=1", ok=True),
            ToolCall(kind=ToolKind.FETCH, connector="mcp:y", locator="mcp:y/t", ok=False),
            ToolCall(kind=ToolKind.CALC, function="f", ok=True),
        ]
    )
    assert sources_read(box) == ["mcp:x", "mcp:x/tool"]  # type: ignore[arg-type]


def test_setup_installs_the_default_engine(
    isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service.set_engine_factory(None)
    monkeypatch.delenv(service.ENGINE_FACTORY_ENV, raising=False)
    with pytest.raises(service.EngineUnavailableError, match="questionme setup"):
        service.get_engine_factory()
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    factory = service.get_engine_factory()
    assert factory is default_engine_factory
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        review = create_review(store, target, requested_by=Actor.user())
        engine = factory(store, review, None)
        assert engine.toolbox is not None


def test_a_never_policy_on_one_tool_is_not_read_and_the_review_goes_on() -> None:
    """A forbidden part of the target is never fetched, so later prompts stay allowed."""
    provider = ScriptedProvider(tracker_handlers())
    settings = Settings(
        default_model=MOCK,
        source_policies={f"{TRACKER}/fills.json": SourcePolicy.NEVER},
    )
    with Store.open() as store:
        ready_store(store)
        done, engine, _ = run(store, provider, settings)
        assert done.status is ReviewStatus.DONE, done.error
        assert engine.toolbox is not None
        assert not any(
            c.ok and (c.locator or "").startswith(f"{TRACKER}/fills.json")
            for c in engine.toolbox.calls
        )
        assert all("price_source" not in m.content for r in provider.requests for m in r.messages)
        assert done.question_ids or done.finding_ids


def test_the_default_engine_registers_fred_and_edgar_when_set_up(
    isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from questionme.config.settings import SecEdgarContact

    monkeypatch.setenv("FRED_API_KEY", "0" * 32)
    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"),
            sec_edgar=SecEdgarContact(name="Test User", email="test@example.com"),
        )
    )
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        review = create_review(store, target, requested_by=Actor.user())
        engine = default_engine_factory(store, review, None)
        assert engine.toolbox is not None
        names = {c.name for c in engine.toolbox.connectors}
        assert {"fred", "edgar"} <= names
        assert engine.toolbox.calc is not None


def test_the_default_engine_leaves_out_free_data_that_is_not_set_up(
    isolated_data_dir: Path,
) -> None:
    """EDGAR needs the SEC contact; sources the user switched off stay out."""
    settings = Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    settings = settings.model_copy(
        update={"free_data": settings.free_data.model_copy(update={"disabled": ["fred"]})}
    )
    save_settings(settings)
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        review = create_review(store, target, requested_by=Actor.user())
        engine = default_engine_factory(store, review, None)
        assert engine.toolbox is not None
        assert not {"fred", "edgar"} & {c.name for c in engine.toolbox.connectors}


@pytest.mark.parametrize(
    ("locator", "expected"),
    [
        ("file:/home/me/public/../private/x.md", "file:/home/me/private/x.md"),
        ("file:///home/me/x.md", "file:/home/me/x.md"),
        ("git:/repo@HEAD:src/../secret.txt", "git:/repo/secret.txt"),
        ("git:/repo@HEAD", "git:/repo"),
        ("github:acme/secret@main:README.md", "github:acme/secret"),
        ("mcp:mingstreet/get_journal?limit=5", "mcp:mingstreet/get_journal"),
        ("mingstreet:top_pick/NVDA", "mcp:mingstreet"),
    ],
)
def test_policy_sources_cover_every_spelling(locator: str, expected: str) -> None:
    assert expected in policy_sources(locator)


def test_a_policy_cannot_be_bypassed_by_respelling_a_path() -> None:
    settings = Settings(
        default_model=MOCK,
        source_policies={
            "file:/home/me/private": SourcePolicy.NEVER,
            "github:acme/secret": SourcePolicy.NEVER,
        },
    )
    with Store.open() as store:
        gateway = Gateway(store, settings, {ProviderKind.MOCK: ScriptedProvider()})
        for locator in (
            "file:/home/me/public/../private/plan.md",
            "github:acme/secret@main:README.md",
        ):
            assert not gateway.sources_allowed(ProviderKind.MOCK, policy_sources(locator))


def test_reviews_in_one_process_share_one_model_client(isolated_data_dir: Path) -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        engines = [
            default_engine_factory(
                store, create_review(store, target, requested_by=Actor.user()), None
            )
            for _ in range(2)
        ]
        clients = {id(e.framer.client.gateway) for e in engines}  # type: ignore[attr-defined]
        assert len(clients) == 1


def test_a_spend_cap_halts_the_meter() -> None:
    from questionme.review.budget import BudgetMeter
    from questionme.review.llm import SpendCapReachedError
    from questionme.schemas import ReviewBudget

    meter = BudgetMeter(ReviewBudget())
    assert not meter.exhausted
    meter.halt("monthly cap")
    assert meter.exhausted
    with pytest.raises(BudgetExhaustedError):
        meter.ensure_available()
    assert issubclass(SpendCapReachedError, BudgetExhaustedError)


def test_a_review_only_model_is_enough_to_run_reviews(
    isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    service.set_engine_factory(None)
    monkeypatch.delenv(service.ENGINE_FACTORY_ENV, raising=False)
    save_settings(Settings(step_models={"review": MOCK}))
    assert service.get_engine_factory() is default_engine_factory


@pytest.mark.parametrize("allowed", [True, False])
def test_the_default_engine_respects_the_model_code_setting(
    isolated_data_dir: Path, allowed: bool
) -> None:
    settings = Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    settings = settings.model_copy(
        update={"sandbox": settings.sandbox.model_copy(update={"model_code": allowed})}
    )
    save_settings(settings)
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        review = create_review(store, target, requested_by=Actor.user())
        engine = default_engine_factory(store, review, None)
        assert engine.toolbox is not None
        assert engine.toolbox.sandbox is not None
        assert engine.toolbox.sandbox.allow_model_code is allowed  # type: ignore[attr-defined]
        if not allowed:
            assert not engine.toolbox.model_code_enabled
