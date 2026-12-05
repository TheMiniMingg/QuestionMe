"""Anthropic (Claude) provider, through the official ``anthropic`` SDK.

* Requests stream and are collected with ``get_final_message()``, so large ``max_tokens``
  values never hit HTTP timeouts.
* ``temperature`` is not sent: the API version this SDK uses rejects sampling parameters.
* Structured output uses ``output_config.format`` (JSON Schema); the result is validated
  again here, against the schema as asked, before it is exposed as ``parsed``. The API
  accepts only a subset of JSON Schema (every object needs ``additionalProperties: false``;
  no length or range limits; every value typed) and answers 400 to anything else, so the
  schema is rewritten for it first (:func:`anthropic_schema`).
* No server-side model fallback is requested. A fallback would let a model that has not
  passed QuestionMe's exams answer; a refusal is returned as ``stop_reason="refusal"``.
* The SDK retries rate limits, overloads and network errors (``max_retries``), but not an
  error that arrives inside a stream after its 200 reply ("The SDK doesn't retry an error in
  a stream", API errors page), nor a connection that drops or stalls part-way (raised as
  ``httpx2.TransportError``, same page). Both are retried here, as often as ``max_retries``
  allows, a few seconds apart. A stream still dropping after that is reported as a transport
  failure, so its worst case is recorded: the request reached the API and may be billed.
"""

from __future__ import annotations

import asyncio
import copy
import logging
import time
from typing import Any

import anthropic
import httpx2
from pydantic import SecretStr

from questionme.i18n import tr
from questionme.models.base import ModelError, ModelRequest, ModelResponse, Pricing, Usage
from questionme.models.errors import ModelTransportError
from questionme.models.pricing import PriceTable
from questionme.models.structured import parse_structured

log = logging.getLogger(__name__)

_RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504, 529}
#: Error types worth another try when they arrive inside a stream (its HTTP status is 200).
_RETRYABLE_STREAM_ERRORS = frozenset(
    {"overloaded_error", "api_error", "timeout_error", "rate_limit_error"}
)
#: Seconds to wait before each retry of a stream that failed part-way.
_STREAM_RETRY_DELAYS_S = (2.0, 5.0, 10.0, 20.0)
# Named explicitly so a stray ANTHROPIC_BASE_URL in the environment can never send the key
# somewhere the settings do not name.
DEFAULT_BASE_URL = "https://api.anthropic.com"


class AnthropicProvider:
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
        self._stream_retries = max_retries
        self._client = anthropic.AsyncAnthropic(
            # With no key the SDK resolves its own credentials (an `ant auth login`
            # profile, for example); QuestionMe never reads those itself.
            api_key=api_key.get_secret_value() if api_key is not None else None,
            base_url=base_url or DEFAULT_BASE_URL,
            max_retries=max_retries,
            timeout=timeout_s,
            http_client=http_client,
        )

    @property
    def name(self) -> str:
        return "anthropic"

    def pricing(self, model: str) -> Pricing | None:
        entry = self._prices.lookup(self.name, model)
        return entry.base if entry else None

    async def complete(self, request: ModelRequest) -> ModelResponse:
        kwargs: dict[str, Any] = {
            "model": request.model,
            "max_tokens": request.max_tokens,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
        }
        if request.system:
            kwargs["system"] = request.system
        if request.response_schema is not None:
            try:
                wire = anthropic_schema(request.response_schema)
            except (ValueError, TypeError, KeyError) as exc:
                # A schema the API cannot take is not a reason to fail the call: the prompt
                # asks for JSON too, and the answer is checked against the schema here.
                log.warning("structured output not requested for %s: %s", request.purpose, exc)
            else:
                kwargs["output_config"] = {"format": {"type": "json_schema", "schema": wire}}
        if request.timeout_s is not None:
            kwargs["timeout"] = request.timeout_s
        started = time.monotonic()
        attempt = 0
        while True:
            try:
                message = await self._stream(kwargs, request)
                break
            except _StreamFailedError as failed:
                if attempt >= self._stream_retries:
                    if failed.dropped:
                        error: ModelError = ModelTransportError(
                            f"anthropic stream for model {request.model!r} dropped part-way: "
                            f"{failed.error_type}"
                        )
                        error.failed_attempts = attempt  # the last one is recorded as dropped
                    else:
                        error = ModelError(
                            f"anthropic stream for model {request.model!r} failed part-way: "
                            f"{failed.error_type}",
                            retryable=True,
                        )
                        error.failed_attempts = attempt + 1
                    raise error from None
                delay = _STREAM_RETRY_DELAYS_S[min(attempt, len(_STREAM_RETRY_DELAYS_S) - 1)]
                log.info(
                    "anthropic stream failed part-way (%s); retrying in %.0f s",
                    failed.error_type,
                    delay,
                )
                attempt += 1
                await _pause(delay)
        latency_ms = int((time.monotonic() - started) * 1000)

        text = "".join(
            getattr(block, "text", "") for block in message.content if block.type == "text"
        )
        u = message.usage
        usage = Usage(
            input_tokens=u.input_tokens or 0,
            output_tokens=u.output_tokens or 0,
            cached_input_tokens=getattr(u, "cache_read_input_tokens", None) or 0,
            cache_write_input_tokens=getattr(u, "cache_creation_input_tokens", None) or 0,
        )
        parsed = (
            parse_structured(text, request.response_schema)
            if request.response_schema is not None
            else None
        )
        return ModelResponse(
            provider=self.name,
            model=message.model or request.model,
            text=text,
            parsed=parsed,
            usage=usage,
            stop_reason=message.stop_reason,
            latency_ms=latency_ms,
            failed_attempts=attempt,
        )

    async def _stream(self, kwargs: dict[str, Any], request: ModelRequest) -> Any:
        """One streamed request, collected into the final message."""
        try:
            async with self._client.messages.stream(**kwargs) as stream:
                return await stream.get_final_message()
        except anthropic.APIStatusError as exc:
            if _failed_in_stream(exc):
                raise _StreamFailedError(_error_type(exc)) from None
            raise ModelError(
                f"anthropic returned HTTP {exc.status_code} for model {request.model!r}: "
                f"{_error_type(exc)}",
                retryable=exc.status_code in _RETRYABLE_STATUS,
                status_code=exc.status_code,
            ) from None
        except (anthropic.APIConnectionError, anthropic.APITimeoutError) as exc:
            raise ModelTransportError(f"anthropic request failed: {type(exc).__name__}") from None
        except httpx2.TransportError as exc:
            # The SDK wraps a failure to connect, but not one while the stream is read: a
            # connection that drops, or a read that waits longer than the timeout.
            raise _StreamFailedError(type(exc).__name__, dropped=True) from None
        except anthropic.AnthropicError as exc:
            raise ModelError(f"anthropic client error: {type(exc).__name__}") from None
        except TypeError as exc:
            # The SDK raises TypeError when it finds no key and no signed-in profile.
            if "authentication" in str(exc).lower():
                raise ModelError(
                    tr(
                        "No Anthropic credentials. Run `questionme setup`, set "
                        "ANTHROPIC_API_KEY, or sign in with `ant auth login`."
                    )
                ) from None
            raise


