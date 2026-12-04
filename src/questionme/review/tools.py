"""The review's read-only toolbox: connectors and tested calculations, metered and logged.

Components never touch a connector or the sandbox directly; they go through a
:class:`ToolBox`, which

* refuses any connector that exposes a write-like method (rule 4: read-only to every target);
* charges every call to the review's :class:`~questionme.review.budget.BudgetMeter`;
* runs tested calculation functions and, when the sandbox can run it under OS isolation,
  short model-written calculations (roadmap step 6), labelled model-written everywhere;
* logs every call (:attr:`ToolBox.calls`) for the transparency view; and
* turns results into :class:`~questionme.schemas.Evidence` whose verification cites the call
  that produced it, so a hypothesis can only be settled by something a tool actually did.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import Collection, Iterable, Sequence
from enum import StrEnum

from pydantic import AwareDatetime, Field

from questionme.config.secrets import SECRET_PATTERNS, looks_like_secret
from questionme.connectors.base import (
    Connector,
    FetchedItem,
    ItemRef,
    write_like_methods,
)
from questionme.review.budget import BudgetMeter
from questionme.sandbox import model_code as model_code_mod
from questionme.sandbox.base import (
    CalcRegistry,
    CalcRequest,
    CalcResult,
    CodeOrigin,
    SandboxRunner,
)
from questionme.schemas import (
    Evidence,
    EvidenceStatus,
    JSONValue,
    QMModel,
    SourceKind,
    SourceRef,
    Verification,
    VerificationMethod,
    content_hash,
    new_id,
    utcnow,
)

log = logging.getLogger(__name__)

#: Characters of fetched text kept as a source excerpt on evidence.
EXCERPT_CHARS = 1500


class ToolKind(StrEnum):
    LIST = "list"
    FETCH = "fetch"
    CALC = "calc"
    CODE = "code"
    """A model-written calculation, run only in the OS-isolated sandbox."""


class ToolCall(QMModel):
    """One call the review made, for the transparency log."""

    id: str = Field(default_factory=lambda: new_id("tcl")[4:])
    kind: ToolKind
    connector: str | None = None
    locator: str | None = None
    function: str | None = None
    inputs: dict[str, JSONValue] | None = None
    code: str | None = None
    """The source of a model-written calculation, kept for the transparency log."""
    ok: bool = False
    error: str | None = None
    started_at: AwareDatetime = Field(default_factory=utcnow)
    duration_ms: int = 0
    calc_ref: str | None = None

    @property
    def ref(self) -> str:
        return self.calc_ref or f"tool:{self.id}"


class ToolOutcome(QMModel):
    call: ToolCall
    item: FetchedItem | None = None
    items: list[ItemRef] | None = None
    calc: CalcResult | None = None

    @property
    def ok(self) -> bool:
        return self.call.ok


class ToolSpec(QMModel):
    """What a component may ask for, shown to the model when it plans an investigation."""

    kind: ToolKind
    name: str
    description: str
    input_schema: dict[str, JSONValue] | None = None


class UnsafeConnectorError(ValueError):
    """A connector exposes a method that looks like it writes."""


class ToolBox:
    """Read-only access for one review. All calls are metered and logged."""

    def __init__(
        self,
        connectors: Sequence[Connector] = (),
        *,
        calc: CalcRegistry | None = None,
        sandbox: SandboxRunner | None = None,
        meter: BudgetMeter | None = None,
        model_code: bool = False,
    ) -> None:
        for connector in connectors:
            bad = write_like_methods(connector)
            if bad:
                raise UnsafeConnectorError(
                    f"connector {connector.name!r} exposes write-like methods {bad}; "
                    "QuestionMe only uses read-only connectors"
                )
        self.connectors = list(connectors)
        self.calc_registry = calc
        self.sandbox = sandbox
        self.meter = meter
        self._model_code = model_code
        self.calls: list[ToolCall] = []
        self.calc_results: dict[str, CalcResult] = {}
        """Successful calculations by ``calc:<run id>``: the only source of figures."""
        self.fetched: dict[str, FetchedItem] = {}
        """Successful fetches by ``tool:<call id>``: data a question's presentation may show."""
        self.untrusted_texts: list[str] = []
        """Every fetched text, kept so quality gates can spot copied (possibly injected) text."""

    # -- discovery ----------------------------------------------------------------------

    def connector_for(self, locator: str) -> Connector | None:
        for connector in self.connectors:
            try:
                if connector.can_read(locator):
                    return connector
            except Exception as exc:  # a broken connector must not stop the review
                log.warning("connector %s failed can_read: %s", connector.name, exc)
                continue
        return None

    def can_read(self, locator: str) -> bool:
        return self.connector_for(locator) is not None

    def catalog(self, *, schemas_for: Collection[str] | None = None) -> list[ToolSpec]:
        """Every tool this review may use.

        ``schemas_for``: when given, only those calculations carry their input schema and the
        rest are listed by name and summary. With every schema the list runs to about 250,000
        characters, too much to send with every planning call.
        """
        specs: list[ToolSpec] = []
        for connector in self.connectors:
            try:
                info = connector.info()
                description = info.description
            except Exception:
                description = "read-only connector"
            specs.append(
                ToolSpec(kind=ToolKind.FETCH, name=connector.name, description=description)
            )
        if self.calc_registry is not None:
            for name in self.calc_registry.names():
                fn = self.calc_registry.get(name)
                schema: dict[str, JSONValue] | None = None
                if schemas_for is None or name in schemas_for:
                    try:
                        schema = fn.input_model.model_json_schema()
                    except Exception:
                        schema = None
                doc = (type(fn).__doc__ or getattr(fn, "__doc__", None) or name).strip()
                specs.append(
                    ToolSpec(
                        kind=ToolKind.CALC,
                        name=name,
                        description=doc.splitlines()[0],
                        input_schema=schema,
                    )
                )
        if self.model_code_enabled:
            specs.append(
                ToolSpec(
                    kind=ToolKind.CODE,
                    name="code",
                    description=(
                        "Only when no tested calculation fits: a short Python calculation you "
                        "write. Define compute(inputs) returning a dict of named numbers; "
                        "inputs is the JSON you pass. May import math, statistics, numpy, "
                        "scipy, pandas and statsmodels; no files, network or other modules. "
                        "Runs isolated; results are labelled model-written."
                    ),
                )
            )
        return specs

    @property
    def model_code_enabled(self) -> bool:
        """Model-written calculations are offered only when asked for and the sandbox runs
        them under OS isolation."""
        return self._model_code and bool(getattr(self.sandbox, "accepts_model_code", False))

    def calc_names(self) -> list[str]:
        return self.calc_registry.names() if self.calc_registry is not None else []

    # -- calls --------------------------------------------------------------------------

    def _charge(self) -> None:
        if self.meter is not None:
            self.meter.charge_tool_call()

    async def list_items(self, locator: str, *, limit: int = 100) -> ToolOutcome:
        self._charge()
        call = ToolCall(kind=ToolKind.LIST, locator=locator)
        started = time.monotonic()
        connector = self.connector_for(locator)
        result = ToolOutcome(call=call)
        if connector is None:
            call.error = "no connector can read this locator (or it is outside the allowlist)"
        else:
            call.connector = connector.name
            try:
                result.items = await connector.list_items(locator, limit=limit)
                call.ok = True
            except Exception as exc:  # one broken call must not fail the whole review
                call.error = f"{type(exc).__name__}: {exc}"
        call.duration_ms = int((time.monotonic() - started) * 1000)
        self.calls.append(call)
        return result

    async def fetch(self, locator: str) -> ToolOutcome:
        self._charge()
        call = ToolCall(kind=ToolKind.FETCH, locator=locator)
        started = time.monotonic()
        connector = self.connector_for(locator)
        result = ToolOutcome(call=call)
        if connector is None:
            call.error = "no connector can read this locator (or it is outside the allowlist)"
        else:
            call.connector = connector.name
            try:
                item = await connector.fetch(locator)
                if not item.source.untrusted and item.source.kind not in (
                    SourceKind.SANDBOX,
                    SourceKind.USER,
                ):
                    # Fetched content is untrusted no matter what the connector says.
                    item = item.model_copy(
                        update={"source": item.source.model_copy(update={"untrusted": True})}
                    )
                item = redact_item(item)
                result.item = item
                call.ok = True
                self.fetched[call.ref] = item
                text = item_text(item)
                if text:
                    self.untrusted_texts.append(text)
            except Exception as exc:  # one broken call must not fail the whole review
                call.error = f"{type(exc).__name__}: {exc}"
        call.duration_ms = int((time.monotonic() - started) * 1000)
        self.calls.append(call)
        return result

    async def calc(self, function: str, inputs: dict[str, JSONValue]) -> ToolOutcome:
        """Run a tested calculation (in the sandbox when one is configured)."""
        self._charge()
        call = ToolCall(kind=ToolKind.CALC, function=function, inputs=inputs)
        started = time.monotonic()
        result = ToolOutcome(call=call)
        try:
            calc = await self._run_calc(function, inputs)
            result.calc = calc
            call.ok = calc.ok
            call.error = calc.error
            call.calc_ref = calc.ref if calc.ok else None
            if calc.ok:
                self.calc_results[calc.ref] = calc
        except Exception as exc:  # a failed calculation is recorded, not raised
            call.error = f"{type(exc).__name__}: {exc}"
        call.duration_ms = int((time.monotonic() - started) * 1000)
        self.calls.append(call)
        return result

    async def calc_code(self, code: str, inputs: dict[str, JSONValue]) -> ToolOutcome:
        """Run a model-written calculation in the OS-isolated sandbox (never in-process)."""
        self._charge()
        name = model_code_mod.function_name(code)
        call = ToolCall(
            kind=ToolKind.CODE,
            function=name,
            inputs=inputs,
            code=code[: model_code_mod.MAX_CODE_CHARS],
        )
        started = time.monotonic()
        result = ToolOutcome(call=call)
        try:
            if not self.model_code_enabled or self.sandbox is None:
                raise PermissionError(
                    "model-written calculations are off (they need the OS-isolated sandbox)"
                )
            check = model_code_mod.check_code(code)
            if not check.ok:
                raise ValueError(check.error)
            request = CalcRequest(
                function=name, inputs=inputs, origin=CodeOrigin.MODEL_WRITTEN, code=code
            )
            calc = await asyncio.to_thread(self.sandbox.run, request)
            if calc.origin is not CodeOrigin.MODEL_WRITTEN or not calc.sandboxed:
                raise RuntimeError("the sandbox did not run the code as model-written")
            result.calc = calc
            call.ok = calc.ok
            call.error = calc.error
            call.calc_ref = calc.ref if calc.ok else None
            if calc.ok:
                self.calc_results[calc.ref] = calc
        except Exception as exc:  # a refused or failed calculation is recorded, not raised
            call.error = f"{type(exc).__name__}: {exc}"
        call.duration_ms = int((time.monotonic() - started) * 1000)
        self.calls.append(call)
        return result

    async def _run_calc(self, function: str, inputs: dict[str, JSONValue]) -> CalcResult:
        if self.calc_registry is None or function not in self.calc_registry:
            raise KeyError(f"no tested calculation named {function!r}")
        if self.sandbox is not None:
            request = CalcRequest(function=function, inputs=inputs, origin=CodeOrigin.TESTED)
            return await asyncio.to_thread(self.sandbox.run, request)
        fn = self.calc_registry.get(function)
        started = time.monotonic()
        try:
            parsed = fn.input_model.model_validate(inputs)
            output = fn(parsed)
            outputs = json.loads(output.model_dump_json())
            return CalcResult(
                function=function,
                function_version=fn.version,
                origin=CodeOrigin.TESTED,
                inputs=inputs,
                outputs=outputs,
                ok=True,
                sandboxed=False,
                duration_ms=int((time.monotonic() - started) * 1000),
            )
        except Exception as exc:  # any error in a tested function is a failed call
            return CalcResult(
                function=function,
                function_version=fn.version,
                origin=CodeOrigin.TESTED,
                inputs=inputs,
                ok=False,
                error=f"{type(exc).__name__}: {exc}",
                sandboxed=False,
            )

    # -- evidence -----------------------------------------------------------------------

    def evidence_for(
        self, outcome: ToolOutcome, *, target_id: str, purpose: str, snapshot_id: str | None
    ) -> Evidence:
        """Evidence describing what one call returned, citing the call.

        The summary is written by code, not a model. Successful calls carry a
        :class:`Verification` naming the call, so the evaluator can settle a hypothesis
        with it; failed calls are ``insufficient`` and can never settle anything.
        """
        call = outcome.call
        sources: list[SourceRef] = []
        verification: Verification | None = None
        purpose = " ".join(purpose.split())[:300] or "investigation"
        if call.kind in (ToolKind.CALC, ToolKind.CODE):
            calc = outcome.calc
            written = call.kind is ToolKind.CODE
            what = (
                f"Model-written calculation {call.function} (not a tested function)"
                if written
                else f"Calculation {call.function}"
            )
            if outcome.ok and calc is not None:
                how = "sandboxed" if calc.sandboxed else "in-process tested function"
                summary = (
                    f"{what} ({how}) for: {purpose}. Inputs {_compact(calc.inputs)}; "
                    f"outputs {_compact(calc.outputs or {})}."
                )
                if written and call.code:
                    summary += f" Code: {_compact(call.code, 800)}"
                verification = Verification(
                    method=VerificationMethod.SANDBOX,
                    check_ref=calc.ref,
                    scope=(
                        f"model-written code {call.function} (untested) on the inputs listed"
                        if written
                        else f"{call.function} on the inputs listed in this evidence"
                    ),
                )
                sources.append(
                    SourceRef(
                        kind=SourceKind.SANDBOX,
                        locator=calc.ref,
                        title=f"{call.function} (model-written)" if written else call.function,
                        untrusted=written,
                    )
                )
            else:
                summary = f"{what} failed for: {purpose}. {call.error or 'no result'}"
        else:
            verb = "Listed" if call.kind is ToolKind.LIST else "Read"
            if outcome.ok and outcome.item is not None:
                item = outcome.item
                text = item_text(item)
                src = item.source
                sources.append(
                    src.model_copy(
                        update={
                            "excerpt": evidence_excerpt(item, text),
                            "content_hash": src.content_hash
                            or (content_hash(text) if text else None),
                        }
                    )
                )
                summary = (
                    f"{verb} {call.locator} with {call.connector} for: {purpose}. "
                    f"{len(text)} characters"
                    f"{' (truncated by the connector)' if item.truncated else ''}."
                )
                verification = Verification(
                    method=VerificationMethod.TOOL,
                    check_ref=call.ref,
                    scope=f"content of {call.locator} as read at {call.started_at.isoformat()}",
                )
            elif outcome.ok and outcome.items is not None:
                names = ", ".join(i.locator for i in outcome.items[:20])
                more = len(outcome.items) - 20
                summary = (
                    f"{verb} {call.locator} with {call.connector} for: {purpose}. "
                    f"{len(outcome.items)} items: {names}{f' and {more} more' if more > 0 else ''}."
                )
                sources.append(
                    SourceRef(
                        kind=SourceKind.MCP_TOOL
                        if (call.connector or "").startswith("mcp")
                        else SourceKind.FILE,
                        locator=call.locator or "?",
                        title=f"listing by {call.connector}",
                    )
                )
                verification = Verification(
                    method=VerificationMethod.TOOL,
                    check_ref=call.ref,
                    scope=f"listing of {call.locator}",
                )
            else:
                summary = f"Could not read {call.locator} for: {purpose}. {call.error}"
        return Evidence(
            id=Evidence.make_id(),
            target_id=target_id,
            snapshot_id=snapshot_id,
            summary=summary[:4000],
            status=EvidenceStatus.UNCHECKED if verification else EvidenceStatus.INSUFFICIENT,
            sources=sources,
            verification=verification,
        )


