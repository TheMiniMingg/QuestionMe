"""Model calls for the review loop: structured output, metered, cost-logged.

Every call goes through :class:`ModelClient`, which

* checks the review's budget before calling and charges the cost afterwards;
* stores one :class:`~questionme.schemas.CostRecord` per call (with the review id), and an
  estimate for each try that failed part-way and was retried;
* asks for JSON matching a Pydantic model and validates it, retrying once with the error;
* remembers the exact model version that answered, for question provenance.

The model only reasons and words things. It never supplies a number shown to the user and
never settles a hypothesis on its own; see ``review/loop.py`` for how that is enforced.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, ValidationError

from questionme.config.settings import ProviderKind
from questionme.models.base import (
    CONTEXT_FULL,
    DECLINED,
    STEP_MAX_TOKENS,
    TRUNCATED,
    Message,
    ModelError,
    ModelProvider,
    ModelRequest,
    ModelResponse,
    cost_record_for,
)
from questionme.models.client import INVESTIGATING_SCOPE, REVIEW_SCOPE, SpendCapError
from questionme.models.client import ModelClient as Gateway
from questionme.models.errors import ModelTransportError
from questionme.review.budget import ASKING_PURPOSES, BudgetExhaustedError, BudgetMeter
from questionme.schemas import BudgetUsage, CostRecord, QuestionProvenance, content_hash
from questionme.store import Store

#: Bumped when any review prompt changes meaningfully; stored on questions as prompt_id.
PROMPT_VERSION = "w6.10"


class StepOutput(BaseModel):
    """Base for structured model output: lenient about extra keys, strict about types."""

    model_config = ConfigDict(extra="ignore")


class StepError(RuntimeError):
    """A model step failed (provider error or output that never validated)."""


class SpendCapReachedError(BudgetExhaustedError):
    """A spend cap from the user's settings refused the call. The loop treats it as the
    review's budget being spent: it stops with what it has found."""

    def __init__(self, cause: SpendCapError, meter: BudgetMeter | None) -> None:
        self.usage = meter.usage() if meter is not None else BudgetUsage()
        self.budget = meter.budget if meter is not None else None  # type: ignore[assignment]
        self.cap_error = cause
        RuntimeError.__init__(self, str(cause))


_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def parse_json_text(text: str) -> object:
    """Parse JSON from model text, tolerating a code fence or leading prose."""
    stripped = _FENCE.sub("", text.strip()).strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        start = min((i for i in (stripped.find("{"), stripped.find("[")) if i >= 0), default=-1)
        if start < 0:
            raise
        return json.loads(stripped[start:])


@dataclass(frozen=True)
class StepRoute:
    """The model one review step uses instead of the review's (``review:<step>`` in
    ``step_models``)."""

    provider: ModelProvider
    model: str
    provider_kind: ProviderKind | None = None


