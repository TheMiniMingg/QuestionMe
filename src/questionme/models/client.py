"""The model client: the one way QuestionMe calls a model.

For every call it

1. picks the provider and model for the step (``Settings.model_for(purpose)``),
2. refuses content from sources whose policy forbids sending it to that model,
3. checks the spend caps against the call's **worst-case** cost (prompt estimate plus
   ``max_tokens`` of output) and the money already spent or reserved by calls in flight,
4. calls the provider, and
5. writes exactly one :class:`~questionme.schemas.CostRecord` with the exact model version
   and the call's tokens and dollars, and returns it with the response. A call that times
   out or loses its connection may still have been billed, so it records its worst case as
   an estimate before the error is raised.

Caps are enforced here, in code. A model cannot talk its way past them.

Concurrency: every call in flight reserves its worst-case cost in the store until its cost
is recorded, and the check and the reservation happen in one write transaction. Calls
running at once, in this process or another (the MCP server, the scheduler's review workers
and a review started in the terminal), therefore see each other's reserved spend and cannot
jointly overshoot a cap. A reservation left by a process that died mid-call lapses after the
call's longest possible run (:func:`reservation_ttl`).
"""

from __future__ import annotations

import json
import logging
import os
import secrets
import sqlite3
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from questionme.config.settings import (
    ModelChoice,
    ProviderKind,
    Settings,
    SourcePolicy,
)
from questionme.i18n import N_, tr
from questionme.models.base import (
    Message,
    ModelError,
    ModelProvider,
    ModelRequest,
    ModelResponse,
    Usage,
    cost_record_for,
)
from questionme.models.errors import ModelTransportError
from questionme.models.mock import estimate_tokens, request_text
from questionme.models.pricing import PriceEntry, PriceTable, is_local_url
from questionme.models.structured import check_schema
from questionme.schemas import CostRecord, JSONValue, RecordId, utcnow
from questionme.store import Store

log = logging.getLogger(__name__)

_MICROS = Decimal(1_000_000)
#: ``SpendCapError.scope`` when the review's own budget refused the call.
REVIEW_SCOPE = N_("this review's")
#: ``SpendCapError.scope`` when a call that investigates would have spent the share of the
#: review's budget kept for writing its questions (``hold_back``).
INVESTIGATING_SCOPE = N_("this review's investigating")
#: The least output room :meth:`ModelClient.fit_to_review_budget` shrinks a call to.
MIN_FITTED_TOKENS = 4096


class SpendCapError(ModelError):
    """A call was refused because it could take spend past a cap."""

    def __init__(self, scope: str, cap: Decimal, spent: Decimal, worst_case: Decimal) -> None:
        self.scope = scope
        self.cap = cap
        self.spent = spent
        self.worst_case = worst_case
        super().__init__(
            tr(
                "Refused: this call could cost up to {worst}, and {scope} spend is {spent} of a "
                "{cap} cap.",
                worst=f"${worst_case:.4f}",
                scope=tr(scope),
                spent=f"${spent:.4f}",
                cap=f"${cap:.2f}",
            )
            + " "
            + tr(CAP_FIXES.get(scope, CAP_FIXES[REVIEW_SCOPE])),
            retryable=False,
        )


#: How to raise each cap, said with the refusal.
CAP_FIXES: dict[str, str] = {
    N_("per-call"): N_("Raise it with `questionme caps set call <dollars>`."),
    N_("this month's"): N_(
        "Raise it with `questionme caps set monthly <dollars>`, or wait for the next month (UTC)."
    ),
    N_("this review's"): N_(
        "A review's budget comes from `questionme caps set review` (reviews you start), "
        "`questionme caps set scheduled-review`, or the PR check's `max_cost_usd`."
    ),
    N_("this review's investigating"): N_(
        "The rest of the review's budget is kept for writing its questions."
    ),
}


