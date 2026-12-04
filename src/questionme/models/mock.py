"""A deterministic, offline model provider for tests, CI, cloud sessions and demos.

Same request in, same response out, with no network and no key. Token counts are estimated
from text length and priced at a fixed, made-up rate so cost logging and spend caps can be
tested end to end. Its outputs are labelled with the ``mock`` provider and a ``mock-``
model version, so they can never be mistaken for a real model's work.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field

from questionme.models.base import (
    ModelError,
    ModelRequest,
    ModelResponse,
    Pricing,
    Usage,
)
from questionme.models.pricing import MOCK_PRICE
from questionme.models.structured import example_for, parse_structured
from questionme.schemas import JSONValue

MOCK_MODEL_VERSION = "mock-1.0.0"
MOCK_ALIASES = frozenset({"mock", "mock-latest"})
"""Model names that the mock answers as :data:`MOCK_MODEL_VERSION`."""
MOCK_PRICING = MOCK_PRICE.base


@dataclass(frozen=True)
class MockReply:
    """A scripted reply. ``text`` or ``data`` (serialised to JSON) becomes the output."""

    text: str | None = None
    data: dict[str, JSONValue] | None = None
    stop_reason: str = "end_turn"
    output_tokens: int | None = None
    input_tokens: int | None = None


Responder = Callable[[ModelRequest], "str | MockReply | dict[str, JSONValue]"]


def estimate_tokens(text: str) -> int:
    """About four characters per token, at least one token for any text."""
    return max(1, (len(text) + 3) // 4) if text else 0


def request_text(request: ModelRequest) -> str:
    parts = ([request.system] if request.system else []) + [m.content for m in request.messages]
    return "\n".join(parts)


@dataclass
class MockProvider:
    """``responder`` decides each reply; without one the mock echoes a stable digest.

    ``fail_next`` makes the next calls raise :class:`ModelError` (for error-path tests).
    Every request is kept in ``calls`` for assertions.
    """

    responder: Responder | None = None
    fail_next: int = 0
    fail_retryable: bool = True
    calls: list[ModelRequest] = field(default_factory=list)

    @property
    def name(self) -> str:
        return "mock"

    def pricing(self, model: str) -> Pricing | None:
        return MOCK_PRICING if model.startswith("mock-") else None

    def model_version(self, requested: str) -> str:
        if requested in MOCK_ALIASES:
            return MOCK_MODEL_VERSION
        if requested.startswith("mock-"):
            return requested
        return f"mock-{requested}"

    async def complete(self, request: ModelRequest) -> ModelResponse:
        self.calls.append(request)
        if self.fail_next > 0:
            self.fail_next -= 1
            raise ModelError("mock provider failure", retryable=self.fail_retryable)

        reply = self._reply(request)
        if reply.data is not None:
            text = json.dumps(reply.data, sort_keys=True)
        elif reply.text is not None:
            text = reply.text
        else:  # pragma: no cover - MockReply always has one of them via _reply
            text = ""
        usage = Usage(
            input_tokens=(
                reply.input_tokens
                if reply.input_tokens is not None
                else estimate_tokens(request_text(request))
            ),
            output_tokens=(
                reply.output_tokens if reply.output_tokens is not None else estimate_tokens(text)
            ),
        )
        usage = usage.model_copy(
            update={"output_tokens": min(usage.output_tokens, request.max_tokens)}
        )
        parsed = (
            parse_structured(text, request.response_schema)
            if request.response_schema is not None
            else None
        )
        return ModelResponse(
            provider=self.name,
            model=self.model_version(request.model),
            text=text,
            parsed=parsed,
            usage=usage,
            stop_reason=reply.stop_reason,
            latency_ms=0,
        )

    def _reply(self, request: ModelRequest) -> MockReply:
        if self.responder is not None:
            out = self.responder(request)
            if isinstance(out, MockReply):
                return out
            if isinstance(out, dict):
                return MockReply(data=out)
            return MockReply(text=out)
        if request.response_schema is not None:
            value = example_for(request.response_schema)
            if isinstance(value, dict):
                return MockReply(data=value)
            return MockReply(text=json.dumps(value))
        digest = hashlib.sha256(
            request.model_dump_json(exclude={"timeout_s"}).encode("utf-8")
        ).hexdigest()[:12]
        return MockReply(text=f"mock reply {digest}")
