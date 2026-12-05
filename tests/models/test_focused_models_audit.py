"""Focused model-layer audit (2026-12-04): provider differences the mock cannot show.

Each test answers the way the provider's current documentation says its API does, through
the real adapter and canned HTTP replies. No network, no keys.
"""

from __future__ import annotations

import asyncio
import json
from decimal import Decimal
from typing import Any

import httpx2
import pytest
from pydantic import SecretStr

from questionme.config.settings import (
    ModelChoice,
    PriceOverride,
    ProviderConfig,
    ProviderKind,
    Settings,
    SpendCaps,
)
from questionme.interfaces.cli.commands.setup import answered_as_note
from questionme.models import anthropic_provider
from questionme.models.anthropic_provider import AnthropicProvider
from questionme.models.base import Message, ModelError, ModelRequest
from questionme.models.client import ModelClient
from questionme.models.errors import ModelTransportError
from questionme.models.openai_provider import OpenAICompatibleProvider, OpenAIProvider
from questionme.models.pricing import KNOWN_PRICES
from questionme.store import Store

from fakes import FAKE_ANTHROPIC_KEY, FAKE_OPENAI_KEY, anthropic_sse, mock_http

SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
    "additionalProperties": False,
}


def req(model: str, **kwargs: object) -> ModelRequest:
    base: dict[str, object] = {
        "model": model,
        "purpose": "test",
        "messages": [Message(role="user", content="hello")],
    }
    base.update(kwargs)
    return ModelRequest.model_validate(base)


def chat(usage: dict[str, Any], *, model: str = "m", text: str = "ok") -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 1_796_000_000,
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": text},
                    "finish_reason": "stop",
                }
            ],
            "usage": usage,
        },
    )


def compatible(handler: Any, base_url: str = "https://example.test/v1") -> tuple[Any, list[Any]]:
    http, seen = mock_http(handler)
    provider = OpenAICompatibleProvider(
        SecretStr("sk-compatible-test"), base_url=base_url, max_retries=0, http_client=http
    )
    return provider, seen


# -- thinking tokens left out of completion_tokens -----------------------------------------


@pytest.mark.parametrize(
    ("usage", "expected_output"),
    [
        # Gemini's OpenAI-compatible layer: completion_tokens leaves thinking out; the total
        # holds it (Google AI forum, "No access to reasoning_tokens", 2026-01-15).
        ({"prompt_tokens": 15, "completion_tokens": 18, "total_tokens": 175}, 160),
        # xAI: reasoning_tokens sit outside completion_tokens, inside total_tokens.
        (
            {
                "prompt_tokens": 32,
                "completion_tokens": 9,
                "total_tokens": 135,
                "completion_tokens_details": {"reasoning_tokens": 94},
            },
            103,
        ),
        # OpenAI: reasoning is already inside completion_tokens; nothing is added.
        (
            {
                "prompt_tokens": 20,
                "completion_tokens": 500,
                "total_tokens": 520,
                "completion_tokens_details": {"reasoning_tokens": 480},
            },
            500,
        ),
        # No total, but more reasoning than output: it cannot have been inside it.
        (
            {
                "prompt_tokens": 10,
                "completion_tokens": 21,
                "completion_tokens_details": {"reasoning_tokens": 78},
            },
            99,
        ),
        # A server that writes counts as whole floats still has them counted.
        ({"prompt_tokens": 15.0, "completion_tokens": 18.0, "total_tokens": 33.0}, 18),
    ],
)
def test_thinking_tokens_count_as_output_whichever_field_holds_them(
    usage: dict[str, Any], expected_output: int
) -> None:
    provider, _ = compatible(lambda r: chat(usage))
    out = asyncio.run(provider.complete(req("gemini-3.8-flash")))
    assert out.usage.output_tokens == expected_output
    assert out.usage.input_tokens == usage["prompt_tokens"]


