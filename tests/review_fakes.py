"""Fakes for review-loop tests: a scripted model, a fake connector, packs and a calculation.

Generated data only; nothing here is real. The scripted provider stands in for W2's mock
provider: no network, no key, deterministic.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, ClassVar

from pydantic import BaseModel

from questionme.connectors.base import ConnectorInfo, FetchedItem, ItemRef
from questionme.models.base import ModelRequest, ModelResponse, Pricing, Usage
from questionme.packs.base import CheckOutcome, CheckResult
from questionme.sandbox.base import CalcRegistry
from questionme.schemas import (
    Domain,
    ExamResult,
    SourceKind,
    SourceRef,
    TargetKind,
)
from questionme.store import Store

EXACT_MODEL = "mock-1-20261203"

Handler = Callable[[ModelRequest], Mapping[str, Any]]


class ScriptedProvider:
    """A deterministic ModelProvider: each purpose maps to a handler returning JSON."""

    def __init__(self, handlers: Mapping[str, Handler] | None = None) -> None:
        self.handlers: dict[str, Handler] = dict(handlers or {})
        self.requests: list[ModelRequest] = []

    @property
    def name(self) -> str:
        return "mock"

    async def complete(self, request: ModelRequest) -> ModelResponse:
        self.requests.append(request)
        handler = self.handlers.get(request.purpose)
        out: Mapping[str, Any] = handler(request) if handler else DEFAULTS[request.purpose](request)
        text = json.dumps(out)
        return ModelResponse(
            provider="mock",
            model=EXACT_MODEL,
            text=text,
            parsed=dict(out),
            usage=Usage(
                input_tokens=len(request.messages[-1].content) // 4, output_tokens=len(text) // 4
            ),
            latency_ms=1,
        )

    def pricing(self, model: str) -> Pricing | None:
        return Pricing(input_per_mtok=Decimal(1), output_per_mtok=Decimal(5))

    def prompts(self, purpose: str) -> list[str]:
        return [r.messages[0].content for r in self.requests if r.purpose == purpose]


def prompt_of(request: ModelRequest) -> str:
    return request.messages[0].content


HYP_ID = re.compile(r"hyp_[0-9a-f]{20,64}")
CALC_REF = re.compile(r"calc:[0-9a-f]{20,64}")


def hypothesis_ids(request: ModelRequest) -> list[str]:
    seen: list[str] = []
    for hid in HYP_ID.findall(prompt_of(request)):
        if hid not in seen:
            seen.append(hid)
    return seen


DEFAULTS: dict[str, Handler] = {
    "frame": lambda r: {"summary": "fake", "claims": [], "domains": [], "missing": []},
    "hypothesize": lambda r: {"hypotheses": []},
    "select_checks": lambda r: {
        "check_ids": re.findall(r'"id": "([A-Z]+-[A-Z]+-\d+)"', prompt_of(r))
    },
    "investigate": lambda r: {"calls": [], "cannot_investigate_reason": "no tool applies"},
    "evaluate": lambda r: {
        "status": "unresolved",
        "note": "only the user knows",
        "evidence_ids": [],
    },
    "extract_facts": lambda r: {"facts": []},
    # Keeps the question as written (an empty rewrite is refused), so scripted reviews only
    # change where a test scripts a rewrite.
    "sharpen": lambda r: {"text": "", "why_it_matters": ""},
    "ask": lambda r: {
        "questions": [
            {
                "hypothesis_id": hid,
                "text": f"What do you know about point {chr(65 + i)} the tools could not read?",
                "why_it_matters": "It changes whether the result can be trusted.",
                "what_would_resolve": "Your answer, or a source QuestionMe can read.",
                "severity": "high",
            }
            for i, hid in enumerate(hypothesis_ids(r))
        ]
    },
    "self_answer": lambda r: {"tools_can_answer": False, "plan": ""},
    "clarify": lambda r: {"text": "What is this target for, and which decision does it feed?"},
}


# --------------------------------------------------------------------------------------
# Connector
# --------------------------------------------------------------------------------------


@dataclass
class FakeConnector:
    """A read-only connector over an in-memory dict of locator -> text or data."""

    prefix: str
    items: dict[str, str | dict[str, Any] | list[Any]]
    connector_name: str = "fake"
    source_kind: SourceKind = SourceKind.MCP_TOOL
    fetched: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.connector_name

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.connector_name,
            description=f"reads fake items under {self.prefix}",
            target_kinds=[TargetKind.ENGINE],
        )

    def can_read(self, locator: str) -> bool:
        return locator.startswith(self.prefix)

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        return [
            ItemRef(locator=loc, size_bytes=len(json.dumps(v)))
            for loc, v in self.items.items()
            if loc.startswith(locator.rstrip("/") + "/")
        ][:limit]

    async def fetch(self, locator: str) -> FetchedItem:
        if locator not in self.items:
            raise FileNotFoundError(locator)
        self.fetched.append(locator)
        value = self.items[locator]
        source = SourceRef(
            kind=self.source_kind,
            locator=locator,
            as_of=datetime(2026, 12, 1, tzinfo=UTC),
        )
        if isinstance(value, str):
            return FetchedItem(source=source, text=value)
        return FetchedItem(source=source, media_type="application/json", data=value)


class WritingConnector(FakeConnector):
    """Exposes a write-like method; the toolbox must refuse it."""

    def update_item(self, locator: str, text: str) -> None:  # pragma: no cover - never called
        self.items[locator] = text


# --------------------------------------------------------------------------------------
# Calculations
# --------------------------------------------------------------------------------------


class TimingInput(BaseModel):
    rows: list[dict[str, str | None]]
    """Each row: input name, decided_at, available_at (ISO dates; available_at may be null)."""


class TimingOutput(BaseModel):
    inputs_checked: int
    inputs_without_availability_time: int
    inputs_available_after_decision: int


class AvailabilityTimingTest:
    """Counts inputs used before they were available (fake stand-in for a W5 function)."""

    name: ClassVar[str] = "timing.availability_test"
    version: ClassVar[str] = "0.0.1"
    input_model: ClassVar[type[BaseModel]] = TimingInput
    output_model: ClassVar[type[BaseModel]] = TimingOutput

    def __call__(self, inputs: Any) -> BaseModel:
        rows = inputs.rows
        missing = sum(1 for r in rows if not r.get("available_at"))
        late = sum(
            1
            for r in rows
            if r.get("available_at") and str(r["available_at"]) > str(r.get("decided_at"))
        )
        return TimingOutput(
            inputs_checked=len(rows),
            inputs_without_availability_time=missing,
            inputs_available_after_decision=late,
        )


class StalenessInput(BaseModel):
    as_of: list[str]
    today: str


class StalenessOutput(BaseModel):
    max_staleness_days: int
    sharpe_ratio: float


class FeedStaleness:
    """Largest gap in days between a feed's as-of dates and today (fake W5 stand-in)."""

    name: ClassVar[str] = "data.feed_staleness"
    version: ClassVar[str] = "0.0.1"
    input_model: ClassVar[type[BaseModel]] = StalenessInput
    output_model: ClassVar[type[BaseModel]] = StalenessOutput

    def __call__(self, inputs: Any) -> BaseModel:
        today = datetime.fromisoformat(inputs.today)
        gaps = [(today - datetime.fromisoformat(d)).days for d in inputs.as_of]
        return StalenessOutput(max_staleness_days=max(gaps), sharpe_ratio=0.4213)


