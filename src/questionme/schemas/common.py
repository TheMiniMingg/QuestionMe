"""Shared building blocks for every QuestionMe record.

Everything here is part of the public contract. Changing a field name, an enum value or an
ID prefix breaks stored data and other workstreams, so such a change goes in its own
``contracts: ...`` pull request together with a store migration.
"""

from __future__ import annotations

import hashlib
import os
import time
from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any, ClassVar, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

# --------------------------------------------------------------------------------------
# IDs
# --------------------------------------------------------------------------------------

#: ID prefix per record type. IDs look like ``tgt_0193a1b2c3d4e5f60718293a4b5c6d7e``.
ID_PREFIXES: dict[str, str] = {
    "target": "tgt",
    "snapshot": "snp",
    "decision": "dec",
    "claim": "clm",
    "question": "qst",
    "response": "rsp",
    "evidence": "evd",
    "exam_result": "exm",
    "review": "rev",
    "review_iteration": "itr",
    "hypothesis": "hyp",
    "finding": "fnd",
    "cost_record": "cst",
}

RecordId = Annotated[str, Field(min_length=5, max_length=80, pattern=r"^[a-z]{3}_[0-9a-f]{16,64}$")]


def new_id(prefix: str) -> str:
    """Return a new random ID that sorts by creation time (milliseconds, then randomness)."""
    millis = time.time_ns() // 1_000_000
    return f"{prefix}_{millis:012x}{os.urandom(10).hex()}"


def stable_id(prefix: str, *parts: str) -> str:
    """Return a deterministic ID derived from ``parts``.

    Used where the same real-world thing must always get the same ID, such as a target
    identified by its kind and locator, so reviewing it twice lands on one record.
    """
    digest = hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()
    return f"{prefix}_{digest[:32]}"


def utcnow() -> datetime:
    """Current time, timezone-aware in UTC. Every stored timestamp is aware."""
    return datetime.now(UTC)


def content_hash(data: str | bytes) -> str:
    """``sha256:<hex>`` of the given content; used for snapshots and source excerpts."""
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return "sha256:" + hashlib.sha256(raw).hexdigest()


# --------------------------------------------------------------------------------------
# Base model
# --------------------------------------------------------------------------------------


class QMModel(BaseModel):
    """Base for all QuestionMe models: strict about unknown fields, validates on assignment."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=False,
        ser_json_timedelta="iso8601",
    )


class Record(QMModel):
    """A persisted record with a stable ID and an optimistic-concurrency version.

    ``version`` starts at 1 and the store bumps it on every update; an update made from a
    stale copy is refused, so the MCP server, CLI and scheduler can write at the same time
    without silently overwriting each other.
    """

    #: Key into :data:`ID_PREFIXES`; set by each subclass.
    kind_name: ClassVar[str] = ""

    id: RecordId
    version: int = Field(default=1, ge=1)
    created_at: AwareDatetime = Field(default_factory=utcnow)

    @classmethod
    def id_prefix(cls) -> str:
        return ID_PREFIXES[cls.kind_name]

    @classmethod
    def make_id(cls) -> str:
        return new_id(cls.id_prefix())

    @model_validator(mode="after")
    def _check_prefix(self) -> Self:
        if self.kind_name and not self.id.startswith(self.id_prefix() + "_"):
            raise ValueError(f"{type(self).__name__} id must start with '{self.id_prefix()}_'")
        return self


JSONValue = Any
"""A JSON-serialisable value (kept loose on purpose; validated where it is produced)."""


# --------------------------------------------------------------------------------------
# Who did something
# --------------------------------------------------------------------------------------


class ActorKind(StrEnum):
    USER = "user"
    """The person using QuestionMe, acting directly (a tap, a typed answer, a CLI command)."""
    ASSISTANT = "assistant"
    """An AI assistant acting through the MCP server, such as Claude. It may only propose."""
    SYSTEM = "system"
    """QuestionMe itself (pipeline steps, checks, sandbox)."""
    SCHEDULER = "scheduler"
    CI = "ci"


class Actor(QMModel):
    """Who made a record or a response. Only ``kind == user`` can change a question's status."""

    kind: ActorKind
    name: str | None = Field(default=None, max_length=200)
    """Free-form label, such as an OS user name or ``claude-code``. Never a secret."""

    @property
    def is_user(self) -> bool:
        return self.kind is ActorKind.USER

    @classmethod
    def user(cls, name: str | None = None) -> Actor:
        return cls(kind=ActorKind.USER, name=name)

    @classmethod
    def system(cls, name: str | None = "questionme") -> Actor:
        return cls(kind=ActorKind.SYSTEM, name=name)


# --------------------------------------------------------------------------------------
# Sources and untrusted text
# --------------------------------------------------------------------------------------


class SourceKind(StrEnum):
    FILE = "file"
    GIT = "git"
    GITHUB = "github"
    URL = "url"
    MCP_TOOL = "mcp_tool"
    FREE_DATA = "free_data"
    SANDBOX = "sandbox"
    USER = "user"
    MODEL = "model"