class SourcePolicyError(ModelError):
    """Content from a source may not be sent to the chosen model."""


@dataclass(frozen=True)
class ModelCall:
    """One completed call: the response and the cost record already written to the store."""

    response: ModelResponse
    cost: CostRecord
    earlier_tries: tuple[CostRecord, ...] = ()
    """Estimated records for tries of this call that failed part-way and were retried."""

    @property
    def total_cost_usd(self) -> Decimal:
        """This call's cost with the earlier tries that may have been billed too."""
        return self.cost.cost_usd + sum((r.cost_usd for r in self.earlier_tries), Decimal(0))

    @property
    def cost_line(self) -> str:
        c = self.cost
        estimate = " (estimated price)" if c.cost_is_estimate else ""
        cached = f", {c.cached_input_tokens} cached" if c.cached_input_tokens else ""
        return (
            f"{c.provider}/{c.model} for {c.purpose}: {c.input_tokens} in{cached}, "
            f"{c.output_tokens} out, ${c.cost_usd:.6f}{estimate}"
        )


def month_start(now: datetime) -> datetime:
    now = now.astimezone(UTC)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _ts(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="microseconds")


#: ``job_state`` rows of the calls in flight (one per call, keyed by a random token). Shared
#: by every process using the data folder, so each one's caps see the others' calls.
IN_FLIGHT_STATE = "_spend_in_flight"


def reservation_ttl(timeout_s: float, max_retries: int) -> timedelta:
    """How long a call's reservation can stand: every attempt timing out, plus slack. Only a
    process that died mid-call leaves one this long."""
    return timedelta(seconds=timeout_s * (max_retries + 1)) + timedelta(minutes=10)


class SpendLedger:
    """Reads recorded spend from the store and tracks reservations of calls in flight, in
    the store, so calls from other processes count too."""

    def __init__(self, store: Store) -> None:
        self._store = store
        self._lock = threading.Lock()
        self._tokens: dict[int, str] = {}
        self._next = 0

    def recorded_for_review(self, review_id: str) -> Decimal:
        row = self._store.fetchone(
            "SELECT COALESCE(SUM(cost_micros), 0) FROM cost_records WHERE review_id = ?",
            (review_id,),
        )
        return Decimal(int(row[0]) if row else 0) / _MICROS

    def recorded_since(self, since: datetime) -> Decimal:
        row = self._store.fetchone(
            "SELECT COALESCE(SUM(cost_micros), 0) FROM cost_records WHERE created_at >= ?",
            (_ts(since),),
        )
        return Decimal(int(row[0]) if row else 0) / _MICROS

    def reserved(self, review_id: str | None = None) -> Decimal:
        """Worst-case cost of the calls in flight in every process (only ``review_id``'s
        when given). Lapsed reservations are not counted."""
        now = _ts(utcnow())
        total = Decimal(0)
        for row in self._store.fetchall(
            "SELECT value FROM job_state WHERE job = ?", (IN_FLIGHT_STATE,)
        ):
            try:
                held = json.loads(row[0])
                if str(held["expires"]) <= now:
                    continue
                if review_id is not None and held.get("review_id") != review_id:
                    continue
                total += Decimal(str(held["usd"]))
            except (ValueError, KeyError, TypeError, ArithmeticError):
                continue  # an unreadable row counts as nothing rather than blocking spend
        return total

    def reserve(
        self, review_id: RecordId | None, amount: Decimal, *, ttl: timedelta = timedelta(hours=1)
    ) -> int:
        key = secrets.token_hex(16)
        now = utcnow()
        value = json.dumps(
            {
                "review_id": review_id,
                "usd": str(amount),
                "pid": os.getpid(),
                "expires": _ts(now + ttl),
            }
        )
        with self._store.transaction():
            self._store.execute(
                "DELETE FROM job_state WHERE job = ? AND json_extract(value, '$.expires') <= ?",
                (IN_FLIGHT_STATE, _ts(now)),
            )
            self._store.execute(
                "INSERT INTO job_state (job, key, value, updated_at) VALUES (?, ?, ?, ?)",
                (IN_FLIGHT_STATE, key, value, _ts(now)),
            )
        with self._lock:
            self._next += 1
            self._tokens[self._next] = key
            return self._next

    def release(self, token: int) -> None:
        with self._lock:
            key = self._tokens.pop(token, None)
        if key is None:
            return
        try:
            self._store.execute(
                "DELETE FROM job_state WHERE job = ? AND key = ?", (IN_FLIGHT_STATE, key)
            )
        except sqlite3.Error as exc:
            # Left in place, it only over-counts until it lapses; the call's own result (or
            # error) matters more than this clean-up.
            log.warning("could not release a spend reservation: %s", exc)


