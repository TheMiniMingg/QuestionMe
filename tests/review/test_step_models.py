"""A model per review step: routing, the exam gate for every model used, source policies,
and the commands that set and show it (``questionme models``, ``exams``, doctor, learning)."""

from __future__ import annotations

import asyncio
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from questionme.config.settings import (
    REVIEW_STEPS,
    ModelChoice,
    PriceOverride,
    ProviderConfig,
    ProviderKind,
    Settings,
    SourcePolicy,
    load_settings,
    save_settings,
)
from questionme.models import ModelClient as Gateway
from questionme.models.base import ModelRequest, ModelResponse
from questionme.review.engine import build_engine, default_engine_factory
from questionme.review.llm import StepRoute
from questionme.review.loop import ExamPolicy, ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.schemas import Actor, Domain, ReviewStatus, TargetKind
from questionme.store import Store
from review_fakes import (
    TRACKER,
    ScriptedProvider,
    pass_exams,
    ready_store,
    tracker_config,
    tracker_handlers,
)

MOCK = ModelChoice(provider=ProviderKind.MOCK, model="mock-1")
STRONG = "mock-strong"
STRONG_EXACT = "mock-strong-20261204"
DOMAINS = (Domain.CORE_REASONING, Domain.QUANT_BACKTESTING, Domain.DATA_SYSTEMS_INTEGRITY)


class StrongProvider(ScriptedProvider):
    """Answers like the scripted provider, under another exact model version."""

    async def complete(self, request: ModelRequest) -> ModelResponse:
        response = await super().complete(request)
        return response.model_copy(update={"model": STRONG_EXACT})


# -- settings ---------------------------------------------------------------------------------


def test_a_misspelt_step_is_refused_rather_than_silently_ignored() -> None:
    with pytest.raises(ValidationError, match="names no review step"):
        Settings(default_model=MOCK, step_models={"review:asking": MOCK})
    # Other purposes keep working as before.
    Settings(default_model=MOCK, step_models={"setup:": MOCK, "review": MOCK})


def test_each_step_falls_back_to_the_review_model_then_the_default() -> None:
    review = ModelChoice(provider=ProviderKind.MOCK, model="mock-review")
    strong = ModelChoice(provider=ProviderKind.MOCK, model=STRONG)
    s = Settings(default_model=MOCK, step_models={"review": review, "review:ask": strong})
    assert s.review_model_for("ask") == strong
    assert s.review_model_for("frame") == review
    assert s.review_models() == [review, strong]
    assert Settings(default_model=MOCK).review_models() == [MOCK]
    # When every step has its own model, the review model is not used and takes no exams.
    every = {f"review:{step}": strong for step in REVIEW_STEPS}
    assert Settings(default_model=MOCK, step_models=every).review_models() == [strong]


# -- the review -------------------------------------------------------------------------------


def _review(store: Store, config: Any) -> Any:
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=Actor.user())
    engine = build_engine(store, review, config)
    return asyncio.run(ReviewLoop(store, engine).run(review.id)), engine


def test_a_step_with_its_own_model_is_sent_to_it_and_its_questions_say_so() -> None:
    weak = ScriptedProvider(tracker_handlers())
    strong = StrongProvider(tracker_handlers())
    with Store.open() as store:
        ready_store(store)
        pass_exams(store, *DOMAINS, model=STRONG_EXACT)
        done, _ = _review(
            store, tracker_config(weak, step_routes={"ask": StepRoute(strong, STRONG)})
        )
        assert done.status is ReviewStatus.DONE, done.error
        assert strong.requests
        assert {r.purpose for r in strong.requests} == {"ask"}
        assert {r.model for r in strong.requests} == {STRONG}
        assert "ask" not in {r.purpose for r in weak.requests}
        assert {r.model for r in weak.requests} == {"mock-1"}
        questions = [store.questions.get(q) for q in done.question_ids]
        assert questions
        assert {q.provenance.model for q in questions if q is not None} == {STRONG_EXACT}


def test_a_topic_is_inspected_only_when_every_model_used_passed_its_exam() -> None:
    with Store.open() as store:
        ready_store(store)
        gate = ExamPolicy(store, "mock", "mock-1", also=[("mock", STRONG)])
        assert not gate.passed(Domain.CORE_REASONING)
        assert ExamPolicy(store, "mock", "mock-1").passed(Domain.CORE_REASONING)
        pass_exams(store, Domain.CORE_REASONING, model=STRONG_EXACT)
        assert gate.passed(Domain.CORE_REASONING)

        # In a review: the strong model has passed nothing, so the domains are skipped.
        weak = ScriptedProvider(tracker_handlers())
        done, _ = _review(
            store,
            tracker_config(
                weak, step_routes={"ask": StepRoute(StrongProvider(tracker_handlers()), "other")}
            ),
        )
        assert done.coverage is not None
        assert Domain.QUANT_BACKTESTING in done.coverage.not_examined


