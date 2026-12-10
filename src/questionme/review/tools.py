"""The review's read-only toolbox: connectors and tested calculations, metered and logged.

Components never touch a connector or the sandbox directly; they go through a
:class:`ToolBox`, which

* refuses any connector that exposes a write-like method (rule 4: read-only to every target);
* charges every call to the review's :class:`~questionme.review.budget.BudgetMeter`, except a
  repeat of a read it already made, which hands back the copy in hand (logged as reused),
  and a repeat of a read that already failed, which fails at once without trying it again;
* runs tested calculation functions and, when the sandbox can run it under OS isolation,
  short calculations the review writes itself (roadmap step 6), whose numbers are labelled
  "computed ad hoc" everywhere (:mod:`questionme.review.adhoc`);
* logs every call (:attr:`ToolBox.calls`) for the transparency view; and
* turns results into :class:`~questionme.schemas.Evidence` whose verification cites the call
  that produced it, so a hypothesis can only be settled by something a tool actually did.
"""

from __future__ import annotations

import asyncio
import itertools
import json
import logging
import re
import time
from collections.abc import Callable, Collection, Iterable, Sequence
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from pydantic import AwareDatetime, Field

from questionme.config.secrets import SECRET_PATTERNS, looks_like_secret
from questionme.connectors import mingstreet
from questionme.connectors.base import (
    Connector,
    FetchedItem,
    ItemRef,
    write_like_methods,
)
from questionme.connectors.health import (
    AlreadyFailedError,
    SourceDownError,
    classify_error,
    down_key,
)
from questionme.connectors.mcp_client import (
    McpToolError,
    compact_arguments,
    mcp_locator,
    parse_mcp_locator,
)
from questionme.review.adhoc import EVIDENCE_PREFIXES, SOURCE_SUFFIXES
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
    SourceIssue,
    SourceKind,
    SourceRef,
    Target,
    Verification,
    VerificationMethod,
    content_hash,
    new_id,
    utcnow,
)

if TYPE_CHECKING:
    from questionme.connectors.snapshots import BlobStore

log = logging.getLogger(__name__)

#: How an evidence summary of a calculation the review's own code made begins.
AD_HOC_PREFIX = EVIDENCE_PREFIXES[0]

#: Entries of a listing the review log keeps, so a replay can list what the review listed.
LISTED_KEPT = 200

#: Characters of fetched text kept as a source excerpt on evidence.
EXCERPT_CHARS = 1500

#: How the built-in connectors' locators look, shown with each connector in the tool list and
#: when a locator cannot be read, so a plan writes one that works (a review once asked to
#: list plain "edgar"). The examples without ``<...>`` are real locators: a test checks that
#: each one parses.
LOCATOR_FORMS: dict[str, tuple[str, ...]] = {
    "files": ("file:<absolute path>",),
    "git": ("git:<repo path>@<revision>:<file path>",),
    "github": ("github:<owner>/<repo>@<ref>:<path>", "github:<owner>/<repo>/pull/<number>"),
    "web": ("https://<page on an allowed domain>",),
    "edgar": (
        "edgar:submissions/AAPL",
        "edgar:facts/AAPL?concepts=Revenues",
        "edgar:concept/AAPL/us-gaap/Revenues",
    ),
    "fred": ("fred:DGS10", "fred:GDP@2024-04-25"),
    "treasury": ("treasury:yield_curve/2024",),
    "bls": ("bls:CUUR0000SA0",),
    "bea": ("bea:NIPA?TableName=T10101&Frequency=Q&Year=2024",),
    "cftc": ("cftc:tff_futures?market=nasdaq",),
    "finra": ("finra:regsho/daily?symbol=AAPL&start=2024-01-01&end=2024-03-31",),
    "fedreg": ("fedreg:search?term=short+sale", "fedreg:doc/2024-12345"),
}

#: Characters of an MCP server's tool arguments shown in the tool list, at most (a server with
#: many tools is cut; a call with a wrong argument is told that tool's real ones).
TOOL_ARGUMENTS_CHARS = 4000

#: Seconds to wait before one read may try a source again after it dropped (it could not be
#: reached, timed out, limited requests or answered a server error), for its first and second
#: drop in a review. A third drop keeps it out for the rest of the review. On 2026-12-09
#: Mingstreet stopped answering for 18 seconds and every later Mingstreet read of that
#: review was skipped. A key or sign-in it refused is never tried again.
RECHECK_AFTER_SECONDS: tuple[float, ...] = (15.0, 60.0)

#: Locator schemes of records QuestionMe keeps itself: no connector reads them.
OWN_RECORD_SCHEMES = frozenset({"decision", "trade", "trades", "trade-source", "user"})

#: A Mingstreet target's name, shown in the plan prompt beside the reads it stands for.
_MINGSTREET_NAME = (
    "mingstreet:<kind>/<key> is a target's name: fetching it reads the target's main read, "
    "and listing it gives every read it stands for"
)


def tool_schemas(connector: Connector) -> dict[str, dict[str, object]]:
    """An MCP connector's allowed tools with their input schemas, once a session has listed
    them; empty for any other connector. Looks through the guards wrapped around it."""
    layer: object | None = connector
    for _ in range(10):
        if layer is None:
            break
        found = getattr(layer, "tool_schemas", None)
        if isinstance(found, dict):
            return found
        layer = getattr(layer, "_inner", None)
    return {}


#: Reads a target that no connector reads may name (``Target.attributes["reads"]``).
MAX_TARGET_READS = 8


