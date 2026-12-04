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
* The SDK retries rate limits, overloads and network errors (``max_retries``).
"""

from __future__ import annotations

import copy
import logging
import time
from typing import Any

import anthropic
from pydantic import SecretStr

from questionme.models.base import ModelError, ModelRequest, ModelResponse, Pricing, Usage
from questionme.models.errors import ModelTransportError
from questionme.models.pricing import PriceTable
from questionme.models.structured import parse_structured

log = logging.getLogger(__name__)

_RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504, 529}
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
        try:
            async with self._client.messages.stream(**kwargs) as stream:
                message = await stream.get_final_message()
        except anthropic.APIStatusError as exc:
            raise ModelError(
                f"anthropic returned HTTP {exc.status_code} for model {request.model!r}: "
                f"{_error_type(exc)}",
                retryable=exc.status_code in _RETRYABLE_STATUS,
            ) from None
        except (anthropic.APIConnectionError, anthropic.APITimeoutError) as exc:
            raise ModelTransportError(f"anthropic request failed: {type(exc).__name__}") from None
        except anthropic.AnthropicError as exc:
            raise ModelError(f"anthropic client error: {type(exc).__name__}") from None
        except TypeError as exc:
            # The SDK raises TypeError when it finds no key and no signed-in profile.
            if "authentication" in str(exc).lower():
                raise ModelError(
                    "No Anthropic credentials. Run `questionme setup`, set "
                    "ANTHROPIC_API_KEY, or sign in with `ant auth login`."
                ) from None
            raise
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
        )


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


def _error_type(exc: anthropic.APIStatusError) -> str:
    """The API's error type, never the body (which can echo request content)."""
    body = exc.body
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict) and isinstance(err.get("type"), str):
            return err["type"]
    return type(exc).__name__
