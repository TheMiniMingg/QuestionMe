"""OpenAI and OpenAI-compatible providers, through the official ``openai`` SDK.

Both use the Chat Completions API, which OpenAI serves and which local servers (Ollama,
LM Studio, vLLM, llama.cpp) implement. Differences:

* ``openai`` sends ``max_completion_tokens``; ``openai_compatible`` sends ``max_tokens``,
  which local servers understand.
* ``openai_compatible`` falls back to JSON mode (``json_object``, with the schema written
  into the system prompt) when a server refuses ``json_schema``, as DeepSeek's API does.
* ``openai_compatible`` always gets an explicit key (a placeholder when none is stored), so
  the SDK can never pick up the user's ``OPENAI_API_KEY`` and send it to another server. For
  the same reason it drops the ``OpenAI-Organization`` and ``OpenAI-Project`` headers the SDK
  fills from ``OPENAI_ORG_ID`` and ``OPENAI_PROJECT_ID``: they name the user's OpenAI account.
* OpenAI counts cached tokens inside ``prompt_tokens``; they are moved into
  ``cached_input_tokens`` so the three input counts stay disjoint (see ``Usage``).
"""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

import openai
from pydantic import SecretStr

from questionme.i18n import tr
from questionme.models.base import ModelError, ModelRequest, ModelResponse, Pricing, Usage
from questionme.models.errors import ModelTransportError
from questionme.models.pricing import PriceTable
from questionme.models.structured import parse_structured

log = logging.getLogger(__name__)

_RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504}
_NO_KEY = "not-needed"
#: Statuses a server answers a request it cannot parse with (vLLM and others use 422).
_SCHEMA_REFUSED_STATUS = {400, 422}
# Named explicitly so a stray OPENAI_BASE_URL in the environment can never send the key
# somewhere the settings do not name.
DEFAULT_BASE_URL = "https://api.openai.com/v1"


#: OpenAI reasoning model names: o1, o3, o4-mini..., gpt-5*, gpt-6*.
_REASONING_MODEL = re.compile(r"^(o\d|gpt-[5-9])", re.IGNORECASE)
#: Google's Gemini models (``gemini-3.8-flash``; ``models/gemini-...`` loses its prefix first).
_GEMINI_MODEL = re.compile(r"^gemini-", re.IGNORECASE)