def calc_registry() -> CalcRegistry:
    return CalcRegistry([AvailabilityTimingTest(), FeedStaleness()])


# --------------------------------------------------------------------------------------
# Packs (shape of W7's loader objects, kept minimal)
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class FakeFact:
    name: str
    type: str
    description: str
    source: str = "tool"
    unit: str | None = None


@dataclass(frozen=True)
class FakeCheck:
    id: str
    title: str
    version: str
    severity: str
    kind: str
    trigger_text: str
    why_it_matters: str
    question_pattern: str
    context_needed: tuple[FakeFact, ...]
    rule: Callable[[Mapping[str, object]], bool]
    investigate: tuple[str, ...] = ()
    calcs: tuple[str, ...] = ()
    target_tags: tuple[str, ...] = ()

    def evaluate(self, facts: Mapping[str, object]) -> CheckResult:
        missing = [f.name for f in self.context_needed if facts.get(f.name) is None]
        if missing:
            return CheckResult(
                check_id=self.id,
                check_version=self.version,
                outcome=CheckOutcome.INSUFFICIENT_CONTEXT,
                missing_facts=missing,
            )
        hit = self.rule(facts)
        return CheckResult(
            check_id=self.id,
            check_version=self.version,
            outcome=CheckOutcome.TRIGGERED if hit else CheckOutcome.CLEAR,
        )

    def render_question(self, facts: Mapping[str, object]) -> str:
        return self.question_pattern


@dataclass
class FakePack:
    id: str
    version: str
    domain: Domain
    check_list: tuple[FakeCheck, ...]

    def checks(self) -> tuple[FakeCheck, ...]:
        return self.check_list

    def knowledge(self) -> tuple[()]:
        return ()

    def exam(self) -> None:
        return None