def test_gemini_thinking_is_charged_against_the_caps() -> None:
    """Before the fix a Gemini call that thought for 4,000 tokens recorded 20 of output."""
    settings = Settings(
        default_model=ModelChoice(
            provider=ProviderKind.OPENAI_COMPATIBLE, model="gemini-3.8-flash"
        ),
        providers={
            ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(
                base_url="https://generativelanguage.googleapis.com/v1beta/openai"
            )
        },
        prices=[
            PriceOverride(
                provider=ProviderKind.OPENAI_COMPATIBLE,
                model="gemini-3.8-flash",
                input_per_mtok=Decimal("0.50"),
                output_per_mtok=Decimal("3"),
            )
        ],
        spend=SpendCaps(monthly_usd=None),
    )
    usage = {"prompt_tokens": 1000, "completion_tokens": 20, "total_tokens": 5020}
    provider, _ = compatible(lambda r: chat(usage, model="gemini-3.8-flash"))
    with Store.open() as store:
        client = ModelClient(store, settings, {ProviderKind.OPENAI_COMPATIBLE: provider})
        call = asyncio.run(client.ask("review", "hi"))
    assert call.cost.output_tokens == 4020
    assert call.cost.cost_usd == Decimal("0.012560")  # 1000 x $0.50/M + 4020 x $3/M
    assert not call.cost.cost_is_estimate


# -- temperature ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("model", "sent"),
    [
        ("gemini-3.8-flash", False),  # Gemini 3: below 1.0 can loop or reason worse
        ("models/gemini-2.5-pro", False),
        ("google/gemini-3.8-flash", False),  # through OpenRouter
        ("openai/gpt-6.2-sol", False),  # an OpenAI reasoning model behind a gateway
        ("o4-mini", False),
        ("deepseek-v4-pro", True),
        ("llama3.3", True),
        ("gpt-oss-120b", True),
        ("grok-4.6", True),
    ],
)
def test_compatible_temperature_is_left_out_where_it_hurts_or_is_refused(
    model: str, sent: bool
) -> None:
    provider, seen = compatible(lambda r: chat({"prompt_tokens": 1, "completion_tokens": 1}))
    asyncio.run(provider.complete(req(model, temperature=0)))
    body = json.loads(seen[0].content)
    assert ("temperature" in body) is sent


# -- OpenAI models served only by the Responses API ------------------------------------------


def test_a_responses_only_openai_model_gets_a_clear_message() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            404,
            json={
                "error": {
                    "message": "This model is only supported in v1/responses and not in "
                    "v1/chat/completions.",
                    "type": "invalid_request_error",
                    "param": "model",
                    "code": None,
                }
            },
        )

    http, seen = mock_http(handler)
    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    with pytest.raises(ModelError) as err:
        asyncio.run(provider.complete(req("gpt-5.5-pro")))
    message = str(err.value)
    assert "Responses API" in message
    assert "gpt-5.5-pro" in message
    assert not err.value.retryable
    assert len(seen) == 1


def test_other_openai_errors_still_show_only_their_type() -> None:
    http, _ = mock_http(
        lambda r: httpx2.Response(
            400, json={"error": {"message": "echo: SECRET-PROMPT", "type": "invalid_request"}}
        )
    )
    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    with pytest.raises(ModelError) as err:
        asyncio.run(provider.complete(req("gpt-6.2-sol")))
    assert "SECRET-PROMPT" not in str(err.value)
    assert "Responses API" not in str(err.value)


# -- Anthropic errors inside a stream --------------------------------------------------------


MESSAGE_START = {
    "type": "message_start",
    "message": {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": {"input_tokens": 10, "output_tokens": 1},
    },
}


def stream_error(error_type: str) -> httpx2.Response:
    """A stream that starts (HTTP 200) and then sends an ``error`` event."""
    error = {"type": "error", "error": {"type": error_type, "message": "echo: SECRET-PROMPT"}}
    body = f"event: message_start\ndata: {json.dumps(MESSAGE_START)}\n\n"
    body += f"event: error\ndata: {json.dumps(error)}\n\n"
    return httpx2.Response(
        200, headers={"content-type": "text/event-stream"}, content=body.encode()
    )