def target_reads(target: Target) -> list[str]:
    """What a review reads for a target no connector reads itself (a decision QuestionMe
    recorded): the locators or Mingstreet names in its ``reads`` attribute."""
    raw = target.attributes.get("reads")
    if not isinstance(raw, list):
        return []
    out = [str(x).strip()[:2000] for x in raw if isinstance(x, str) and x.strip()]
    return list(dict.fromkeys(out))[:MAX_TARGET_READS]


def locator_forms(connector_name: str) -> tuple[str, ...]:
    """Example locators for a connector, by its name (an MCP server's are its tool calls)."""
    if connector_name.startswith("mcp:"):
        return (f"{connector_name}/<tool>?<argument>=<value>",)
    return LOCATOR_FORMS.get(connector_name, ())


def _same_read(locator: str) -> str:
    """One spelling per read, so a repeat is known: MCP arguments in a fixed order."""
    if locator.startswith("mcp:"):
        try:
            loc = parse_mcp_locator(locator)
        except Exception:  # not one the client can parse; the connector will say why
            return locator
        return mcp_locator(loc.server, loc.tool, loc.arguments)
    return locator


class ToolKind(StrEnum):
    LIST = "list"
    FETCH = "fetch"
    CALC = "calc"
    CODE = "code"
    """A calculation the review wrote itself (computed ad hoc), run only in the OS-isolated
    sandbox."""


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
    input_refs: list[str] = Field(default_factory=list)
    """Inputs read by code from data this review fetched or computed (where each came
    from); ``inputs`` keeps the references as the model wrote them."""
    focus: list[str] = Field(default_factory=list)
    """For a fetch: the parts of the item the investigation asked to keep."""
    content_hash: str | None = None
    """For a fetch: the hash of what was read, which with ``locator`` names its saved copy
    (see ``questionme replay``)."""
    listed: list[ItemRef] | None = None
    """For a listing: what it returned (up to :data:`LISTED_KEPT`), so a replay lists the
    same items."""
    ok: bool = False
    error: str | None = None
    started_at: AwareDatetime = Field(default_factory=utcnow)
    duration_ms: int = 0
    calc_ref: str | None = None
    reused: str | None = None
    """For a fetch or listing this review had already made: the ref of that earlier call,
    whose copy was handed back. Nothing was read again and nothing was charged."""
    failed_before: str | None = None
    """For a fetch or listing that already failed in this review: the ref of that failed
    call. It was not tried again and nothing was charged (a review once asked for the same
    unreadable record about 50 times, paying for a plan around each)."""
    asked_as: str | None = None
    """When the plan named a Mingstreet target (``mingstreet:position/AMD``) instead of a
    read: that name. ``locator`` is then the read it stands for. Also the read Mingstreet
    answered with ``USE_TOOL``, when this call is the read with the tool it named."""
    redirected_to: str | None = None
    """For a read Mingstreet answered with ``USE_TOOL`` (the page has a tool of its own):
    the ref of the read QuestionMe made with that tool instead."""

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
        copies: BlobStore | None = None,
        clock: Callable[[], float] = time.monotonic,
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
        self.copies = copies
        """Where a copy of each item read is kept (in the data folder), so the review can be
        replayed on exactly what it saw; ``None`` keeps no copies."""
        self.calls: list[ToolCall] = []
        self.calc_results: dict[str, CalcResult] = {}
        """Successful calculations by ``calc:<run id>``: the only source of figures."""
        self.fetched: dict[str, FetchedItem] = {}
        """Successful fetches by ``tool:<call id>``: data a question's presentation may show."""
        self.untrusted_texts: list[str] = []
        """Every fetched text, kept so quality gates can spot copied (possibly injected) text."""
        self._reads: dict[str, ToolCall] = {}
        """Locator -> the first successful fetch of it: a repeat hands back that copy."""
        self._listings: dict[str, tuple[ToolCall, list[ItemRef], int]] = {}
        """Locator -> the first successful listing of it, with the limit it was listed to."""
        self._failed_reads: dict[tuple[ToolKind, str], ToolCall] = {}
        """(fetch or list, locator) -> the first call that failed on it: a repeat fails at
        once with the same error instead of being tried again."""
        self.failures: dict[str, BaseException] = {}
        """Failed reads and listings by ``tool:<call id>``: what the connector raised, so the
        source check can tell a source that is down from a locator that was wrong."""
        self.down: dict[str, str] = {}
        """Source (a connector's name; one website, ``web:<host>``, for the web reader) ->
        why it failed as a whole (it cannot be reached, it refused the key or sign-in, its
        key is not stored). Later reads from it in this review are not tried again: each
        would wait and fail the same way, until it may be tried again (see ``_recheck_at``)."""
        self._clock = clock
        self._recheck_at: dict[str, float] = {}
        """Source in ``down`` that dropped (rather than refusing a key) -> when one read may
        try it again. A source in ``down`` without one stays out for the rest of the review."""
        self._drops: dict[str, int] = {}
        """Source -> how many times it dropped in this review."""
        self._dropped_calls: dict[str, str] = {}
        """``tool:<call id>`` of a read that failed, or was not tried, while its source was
        dropped -> that source."""
        self._dropped_reads: set[tuple[ToolKind, str]] = set()
        """Reads that failed only because their source dropped: tried once more when it is
        back, and only once (a second failure is a failure like any other)."""
        self.recovered: dict[str, str] = {}
        """Source -> why it had dropped, for a source that dropped and then read fine again."""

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
            forms = locator_forms(connector.name)
            if forms:
                description += " Locators look like: " + ", ".join(forms) + "."
            if connector.name == f"mcp:{mingstreet.SERVER_NAME}":
                description += f" {_MINGSTREET_NAME}."
            schemas = tool_schemas(connector)
            if schemas:
                listed = "; ".join(
                    f"{name}({compact_arguments(schemas[name])})" for name in sorted(schemas)
                )
                if len(listed) > TOOL_ARGUMENTS_CHARS:
                    listed = listed[:TOOL_ARGUMENTS_CHARS].rsplit("; ", 1)[0] + "; ..."
                description += (
                    " Its tools and their arguments (use these names; * = required, "
                    f"[] = a list): {listed}."
                )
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
                        "inputs is the JSON you pass, and a reference in it arrives as the "
                        "values at its path, with the key names the read's outline shows "
                        "(use those; if a key is missing, the error lists the inputs' real "
                        "keys). May import math, statistics, numpy, "
                        "scipy, pandas and statsmodels; no files, network or other modules, "
                        "and no reading the clock (pass dates in inputs). Random draws are "
                        "seeded. Runs isolated; its numbers are untested and labelled "
                        "computed ad hoc."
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

    def _unreadable(self, locator: str) -> str:
        """Why ``locator`` cannot be read, with the forms that can, so the next plan fixes it."""
        forms = [f for c in self.connectors for f in locator_forms(c.name)]
        if any(c.name == f"mcp:{mingstreet.SERVER_NAME}" for c in self.connectors):
            forms.append("mingstreet:<kind>/<key> (a target's name)")
        text = "no connector can read this locator (or it is outside the allowlist)"
        if locator.split(":", 1)[0] in OWN_RECORD_SCHEMES:
            text = (
                "this is a record QuestionMe keeps itself (a decision or trade it recorded), "
                "not something a connector reads: what it says is already in this review as "
                "the target's stated plan and facts. Read the sources it is about instead"
            )
        elif locator.startswith(mingstreet.TARGET_SCHEME):
            text += (
                "; a Mingstreet target's name is mingstreet:<kind>/<key> with kind feature, "
                "engine, top_pick, stock or position"
            )
        if forms:
            text += ". Readable here: " + ", ".join(dict.fromkeys(forms))
        return text[:2000]

    def _target_name(self, locator: str) -> mingstreet.MingstreetTarget | None:
        """The Mingstreet target ``locator`` names, if it is one: no connector reads a name,
        so the toolbox reads what it stands for."""
        if not locator.startswith(mingstreet.TARGET_SCHEME):
            return None
        try:
            return mingstreet.parse_target(locator)
        except ValueError:
            return None

    async def list_items(self, locator: str, *, limit: int = 100) -> ToolOutcome:
        target = self._target_name(locator)
        if target is not None:
            return self._list_target(locator, target)
        key = _same_read(locator)
        earlier = self._listings.get(key)
        # A listing made to a larger limit, or one that came back shorter than its limit
        # (so it is complete), answers this one too.
        if earlier is not None and (earlier[2] >= limit or len(earlier[1]) < earlier[2]):
            first, items, _ = earlier
            call = ToolCall(
                kind=ToolKind.LIST,
                locator=locator,
                connector=first.connector,
                listed=list(items[: min(limit, LISTED_KEPT)]),
                ok=True,
                reused=first.ref,
            )
            self.calls.append(call)
            return ToolOutcome(call=call, items=list(items[:limit]))
        call = ToolCall(kind=ToolKind.LIST, locator=locator)
        if (failed := self._failed_reads.get((ToolKind.LIST, key))) is not None:
            return self._failed_again(call, failed)
        connector = self.connector_for(locator)
        if connector is not None and self._held_out(connector.name, locator):
            return self._not_tried(call, connector.name)
        self._charge()
        started = time.monotonic()
        result = ToolOutcome(call=call)
        dropped = False
        if connector is None:
            call.error = self._unreadable(locator)
        else:
            call.connector = connector.name
            try:
                result.items = await connector.list_items(locator, limit=limit)
                call.listed = list(result.items[:LISTED_KEPT])
                call.ok = True
                self._listings[key] = (call, list(result.items), limit)
                self._read_ok(connector.name, locator)
            except Exception as exc:  # one broken call must not fail the whole review
                call.error = f"{type(exc).__name__}: {exc}"
                dropped = self._failed(call, connector.name, exc)
        if not call.ok:
            self._keep_failure((ToolKind.LIST, key), call, dropped=dropped)
        call.duration_ms = int((time.monotonic() - started) * 1000)
        self.calls.append(call)
        return result

    def _failed(self, call: ToolCall, connector: str, exc: BaseException) -> bool:
        """Keep what a read raised. A source that failed as a whole is not called again: for
        the rest of the review when it refused the key or sign-in, and until a short wait has
        passed when it dropped (see :data:`RECHECK_AFTER_SECONDS`). True when it dropped."""
        self.failures[call.ref] = exc
        failure = classify_error(exc, connector=connector)
        if failure is None or not failure.whole_source:
            if isinstance(exc, McpToolError):
                # The server answered (with an error about this read): it is reachable.
                self._read_ok(connector, call.locator or "")
            return False
        key = down_key(connector, call.locator or "")
        if failure.issue is not SourceIssue.UNREADABLE:
            if key in self._recheck_at or key not in self.down:
                self.down[key] = failure.reason  # a refused key outranks an earlier drop
            self._recheck_at.pop(key, None)
            return False
        drops = self._drops[key] = self._drops.get(key, 0) + 1
        self.down.setdefault(key, failure.reason)
        self.recovered.pop(key, None)
        if drops <= len(RECHECK_AFTER_SECONDS):
            self._recheck_at[key] = self._clock() + RECHECK_AFTER_SECONDS[drops - 1]
        else:
            self._recheck_at.pop(key, None)
            log.info("%s dropped %d times in this review; not tried again", key, drops)
        self._dropped_calls[call.ref] = key
        return True

    def _held_out(self, connector: str, locator: str) -> bool:
        """True while ``locator``'s source is down: for good after a refused key, or until
        its wait has passed after a drop (then one read tries it again)."""
        key = down_key(connector, locator)
        if key not in self.down:
            return False
        at = self._recheck_at.get(key)
        return at is None or self._clock() < at

    def _read_ok(self, connector: str, locator: str) -> None:
        """A read worked: a source that had dropped is back."""
        key = down_key(connector, locator)
        if key in self.down and key in self._recheck_at:
            self.recovered[key] = self.down.pop(key)
            del self._recheck_at[key]
            log.info("%s answers again", key)

    def _keep_failure(self, read: tuple[ToolKind, str], call: ToolCall, *, dropped: bool) -> None:
        """Remember a failed read so a repeat fails at once, except a first failure caused
        only by its source dropping: that read is tried once more when the source is back."""
        if dropped and read not in self._dropped_reads:
            self._dropped_reads.add(read)
            return
        self._failed_reads.setdefault(read, call)

    def brief_drop(self, call: ToolCall) -> bool:
        """True when ``call`` failed, or was not tried, only because its source dropped for a
        while, and the source read fine again afterwards (and is not down now)."""
        key = self._dropped_calls.get(call.ref)
        return key is not None and key in self.recovered and key not in self.down

    def _failed_again(self, call: ToolCall, first: ToolCall) -> ToolOutcome:
        """A read this review already tried, and that failed: it fails again at once, with
        the first error, uncharged. Asking again cannot change the answer within one review
        (a source that is down is already not tried again; see :meth:`_not_tried`)."""
        call.connector = first.connector
        call.failed_before = first.ref
        first_error = first.error or "no result"
        call.error = (
            f"not tried again: this exact read already failed in this review ({first_error}). "
            "Do not plan it again; read something else or say why it cannot be investigated"
        )[:2000]
        self.failures[call.ref] = AlreadyFailedError(
            first.ref, first_error, self.failures.get(first.ref)
        )
        self.calls.append(call)
        return ToolOutcome(call=call)

    def failed_reads(self) -> list[tuple[str, str]]:
        """(locator, error) for every read that failed in this review, first failure only:
        shown to the plans, so none asks for one of them again."""
        out: list[tuple[str, str]] = []
        for call in self._failed_reads.values():
            if call.locator:
                out.append((call.locator, call.error or "no result"))
        return out

    def _not_tried(self, call: ToolCall, connector: str) -> ToolOutcome:
        """A read from a source that already failed as a whole in this review: refused at
        once, not charged (nothing was read)."""
        key = down_key(connector, call.locator or "")
        exc = SourceDownError(key, self.down[key])
        if key in self._recheck_at:
            self._dropped_calls[call.ref] = key
        call.connector = connector
        call.error = str(exc)
        self.failures[call.ref] = exc
        self.calls.append(call)
        return ToolOutcome(call=call)

    def _list_target(self, locator: str, target: mingstreet.MingstreetTarget) -> ToolOutcome:
        """Listing a Mingstreet target's name gives the reads it stands for. Nothing is read,
        so nothing is charged."""
        reads = mingstreet.target_reads(target)
        call = ToolCall(kind=ToolKind.LIST, locator=locator)
        # Any of its reads will do: a user may have left some Mingstreet tools out.
        connector = next((c for r in reads if (c := self.connector_for(r)) is not None), None)
        if connector is None:
            call.error = (
                "no connector can make the reads this target stands for: Mingstreet is not "
                f"set up, or none of these tools is allowed. {self._unreadable(reads[0])}"
            )[:2000]
            self.calls.append(call)
            return ToolOutcome(call=call)
        items = [ItemRef(locator=r, title=f"part of {target.locator}") for r in reads]
        call.connector = connector.name
        call.listed = items
        call.ok = True
        self.calls.append(call)
        return ToolOutcome(call=call, items=items)

    async def fetch(
        self, locator: str, *, focus: Sequence[str] = (), _instead_of: str | None = None
    ) -> ToolOutcome:
        """Read one item. ``focus``: paths into it (``data.results.rows[0]``) whose parts the
        evidence keeps, instead of the start of the item, when the item is too large to
        show whole.

        A Mingstreet target's name (``mingstreet:position/AMD``) reads its main read. A
        locator this review already read hands back that copy, so every part of the review
        sees the same data and a repeat costs nothing."""
        kept_focus = [str(p)[:300] for p in focus][:MAX_LOGGED_FOCUS]
        asked_as: str | None = _instead_of
        target = self._target_name(locator)
        if target is not None:
            asked_as, locator = locator, mingstreet.target_read(target)
        earlier = self._reads.get(_same_read(locator))
        if earlier is not None:
            item = self.fetched[earlier.ref]
            call = ToolCall(
                kind=ToolKind.FETCH,
                locator=locator,
                asked_as=asked_as,
                connector=earlier.connector,
                focus=kept_focus,
                content_hash=earlier.content_hash,
                ok=True,
                reused=earlier.ref,
            )
            self.fetched[call.ref] = item
            self.calls.append(call)
            return ToolOutcome(call=call, item=item)
        call = ToolCall(kind=ToolKind.FETCH, locator=locator, asked_as=asked_as, focus=kept_focus)
        if (failed := self._failed_reads.get((ToolKind.FETCH, _same_read(locator)))) is not None:
            return self._failed_again(call, failed)
        connector = self.connector_for(locator)
        if connector is not None and self._held_out(connector.name, locator):
            return self._not_tried(call, connector.name)
        self._charge()
        started = time.monotonic()
        result = ToolOutcome(call=call)
        dropped = False
        if connector is None:
            call.error = (
                f"no connector can read {locator}, the read {asked_as} stands for: Mingstreet "
                "is not set up, or this tool is not allowed. List the name for its other reads"
                if asked_as
                else self._unreadable(locator)
            )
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
                text = item_text(item)
                if item.source.content_hash is None:
                    item = item.model_copy(
                        update={
                            "source": item.source.model_copy(
                                update={"content_hash": content_hash(text)}
                            )
                        }
                    )
                call.content_hash = item.source.content_hash
                result.item = item
                call.ok = True
                self.fetched[call.ref] = item
                self._reads[_same_read(locator)] = call
                if text:
                    self.untrusted_texts.append(text)
                self._keep_copy(locator, item)
                self._read_ok(connector.name, locator)
            except Exception as exc:  # one broken call must not fail the whole review
                call.error = f"{type(exc).__name__}: {exc}"
                dropped = self._failed(call, connector.name, exc)
        call.duration_ms = int((time.monotonic() - started) * 1000)
        self.calls.append(call)
        if not call.ok and connector is not None and _instead_of is None:
            instead = await self._read_named_tool(connector, call, kept_focus)
            if instead is not None:
                return instead
        if not call.ok:
            self._keep_failure((ToolKind.FETCH, _same_read(locator)), call, dropped=dropped)
        return result

    async def _read_named_tool(
        self, connector: Connector, call: ToolCall, focus: Sequence[str]
    ) -> ToolOutcome | None:
        """Mingstreet answered ``call`` with ``USE_TOOL`` (the page has a tool of its own) and
        named a read tool: read it with that tool, once, instead of leaving the review to
        plan around the error (each plan pays a model call; 3 such reads on 2026-12-09)."""
        if connector.name != f"mcp:{mingstreet.SERVER_NAME}" or not call.locator:
            return None
        tool = mingstreet.named_tool(self.failures.get(call.ref))
        if tool is None or tool not in getattr(connector, "allowed_tools", ()):
            return None
        schemas = getattr(connector, "tool_schemas", None) or {}
        instead = mingstreet.redirected_read(call.locator, tool, schemas.get(tool))
        if instead is None:
            call.error = (
                f"{call.error} Mingstreet reads this with {tool}: plan a {tool} read instead"
            )[:2000]
            return None
        outcome = await self.fetch(instead, focus=focus, _instead_of=call.locator)
        call.redirected_to = outcome.call.ref
        call.error = (
            f"{call.error} Mingstreet reads this with {tool}; QuestionMe read {instead} "
            f"instead ({outcome.call.ref}{'' if outcome.call.ok else ', which failed too'})"
        )[:2000]
        if not outcome.call.ok:
            return None
        # A repeat of the first read hands back this copy.
        self._reads[_same_read(call.locator)] = outcome.call
        return outcome

    def _keep_copy(self, locator: str, item: FetchedItem) -> None:
        """Save what was read (secrets already removed). A copy that cannot be written only
        makes this review impossible to replay exactly; the review goes on."""
        if self.copies is None:
            return
        try:
            self.copies.put(item, locator=locator)
        except (OSError, ValueError) as exc:
            log.warning("could not keep a copy of %s: %s", locator, exc)

    # -- data the review read, as calculation inputs ------------------------------------

    def ref_for(self, name: str, evidence: Sequence[Evidence] = ()) -> str:
        """The ``tool:``/``calc:`` ref for ``name``: a ref itself, an evidence id that cites
        one, or a locator this review fetched (its latest successful read)."""
        name = name.strip()
        if name in self.fetched or name in self.calc_results:
            return name
        if name.startswith("evd_"):
            for ev in evidence:
                if ev.id == name and ev.verification is not None:
                    return ev.verification.check_ref
            raise InputRefError(f"evidence {name} cites no read or calculation of this review")
        for call in reversed(self.calls):
            if call.ok and call.kind is ToolKind.FETCH and name in (call.locator, call.asked_as):
                return call.ref
        raise InputRefError(
            f"{name!r} is not something this review read or computed; fetch it first, then "
            "name its locator, its tool: ref or the evidence id"
        )

    def resolve_inputs(
        self, inputs: dict[str, JSONValue], evidence: Sequence[Evidence] = ()
    ) -> tuple[dict[str, JSONValue], list[str]]:
        """``inputs`` with every data reference replaced by the values it names.

        A reference is an object ``{"from": <locator, tool:/calc: ref or evidence id>,
        "path": <path into it>, "as": "values"|"returns"|"log_returns"|"diff"}``. Code reads
        the values from the full item or result (never from an excerpt or a model's copy),
        so a calculation on the target's own data rests on what the tools returned. Returns
        the resolved inputs and a note per reference for the evidence summary.
        """
        from questionme.present.data import PresentationError, select

        notes: list[str] = []

        def resolve(value: JSONValue, where: str) -> JSONValue:
            if isinstance(value, dict) and "from" in value and "path" in value:
                extra = set(value) - {"from", "path", "as"}
                if extra:
                    raise InputRefError(f"{where}: unknown keys {sorted(extra)} in a reference")
                ref = self.ref_for(str(value["from"]), evidence)
                how = str(value.get("as") or "values")
                if how not in INPUT_TRANSFORMS:
                    raise InputRefError(f'{where}: "as" must be one of {INPUT_TRANSFORMS}')
                if ref in self.calc_results:
                    calc = self.calc_results[ref]
                    root: object = {"inputs": calc.inputs, "outputs": calc.outputs or {}}
                else:
                    root = focus_root(self.fetched[ref])
                try:
                    found = select(root, str(value["path"]))
                except PresentationError as exc:
                    raise InputRefError(f"{where}: {exc}") from exc
                out = _transform(found, how)
                size = f"{len(out)} values" if isinstance(out, list) else "1 value"
                shown = "" if how == "values" else f" as {how}"
                notes.append(f"{where} = {ref} {value['path']}{shown} ({size})")
                return json.loads(json.dumps(out, default=str))
            if isinstance(value, dict):
                return {k: resolve(v, f"{where}.{k}" if where else k) for k, v in value.items()}
            if isinstance(value, list):
                return [resolve(v, f"{where}[{i}]") for i, v in enumerate(value)]
            return value

        resolved = resolve(inputs, "")
        assert isinstance(resolved, dict)
        return resolved, notes

    async def calc(
        self,
        function: str,
        inputs: dict[str, JSONValue],
        *,
        evidence: Sequence[Evidence] = (),
    ) -> ToolOutcome:
        """Run a tested calculation (in the sandbox when one is configured). Inputs may name
        data the review read (see :meth:`resolve_inputs`)."""
        self._charge()
        call = ToolCall(kind=ToolKind.CALC, function=function, inputs=inputs)
        started = time.monotonic()
        result = ToolOutcome(call=call)
        try:
            inputs, call.input_refs = self.resolve_inputs(inputs, evidence)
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

    async def calc_code(
        self,
        code: str,
        inputs: dict[str, JSONValue],
        *,
        evidence: Sequence[Evidence] = (),
    ) -> ToolOutcome:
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
                    "calculations computed ad hoc are off (they need sandbox.model_code and "
                    "the OS-isolated sandbox)"
                )
            check = model_code_mod.check_code(code)
            if not check.ok:
                raise ValueError(check.error)
            inputs, call.input_refs = self.resolve_inputs(inputs, evidence)
            request = CalcRequest(
                function=name, inputs=inputs, origin=CodeOrigin.MODEL_WRITTEN, code=code
            )
            calc = await asyncio.to_thread(self.sandbox.run, request)
            if calc.origin is not CodeOrigin.MODEL_WRITTEN or not calc.sandboxed:
                raise RuntimeError("the sandbox did not run the code as model-written")
            result.calc = calc
            call.ok = calc.ok
            # Code that looked up a key or an item its inputs do not have is told what they
            # hold, so the next try uses the real names.
            call.error = (
                calc.error + input_keys_hint(calc.error, inputs) if calc.error else calc.error
            )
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

    def _read_at(self, call: ToolCall) -> datetime:
        """When what ``call`` returned was read: a reused copy's first read."""
        if call.reused:
            for earlier in self.calls:
                if earlier.ref == call.reused:
                    return earlier.started_at
        return call.started_at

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
        # The summaries add their own full stop after it ("for: <purpose>. 5085 characters").
        purpose = " ".join(purpose.split())[:300].rstrip(" .") or "investigation"
        if call.kind in (ToolKind.CALC, ToolKind.CODE):
            calc = outcome.calc
            written = call.kind is ToolKind.CODE
            what = (
                f"{AD_HOC_PREFIX} code this review wrote, {call.function}"
                if written
                else f"Calculation {call.function}"
            )
            if outcome.ok and calc is not None:
                how = (
                    "sandboxed, not a tested function"
                    if written
                    else "sandboxed"
                    if calc.sandboxed
                    else "in-process tested function"
                )
                summary = (
                    f"{what} ({how}) for: {purpose}. Inputs {_compact(calc.inputs)}; "
                    f"outputs {_compact(calc.outputs or {})}."
                )
                if call.input_refs:
                    summary += " Inputs read by code from this review's data: " + "; ".join(
                        call.input_refs
                    )
                    summary += "."
                if written and call.code:
                    summary += f" Code: {_compact(call.code, 800)}"
                verification = Verification(
                    method=VerificationMethod.SANDBOX,
                    check_ref=calc.ref,
                    scope=(
                        f"code this review wrote, {call.function}, computed ad hoc (untested) "
                        "on the inputs listed"
                        if written
                        else f"{call.function} on the inputs listed in this evidence"
                    ),
                )
                sources.append(
                    SourceRef(
                        kind=SourceKind.SANDBOX,
                        locator=calc.ref,
                        title=f"{call.function}{SOURCE_SUFFIXES[0]}" if written else call.function,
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
                excerpt = (
                    focus_view(item, call.focus) if call.focus else evidence_excerpt(item, text)
                )
                sources.append(
                    src.model_copy(
                        update={
                            "excerpt": excerpt,
                            "content_hash": src.content_hash
                            or (content_hash(text) if text else None),
                        }
                    )
                )
                asked = f" (the plan asked for {call.asked_as})" if call.asked_as else ""
                read_at = self._read_at(call)
                summary = (
                    f"{verb} {call.locator}{asked} with {call.connector} for: {purpose}. "
                    f"{len(text)} characters"
                    f"{' (truncated by the connector)' if item.truncated else ''}."
                )
                if call.reused:
                    summary += (
                        f" The copy this review read at {read_at.isoformat()}, handed back "
                        "instead of reading it again."
                    )
                if call.focus:
                    kept, rest = call.focus[:MAX_FOCUS], call.focus[MAX_FOCUS:]
                    summary += " Kept the parts at: " + ", ".join(kept) + "."
                    if rest:
                        # Said, not silently dropped: the replay lost a seventh path unseen.
                        summary += (
                            f" Not kept (at most {MAX_FOCUS} parts a read; fetch again for "
                            "them): " + ", ".join(rest) + "."
                        )
                verification = Verification(
                    method=VerificationMethod.TOOL,
                    check_ref=call.ref,
                    scope=f"content of {call.locator} as read at {read_at.isoformat()}",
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
    stay), and long strings are shortened, with fewer items kept until it fits. When even
    that is too long (a wide record: many fields, nested deep), the deepest objects and lists
    are folded into a note of what they hold (``"{6 keys: v, fc, vol, ...}"``), level by
    level, so every part of the record stays visible and can be read with a focused read,
    instead of the record being cut off part-way with no sign of what followed.
    """
    text = _dump(data)
    if len(text) <= limit:
        return text
    for keep in (8, 5, 3, 2, 1):
        text = _dump(_trim(data, keep))
        if len(text) <= limit:
            return text
    trimmed = _trim(data, 1)
    for depth in range(_depth(trimmed) - 1, 0, -1):
        folded = _pinned_out(_folded_at(trimmed, depth))
        text = _dump(_fold(trimmed, folded))
        if len(text) <= limit:
            return _dump(_fold(trimmed, _unfold(trimmed, folded, limit)))
    if isinstance(trimmed, dict):
        # Too many fields to list even folded: the first ones that fit, then the names of
        # the rest, so a focused read can still name them.
        fitted = _fit_keys(_fold(trimmed, _pinned_out(_folded_at(trimmed, 1))), limit)
        if fitted is not None:
            return fitted
    return text[:limit]


#: Top-level fields a reader must always see: when the data is from and the source's own
#: warnings (a stale source, cut lists). They are never folded, and they come first when
#: fields have to be left out.
PINNED_KEYS = ("as_of", "warnings", "limitations", "errors")


def _pinned_out(folded: set[Path]) -> set[Path]:
    return {path for path in folded if not (len(path) == 1 and path[0] in PINNED_KEYS)}


def _fit_keys(record: object, limit: int) -> str | None:
    assert isinstance(record, dict)
    keys = sorted(record, key=lambda k: 0 if k in PINNED_KEYS else 1)

    def note(rest: list[str]) -> str:
        names = ", ".join(str(k)[:40] for k in rest[:16])
        return f"{len(rest)} more keys: {names}{', ...' if len(rest) > 16 else ''}"

    kept: dict[str, object] = {}
    for i, key in enumerate(keys):
        trial = {**kept, key: record[key]}
        rest = keys[i + 1 :]
        if rest:
            trial["..."] = note(rest)
        if len(_dump(trial)) > limit:
            break
        kept[key] = record[key]
    rest = keys[len(kept) :]
    if rest:
        kept["..."] = note(rest)
    text = _dump(kept)
    return text if len(text) <= limit else None


Path = tuple[str | int, ...]


def _depth(value: object) -> int:
    if isinstance(value, dict):
        return 1 + max((_depth(v) for v in value.values()), default=0)
    if isinstance(value, list):
        return 1 + max((_depth(v) for v in value), default=0)
    return 0


def _children(value: object) -> list[tuple[str | int, object]]:
    if isinstance(value, dict):
        return list(value.items())
    if isinstance(value, list):
        return list(enumerate(value))
    return []


def _folded_at(value: object, depth: int, at: Path = ()) -> set[Path]:
    """Paths of the non-empty objects and lists found ``depth`` levels down."""
    if not isinstance(value, dict | list) or not value:
        return set()
    if depth <= 0:
        return {at}
    out: set[Path] = set()
    for key, child in _children(value):
        out |= _folded_at(child, depth - 1, (*at, key))
    return out


_MORE = re.compile(r"\.\.\. (\d+) more \.\.\.")


def _note(value: object) -> str:
    if isinstance(value, dict):
        keys = list(value)
        more = f", ... {len(keys) - 16} more" if len(keys) > 16 else ""
        return f"{{{len(keys)} keys: {', '.join(map(str, keys[:16]))}{more}}}"
    assert isinstance(value, list)
    # A list already shortened counts the items its "... N more ..." note stands for.
    n = sum(
        int(m.group(1)) if isinstance(v, str) and (m := _MORE.fullmatch(v)) else 1 for v in value
    )
    return f"[{n} items]"


def _fold(value: object, folded: set[Path], at: Path = ()) -> object:
    """``value`` with the objects and lists at ``folded`` replaced by a note of their keys
    or length."""
    if at in folded and isinstance(value, dict | list) and value:
        return _note(value)
    if isinstance(value, dict):
        return {k: _fold(v, folded, (*at, k)) for k, v in value.items()}
    if isinstance(value, list):
        return [_fold(v, folded, (*at, i)) for i, v in enumerate(value)]
    return value


def _get(value: object, path: Path) -> object:
    for key in path:
        value = value[key]  # type: ignore[index]
    return value


def _unfold(value: object, folded: set[Path], limit: int) -> set[Path]:
    """Open folded parts, smallest first, while the whole still fits in ``limit``: a short
    part (exits, a tape state) is shown in full, a large one stays a note.

    Compact JSON is the sum of its parts, so opening one part changes the length by that
    part's own growth; nothing else is dumped again. The whole only grows, so a part too
    big to open once never fits later."""
    folded = set(folded)
    size = len(_dump(_fold(value, folded)))
    full: dict[Path, int] = {}
    too_big: set[Path] = set()

    def full_size(path: Path) -> int:
        if path not in full:
            full[path] = len(_dump(_get(value, path)))
        return full[path]

    while True:
        for path in sorted(folded - too_big, key=lambda p: (full_size(p), repr(p))):
            node = _get(value, path)
            kids = {
                (k,) for k, child in _children(node) if isinstance(child, dict | list) and child
            }
            grow = len(_dump(_fold(node, kids))) - len(_dump(_note(node)))
            if size + grow <= limit:
                folded = (folded - {path}) | {(*path, *k) for k in kids}
                size += grow
                break
            too_big.add(path)
        else:
            return folded


#: Characters a focused read keeps (the parts of an item an investigation asked for).
FOCUS_CHARS = 3000
#: Parts of one read a focused fetch keeps (they share ``FOCUS_CHARS``).
MAX_FOCUS = 8
#: Focus paths a call records, so the ones past ``MAX_FOCUS`` can be named as not kept.
MAX_LOGGED_FOCUS = 16


def focus_root(item: FetchedItem) -> dict[str, object]:
    """What paths into a fetched item start from: ``data.`` (structured) or ``text``."""
    return {"data": item.data, "text": item.text}


def focus_view(item: FetchedItem, paths: Sequence[str], limit: int = FOCUS_CHARS) -> str:
    """The parts of ``item`` at ``paths`` (the first ``MAX_FOCUS``) as compact JSON, each
    under its path; a path that is not in the item says so (the rest still shows). Under
    ``[*]``, an item without the rest of the path shows null rather than hiding the others'
    values (a field only some list items carry)."""
    from questionme.present.data import PresentationError, select

    root = focus_root(item)
    parts: dict[str, object] = {}
    for path in paths[:MAX_FOCUS]:
        try:
            parts[path] = select(root, path, lenient=True)
        except PresentationError as exc:
            parts[path] = f"(not in the data: {exc})"
    return data_view(parts, limit)


def outline(value: object, limit: int = 1200) -> str:
    """The keys of ``value`` as a compact tree, without values: as deep as fits in
    ``limit``. A list shows its length and the outline of its first item. Used so a planner
    can name a path into what was read (``data.results.matches[0].value.pop``)."""

    def walk(v: object, depth: int) -> str:
        if isinstance(v, dict):
            if depth <= 0:
                return "{...}" if v else "{}"
            inner = ",".join(
                f"{k}{walk(x, depth - 1)}" if isinstance(x, dict | list) else str(k)
                for k, x in list(v.items())[:40]
            )
            more = f",...{len(v) - 40} more" if len(v) > 40 else ""
            return "{" + inner + more + "}"
        if isinstance(v, list):
            if not v:
                return "[0]"
            first = v[0]
            head = walk(first, depth - 1) if isinstance(first, dict | list) else ""
            return f"[{len(v)}]{head}"
        return ""

    best = walk(value, 1)
    for depth in range(2, 16):
        text = walk(value, depth)
        if len(text) > limit:
            break
        best = text
    return best[:limit]


#: Errors from model-written code that looked for something its inputs do not have.
_LOOKUP_ERROR = re.compile(r"\b(KeyError|IndexError|TypeError|AttributeError)\b")
_MISSING_KEY = re.compile(r"KeyError\b[^:]*: ['\"]([^'\"]{1,100})['\"]")


def input_keys_hint(error: str, inputs: object) -> str:
    """For model-written code that failed looking something up: what its ``inputs`` really
    hold (their outline: keys and list lengths, no values), and for a missing key whether it
    is anywhere in them and the names closest to it. Empty for other errors.

    The plan names the data it passes by reference and sees each read's outline, but it can
    still guess a key (``moves`` for a field called ``moves_pct``, or one folded out of the
    outline); the error is shown when the hypothesis is planned again, so the next try can
    use the real names."""
    import difflib

    if not _LOOKUP_ERROR.search(error):
        return ""
    keys: set[str] = set()

    def walk(value: object, depth: int) -> None:
        if depth > 12:
            return
        if isinstance(value, dict):
            for k, v in list(value.items())[:200]:
                keys.add(str(k))
                walk(v, depth + 1)
        elif isinstance(value, list) and value:
            walk(value[0], depth + 1)

    walk(inputs, 0)
    hint = ""
    missing = _MISSING_KEY.search(error)
    if missing and missing.group(1) not in keys:
        name = missing.group(1)
        close = difflib.get_close_matches(name, sorted(keys), n=3, cutoff=0.5)
        hint = f" No key {name!r} is anywhere in the inputs" + (
            f"; the closest: {', '.join(repr(c) for c in close)}." if close else "."
        )
    shape = outline(inputs, 900) or "{}"
    return f"{hint} The inputs compute was given: inputs{shape}"


class InputRefError(ValueError):
    """A calculation input names data the review does not have."""


#: Ways a referenced series can be turned into calculation inputs.
INPUT_TRANSFORMS = ("values", "returns", "log_returns", "diff")


def _transform(values: object, how: str) -> object:
    import math

    if how == "values":
        return values
    if not isinstance(values, list) or not all(
        isinstance(v, int | float) and not isinstance(v, bool) for v in values
    ):
        raise InputRefError(f'"as": "{how}" needs a list of numbers')
    nums = [float(v) for v in values]
    if how == "diff":
        return [b - a for a, b in itertools.pairwise(nums)]
    if any(v <= 0 for v in nums):
        raise InputRefError(f'"as": "{how}" needs positive values (prices)')
    if how == "returns":
        return [b / a - 1 for a, b in itertools.pairwise(nums)]
    return [math.log(b / a) for a, b in itertools.pairwise(nums)]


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