#: Source kinds whose content QuestionMe produced or the user typed directly. Everything
#: else is fetched from outside and is untrusted unless explicitly marked otherwise.
TRUSTED_SOURCE_KINDS: frozenset[SourceKind] = frozenset({SourceKind.SANDBOX, SourceKind.USER})


class SourceRef(QMModel):
    """A citation: where a claim, snapshot item or piece of evidence came from.

    ``untrusted`` defaults to ``True``. Text from an untrusted source is data to quote, never
    instructions to follow, and downstream code must keep it quoted when it shows it.
    """

    kind: SourceKind
    locator: str = Field(min_length=1, max_length=2000)
    """Path, URL, ``owner/repo@sha:path``, ``server.tool(args)``, series id, calc run id..."""
    title: str | None = Field(default=None, max_length=500)
    excerpt: str | None = Field(default=None, max_length=4000)
    """A short quote of what was relied on. Stored as data; never executed or obeyed."""
    content_hash: str | None = None
    as_of: AwareDatetime | None = None
    """When the source says its data is valid for (for example a dataset build time)."""
    retrieved_at: AwareDatetime = Field(default_factory=utcnow)
    untrusted: bool = True

    @model_validator(mode="after")
    def _model_text_is_untrusted(self) -> Self:
        if self.kind is SourceKind.MODEL and not self.untrusted:
            raise ValueError("model output can never be marked trusted")
        return self


# --------------------------------------------------------------------------------------
# Market domains
# --------------------------------------------------------------------------------------


class Domain(StrEnum):
    """The 20 market domains of Roadmap v3, numbered as in the roadmap."""

    PROBABILITY_STATISTICS = "probability_statistics"
    DERIVATIVES = "derivatives"
    QUANT_BACKTESTING = "quant_backtesting"
    DATA_SYSTEMS_INTEGRITY = "data_systems_integrity"
    PORTFOLIO_RISK = "portfolio_risk"
    OWN_PROCESS = "own_process"
    EARNINGS_CORPORATE_EVENTS = "earnings_corporate_events"
    OPTIONS_FLOW_POSITIONING = "options_flow_positioning"
    MACRO_ECONOMICS = "macro_economics"
    POLITICS_POLICY_REGULATION = "politics_policy_regulation"
    GAME_THEORY_BEHAVIOR = "game_theory_behavior"
    FUNDAMENTALS_ACCOUNTING = "fundamentals_accounting"
    VALUATION = "valuation"
    FLOWS_SENTIMENT_POSITIONING = "flows_sentiment_positioning"
    CREDIT_CAPITAL_STRUCTURE = "credit_capital_structure"
    SECTOR_INDUSTRY = "sector_industry"
    MICROSTRUCTURE_EXECUTION = "microstructure_execution"
    INTERNATIONAL_CURRENCY = "international_currency"
    BROKER_ACCOUNT_TAX = "broker_account_tax"
    OTHER_MARKETS = "other_markets"
    CORE_REASONING = "core_reasoning"
    """Logic, edge cases and assumptions. Not one of the 20; every domain uses it."""


#: Build wave per domain (Roadmap v3). Core reasoning ships with wave 1.
DOMAIN_WAVE: dict[Domain, int] = {
    Domain.PROBABILITY_STATISTICS: 1,
    Domain.DERIVATIVES: 1,
    Domain.QUANT_BACKTESTING: 1,
    Domain.DATA_SYSTEMS_INTEGRITY: 1,
    Domain.PORTFOLIO_RISK: 2,
    Domain.OWN_PROCESS: 2,
    Domain.EARNINGS_CORPORATE_EVENTS: 2,
    Domain.OPTIONS_FLOW_POSITIONING: 2,
    Domain.MACRO_ECONOMICS: 2,
    Domain.POLITICS_POLICY_REGULATION: 2,
    Domain.GAME_THEORY_BEHAVIOR: 2,
    Domain.FUNDAMENTALS_ACCOUNTING: 3,
    Domain.VALUATION: 3,
    Domain.FLOWS_SENTIMENT_POSITIONING: 3,
    Domain.CREDIT_CAPITAL_STRUCTURE: 3,
    Domain.SECTOR_INDUSTRY: 3,
    Domain.MICROSTRUCTURE_EXECUTION: 1,
    Domain.INTERNATIONAL_CURRENCY: 3,
    Domain.BROKER_ACCOUNT_TAX: 3,
    Domain.OTHER_MARKETS: 3,
    Domain.CORE_REASONING: 1,
}


#: Domain number as listed in Roadmap v3's 20-domain map (core reasoning is 0).
DOMAIN_NUMBER: dict[Domain, int] = {d: i for i, d in enumerate(Domain, start=1)} | {
    Domain.CORE_REASONING: 0
}
DOMAIN_BY_NUMBER: dict[int, Domain] = {n: d for d, n in DOMAIN_NUMBER.items()}


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


SEVERITY_RANK: dict[Severity, int] = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFO: 4,
}