class _StreamFailedError(Exception):
    """An overload or server error that arrived inside a stream (see ``_failed_in_stream``),
    or, with ``dropped``, a connection that dropped or stalled while the stream was read."""

    def __init__(self, error_type: str, *, dropped: bool = False) -> None:
        super().__init__(error_type)
        self.error_type = error_type
        self.dropped = dropped


_TYPED = ("type", "anyOf", "oneOf", "allOf", "const", "enum", "$ref")
_ANY_VALUE_NOTE = "Any JSON value, written as JSON text."


def anthropic_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """``schema`` rewritten into the JSON Schema subset Anthropic's structured outputs take.

    The SDK's ``transform_schema`` closes every object (``additionalProperties: false``),
    turns ``oneOf`` into ``anyOf`` and moves unsupported keywords (lengths, ranges, defaults)
    into the description. It refuses a value with no type at all (a free-form JSON field),
    and it closes a map with no listed keys (``dict[str, X]``), after which the only answer
    the API allows is ``{}``. Both are asked for as JSON text instead, and the reader of the
    field decodes it (:func:`questionme.models.structured.decode_json_text`). Validation
    still uses the original schema.
    """
    return anthropic.transform_schema(_type_free_values(copy.deepcopy(schema)))


def _open_map(node: dict[str, Any]) -> bool:
    """An object with no listed keys (a ``dict[str, X]`` field). Closed with
    ``additionalProperties: false`` and no properties, the only answer the API allows is
    ``{}``, so it is asked for as JSON text too."""
    return node.get("type") == "object" and not node.get("properties")


def _type_free_values(node: Any) -> Any:
    if not isinstance(node, dict):
        return node
    if (not any(key in node for key in _TYPED) and "properties" not in node) or _open_map(node):
        described = node.get("description")
        note = f"{described} {_ANY_VALUE_NOTE}" if described else _ANY_VALUE_NOTE
        out: dict[str, Any] = {"type": "string", "description": note}
        if "title" in node:
            out["title"] = node["title"]
        return out
    out = dict(node)
    for key in ("properties", "$defs", "definitions"):
        if isinstance(out.get(key), dict):
            out[key] = {name: _type_free_values(sub) for name, sub in out[key].items()}
    for key in ("anyOf", "oneOf", "allOf", "prefixItems"):
        if isinstance(out.get(key), list):
            out[key] = [_type_free_values(sub) for sub in out[key]]
    if isinstance(out.get("items"), dict):
        out["items"] = _type_free_values(out["items"])
    return out


def _failed_in_stream(exc: anthropic.APIStatusError) -> bool:
    """An overload or server error sent as an ``error`` event inside a stream, after the
    reply's 200 status (the SDK raises it with that status and does not retry it)."""
    return exc.status_code == 200 and _error_type(exc) in _RETRYABLE_STREAM_ERRORS


async def _pause(seconds: float) -> None:
    await asyncio.sleep(seconds)


def _error_type(exc: anthropic.APIStatusError) -> str:
    """The API's error type, never the body (which can echo request content)."""
    body = exc.body
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict) and isinstance(err.get("type"), str):
            return err["type"]
    return type(exc).__name__