def _n(value: object) -> int:
    return int(str(value))


LOOKAHEAD = FakeCheck(
    id="FIN-BT-001",
    title="Inputs used before they were available",
    version="0.1.0",
    severity="critical",
    kind="logic_flaw",
    trigger_text="Some inputs became available after the decision that used them",
    why_it_matters="Look-ahead makes a backtest look better than anything tradable.",
    question_pattern="When was each untimed input actually available to you?",
    context_needed=(
        FakeFact("inputs_checked", "int", "inputs whose timing was checked"),
        FakeFact("inputs_without_availability_time", "int", "inputs with no availability time"),
        FakeFact("inputs_available_after_decision", "int", "inputs available after the decision"),
    ),
    rule=lambda f: (
        _n(f["inputs_checked"]) > 0
        and (
            _n(f["inputs_without_availability_time"]) > 0
            or _n(f["inputs_available_after_decision"]) > 0
        )
    ),
    investigate=("Run the availability timing test on the tracker's inputs.",),
    calcs=("timing.availability_test",),
    target_tags=("backtest", "engine"),
)

STALE_FEED = FakeCheck(
    id="DATA-INT-002",
    title="A feed is staler than the decision can tolerate",
    version="0.1.0",
    severity="high",
    kind="data_quality",
    trigger_text="A data feed may be staler than the decisions using it can tolerate",
    why_it_matters="Decisions on stale data act on a market that has moved.",
    question_pattern="How stale can this feed get before the tracker's signal is wrong?",
    context_needed=(
        FakeFact("max_staleness_days", "int", "largest gap between as-of and today"),
        FakeFact("acceptable_staleness_days", "int", "how stale is acceptable", source="user"),
    ),
    rule=lambda f: _n(f["max_staleness_days"]) > _n(f["acceptable_staleness_days"]),
    investigate=("Measure feed staleness from the dataset as-of dates.",),
    calcs=("data.feed_staleness",),
    target_tags=("engine",),
)


def packs() -> list[FakePack]:
    return [
        FakePack("backtesting", "0.1.0", Domain.QUANT_BACKTESTING, (LOOKAHEAD,)),
        FakePack("data_integrity", "0.1.0", Domain.DATA_SYSTEMS_INTEGRITY, (STALE_FEED,)),
    ]


def current_exam_version(domain: Domain) -> str | None:
    """The installed pack's current exam fingerprint for ``domain`` (``None`` if none)."""
    from questionme.exams.standing import builtin_exams

    info = builtin_exams().get(domain)
    return info.version if info is not None else None


def pass_exams(store: Store, *domains: Domain, model: str = EXACT_MODEL) -> None:
    for d in domains:
        store.exam_results.add(
            ExamResult(
                id=ExamResult.make_id(),
                domain=d,
                pack_ref="fake@0.1.0",
                provider="mock",
                model=model,
                seed=1,
                items_total=10,
                items_correct=10,
                pass_threshold=0.8,
                passed=True,
                exam_version=current_exam_version(d),
            )
        )


# --------------------------------------------------------------------------------------
# The thin-slice scenario: a fake "bottom tracker" engine behind a fake MCP connector
# --------------------------------------------------------------------------------------

TRACKER = "mcp:fakestreet/bottom_tracker"

INPUT_ROWS = [
    {"input": "close", "decided_at": "2026-11-02", "available_at": "2026-11-01"},
    {"input": "earnings_date", "decided_at": "2026-11-02", "available_at": "2026-11-03"},
    {"input": "sentiment", "decided_at": "2026-11-02", "available_at": None},
]


def tracker_items(extra: Mapping[str, Any] | None = None) -> dict[str, Any]:
    items: dict[str, Any] = {
        f"{TRACKER}/README.md": (
            "FAKE bottom tracker. Flags fake stocks near a 52-week low and backtests a "
            "mean-reversion entry on daily closes, earnings dates and a sentiment score."
        ),
        f"{TRACKER}/inputs.json": {"rows": INPUT_ROWS},
        f"{TRACKER}/feed_health.json": {
            "as_of": ["2026-11-28", "2026-11-30"],
            "today": "2026-12-01",
        },
        f"{TRACKER}/fills.json": {"fills": [{"symbol": "FAKE", "price_source": "model close"}]},
    }
    items.update(extra or {})
    return items


