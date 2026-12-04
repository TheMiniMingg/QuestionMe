"""Provider adapters against canned HTTP replies. No network, no real keys."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx2
import pytest
from pydantic import SecretStr

from questionme.models.anthropic_provider import AnthropicProvider
from questionme.models.base import Message, ModelError, ModelProvider, ModelRequest
from questionme.models.errors import ModelTransportError
from questionme.models.mock import MOCK_MODEL_VERSION, MockProvider, MockReply
from questionme.models.openai_provider import OpenAICompatibleProvider, OpenAIProvider

from fakes import FAKE_ANTHROPIC_KEY, FAKE_OPENAI_KEY, anthropic_sse, mock_http, openai_completion

SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}, "n": {"type": "integer"}},
    "required": ["answer", "n"],
    "additionalProperties": False,
}


def req(**kwargs: object) -> ModelRequest:
    base: dict[str, object] = {
        "model": "claude-opus-5-5",
        "purpose": "test",
        "messages": [Message(role="user", content="hello")],
    }
    base.update(kwargs)
    return ModelRequest.model_validate(base)


# -- mock ---------------------------------------------------------------------------------


def test_mock_is_deterministic_and_reports_an_exact_version() -> None:
    provider = MockProvider()
    first = asyncio.run(provider.complete(req(model="mock")))
    second = asyncio.run(provider.complete(req(model="mock")))
    assert first.text == second.text
    assert first.model == MOCK_MODEL_VERSION
    assert first.provider == "mock"
    assert first.usage.input_tokens > 0
    assert isinstance(provider, ModelProvider)


def test_mock_fills_a_response_schema() -> None:
    out = asyncio.run(MockProvider().complete(req(model="mock", response_schema=SCHEMA)))
    assert out.parsed == {"answer": "mock", "n": 0}


def test_mock_scripted_replies_and_failures() -> None:
    provider = MockProvider(responder=lambda r: MockReply(text="hi", output_tokens=9), fail_next=1)
    with pytest.raises(ModelError) as err:
        asyncio.run(provider.complete(req(model="mock")))
    assert err.value.retryable
    out = asyncio.run(provider.complete(req(model="mock")))
    assert (out.text, out.usage.output_tokens) == ("hi", 9)
    assert len(provider.calls) == 2


def test_mock_never_reports_more_output_than_max_tokens() -> None:
    provider = MockProvider(responder=lambda r: MockReply(text="x", output_tokens=10_000))
    out = asyncio.run(provider.complete(req(model="mock", max_tokens=50)))
    assert out.usage.output_tokens == 50


# -- anthropic ----------------------------------------------------------------------------


def test_anthropic_records_exact_model_usage_and_sends_no_sampling_params() -> None:
    http, seen = mock_http(
        lambda r: anthropic_sse(
            "Hi there", model="claude-opus-5-5", input_tokens=30, output_tokens=4, cache_read=10
        )
    )
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
    out = asyncio.run(provider.complete(req(system="be brief", temperature=0.3)))
    assert out.text == "Hi there"
    assert out.model == "claude-opus-5-5"
    assert out.usage.input_tokens == 30
    assert out.usage.cached_input_tokens == 10
    assert out.usage.output_tokens == 4
    assert out.stop_reason == "end_turn"

    body = json.loads(seen[0].content)
    assert body["model"] == "claude-opus-5-5"
    assert body["system"] == "be brief"
    assert body["stream"] is True
    assert "temperature" not in body
    assert "fallbacks" not in body
    assert seen[0].url.path == "/v1/messages"


def test_anthropic_structured_output_is_requested_and_validated() -> None:
    http, seen = mock_http(lambda r: anthropic_sse(json.dumps({"answer": "yes", "n": 2})))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
    out = asyncio.run(provider.complete(req(response_schema=SCHEMA)))
    assert out.parsed == {"answer": "yes", "n": 2}
    body = json.loads(seen[0].content)
    assert body["output_config"]["format"]["type"] == "json_schema"


def test_anthropic_invalid_structured_output_is_not_parsed() -> None:
    http, _ = mock_http(lambda r: anthropic_sse(json.dumps({"answer": "yes"})))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
    out = asyncio.run(provider.complete(req(response_schema=SCHEMA)))
    assert out.parsed is None


def test_anthropic_refusal_is_reported_not_hidden() -> None:
    http, _ = mock_http(lambda r: anthropic_sse("", stop_reason="refusal"))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
    out = asyncio.run(provider.complete(req()))
    assert out.stop_reason == "refusal"
    assert out.text == ""


@pytest.mark.parametrize(
    ("status", "retryable"), [(429, True), (529, True), (400, False), (401, False)]
)
def test_anthropic_errors_become_model_errors_without_the_body(
    status: int, retryable: bool
) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            status,
            json={
                "type": "error",
                "error": {"type": "some_error", "message": "echo: SECRET-PROMPT"},
            },
        )

    http, _ = mock_http(handler)
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
    with pytest.raises(ModelError) as err:
        asyncio.run(provider.complete(req()))
    assert err.value.retryable is retryable
    assert "SECRET-PROMPT" not in str(err.value)
    assert FAKE_ANTHROPIC_KEY not in str(err.value)


# -- openai -------------------------------------------------------------------------------


def test_openai_moves_cached_tokens_out_of_the_prompt_count() -> None:
    http, seen = mock_http(
        lambda r: openai_completion("ok", prompt_tokens=100, completion_tokens=5, cached_tokens=60)
    )
    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    out = asyncio.run(provider.complete(req(model="gpt-6.2-sol", system="sys")))
    assert out.model == "gpt-6.2-sol-2026-11-01"
    assert (out.usage.input_tokens, out.usage.cached_input_tokens) == (40, 60)
    body = json.loads(seen[0].content)
    assert body["max_completion_tokens"] == 4096
    assert "max_tokens" not in body
    assert body["messages"][0] == {"role": "system", "content": "sys"}
    assert seen[0].headers["authorization"] == f"Bearer {FAKE_OPENAI_KEY}"


def test_openai_without_a_key_refuses_to_build() -> None:
    with pytest.raises(ModelError):
        OpenAIProvider(None)


def test_openai_structured_output_and_refusal() -> None:
    http, seen = mock_http(lambda r: openai_completion(json.dumps({"answer": "a", "n": 1})))
    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    out = asyncio.run(provider.complete(req(model="gpt-6.2-sol", response_schema=SCHEMA)))
    assert out.parsed == {"answer": "a", "n": 1}
    assert json.loads(seen[0].content)["response_format"]["type"] == "json_schema"

    http, _ = mock_http(lambda r: openai_completion(None, refusal="no"))
    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    out = asyncio.run(provider.complete(req(model="gpt-6.2-sol")))
    assert out.stop_reason == "refusal"


def test_compatible_never_sends_the_users_openai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", FAKE_OPENAI_KEY)
    http, seen = mock_http(lambda r: openai_completion('```json\n{"answer": "a", "n": 3}\n```'))
    provider = OpenAICompatibleProvider(
        None, base_url="http://localhost:11434/v1", max_retries=0, http_client=http
    )
    out = asyncio.run(provider.complete(req(model="llama3", response_schema=SCHEMA, temperature=0)))
    assert FAKE_OPENAI_KEY not in seen[0].headers.get("authorization", "")
    body = json.loads(seen[0].content)
    assert body["max_tokens"] == 4096
    assert body["temperature"] == 0
    assert str(seen[0].url).startswith("http://localhost:11434/v1/")
    assert out.parsed == {"answer": "a", "n": 3}  # fenced JSON is accepted
    assert provider.pricing("llama3") is not None  # local server: free, known price


def test_compatible_needs_a_base_url() -> None:
    with pytest.raises(ModelError):
        OpenAICompatibleProvider(None)


def test_server_without_usage_reports_zero_tokens() -> None:
    http, _ = mock_http(lambda r: openai_completion("ok", include_usage=False))
    provider = OpenAICompatibleProvider(
        None, base_url="http://localhost:1234/v1", max_retries=0, http_client=http
    )
    out = asyncio.run(provider.complete(req(model="m")))
    assert (out.usage.input_tokens, out.usage.output_tokens) == (0, 0)


def test_openai_errors_are_mapped() -> None:
    http, _ = mock_http(lambda r: httpx2.Response(503, json={"error": {"type": "overloaded"}}))
    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    with pytest.raises(ModelError) as err:
        asyncio.run(provider.complete(req(model="gpt-6.2-sol")))
    assert err.value.retryable
    assert "overloaded" in str(err.value)


def test_first_party_providers_ignore_base_url_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A stray *_BASE_URL must never send the key somewhere the settings do not name."""
    monkeypatch.setenv("OPENAI_BASE_URL", "http://elsewhere.invalid/v1")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://elsewhere.invalid")
    http, seen = mock_http(lambda r: openai_completion("ok"))
    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    asyncio.run(provider.complete(req(model="gpt-6.2-sol")))
    assert seen[0].url.host == "api.openai.com"

    http, seen = mock_http(lambda r: anthropic_sse("ok"))
    provider = AnthropicProvider(SecretStr(FAKE_ANTHROPIC_KEY), max_retries=0, http_client=http)
    asyncio.run(provider.complete(req()))
    assert seen[0].url.host == "api.anthropic.com"