@pytest.fixture
def no_pause(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    waited: list[float] = []

    async def pause(seconds: float) -> None:
        waited.append(seconds)

    monkeypatch.setattr(anthropic_provider, "_pause", pause)
    return waited


def test_an_overload_inside_a_claude_stream_is_retried(no_pause: list[float]) -> None:
    """The SDK does not retry an error in a stream (API errors page); QuestionMe always
    streams Claude, so a mid-stream overload used to fail the step at once."""
    replies = iter([stream_error("overloaded_error"), anthropic_sse('{"answer": "a"}')])
    http, seen = mock_http(lambda r: next(replies))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=2, http_client=http)
    out = asyncio.run(provider.complete(req("claude-opus-5-5", response_schema=SCHEMA)))
    assert out.parsed == {"answer": "a"}
    assert len(seen) == 2
    assert no_pause == [2.0]


def test_a_claude_stream_that_keeps_failing_gives_up_after_max_retries(
    no_pause: list[float],
) -> None:
    http, seen = mock_http(lambda r: stream_error("overloaded_error"))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=2, http_client=http)
    with pytest.raises(ModelError) as err:
        asyncio.run(provider.complete(req("claude-opus-5-5")))
    assert len(seen) == 3
    assert err.value.retryable
    assert "overloaded_error" in str(err.value)
    assert "SECRET-PROMPT" not in str(err.value)


class _DropsPartWay(httpx2.AsyncByteStream):
    """A stream body that starts, then loses its connection (or stalls past the timeout)."""

    def __init__(self, error: type[httpx2.TransportError]) -> None:
        self.error = error

    async def __aiter__(self):  # type: ignore[override]
        yield f"event: message_start\ndata: {json.dumps(MESSAGE_START)}\n\n".encode()
        raise self.error("connection lost part-way")


def dropped(error: type[httpx2.TransportError] = httpx2.RemoteProtocolError) -> httpx2.Response:
    return httpx2.Response(
        200, headers={"content-type": "text/event-stream"}, stream=_DropsPartWay(error)
    )


@pytest.mark.parametrize(
    "error", [httpx2.RemoteProtocolError, httpx2.ReadError, httpx2.ReadTimeout]
)
def test_a_claude_stream_that_drops_part_way_is_retried(
    no_pause: list[float], error: type[httpx2.TransportError]
) -> None:
    """The SDK raises a connection lost while a stream is read as a bare
    ``httpx2.TransportError`` (API errors page): it was neither retried nor a ModelError,
    so it escaped the step's error handling, failed the whole review and left no cost."""
    replies = iter([dropped(error), anthropic_sse('{"answer": "a"}')])
    http, seen = mock_http(lambda r: next(replies))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=2, http_client=http)
    out = asyncio.run(provider.complete(req("claude-opus-5-5", response_schema=SCHEMA)))
    assert out.parsed == {"answer": "a"}
    assert len(seen) == 2
    assert no_pause == [2.0]


def test_a_claude_stream_that_keeps_dropping_is_a_costed_transport_failure(
    no_pause: list[float],
) -> None:
    http, seen = mock_http(lambda r: dropped())
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=2, http_client=http)
    settings = Settings(
        default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-opus-5-5"),
        spend=SpendCaps(monthly_usd=None),
    )
    with Store.open() as store:
        client = ModelClient(store, settings, {ProviderKind.ANTHROPIC: provider})
        with pytest.raises(ModelTransportError) as err:
            asyncio.run(client.ask("review", "hi"))
        assert len(seen) == 3
        assert no_pause == [2.0, 5.0]
        assert "dropped part-way: RemoteProtocolError" in str(err.value)
        # The request reached the API and may have been billed: its worst case counts.
        assert err.value.cost is not None
        assert err.value.cost.cost_is_estimate
        # The two earlier tries dropped part-way too: each may have been billed.
        assert store.cost_records.count() == 3