class OpenAIProvider:
    provider_name = "openai"

    def __init__(
        self,
        api_key: SecretStr | None,
        *,
        base_url: str | None = None,
        max_retries: int = 2,
        timeout_s: float = 600,
        prices: PriceTable | None = None,
        http_client: Any | None = None,
    ) -> None:
        self._prices = prices or PriceTable()
        self._base_url = base_url
        key = api_key.get_secret_value() if api_key is not None else None
        if key is None and self.provider_name == "openai":
            raise ModelError(tr("No OpenAI key. Run `questionme setup` or set OPENAI_API_KEY."))
        self._client = openai.AsyncOpenAI(
            api_key=key or _NO_KEY,
            base_url=base_url or DEFAULT_BASE_URL,
            max_retries=max_retries,
            timeout=timeout_s,
            http_client=http_client,
            default_headers=self._account_headers(),
        )

    def _account_headers(self) -> dict[str, Any]:
        """Headers that override the SDK's own; none for OpenAI itself."""
        return {}

    @property
    def name(self) -> str:
        return self.provider_name

    @property
    def base_url(self) -> str | None:
        return self._base_url

    def pricing(self, model: str) -> Pricing | None:
        entry = self._prices.lookup(self.name, model, base_url=self._base_url)
        return entry.base if entry else None

    def _token_limit(self, request: ModelRequest) -> dict[str, int]:
        return {"max_completion_tokens": request.max_tokens}

    def _takes_temperature(self, model: str) -> bool:
        """OpenAI's reasoning models (o-series, GPT-5 and GPT-6) refuse ``temperature``
        unless reasoning is off, so it is not sent to them."""
        return not _REASONING_MODEL.match(model)

    def _structured_output(
        self, request: ModelRequest, schema: dict[str, Any]
    ) -> tuple[str | None, dict[str, Any]]:
        """``(system prompt, response_format)`` for a request that asks for JSON."""
        return request.system, {
            "type": "json_schema",
            "json_schema": {"name": "response", "schema": schema, "strict": False},
        }

    async def complete(self, request: ModelRequest) -> ModelResponse:
        system = request.system
        response_format: dict[str, Any] | None = None
        if request.response_schema is not None:
            system, response_format = self._structured_output(request, request.response_schema)
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages += [{"role": m.role, "content": m.content} for m in request.messages]
        kwargs: dict[str, Any] = {
            "model": request.model,
            "messages": messages,
            **self._token_limit(request),
        }
        if request.temperature is not None and self._takes_temperature(request.model):
            kwargs["temperature"] = request.temperature
        if response_format is not None:
            kwargs["response_format"] = response_format
        if request.timeout_s is not None:
            kwargs["timeout"] = request.timeout_s
        started = time.monotonic()
        try:
            completion = await self._client.chat.completions.create(**kwargs)
        except openai.APIStatusError as exc:
            if _responses_only(exc):
                raise ModelError(
                    f"{request.model!r} is served only through OpenAI's Responses API, and "
                    "QuestionMe uses Chat Completions. Pick a model that offers Chat "
                    "Completions (OpenAI's pro models do not), for example with "
                    "`questionme setup --model gpt-6.2-sol`.",
                    status_code=exc.status_code,
                ) from None
            raise ModelError(
                f"{self.name} returned HTTP {exc.status_code} for model {request.model!r}: "
                f"{_error_type(exc)}",
                retryable=exc.status_code in _RETRYABLE_STATUS,
                status_code=exc.status_code,
            ) from None
        except (openai.APIConnectionError, openai.APITimeoutError) as exc:
            raise ModelTransportError(f"{self.name} request failed: {type(exc).__name__}") from None
        except openai.OpenAIError as exc:
            raise ModelError(f"{self.name} client error: {type(exc).__name__}") from None
        latency_ms = int((time.monotonic() - started) * 1000)

        if not completion.choices:
            raise ModelError(f"{self.name} returned no choices for model {request.model!r}")
        choice = completion.choices[0]
        message = choice.message
        text = message.content or ""
        stop_reason = choice.finish_reason
        if not text and getattr(message, "refusal", None):
            stop_reason = "refusal"

        usage = _usage(completion.usage)
        parsed = (
            parse_structured(text, request.response_schema)
            if request.response_schema is not None
            else None
        )
        return ModelResponse(
            provider=self.name,
            model=completion.model or request.model,
            text=text,
            parsed=parsed,
            usage=usage,
            stop_reason=stop_reason,
            latency_ms=latency_ms,
        )