def test_anthropic_without_any_credentials_is_a_model_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / ".config"))
    http, _ = mock_http(lambda r: anthropic_sse("ok"))
    provider = AnthropicProvider(None, max_retries=0, http_client=http)
    with pytest.raises(ModelError, match="No Anthropic credentials"):
        asyncio.run(provider.complete(req()))


def test_timeouts_are_transport_errors() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("slow", request=request)

    http, _ = mock_http(handler)
    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    with pytest.raises(ModelTransportError):
        asyncio.run(provider.complete(req(model="gpt-6.2-sol")))


def test_compatible_falls_back_to_json_mode_when_json_schema_is_refused() -> None:
    """DeepSeek's API takes only ``text`` and ``json_object`` as response formats."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if body.get("response_format", {}).get("type") == "json_schema":
            return httpx2.Response(
                400, json={"error": {"type": "invalid_request_error", "message": "no"}}
            )
        return openai_completion(json.dumps({"answer": "a", "n": 2}))

    http, seen = mock_http(handler)
    provider = OpenAICompatibleProvider(
        SecretStr("sk-deepseek-test"),
        base_url="https://api.deepseek.com",
        max_retries=0,
        http_client=http,
    )
    out = asyncio.run(
        provider.complete(req(model="deepseek-v4-pro", system="sys", response_schema=SCHEMA))
    )
    assert out.parsed == {"answer": "a", "n": 2}
    assert len(seen) == 2
    retry = json.loads(seen[1].content)
    assert retry["response_format"] == {"type": "json_object"}
    system = retry["messages"][0]["content"]
    assert system.startswith("sys\n\n")
    assert "JSON" in system
    assert '"answer"' in system

    # Later calls go straight to JSON mode; plain calls are unchanged.
    asyncio.run(provider.complete(req(model="deepseek-v4-pro", response_schema=SCHEMA)))
    assert len(seen) == 3
    assert json.loads(seen[2].content)["messages"][0]["content"].startswith("Reply with only")
    asyncio.run(provider.complete(req(model="deepseek-v4-pro", system="sys")))
    plain = json.loads(seen[3].content)
    assert "response_format" not in plain
    assert plain["messages"][0]["content"] == "sys"


def test_compatible_reports_the_original_error_when_json_mode_is_refused_too() -> None:
    http, seen = mock_http(
        lambda r: httpx2.Response(400, json={"error": {"type": "model_not_found"}})
    )
    provider = OpenAICompatibleProvider(
        None, base_url="https://example.test/v1", max_retries=0, http_client=http
    )
    with pytest.raises(ModelError) as err:
        asyncio.run(provider.complete(req(model="nope", response_schema=SCHEMA)))
    assert err.value.status_code == 400
    assert "model_not_found" in str(err.value)
    assert len(seen) == 2
    # Not switched to JSON mode: the next call tries json_schema first again.
    with pytest.raises(ModelError):
        asyncio.run(provider.complete(req(model="nope", response_schema=SCHEMA)))
    assert json.loads(seen[2].content)["response_format"]["type"] == "json_schema"


def test_openai_does_not_fall_back_from_json_schema() -> None:
    http, seen = mock_http(lambda r: httpx2.Response(400, json={"error": {"type": "bad"}}))
    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, http_client=http)
    with pytest.raises(ModelError):
        asyncio.run(provider.complete(req(model="gpt-6.2-sol", response_schema=SCHEMA)))
    assert len(seen) == 1


def test_a_call_uses_the_configured_timeout_unless_it_names_its_own() -> None:
    """A thinking model's answer can take minutes and an OpenAI call is not streamed, so the
    configured provider timeout (600 s by default) applies, not a fixed 120 s."""
    seen: list[dict[str, object]] = []

    async def create(**kwargs: object) -> object:
        seen.append(kwargs)
        raise ModelTransportError("stop here")

    provider = OpenAIProvider(SecretStr(FAKE_OPENAI_KEY), max_retries=0, timeout_s=900)
    provider._client.chat.completions.create = create  # type: ignore[method-assign]
    for request in (req(model="gpt-6.2-sol"), req(model="gpt-6.2-sol", timeout_s=60)):
        with pytest.raises(ModelTransportError):
            asyncio.run(provider.complete(request))
    assert "timeout" not in seen[0]  # the client's own 900 s applies
    assert seen[1]["timeout"] == 60
    assert (
        ModelRequest(model="m", purpose="p", messages=[Message(role="user", content="x")]).timeout_s
        is None
    )