class ModelClient:
    """A review's model calls, bound to its store, meter and id: the review's provider and
    model, or a step's own (``routes``, keyed by step purpose)."""

    def __init__(
        self,
        provider: ModelProvider,
        model: str,
        *,
        store: Store | None = None,
        meter: BudgetMeter | None = None,
        review_id: str | None = None,
        max_tokens: int = STEP_MAX_TOKENS,
        temperature: float | None = 0.0,
        gateway: Gateway | None = None,
        provider_kind: ProviderKind | None = None,
        sources: Callable[[], Iterable[str]] | None = None,
        routes: Mapping[str, StepRoute] | None = None,
    ) -> None:
        self.provider = provider
        self.model = model
        self.store = store
        self.meter = meter
        self.review_id = review_id
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.gateway = gateway
        """The model layer's client (``questionme.models.ModelClient``). When set, every call
        goes through it: spend caps and source policies are checked before the call and it
        writes the one cost record. Without it (tests), the provider is called directly."""
        self.provider_kind = provider_kind
        self.sources = sources
        """Names of the sources whose content may be in the next prompt, read per call."""
        self.routes = dict(routes or {})
        """Steps that use a model of their own, keyed by purpose (``ask``, ``investigate``)."""
        self.exact_model: str | None = None
        """The exact model version from the latest response."""
        self.exact_models: dict[str, str] = {}
        """The exact model version from each step's latest response."""
        self.calls = 0

    def route(self, purpose: str) -> StepRoute:
        """The provider and model ``purpose`` is sent to."""
        own = self.routes.get(purpose)
        if own is not None:
            return own
        return StepRoute(self.provider, self.model, self.provider_kind)

    async def structured[T: StepOutput](
        self, purpose: str, *, system: str, prompt: str, output: type[T]
    ) -> T:
        """Ask for JSON matching ``output``; validate it, retrying once with the error."""
        schema = output.model_json_schema()
        messages = [Message(role="user", content=prompt)]
        last_error = ""
        for attempt in range(2):
            if attempt:
                messages = [
                    *messages,
                    Message(
                        role="user",
                        content=f"That output was invalid: {last_error}. "
                        "Reply again with only JSON matching the schema.",
                    ),
                ]
            response = await self._call(purpose, system, messages, schema)
            if response.parsed is None and response.stop_reason in DECLINED:
                # Re-asking with "that output was invalid" cannot change a refusal or a
                # provider's filter, so the step fails at once and says why.
                raise StepError(f"{purpose}: the model declined to answer ({response.stop_reason})")
            if response.parsed is None and response.stop_reason == CONTEXT_FULL:
                raise StepError(
                    f"{purpose}: the prompt and answer filled the model's context window"
                )
            if response.stop_reason in TRUNCATED and response.parsed is None:
                # Thinking models count their thinking against max_tokens, so a long think
                # can cut the answer off. Ask once more with room to finish, not "invalid".
                response = await self._call(
                    purpose, system, messages, schema, max_tokens=self.max_tokens * 2
                )
            try:
                if response.parsed is not None:
                    return output.model_validate(response.parsed)
                return output.model_validate(parse_json_text(response.text))
            except (ValidationError, json.JSONDecodeError, ValueError) as exc:
                last_error = str(exc)[:1500]
                said = response.text
                if not said.strip() and response.parsed is not None:
                    # Native structured output leaves text empty; an empty assistant turn
                    # would be rejected, so echo back what was parsed.
                    said = json.dumps(response.parsed, default=str)
                messages = [*messages, Message(role="assistant", content=(said or "{}")[:4000])]
        raise StepError(f"{purpose}: model output did not validate: {last_error}")

    async def _call(
        self,
        purpose: str,
        system: str,
        messages: list[Message],
        schema: dict[str, object],
        *,
        max_tokens: int | None = None,
    ) -> ModelResponse:
        if self.meter is not None:
            self.meter.ensure_model_available()
            if purpose not in ASKING_PURPOSES:
                # Investigating stops at the share kept for asking, checked before every
                # call and not only between concerns (one concern's calls once ran past it).
                self.meter.ensure_loop_available()
        route = self.route(purpose)
        request = ModelRequest(
            model=route.model,
            purpose=purpose,
            system=system,
            messages=messages,
            response_schema=schema,
            review_id=self.review_id,
            max_tokens=max_tokens or self.max_tokens,
            temperature=self.temperature,
        )
        if self.gateway is not None:
            return await self._call_through_gateway(purpose, request, route)
        try:
            response = await route.provider.complete(request)
        except ModelError as exc:
            raise StepError(f"{purpose}: model call failed: {exc}") from exc
        self._answered(purpose, response.model)
        record = cost_record_for(route.provider, request, response)
        if self.store is not None:
            self.store.cost_records.add(record)
        if self.meter is not None:
            self.meter.charge_cost(record.cost_usd)
        return response

    def _answered(self, purpose: str, exact: str) -> None:
        self.calls += 1
        self.exact_model = exact
        self.exact_models[purpose] = exact

    async def _call_through_gateway(
        self, purpose: str, request: ModelRequest, route: StepRoute
    ) -> ModelResponse:
        assert self.gateway is not None
        sources = sorted(set(self.sources())) if self.sources is not None else []
        hold_back = self._hold_back(purpose)
        try:
            request = self.gateway.fit_to_review_budget(
                request, provider=route.provider_kind, hold_back=hold_back
            )
            call = await self.gateway.complete(
                request, provider=route.provider_kind, sources=sources, hold_back=hold_back
            )
        except SpendCapError as exc:
            # A user spend cap stops the review the same way its own budget does: nothing
            # more is spent, so the loop does not reopen work that would be refused again.
            # The review's own cap only ends the investigating: asking may still fit in
            # what is left (it is fitted to it, see ``fit_to_review_budget``).
            if self.meter is not None:
                if exc.scope in (REVIEW_SCOPE, INVESTIGATING_SCOPE):
                    self.meter.stop_investigating(str(exc))
                else:
                    self.meter.halt(str(exc))
            raise SpendCapReachedError(exc, self.meter) from exc
        except ModelTransportError as exc:
            # The provider may have billed it: the gateway recorded an estimate, so the
            # review's meter counts it too.
            if self.meter is not None and exc.cost is not None:
                self.meter.charge_cost(exc.cost.cost_usd)
            self._charge_earlier_tries(exc.earlier_tries)
            raise StepError(f"{purpose}: model call failed: {exc}") from exc
        except ModelError as exc:  # includes SourcePolicyError: this step fails, not the review
            self._charge_earlier_tries(exc.earlier_tries)
            raise StepError(f"{purpose}: model call failed: {exc}") from exc
        self._answered(purpose, call.response.model)
        if self.meter is not None:
            self.meter.charge_cost(call.total_cost_usd)
        return call.response

    def _hold_back(self, purpose: str) -> Decimal:
        """What a ``purpose`` call may not spend of the review's budget: the share kept for
        asking, unless the call is one of the asking steps."""
        if self.meter is None or purpose in ASKING_PURPOSES:
            return Decimal(0)
        return self.meter.ask_reserve_usd

    def _charge_earlier_tries(self, records: Iterable[CostRecord]) -> None:
        """Tries that failed part-way were recorded as estimates: the meter counts them."""
        if self.meter is not None:
            for record in records:
                self.meter.charge_cost(record.cost_usd)

    def provenance(
        self,
        purpose: str,
        system: str,
        *,
        pack_refs: list[str] | None = None,
        check_id: str | None = None,
    ) -> QuestionProvenance:
        route = self.route(purpose)
        return QuestionProvenance(
            provider=route.provider.name,
            model=self.exact_models.get(purpose) or route.model,
            pack_refs=sorted(set(pack_refs or [])),
            check_id=check_id,
            prompt_id=f"{purpose}@{PROMPT_VERSION}",
            prompt_hash=content_hash(system),
        )