class OpenAICompatibleProvider(OpenAIProvider):
    provider_name = "openai_compatible"

    def __init__(
        self, api_key: SecretStr | None, *, base_url: str | None = None, **kwargs: Any
    ) -> None:
        if not base_url:
            raise ModelError(
                "openai_compatible needs a base_url (for example http://localhost:11434/v1)"
            )
        super().__init__(api_key, base_url=base_url, **kwargs)
        self._json_mode_only = False
        """Set once this server has refused ``json_schema`` and accepted JSON mode."""

    def _account_headers(self) -> dict[str, Any]:
        """The SDK sends ``OPENAI_ORG_ID`` and ``OPENAI_PROJECT_ID`` from the environment as
        headers; another company's server has no use for the user's OpenAI account ids."""
        return {"OpenAI-Organization": openai.omit, "OpenAI-Project": openai.omit}

    def _token_limit(self, request: ModelRequest) -> dict[str, int]:
        return {"max_tokens": request.max_tokens}

    def _structured_output(
        self, request: ModelRequest, schema: dict[str, Any]
    ) -> tuple[str | None, dict[str, Any]]:
        if not self._json_mode_only:
            return super()._structured_output(request, schema)
        # JSON mode only promises some JSON object, so the schema goes into the prompt.
        # The prompt also has to name JSON, which DeepSeek's JSON mode requires.
        spec = (
            "Reply with only one JSON object, no other text, that matches this JSON "
            f"Schema:\n{json.dumps(schema, separators=(',', ':'))}"
        )
        system = f"{request.system}\n\n{spec}" if request.system else spec
        return system, {"type": "json_object"}

    async def complete(self, request: ModelRequest) -> ModelResponse:
        if request.response_schema is None or self._json_mode_only:
            return await super().complete(request)
        try:
            return await super().complete(request)
        except ModelError as exc:
            if exc.status_code not in _SCHEMA_REFUSED_STATUS:
                raise
            first = exc
        # The server refused the request, most likely over ``json_schema`` (DeepSeek allows
        # only ``text`` and ``json_object``). Try JSON mode once; keep it if it works.
        self._json_mode_only = True
        try:
            response = await super().complete(request)
        except ModelError as second:
            self._json_mode_only = False
            if second.status_code in _SCHEMA_REFUSED_STATUS:
                raise first from None  # refused either way: report the original request
            raise
        except BaseException:
            self._json_mode_only = False
            raise
        log.info("%s: server refused json_schema; using JSON mode", self.name)
        return response

    def _takes_temperature(self, model: str) -> bool:
        """Local servers name models freely and take it. Not sent to Gemini, whose docs warn
        that a temperature below its default of 1.0 can make Gemini 3 loop or reason worse,
        nor to OpenAI's reasoning models served through a gateway (``openai/gpt-6.2-sol``
        on OpenRouter, an Azure deployment), which refuse it."""
        name = model.rsplit("/", 1)[-1]
        return not (_GEMINI_MODEL.match(name) or _REASONING_MODEL.match(name))


def _usage(raw: Any) -> Usage:
    if raw is None:
        # Some local servers omit usage; record zero tokens rather than inventing numbers.
        return Usage(input_tokens=0, output_tokens=0)
    prompt = _count(raw, "prompt_tokens")
    output = _count(raw, "completion_tokens")
    # OpenAI counts reasoning tokens inside ``completion_tokens``. Gemini's and xAI's
    # OpenAI-style APIs leave them out (they appear only in ``total_tokens``) but bill them
    # as output, so whatever the total holds beyond the prompt is counted as output.
    total = _count(raw, "total_tokens") or None
    if total is not None and total > prompt + output:
        output = total - prompt
    elif total is None:
        reasoning = _count(getattr(raw, "completion_tokens_details", None), "reasoning_tokens")
        if reasoning > output:  # more reasoning than all output: it was left out of it
            output += reasoning
    details = getattr(raw, "prompt_tokens_details", None)
    cached = min(_count(details, "cached_tokens"), prompt)
    return Usage(input_tokens=prompt - cached, output_tokens=output, cached_input_tokens=cached)


def _count(obj: Any, name: str) -> int:
    """A non-negative token count from a usage object (some servers write ``18.0``), 0 when
    it is missing or malformed."""
    value = getattr(obj, name, None) if obj is not None else None
    if isinstance(value, bool) or not isinstance(value, int | float) or not value > 0:
        return 0
    return int(value)


def _responses_only(exc: openai.APIStatusError) -> bool:
    """OpenAI's refusal of a model that Chat Completions does not serve ("This model is only
    supported in v1/responses and not in v1/chat/completions."). Only this fixed phrase is
    read from the body, which is never shown (it can echo request content)."""
    body = exc.body
    err = body.get("error", body) if isinstance(body, dict) else None
    message = err.get("message") if isinstance(err, dict) else None
    return exc.status_code in (400, 404) and isinstance(message, str) and "v1/responses" in message


def _error_type(exc: openai.APIStatusError) -> str:
    body = exc.body
    if isinstance(body, dict):
        err = body.get("error", body)
        if isinstance(err, dict):
            for key in ("type", "code"):
                if isinstance(err.get(key), str):
                    return err[key]
    return type(exc).__name__