class ModelClient:
    """Call models with cost logging, spend caps and source policies applied."""

    def __init__(
        self,
        store: Store,
        settings: Settings,
        providers: Mapping[ProviderKind, ModelProvider],
        *,
        prices: PriceTable | None = None,
        provider_factory: Callable[[ProviderKind], ModelProvider] | None = None,
    ) -> None:
        self._store = store
        self._settings = settings
        self._providers = dict(providers)
        self._factory = provider_factory
        self._provider_lock = threading.Lock()
        self._prices = prices or price_table_from(settings)
        self._ledger = SpendLedger(store)
        self._check_lock = threading.Lock()

    @property
    def settings(self) -> Settings:
        return self._settings

    @property
    def ledger(self) -> SpendLedger:
        return self._ledger

    # -- building requests -------------------------------------------------------------

    def request(
        self,
        purpose: str,
        messages: Iterable[Message] | str,
        *,
        system: str | None = None,
        max_tokens: int = 4096,
        response_schema: dict[str, JSONValue] | None = None,
        review_id: RecordId | None = None,
        temperature: float | None = None,
        timeout_s: float | None = None,
    ) -> tuple[ModelRequest, ModelChoice]:
        """A request for ``purpose`` using the model configured for that step."""
        choice = self._settings.model_for(purpose)
        msgs = (
            [Message(role="user", content=messages)]
            if isinstance(messages, str)
            else list(messages)
        )
        return (
            ModelRequest(
                model=choice.model,
                purpose=purpose,
                messages=msgs,
                system=system,
                max_tokens=max_tokens,
                response_schema=response_schema,
                review_id=review_id,
                temperature=temperature,
                timeout_s=timeout_s,
            ),
            choice,
        )

    async def ask(
        self,
        purpose: str,
        messages: Iterable[Message] | str,
        *,
        sources: Iterable[str] = (),
        **kwargs: object,
    ) -> ModelCall:
        """Build a request for ``purpose`` and run it (see :meth:`complete`)."""
        request, choice = self.request(purpose, messages, **kwargs)  # type: ignore[arg-type]
        return await self.complete(request, provider=choice.provider, sources=sources)

    # -- the call -------------------------------------------------------------------------

    async def complete(
        self,
        request: ModelRequest,
        *,
        provider: ProviderKind | None = None,
        sources: Iterable[str] = (),
        hold_back: Decimal = Decimal(0),
    ) -> ModelCall:
        """Run one request. ``sources`` names where the prompt's content came from.

        ``hold_back``: dollars of the request's review budget this call may not use (the
        share kept for writing questions, when the call investigates). It is refused with
        :data:`INVESTIGATING_SCOPE` when its worst case would reach into them.

        Raises :class:`SpendCapError` or :class:`SourcePolicyError` before any network call
        when a limit would be broken, and :class:`ModelError` when the provider fails.
        """
        kind = provider or self._settings.model_for(request.purpose).provider
        impl = self._provider(kind)
        if request.response_schema is not None:
            check_schema(request.response_schema)
        self._check_sources(kind, sources)
        base_url = self._settings.provider_config(kind).base_url
        price, _ = self._prices.lookup_or_fallback(impl.name, request.model, base_url=base_url)
        worst = worst_case_cost(request, price)
        cfg = self._settings.provider_config(kind)
        ttl = reservation_ttl(request.timeout_s or cfg.timeout_s, cfg.max_retries)
        token = self._check_and_reserve(request.review_id, worst, ttl=ttl, hold_back=hold_back)
        started = time.monotonic()
        try:
            try:
                response = await impl.complete(request)
            except ModelTransportError as exc:
                # The request may have reached the provider and been billed, so the worst
                # case is recorded as an estimate and still counts against the caps.
                exc.cost = self._failed_call_record(impl, request, price, started)
                self._store.cost_records.add(exc.cost)
                exc.earlier_tries = self._record_failed_attempts(
                    impl, request, price, started, exc.failed_attempts
                )
                raise
            except ModelError as exc:
                # A stream that failed part-way was answered, at least in part: billed too.
                exc.earlier_tries = self._record_failed_attempts(
                    impl, request, price, started, exc.failed_attempts
                )
                raise
            record = self._cost_record(impl, request, response, base_url)
            self._store.cost_records.add(record)
            earlier = self._record_failed_attempts(
                impl, request, price, started, response.failed_attempts
            )
        finally:
            # Released only after the spend is recorded, so a concurrent check never sees
            # it as neither reserved nor recorded.
            self._ledger.release(token)
        call = ModelCall(response=response, cost=record, earlier_tries=earlier)
        log.info("model call: %s", call.cost_line)
        return call

    def fit_to_review_budget(
        self,
        request: ModelRequest,
        *,
        provider: ProviderKind | None = None,
        floor: int = MIN_FITTED_TOKENS,
        hold_back: Decimal = Decimal(0),
    ) -> ModelRequest:
        """``request`` with ``max_tokens`` lowered so its worst case fits what is left of
        its review's budget (less ``hold_back``, see :meth:`complete`), never below ``floor``.

        Every call is checked at its worst case (the full ``max_tokens`` of output), which
        on a thinking model is far above what a call usually costs. Near the end of a small
        budget that would refuse the call that writes the questions even though the money
        it is likely to use is there. Unchanged when it already fits, when it has no review,
        or when even ``floor`` tokens would not fit (the cap check then refuses it).
        """
        if request.review_id is None:
            return request
        kind = provider or self._settings.model_for(request.purpose).provider
        impl = self._provider(kind)
        base_url = self._settings.provider_config(kind).base_url
        price, _ = self._prices.lookup_or_fallback(impl.name, request.model, base_url=base_url)
        with self._check_lock:
            room = (
                self._review_cap(request.review_id)
                - self._ledger.recorded_for_review(request.review_id)
                - self._ledger.reserved(request.review_id)
                - max(Decimal(0), hold_back)
            )
        if worst_case_cost(request, price) <= room:
            return request
        lo, hi = floor, request.max_tokens - 1
        if hi < lo or worst_case_cost(request.model_copy(update={"max_tokens": lo}), price) > room:
            return request
        while lo < hi:  # the largest max_tokens whose worst case fits
            mid = (lo + hi + 1) // 2
            if worst_case_cost(request.model_copy(update={"max_tokens": mid}), price) <= room:
                lo = mid
            else:
                hi = mid - 1
        log.info(
            "%s: output room lowered from %d to %d tokens to fit the review's budget",
            request.purpose,
            request.max_tokens,
            lo,
        )
        return request.model_copy(update={"max_tokens": lo})

    # -- helpers ---------------------------------------------------------------------------

    def provider(self, kind: ProviderKind) -> ModelProvider:
        """The provider adapter for ``kind``, built on first use."""
        return self._provider(kind)

    def _provider(self, kind: ProviderKind) -> ModelProvider:
        with self._provider_lock:
            if kind not in self._providers:
                if self._factory is None:
                    raise ModelError(
                        tr(
                            "Provider {name} is not set up. Run `questionme setup`.",
                            name=kind.value,
                        )
                    )
                # Built on first use; a ModelError here (a missing key, say) fails only
                # the calls routed to this provider.
                self._providers[kind] = self._factory(kind)
            return self._providers[kind]

    def is_local(self, kind: ProviderKind) -> bool:
        if kind is ProviderKind.MOCK:
            return True
        if kind is ProviderKind.OPENAI_COMPATIBLE:
            return is_local_url(self._settings.provider_config(kind).base_url)
        return False

    def sources_allowed(self, kind: ProviderKind, sources: Iterable[str]) -> bool:
        """Whether content from all of ``sources`` may be sent to ``kind``."""
        try:
            self._check_sources(kind, sources)
        except SourcePolicyError:
            return False
        return True

    def _check_sources(self, kind: ProviderKind, sources: Iterable[str]) -> None:
        for source in sources:
            policy = self._settings.source_policy(source)
            if policy is SourcePolicy.NEVER:
                raise SourcePolicyError(
                    tr("Content from {source} may not be sent to any model.", source=repr(source))
                )
            if policy is SourcePolicy.LOCAL_ONLY and not self.is_local(kind):
                raise SourcePolicyError(
                    tr(
                        "Content from {source} may only go to a model on this machine; {name} is "
                        "not local.",
                        source=repr(source),
                        name=kind.value,
                    )
                )

    def _check_and_reserve(
        self,
        review_id: RecordId | None,
        worst: Decimal,
        *,
        ttl: timedelta = timedelta(hours=1),
        hold_back: Decimal = Decimal(0),
    ) -> int:
        spend = self._settings.spend
        # One check at a time: the lock within this process, the write transaction across
        # processes. Two calls cannot both pass on the same headroom, because the reservation
        # is visible to the next check before this one returns.
        with self._check_lock, self._store.transaction():
            if spend.per_call_usd is not None and worst > spend.per_call_usd:
                raise SpendCapError(N_("per-call"), spend.per_call_usd, Decimal(0), worst)
            if review_id is not None:
                cap = self._review_cap(review_id)
                spent = self._ledger.recorded_for_review(review_id) + self._ledger.reserved(
                    review_id
                )
                if spent + worst > cap:
                    raise SpendCapError(REVIEW_SCOPE, cap, spent, worst)
                if hold_back > 0 and spent + worst > cap - hold_back:
                    raise SpendCapError(
                        INVESTIGATING_SCOPE, max(Decimal(0), cap - hold_back), spent, worst
                    )
            if spend.monthly_usd is not None:
                spent = self._ledger.recorded_since(month_start(utcnow())) + self._ledger.reserved()
                if spent + worst > spend.monthly_usd:
                    raise SpendCapError(N_("this month's"), spend.monthly_usd, spent, worst)
            return self._ledger.reserve(review_id, worst, ttl=ttl)

    def _review_cap(self, review_id: RecordId) -> Decimal:
        """The review's own budget when the review is stored, else the settings default."""
        review = self._store.reviews.get(review_id)
        if review is not None:
            return review.budget.max_cost_usd
        return self._settings.spend.per_review_usd

    def _record_failed_attempts(
        self,
        impl: ModelProvider,
        request: ModelRequest,
        price: PriceEntry,
        started: float,
        count: int,
    ) -> tuple[CostRecord, ...]:
        """An estimated record (the worst case) for each try that failed part-way."""
        records = tuple(
            self._failed_call_record(impl, request, price, started) for _ in range(count)
        )
        for record in records:
            self._store.cost_records.add(record)
        return records

    def _failed_call_record(
        self, impl: ModelProvider, request: ModelRequest, price: PriceEntry, started: float
    ) -> CostRecord:
        usage = worst_case_usage(request)
        return CostRecord(
            id=CostRecord.make_id(),
            provider=impl.name,
            model=request.model,
            purpose=request.purpose,
            review_id=request.review_id,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cost_usd=price.cost(usage),
            cost_is_estimate=True,
            latency_ms=int((time.monotonic() - started) * 1000),
        )

    def _cost_record(
        self,
        impl: ModelProvider,
        request: ModelRequest,
        response: ModelResponse,
        base_url: str | None,
    ) -> CostRecord:
        usage = response.usage
        usage_estimated = False
        if usage.total_input_tokens == 0 and usage.output_tokens == 0:
            # The provider reported no usage (some local servers): estimate from text so the
            # call still counts against caps, and say so.
            usage = Usage(
                input_tokens=estimate_tokens(request_text(request)),
                output_tokens=estimate_tokens(response.text),
            )
            usage_estimated = True
            response = response.model_copy(update={"usage": usage})
        record = cost_record_for(impl, request, response)
        price, price_estimated = self._price_answered(impl, request, response, base_url)
        return record.model_copy(
            update={
                "cost_usd": price.cost(usage),
                "cost_is_estimate": price_estimated or usage_estimated,
            }
        )

    def _price_answered(
        self,
        impl: ModelProvider,
        request: ModelRequest,
        response: ModelResponse,
        base_url: str | None,
    ) -> tuple[PriceEntry, bool]:
        """``(price, is_estimate)`` for the model that answered. A server can answer under
        another name than the one asked for (OpenRouter names the model its router picked;
        a local server, the model it has loaded). That name has no price of its own, so the
        price set for the model asked for is used, marked an estimate, rather than the
        provider's highest rate (which overstated a $0.01 call as about $1 and spent the
        monthly cap within a few dozen calls)."""
        entry = self._prices.lookup(impl.name, response.model, base_url=base_url)
        if entry is not None:
            return entry, False
        entry = self._prices.lookup(impl.name, request.model, base_url=base_url)
        if entry is not None:
            return entry, True
        return self._prices.lookup_or_fallback(impl.name, response.model, base_url=base_url)