def tracker_connector(extra: Mapping[str, Any] | None = None) -> FakeConnector:
    return FakeConnector(
        prefix="mcp:fakestreet", items=tracker_items(extra), connector_name="mcp:fakestreet"
    )


def _frame(r: ModelRequest) -> Mapping[str, Any]:
    return {
        "summary": "A fake engine that flags stocks near lows and backtests an entry rule.",
        "claims": [
            {
                "statement": "Backtests a mean-reversion entry on daily closes",
                "kind": "observed_behaviour",
                "source": 0,
            },
            {
                "statement": "Meant to find entries near 52-week lows",
                "kind": "documented_intent",
                "source": 0,
            },
        ],
        "domains": ["quant_backtesting", "data_systems_integrity", "probability_statistics"],
        "missing": [],
    }


def _hypothesize(r: ModelRequest) -> Mapping[str, Any]:
    if "Iteration 1." not in prompt_of(r):
        return {"hypotheses": []}
    return {
        "hypotheses": [
            {
                "kind": "hidden_assumption",
                "statement": "The backtest assumes every entry fills at the model close",
                "stake": "Real fills could be worse and erase the edge",
                "severity": "high",
                "domains": ["quant_backtesting"],
            },
            {
                "kind": "failure_mode",
                "statement": "Win rate is reported without a confidence interval",
                "stake": "A small sample could look like skill",
                "severity": "medium",
                "domains": ["probability_statistics"],
            },
        ]
    }


def _investigate(r: ModelRequest) -> Mapping[str, Any]:
    p = prompt_of(r)
    if "FIN-BT-001" in p:
        return {
            "calls": [
                {
                    "tool": "calc",
                    "function": "timing.availability_test",
                    "inputs": {"rows": INPUT_ROWS},
                    "why": "time every input",
                }
            ]
        }
    if "DATA-INT-002" in p:
        return {
            "calls": [
                {
                    "tool": "calc",
                    "function": "data.feed_staleness",
                    "inputs": {"as_of": ["2026-11-28", "2026-11-30"], "today": "2026-12-01"},
                    "why": "measure feed staleness",
                }
            ]
        }
    return {
        "calls": [
            {"tool": "fetch", "locator": f"{TRACKER}/fills.json", "why": "see how fills are priced"}
        ]
    }


def _evaluate(r: ModelRequest) -> Mapping[str, Any]:
    return {
        "status": "unresolved",
        "note": "The fills file records model closes only.",
        "evidence_ids": re.findall(r"evd_[0-9a-f]+", prompt_of(r))[:1],
        "why_only_the_user_can_answer": "only the user knows what the broker actually filled",
    }


STALENESS_REF = re.compile(r'"calc_ref": "(calc:[0-9a-f]+)", "function": "data.feed_staleness"')


def _ask(r: ModelRequest) -> Mapping[str, Any]:
    out = dict(DEFAULTS["ask"](r))
    prompt = prompt_of(r)
    ref = STALENESS_REF.search(prompt)
    # The question about the DATA-INT-002 hypothesis: the one whose block names the check.
    starts = sorted((prompt.find(str(q["hypothesis_id"])), q) for q in out["questions"])
    at = prompt.find("DATA-INT-002")
    owner = [q for pos, q in starts if 0 <= pos <= at][-1:] if at >= 0 else []
    for q in owner:
        if ref:
            q["figures"] = [
                {
                    "label": "largest feed gap (days)",
                    "calc_ref": ref.group(1),
                    "output_key": "max_staleness_days",
                }
            ]
            break
    return out


def tracker_handlers() -> dict[str, Handler]:
    return {
        "frame": _frame,
        "hypothesize": _hypothesize,
        "investigate": _investigate,
        "evaluate": _evaluate,
        "ask": _ask,
    }


def tracker_config(provider: ScriptedProvider, **overrides: Any) -> Any:
    from questionme.review.engine import EngineConfig

    fields: dict[str, Any] = {
        "provider": provider,
        "model": "mock-1",
        "connectors": [tracker_connector()],
        "packs": packs(),
        "calc": calc_registry(),
    }
    fields.update(overrides)
    return EngineConfig(**fields)


def tracker_factory(provider: ScriptedProvider, **overrides: Any) -> Any:
    from questionme.review.engine import build_engine

    def factory(store: Store, review: Any, cancel: Any) -> Any:
        return build_engine(
            store, review, tracker_config(provider, **overrides), cancel_event=cancel
        )

    return factory


def ready_store(store: Store) -> None:
    pass_exams(
        store, Domain.CORE_REASONING, Domain.QUANT_BACKTESTING, Domain.DATA_SYSTEMS_INTEGRITY
    )