def _costed(provider: AnthropicProvider) -> tuple[ModelClient, Store]:
    settings = Settings(
        default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-opus-5-5"),
        spend=SpendCaps(monthly_usd=None),
    )
    store = Store.open()
    return ModelClient(store, settings, {ProviderKind.ANTHROPIC: provider}), store


def test_a_retried_claude_stream_records_an_estimate_for_the_try_that_failed(
    no_pause: list[float],
) -> None:
    """A stream that failed part-way had started answering, so it may have been billed:
    it used to leave no cost record once a retry succeeded."""
    replies = iter([dropped(), stream_error("overloaded_error"), anthropic_sse('{"answer": "a"}')])
    http, seen = mock_http(lambda r: next(replies))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=2, http_client=http)
    client, store = _costed(provider)
    with store:
        asyncio.run(client.ask("review", "hi"))
        assert len(seen) == 3
        records = sorted(store.cost_records.find(), key=lambda r: r.cost_is_estimate)
        assert [r.cost_is_estimate for r in records] == [False, True, True]


def test_a_claude_stream_that_keeps_failing_records_every_try(no_pause: list[float]) -> None:
    http, seen = mock_http(lambda r: stream_error("overloaded_error"))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=2, http_client=http)
    client, store = _costed(provider)
    with store, pytest.raises(ModelError) as err:
        asyncio.run(client.ask("review", "hi"))
    assert not isinstance(err.value, ModelTransportError)
    assert len(seen) == 3
    with Store.open() as again:
        assert again.cost_records.count() == 3
        assert all(r.cost_is_estimate for r in again.cost_records.find())


def test_a_refused_claude_request_records_no_cost(no_pause: list[float]) -> None:
    """An error before the stream starts (a 400) was not billed."""
    http, _ = mock_http(
        lambda r: httpx2.Response(
            400,
            json={"type": "error", "error": {"type": "invalid_request_error", "message": "no"}},
        )
    )
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
    client, store = _costed(provider)
    with store, pytest.raises(ModelError):
        asyncio.run(client.ask("review", "hi"))
    with Store.open() as again:
        assert again.cost_records.count() == 0


@pytest.mark.parametrize(
    ("error_type", "retries"), [("invalid_request_error", 2), ("api_error", 0)]
)
def test_claude_stream_errors_not_retried(
    no_pause: list[float], error_type: str, retries: int
) -> None:
    http, seen = mock_http(lambda r: stream_error(error_type))
    provider = AnthropicProvider(
        SecretStr(FAKE_ANTHROPIC_KEY), max_retries=retries, http_client=http
    )
    with pytest.raises(ModelError):
        asyncio.run(provider.complete(req("claude-opus-5-5")))
    assert len(seen) == 1
    assert no_pause == []


# -- answered under another name ------------------------------------------------------------


def router_settings() -> Settings:
    return Settings(
        default_model=ModelChoice(provider=ProviderKind.OPENAI_COMPATIBLE, model="openrouter/auto"),
        providers={
            ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(base_url="https://openrouter.ai/api/v1")
        },
        prices=[
            PriceOverride(
                provider=ProviderKind.OPENAI_COMPATIBLE,
                model="openrouter/auto",
                input_per_mtok=Decimal("1"),
                output_per_mtok=Decimal("4"),
            )
        ],
        spend=SpendCaps(monthly_usd=None),
    )


