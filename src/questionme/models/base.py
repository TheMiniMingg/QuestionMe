"""Model layer contract: one interface over every provider (Anthropic, OpenAI, local, mock).

Workstream W2 implements the providers. The rules every provider follows:

* ``complete`` returns the **exact** model version the provider reports, not the alias asked
  for, so exams and questions are pinned to what actually answered.
* Every call produces exactly one :class:`~questionme.schemas.CostRecord`, built with
  :func:`cost_record_for` and stored by the caller (``store.cost_records.add``). A call
  whose price is unknown is still recorded, with ``cost_is_estimate=True``. A try that
  failed part-way and was retried (``failed_attempts``) gets an estimated record of its own.
* Keys come from the keychain or environment (``config/secrets.py``), never from arguments
  that might be logged, and never from files inside a repository.
* Tests and cloud sessions use the deterministic mock provider; no real keys.
"""

from __future__ import annotations

from decimal import ROUND_CEILING, Decimal
from typing import Literal, Protocol, runtime_checkable

from pydantic import Field

from questionme.schemas import CostRecord, JSONValue, QMModel, RecordId

_MTOK = Decimal(1_000_000)


class Message(QMModel):
    role: Literal["user", "assistant"]
    content: str


#: Output room for one review step. Current models think before they answer (Claude Opus 5.5
#: cannot turn thinking off) and the thinking counts against ``max_tokens``, so a tight cap
#: cuts the JSON answer off. Spend caps reserve this much output per call, so it is kept
#: well inside the share of a review budget kept for asking.
STEP_MAX_TOKENS = 8192
#: Output room for one exam answer (a short JSON object after the model's thinking).
EXAM_MAX_TOKENS = 8192
#: Stop reasons that mean the output was cut off at ``max_tokens``.
TRUNCATED = frozenset({"max_tokens", "length"})
#: Stop reasons that mean the model declined, or the provider's filter stopped the answer
#: (Anthropic ``refusal``; OpenAI ``content_filter``). Asking again the same way does not help.
DECLINED = frozenset({"refusal", "content_filter"})
#: Anthropic's stop reason when the prompt and answer filled the model's context window.
#: More output room cannot help, unlike ``TRUNCATED``.
CONTEXT_FULL = "model_context_window_exceeded"


class ModelRequest(QMModel):
    """One call to a model. ``purpose`` names the pipeline step and lands in the cost log."""

    model: str = Field(min_length=1, max_length=200)
    """Model name or alias as configured; the response carries the exact version."""
    purpose: str = Field(min_length=1, max_length=100)
    messages: list[Message] = Field(min_length=1)
    system: str | None = None
    max_tokens: int = Field(default=4096, ge=1)
    temperature: float | None = Field(default=None, ge=0, le=2)
    response_schema: dict[str, JSONValue] | None = None
    """JSON Schema the output must follow, for structured output where supported."""
    review_id: RecordId | None = None
    timeout_s: float | None = Field(default=None, gt=0)
    """Seconds this call may take; ``None`` uses the provider's configured timeout
    (``providers.<name>.timeout_s``, 600 by default). A thinking model's answer can take
    minutes, and an OpenAI call is not streamed, so nothing arrives until it is done."""


class Usage(QMModel):
    """Token counts for one call, normalised across providers.

    The three input counts are disjoint and add up to the whole prompt. Providers that
    report cached tokens as part of the prompt total (OpenAI's ``prompt_tokens``) must
    subtract them into ``cached_input_tokens``; providers that report them separately
    (Anthropic's ``cache_read_input_tokens``) map directly.
    """

    input_tokens: int = Field(ge=0)
    """Uncached input tokens, billed at the normal input rate."""
    output_tokens: int = Field(ge=0)
    cached_input_tokens: int = Field(default=0, ge=0)
    """Input tokens read from a prompt cache."""
    cache_write_input_tokens: int = Field(default=0, ge=0)
    """Input tokens written to a prompt cache, where the provider bills that separately."""

    @property
    def total_input_tokens(self) -> int:
        return self.input_tokens + self.cached_input_tokens + self.cache_write_input_tokens


class ModelResponse(QMModel):
    provider: str
    model: str
    """Exact model version that produced this output."""
    text: str
    parsed: dict[str, JSONValue] | None = None
    """Parsed JSON when ``response_schema`` was given and the output validated."""
    usage: Usage
    stop_reason: str | None = None
    latency_ms: int | None = Field(default=None, ge=0)
    failed_attempts: int = Field(default=0, ge=0)
    """Earlier tries of this call that failed part-way through and were retried. Each may
    have been billed, so the client records an estimate for each."""


class Pricing(QMModel):
    """US dollars per million tokens."""

    input_per_mtok: Decimal = Field(ge=0)
    output_per_mtok: Decimal = Field(ge=0)
    cached_input_per_mtok: Decimal | None = Field(default=None, ge=0)
    """Cache-read rate; defaults to the input rate."""
    cache_write_per_mtok: Decimal | None = Field(default=None, ge=0)
    """Cache-write rate; defaults to the input rate."""

    def cost(self, usage: Usage) -> Decimal:
        """Dollar cost, rounded up to the next millionth so spend is never understated."""
        read_rate = self.cached_input_per_mtok
        write_rate = self.cache_write_per_mtok
        total = (
            Decimal(usage.input_tokens) * self.input_per_mtok
            + Decimal(usage.cached_input_tokens)
            * (read_rate if read_rate is not None else self.input_per_mtok)
            + Decimal(usage.cache_write_input_tokens)
            * (write_rate if write_rate is not None else self.input_per_mtok)
            + Decimal(usage.output_tokens) * self.output_per_mtok
        ) / _MTOK
        return total.quantize(Decimal("0.000001"), rounding=ROUND_CEILING)


class ModelError(RuntimeError):
    """A provider failed. ``retryable`` tells the caller whether trying again may help."""

    def __init__(
        self, message: str, *, retryable: bool = False, status_code: int | None = None
    ) -> None:
        super().__init__(message)
        self.retryable = retryable
        self.status_code = status_code
        """The HTTP status the provider answered with, when there was one."""
        self.failed_attempts = 0
        """Tries of this call that failed part-way through (after the provider started
        answering), not counting a final dropped connection, which is recorded on its own.
        Each may have been billed, so the client records an estimate for each."""
        self.earlier_tries: tuple[CostRecord, ...] = ()
        """The estimated records the client wrote for those tries."""


@runtime_checkable
class ModelProvider(Protocol):
    """A model provider adapter."""

    @property
    def name(self) -> str:
        """Provider id, such as ``anthropic``, ``openai``, ``openai_compatible``, ``mock``."""
        ...

    async def complete(self, request: ModelRequest) -> ModelResponse:
        """Run one request. Raises :class:`ModelError` on failure."""
        ...

    def pricing(self, model: str) -> Pricing | None:
        """Price for an exact model version, or ``None`` if unknown."""
        ...


def cost_record_for(
    provider: ModelProvider, request: ModelRequest, response: ModelResponse
) -> CostRecord:
    """Build the cost record for one call. Unknown prices are recorded as a $0 estimate."""
    price = provider.pricing(response.model)
    return CostRecord(
        id=CostRecord.make_id(),
        provider=response.provider,
        model=response.model,
        purpose=request.purpose,
        review_id=request.review_id,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
        cached_input_tokens=response.usage.cached_input_tokens,
        cache_write_input_tokens=response.usage.cache_write_input_tokens,
        cost_usd=price.cost(response.usage) if price else Decimal(0),
        cost_is_estimate=price is None,
        latency_ms=response.latency_ms,
    )