def test_content_one_model_may_not_see_is_not_read_for_any_step() -> None:
    """What one step reads reaches later steps' prompts, so a local-only source is not read
    when any step goes to a hosted model."""
    weak = ScriptedProvider(tracker_handlers())
    hosted = StrongProvider(tracker_handlers())
    settings = Settings(
        default_model=MOCK,
        providers={
            ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(base_url="https://api.example.com/v1")
        },
        prices=[
            PriceOverride(
                provider=ProviderKind.OPENAI_COMPATIBLE,
                model=STRONG,
                input_per_mtok=Decimal(1),
                output_per_mtok=Decimal(2),
            )
        ],
        source_policies={f"{TRACKER}/fills.json": SourcePolicy.LOCAL_ONLY},
    )
    with Store.open() as store:
        ready_store(store)
        pass_exams(store, *DOMAINS, model=STRONG_EXACT)
        gateway = Gateway(
            store,
            settings,
            {ProviderKind.MOCK: weak, ProviderKind.OPENAI_COMPATIBLE: hosted},
        )
        route = StepRoute(gateway.provider(ProviderKind.OPENAI_COMPATIBLE), STRONG)
        route = StepRoute(route.provider, STRONG, ProviderKind.OPENAI_COMPATIBLE)
        done, engine = _review(
            store,
            tracker_config(
                weak,
                gateway=gateway,
                provider_kind=ProviderKind.MOCK,
                step_routes={"ask": route},
            ),
        )
        assert done.status is ReviewStatus.DONE, done.error
        assert not any(
            c.ok and (c.locator or "").startswith(f"{TRACKER}/fills.json")
            for c in engine.toolbox.calls
        )
        prompts = [m.content for p in (weak, hosted) for r in p.requests for m in r.messages]
        assert prompts
        assert all("price_source" not in text for text in prompts)
        assert {r.purpose for r in hosted.requests} == {"ask"}


def test_a_gateway_needs_the_kind_of_every_model() -> None:
    weak = ScriptedProvider(tracker_handlers())
    with Store.open() as store:
        gateway = Gateway(store, Settings(default_model=MOCK), {ProviderKind.MOCK: weak})
        config = tracker_config(
            weak,
            gateway=gateway,
            provider_kind=ProviderKind.MOCK,
            step_routes={"ask": StepRoute(weak, STRONG)},
        )
        with pytest.raises(ValueError, match="provider_kind"):
            _review(store, config)


def test_the_default_engine_routes_the_steps_settings_name(isolated_data_dir: Path) -> None:
    strong = ModelChoice(provider=ProviderKind.MOCK, model=STRONG)
    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"),
            step_models={"review:ask": strong, "review:sharpen": strong},
        )
    )
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        review = create_review(store, target, requested_by=Actor.user())
        engine = default_engine_factory(store, review, None)
        client = engine.asker.client  # type: ignore[attr-defined]
        assert set(client.routes) == {"ask", "sharpen"}
        assert client.route("ask").model == STRONG
        assert client.route("frame").model == "mock"
        assert engine.exam_policy is not None
        assert engine.exam_policy.models == [("mock", "mock"), ("mock", STRONG)]


# -- the commands -----------------------------------------------------------------------------

runner = CliRunner()


def invoke(*args: str, input: str | None = None) -> Any:
    from questionme.interfaces.cli.app import build_app

    return runner.invoke(build_app(plugins=False), list(args), input=input)


def test_models_set_show_and_reset() -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    shown = invoke("models")
    assert shown.exit_code == 0, shown.output
    assert "Review model: mock mock" in shown.output
    for step in REVIEW_STEPS:
        assert step in shown.output
    assert "<-" not in shown.output

    bad = invoke("models", "set", "asking", "mock", STRONG)
    assert bad.exit_code == 2
    assert "not a review step" in bad.output

    done = invoke("models", "set", "ask", "mock", STRONG)
    assert done.exit_code == 0, done.output
    assert "Saved: the ask step uses mock mock-strong" in done.output
    assert load_settings().step_models == {
        "review:ask": ModelChoice(provider=ProviderKind.MOCK, model=STRONG)
    }
    shown = invoke("models")
    assert f"<- uses mock {STRONG}" in shown.output
    assert "Your reviews use 2 models" in shown.output

    everything = invoke("models", "set", "review", "mock", "mock-review")
    assert everything.exit_code == 0, everything.output
    assert load_settings().model_for("review").model == "mock-review"
    # The ask step keeps its own model, and the message says so.
    assert "except ask, which keep their own model" in everything.output
    assert load_settings().review_model_for("ask").model == STRONG

    assert invoke("models", "reset", "ask").exit_code == 0
    assert set(load_settings().step_models) == {"review"}
    assert "Nothing to reset" in invoke("models", "reset", "ask").output
    assert invoke("models", "reset", "--all").exit_code == 0
    assert load_settings().step_models == {}