def test_a_model_answering_under_another_name_is_priced_as_the_one_asked_for() -> None:
    """OpenRouter names the model its router picked. Priced at the provider's highest rate
    ($60 in, $270 out), a $0.01 call was recorded at about $1."""
    usage = {"prompt_tokens": 1000, "completion_tokens": 2000, "total_tokens": 3000}
    provider, _ = compatible(lambda r: chat(usage, model="anthropic/claude-sonnet-5.5"))
    with Store.open() as store:
        client = ModelClient(store, router_settings(), {ProviderKind.OPENAI_COMPATIBLE: provider})
        call = asyncio.run(client.ask("review", "hi"))
    assert call.cost.model == "anthropic/claude-sonnet-5.5"
    assert call.cost.cost_usd == Decimal("0.009000")
    assert call.cost.cost_is_estimate


def test_the_answering_models_own_price_wins_when_it_has_one() -> None:
    s = router_settings()
    s = s.model_copy(
        update={
            "prices": [
                *s.prices,
                PriceOverride(
                    provider=ProviderKind.OPENAI_COMPATIBLE,
                    model="anthropic/claude-sonnet-5.5",
                    input_per_mtok=Decimal("2"),
                    output_per_mtok=Decimal("10"),
                ),
            ]
        }
    )
    usage = {"prompt_tokens": 1000, "completion_tokens": 2000, "total_tokens": 3000}
    provider, _ = compatible(lambda r: chat(usage, model="anthropic/claude-sonnet-5.5"))
    with Store.open() as store:
        client = ModelClient(store, s, {ProviderKind.OPENAI_COMPATIBLE: provider})
        call = asyncio.run(client.ask("review", "hi"))
    assert call.cost.cost_usd == Decimal("0.022000")
    assert not call.cost.cost_is_estimate


@pytest.mark.parametrize(
    ("configured", "answered", "noted"),
    [
        ("claude-opus-5-5", "claude-opus-5-5", False),
        ("gpt-4o", "gpt-4o-2024-08-06", False),
        ("mock", "mock-1.0.0", False),
        ("openrouter/auto", "anthropic/claude-sonnet-5.5", True),
        ("grok-4", "grok-4-0709", True),
    ],
)
def test_setup_and_exams_say_when_the_answering_name_differs(
    configured: str, answered: str, noted: bool
) -> None:
    note = answered_as_note(configured, answered)
    assert (note is not None) is noted
    if note:
        assert f"--model {answered}" in note


# -- prices -----------------------------------------------------------------------------------


def test_every_anthropic_model_still_served_has_a_price() -> None:
    """Checked against the pricing page and the models list on 2026-12-04 (Opus 4.1, Opus 4,
    Sonnet 4.5 and Sonnet 4 are retired)."""
    served = {
        "claude-fable-5-2": ("8", "40", "0.20"),
        "claude-mythos-5-2": ("8", "40", "0.20"),
        "claude-fable-5-1": ("10", "50", "0.25"),
        "claude-mythos-5-1": ("10", "50", "0.25"),
        "claude-fable-5": ("10", "50", "1"),
        "claude-mythos-5": ("10", "50", "1"),
        "claude-opus-5-5": ("4", "20", "0.20"),
        "claude-opus-5": ("5", "25", "0.50"),
        "claude-opus-4-8": ("5", "25", "0.50"),
        "claude-opus-4-7": ("5", "25", "0.50"),
        "claude-opus-4-6": ("5", "25", "0.50"),
        "claude-opus-4-5": ("5", "25", "0.50"),
        "claude-sonnet-5-5": ("2", "10", "0.10"),
        "claude-sonnet-5": ("2", "10", "0.20"),
        "claude-sonnet-4-6": ("3", "15", "0.30"),
        "claude-haiku-5-5": ("0.10", "0.50", "0.01"),
        "claude-haiku-4-5": ("1", "5", "0.10"),
    }
    table = KNOWN_PRICES["anthropic"]
    for model, (inp, out, read) in served.items():
        base = table[model].base
        assert (base.input_per_mtok, base.output_per_mtok) == (Decimal(inp), Decimal(out)), model
        assert base.cached_input_per_mtok == Decimal(read), model