def evidence_excerpt(item: FetchedItem, text: str, limit: int = EXCERPT_CHARS) -> str | None:
    """What the review keeps of a fetched item to show the model and check numbers against.

    Led by the connector's own excerpt when it chose one rather than just cutting the content
    (the free-data sources put the latest values there). Then the content: structured data
    as compact JSON whose long lists keep both their first and last rows (see
    :func:`data_view`), other text from its start. Cutting pretty-printed JSON from the start
    showed a Mingstreet read's envelope and its oldest rows, never the latest ones.
    """
    own = item.source.excerpt
    chosen = own if own and not (text and text.startswith(own)) else None
    structured = item.data is not None and (
        item.text is None or item.media_type == "application/json"
    )
    if not text and not structured:
        return own
    lead = f"{chosen[: limit // 2].rstrip()}\n---\n" if chosen else ""
    body = data_view(item.data, limit - len(lead)) if structured else text
    return f"{lead}{body}"[:limit]


def data_view(data: object, limit: int) -> str:
    """``data`` as compact JSON in at most ``limit`` characters.

    When it does not fit, every long list keeps its first and last few items around a note
    of how many were left out (a series can run oldest-first or newest-first, so both ends
    stay), and long strings are shortened, with fewer items kept until it fits.
    """
    text = _dump(data)
    if len(text) <= limit:
        return text
    for keep in (8, 5, 3, 2, 1):
        text = _dump(_trim(data, keep))
        if len(text) <= limit:
            return text
    return text[:limit]