def test_models_set_asks_for_a_missing_key_and_a_missing_price(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from questionme.interfaces.cli.commands import setup as setup_cmd

    stored: dict[str, str] = {}

    class Keychain:
        def get(self, name: Any) -> Any:
            return None

        def set(self, name: Any, value: str) -> None:
            stored[name.value] = value

        def keychain_name(self) -> str:
            return "test keychain"

    monkeypatch.setattr(setup_cmd, "_secret_store", Keychain)
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    out = invoke(
        "models",
        "set",
        "investigate",
        "openai_compatible",
        "deepseek-flash",
        "--base-url",
        "https://api.deepseek.com",
        "--key-stdin",
        input="sk-test-not-a-real-key\n",
    )
    assert out.exit_code == 0, out.output
    assert stored == {"openai_compatible_api_key": "sk-test-not-a-real-key"}
    assert "no price for openai_compatible / deepseek-flash" in out.output
    settings = load_settings()
    assert settings.review_model_for("investigate").model == "deepseek-flash"
    assert settings.provider_config(ProviderKind.OPENAI_COMPATIBLE).base_url == (
        "https://api.deepseek.com"
    )
    priced = invoke(
        "models",
        "set",
        "investigate",
        "openai_compatible",
        "deepseek-flash",
        "--price-in",
        "0.30",
        "--price-out",
        "1.20",
        input="\n",
    )
    assert priced.exit_code == 0, priced.output
    assert "no price" not in priced.output
    assert [(p.model, p.input_per_mtok) for p in load_settings().prices] == [
        ("deepseek-flash", Decimal("0.30"))
    ]


def test_exams_run_examines_every_model_reviews_use() -> None:
    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"),
            step_models={"review:ask": ModelChoice(provider=ProviderKind.MOCK, model=STRONG)},
        )
    )
    status = invoke("exams")
    assert status.exit_code == 0, status.output
    assert "Review model 1 of 2: mock mock (frame" in status.output
    assert f"Review model 2 of 2: mock {STRONG} (ask)" in status.output
    assert "every model above" in status.output

    ran = invoke("exams", "run", "core_reasoning", "--items", "1", "--seed", "3", "--yes")
    assert ran.exit_code == 0, ran.output
    assert f"to mock mock (1 exam(s)); mock {STRONG} (1 exam(s))" in ran.output
    with Store.open() as store:
        models = {r.model for r in store.exam_results.find(domain=Domain.CORE_REASONING)}
    assert models == {"mock-1.0.0", STRONG}


def test_exams_run_stops_before_spending_when_a_model_has_no_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"),
            step_models={"review:ask": ModelChoice(provider=ProviderKind.OPENAI, model="gpt-x")},
        )
    )
    ran = invoke("exams", "run", "core_reasoning", "--items", "1", "--yes")
    assert ran.exit_code == 2, ran.output
    with Store.open() as store:
        # The first model took nothing: the run stopped before any exam started.
        assert list(store.exam_results.find(domain=Domain.CORE_REASONING)) == []


def test_setup_counts_the_exams_of_every_model() -> None:
    from questionme.onboarding.steps import exams_to_take

    one = Settings(
        default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-opus-5-5")
    )
    two = one.model_copy(
        update={
            "step_models": {
                "review:investigate": ModelChoice(
                    provider=ProviderKind.ANTHROPIC, model="claude-haiku-5-5"
                )
            }
        }
    )
    single, double = exams_to_take(one), exams_to_take(two)
    assert set(single) == set(double)
    assert all(double[k] == 2 * single[k] for k in single)


def test_doctor_checks_the_key_of_every_provider_reviews_use() -> None:
    from questionme.onboarding.doctor import Context, _model, _model_key

    settings = Settings(
        default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-opus-5-5"),
        step_models={
            "review:investigate": ModelChoice(provider=ProviderKind.OPENAI, model="gpt-6.2-sol")
        },
    )

    class Keys:
        def get(self, name: Any) -> Any:
            if name.value == "anthropic_api_key":
                return SimpleNamespace(source=None, where="keychain")
            return None

        def in_keychain(self, name: Any) -> bool:
            return True

    ctx = Context(settings=settings, secrets=Keys())
    line = _model(ctx)
    assert "investigate on openai / gpt-6.2-sol" in line.detail
    key = _model_key(ctx)
    assert key is not None
    assert key.state == "fail"
    assert "anthropic: in the system keychain" in key.detail
    assert "openai: none stored" in key.detail
    assert key.fix == "questionme models set investigate openai gpt-6.2-sol --replace-key"


def test_learning_changes_wait_for_every_model_reviews_use() -> None:
    from questionme.exams.standing import current_exams
    from questionme.packs.loader import load_packs
    from questionme.schedule.learning import exam_gate

    exams = current_exams(load_packs())
    proposal = SimpleNamespace(domains=[Domain.CORE_REASONING])
    with Store.open() as store:
        pass_exams(store, Domain.CORE_REASONING, model="mock-1-20261203")
        models = [("mock", "mock-1"), ("mock", STRONG)]
        _, missing = exam_gate(store, proposal, models=models, exams=exams)  # type: ignore[arg-type]
        assert missing == [Domain.CORE_REASONING]
        pass_exams(store, Domain.CORE_REASONING, model=STRONG_EXACT)
        ids, missing = exam_gate(store, proposal, models=models, exams=exams)  # type: ignore[arg-type]
        assert missing == []
        assert len(ids) == 2
