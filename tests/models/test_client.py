"""The model client: cost logging, spend caps, source policies, step models."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from decimal import Decimal

import pytest

from questionme.config.secrets import SecretStore
from questionme.config.settings import (
    ModelChoice,
    PriceOverride,
    ProviderConfig,
    ProviderKind,
    Settings,
    SourcePolicy,
    SpendCaps,
)
from questionme.models import MockProvider, MockReply, ModelClient, build_client
from questionme.models.base import Message, ModelError, ModelRequest
from questionme.models.client import (
    SourcePolicyError,
    SpendCapError,
    month_start,
    worst_case_usage,
)
from questionme.models.errors import ModelTransportError
from questionme.models.structured import InvalidSchemaError
from questionme.schemas import CostRecord, ReviewBudget, utcnow
from questionme.store import Store

from factories import review, target

MOCK = ModelChoice(provider=ProviderKind.MOCK, model="mock")


def settings(**kwargs: object) -> Settings:
    base: dict[str, object] = {"default_model": MOCK}
    base.update(kwargs)
    return Settings.model_validate(base)


def client(
    store: Store, s: Settings | None = None, provider: MockProvider | None = None
) -> ModelClient:
    return ModelClient(store, s or settings(), {ProviderKind.MOCK: provider or MockProvider()})


def test_every_call_writes_one_cost_record_with_the_exact_version() -> None:
    with Store.open() as store:
        c = client(store)
        call = asyncio.run(c.ask("map", "x" * 400))
        assert store.cost_records.count() == 1
        stored = store.cost_records.require(call.cost.id)
        assert stored == call.cost
        assert stored.model == "mock-1.0.0"
        assert stored.provider == "mock"
        assert stored.purpose == "map"
        assert stored.input_tokens == 100
        # 100 in at $1/M + output at $2/M, rounded up to the next millionth
        assert (
            stored.cost_usd == Decimal("0.000100") + Decimal(stored.output_tokens * 2) / 1_000_000
        )
        assert not stored.cost_is_estimate
        assert "mock/mock-1.0.0 for map" in call.cost_line


def test_a_failed_call_writes_no_cost_and_releases_its_reservation() -> None:
    with Store.open() as store:
        c = client(store, provider=MockProvider(fail_next=1))
        with pytest.raises(ModelError):
            asyncio.run(c.ask("map", "hi"))
        assert store.cost_records.count() == 0
        assert c.ledger.reserved() == 0


def test_per_call_cap_uses_worst_case_cost() -> None:
    s = settings(spend=SpendCaps(per_call_usd=Decimal("0.001"), monthly_usd=None))
    with Store.open() as store:
        c = client(store, s)
        asyncio.run(c.ask("map", "hi", max_tokens=100))  # worst case ~ $0.0002
        with pytest.raises(SpendCapError) as err:
            asyncio.run(c.ask("map", "hi", max_tokens=1_000))  # worst case > $0.002
        assert err.value.scope == "per-call"
        assert store.cost_records.count() == 1  # the refused call never ran


def test_monthly_cap_counts_spend_already_recorded_this_month() -> None:
    s = settings(spend=SpendCaps(monthly_usd=Decimal("0.01"), per_call_usd=None))
    with Store.open() as store:
        store.cost_records.add(_spent(Decimal("0.0099")))
        last_month = _spent(Decimal("5"))
        last_month = last_month.model_copy(
            update={"created_at": month_start(utcnow()) - timedelta(days=1)}
        )
        store.cost_records.add(last_month)  # does not count against this month
        c = client(store, s)
        with pytest.raises(SpendCapError) as err:
            asyncio.run(c.ask("map", "hi", max_tokens=1_000))
        assert err.value.scope == "this month's"
        asyncio.run(c.ask("map", "hi", max_tokens=10))  # small enough to fit


def test_review_cap_uses_the_reviews_own_budget() -> None:
    with Store.open() as store:
        t = store.targets.add(target())
        r = review(t).model_copy(update={"budget": ReviewBudget(max_cost_usd=Decimal("0.0005"))})
        store.reviews.add(r)
        c = client(store, settings(spend=SpendCaps(monthly_usd=None, per_call_usd=None)))
        provider_reply = MockReply(text="ok", input_tokens=100, output_tokens=100)  # $0.0003
        c = ModelClient(
            store,
            c.settings,
            {ProviderKind.MOCK: MockProvider(responder=lambda r: provider_reply)},
        )
        asyncio.run(c.ask("generate", "hi", max_tokens=100, review_id=r.id))
        with pytest.raises(SpendCapError) as err:
            asyncio.run(c.ask("generate", "hi", max_tokens=100, review_id=r.id))
        assert err.value.scope == "this review's"
        # Other work is not blocked by this review's cap.
        asyncio.run(c.ask("generate", "hi", max_tokens=100))


def test_unknown_review_falls_back_to_the_settings_cap() -> None:
    s = settings(
        spend=SpendCaps(per_review_usd=Decimal("0.00001"), monthly_usd=None, per_call_usd=None)
    )
    with Store.open() as store:
        c = client(store, s)
        with pytest.raises(SpendCapError):
            asyncio.run(c.ask("generate", "hi", max_tokens=100, review_id="rev_" + "0" * 32))


def test_parallel_calls_cannot_jointly_overshoot_a_cap() -> None:
    """Ten calls race; each could cost $0.0002 at worst; the cap fits only some of them."""
    s = settings(spend=SpendCaps(monthly_usd=Decimal("0.001"), per_call_usd=None))

    async def slow(request: ModelRequest) -> str:
        return "ok"

    class SlowMock(MockProvider):
        async def complete(self, request: ModelRequest):  # type: ignore[override]
            await asyncio.sleep(0.01)
            return await super().complete(request)

    async def run(c: ModelClient) -> list[object]:
        return await asyncio.gather(
            *(c.ask("map", "hi", max_tokens=100) for _ in range(10)), return_exceptions=True
        )

    with Store.open() as store:
        c = ModelClient(store, s, {ProviderKind.MOCK: SlowMock()})
        results = asyncio.run(run(c))
        refused = [r for r in results if isinstance(r, SpendCapError)]
        assert refused, "some calls must be refused"
        total = sum((r.cost_usd for r in store.cost_records.iter_all()), Decimal(0))
        assert total <= Decimal("0.001")


def test_unpriced_model_is_costed_high_and_flagged_as_an_estimate() -> None:
    class Unpriced(MockProvider):
        """Stands in for a real provider (mock models are always priced)."""

        @property
        def name(self) -> str:
            return "openai"

        def model_version(self, requested: str) -> str:
            return "brand-new-model"

    with Store.open() as store:
        c = ModelClient(
            store,
            settings(spend=SpendCaps(monthly_usd=None, per_call_usd=None)),
            {ProviderKind.MOCK: Unpriced()},
        )
        call = asyncio.run(c.ask("map", "hi"))
        assert call.cost.cost_is_estimate
        assert call.cost.cost_usd > 0


def test_price_overrides_from_settings_are_used() -> None:
    s = settings(
        prices=[
            PriceOverride(
                provider=ProviderKind.MOCK,
                model="mock-1.0.0",
                input_per_mtok=Decimal(1_000_000),
                output_per_mtok=Decimal(0),
            )
        ],
        spend=SpendCaps(monthly_usd=None, per_call_usd=None),
    )
    with Store.open() as store:
        call = asyncio.run(
            client(
                store, s, MockProvider(responder=lambda r: MockReply(text="x", input_tokens=3))
            ).ask("map", "hi")
        )
        assert call.cost.cost_usd == Decimal(3)


def test_missing_usage_is_estimated_and_flagged() -> None:
    with Store.open() as store:
        reply = MockReply(text="some answer", input_tokens=0, output_tokens=0)
        call = asyncio.run(
            client(store, provider=MockProvider(responder=lambda r: reply)).ask("map", "hello")
        )
        assert call.cost.input_tokens > 0
        assert call.cost.cost_is_estimate


def test_step_models_pick_the_provider_and_model() -> None:
    s = settings(
        step_models={
            "exam:": ModelChoice(provider=ProviderKind.MOCK, model="mock-exam"),
            "exam:derivatives": ModelChoice(provider=ProviderKind.MOCK, model="mock-deriv"),
        }
    )
    with Store.open() as store:
        c = client(store, s)
        assert asyncio.run(c.ask("exam:probability", "q")).response.model == "mock-exam"
        assert asyncio.run(c.ask("exam:derivatives", "q")).response.model == "mock-deriv"
        assert asyncio.run(c.ask("map", "q")).response.model == "mock-1.0.0"


def test_source_policies_are_enforced_before_the_call() -> None:
    s = settings(
        default_model=ModelChoice(provider=ProviderKind.OPENAI_COMPATIBLE, model="llama"),
        providers={
            ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(base_url="https://remote.example/v1")
        },
        source_policies={
            "mcp:mingstreet": SourcePolicy.LOCAL_ONLY,
            "file:secrets": SourcePolicy.NEVER,
        },
    )
    remote = MockProvider()
    with Store.open() as store:
        c = ModelClient(store, s, {ProviderKind.OPENAI_COMPATIBLE: remote})
        with pytest.raises(SourcePolicyError):
            asyncio.run(c.ask("map", "x", sources=["mcp:mingstreet/get_journal"]))
        with pytest.raises(SourcePolicyError):
            asyncio.run(c.ask("map", "x", sources=["file:secrets"]))
        assert remote.calls == []
        # A source without a policy may go anywhere.
        asyncio.run(c.ask("map", "x", sources=["mcp:other"]))

        local = s.model_copy(
            update={
                "providers": {
                    ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(
                        base_url="http://localhost:11434/v1"
                    )
                }
            }
        )
        c = ModelClient(store, local, {ProviderKind.OPENAI_COMPATIBLE: MockProvider()})
        asyncio.run(c.ask("map", "x", sources=["mcp:mingstreet/get_journal"]))


def test_an_invalid_schema_is_refused_before_the_call() -> None:
    with Store.open() as store:
        provider = MockProvider()
        c = client(store, provider=provider)
        with pytest.raises(InvalidSchemaError):
            asyncio.run(c.ask("map", "x", response_schema={"type": "no-such-type"}))
        assert provider.calls == []


def test_a_provider_that_is_not_set_up_is_a_clear_error() -> None:
    with Store.open() as store:
        c = ModelClient(store, settings(), {})
        with pytest.raises(ModelError, match="not set up"):
            asyncio.run(c.ask("map", "x"))


def test_build_client_wires_providers_from_settings() -> None:
    with Store.open() as store:
        c = build_client(store, settings(), SecretStore(use_keyring=False, environ={}))
        call = asyncio.run(c.ask("map", "hello"))
        assert call.cost.provider == "mock"


def _spent(amount: Decimal) -> CostRecord:
    return CostRecord(
        id=CostRecord.make_id(),
        provider="mock",
        model="mock-1.0.0",
        purpose="earlier",
        input_tokens=1,
        output_tokens=1,
        cost_usd=amount,
    )


def test_a_timed_out_call_records_its_worst_case_as_an_estimate() -> None:
    """A timeout may still be billed, so it counts against the caps."""

    class TimesOut(MockProvider):
        async def complete(self, request: ModelRequest):  # type: ignore[override]
            raise ModelTransportError("mock request failed: APITimeoutError")

    with Store.open() as store:
        c = client(store, provider=TimesOut())
        with pytest.raises(ModelTransportError):
            asyncio.run(c.ask("map", "hi", max_tokens=1_000))
        (record,) = store.cost_records.iter_all()
        assert record.cost_is_estimate
        assert record.output_tokens == 1_000
        assert record.cost_usd > 0
        assert c.ledger.reserved() == 0


def test_the_reservation_is_held_until_the_cost_is_recorded() -> None:
    with Store.open() as store:
        c = client(store)
        seen: list[Decimal] = []
        add = store.cost_records.add

        def watching_add(record: CostRecord) -> None:
            seen.append(c.ledger.reserved())
            add(record)

        store.cost_records.add = watching_add  # type: ignore[method-assign]
        asyncio.run(c.ask("map", "hi"))
        assert seen
        assert seen[0] > 0
        assert c.ledger.reserved() == 0


def test_worst_case_counts_dense_text_high() -> None:
    def prompt_tokens(text: str) -> int:
        r = ModelRequest(model="m", purpose="p", messages=[Message(role="user", content=text)])
        return worst_case_usage(r).input_tokens

    # CJK often takes a token or more per character; English about one per four.
    assert prompt_tokens("汉" * 1_000) >= 2_000
    assert 500 <= prompt_tokens("word " * 200) <= 600


def test_mock_provider_is_priced_at_the_mock_rate_for_any_model_name() -> None:
    s = settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="gpt-6.2-sol"))
    with Store.open() as store:
        call = asyncio.run(client(store, s).ask("map", "hi", max_tokens=8_000))
        assert not call.cost.cost_is_estimate


def test_a_provider_missing_its_key_fails_only_its_own_calls() -> None:
    s = settings(
        step_models={"exam:": ModelChoice(provider=ProviderKind.OPENAI, model="gpt-6.2-sol")}
    )
    with Store.open() as store:
        c = build_client(store, s, SecretStore(use_keyring=False, environ={}))
        assert asyncio.run(c.ask("map", "hello")).cost.provider == "mock"
        with pytest.raises(ModelError, match="No OpenAI key"):
            asyncio.run(c.ask("exam:derivatives", "hello"))