def _dump(value: object) -> str:
    return json.dumps(value, default=str, ensure_ascii=False, separators=(",", ":"))


def _trim(value: object, keep: int) -> object:
    if isinstance(value, dict):
        return {k: _trim(v, keep) for k, v in value.items()}
    if isinstance(value, list):
        if len(value) <= 2 * keep + 1:
            return [_trim(v, keep) for v in value]
        left_out = f"... {len(value) - 2 * keep} more ..."
        return [
            *(_trim(v, keep) for v in value[:keep]),
            left_out,
            *(_trim(v, keep) for v in value[-keep:]),
        ]
    if isinstance(value, str) and len(value) > 40 * keep:
        return value[: 40 * keep] + "..."
    return value


#: What a credential-shaped value in fetched content is replaced with.
REDACTED = "[redacted: looks like a credential]"


def redact_item(item: FetchedItem) -> FetchedItem:
    """``item`` with anything shaped like a key or token replaced, in its text, its data and
    its excerpt, so a key someone left in a file, a commit or a page never reaches the model
    provider or a question's figure. The citation's content hash stays that of the original.
    """

    def scrub(value: object) -> object:
        if isinstance(value, str):
            for pattern in SECRET_PATTERNS:
                value = pattern.sub(REDACTED, value)
            return value
        if isinstance(value, dict):
            return {scrub(k): scrub(v) for k, v in value.items()}
        if isinstance(value, list):
            return [scrub(v) for v in value]
        return value

    texts = [item.text or "", item.source.excerpt or "", item.source.title or ""]
    if item.data is not None:
        texts.append(json.dumps(item.data, default=str, ensure_ascii=False))
    if not any(looks_like_secret(t) for t in texts if t):
        return item
    source = item.source.model_copy(
        update={
            "excerpt": scrub(item.source.excerpt) if item.source.excerpt else None,
            "title": scrub(item.source.title) if item.source.title else None,
        }
    )
    return item.model_copy(
        update={
            "source": source,
            "text": scrub(item.text) if item.text is not None else None,
            "data": scrub(item.data) if item.data is not None else None,
        }
    )


def item_text(item: FetchedItem) -> str:
    """The text of a fetched item, or its structured data as JSON."""
    if item.text is not None:
        return item.text
    if item.data is not None:
        return json.dumps(item.data, default=str, ensure_ascii=False)
    return ""


def _compact(value: object, limit: int = 600) -> str:
    text = json.dumps(value, default=str, ensure_ascii=False, sort_keys=True)
    return text if len(text) <= limit else text[:limit] + "...}"


def calc_outputs(evidence: Iterable[Evidence], results: dict[str, CalcResult]) -> list[CalcResult]:
    """Calculation results cited by ``evidence`` (in order), looked up by ``calc:<id>``."""
    found: list[CalcResult] = []
    for ev in evidence:
        if ev.verification and ev.verification.method is VerificationMethod.SANDBOX:
            calc = results.get(ev.verification.check_ref)
            if calc is not None:
                found.append(calc)
    return found