def worst_case_usage(request: ModelRequest) -> Usage:
    """An over-estimate of a request's tokens: the prompt counted high, plus full output.

    Tokenizers differ, so this is a bound, not a count: 1 token per 2 ASCII characters
    (typical English and code run 3 to 4 characters per token, dense base64 about 2.5) and
    2 tokens per other character (CJK and emoji often take 1 to 2 each), plus 8 per message
    for role framing. The schema is counted too when there is one.
    """
    text = request_text(request)
    if request.response_schema:
        text += str(request.response_schema)
    non_ascii = sum(1 for ch in text if ord(ch) > 127)
    ascii_chars = len(text) - non_ascii
    prompt_tokens = ascii_chars // 2 + 2 * non_ascii + 8 * (len(request.messages) + 1) + 1
    return Usage(input_tokens=prompt_tokens, output_tokens=request.max_tokens)


def worst_case_cost(request: ModelRequest, price: PriceEntry) -> Decimal:
    """Upper-bound cost of a request (see :func:`worst_case_usage`)."""
    return price.cost(worst_case_usage(request))


def price_table_from(settings: Settings) -> PriceTable:
    from questionme.models.base import Pricing
    from questionme.models.pricing import PriceEntry as _Entry
    from questionme.models.pricing import PriceOverrideSpec

    return PriceTable.with_overrides(
        PriceOverrideSpec(
            provider=o.provider.value,
            model=o.model,
            entry=_Entry(
                Pricing(
                    input_per_mtok=o.input_per_mtok,
                    output_per_mtok=o.output_per_mtok,
                    cached_input_per_mtok=o.cached_input_per_mtok,
                    cache_write_per_mtok=o.cache_write_per_mtok,
                )
            ),
        )
        for o in settings.prices
    )
