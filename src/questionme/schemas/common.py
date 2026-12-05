"""Shared building blocks for every QuestionMe record.

Everything here is part of the public contract. Changing a field name, an enum value or an
ID prefix breaks stored data and other workstreams, so such a change goes in its own
``contracts: ...`` pull request together with a store migration.
"""

from __future__ import annotations

import hashlib
import os
import time
from datetime import UTC, date, datetime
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
    "problem": "prb",
    "job_run": "run",
    "delivery": "dlv",
    "proposal": "prp",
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
    newest_observation: date | None = None
    """For a dated series: the date of its newest row, the period that value describes
    (2026-10-01 for October's figure, a settlement date for short interest). A source that
    serves today's values with no publish time is cited as of the read; this date is what
    shows a stalled or discontinued series."""
    retrieved_at: AwareDatetime = Field(default_factory=utcnow)
    untrusted: bool = True

    @model_validator(mode="after")
    def _model_text_is_untrusted(self) -> Self:
        if self.kind is SourceKind.MODEL and not self.untrusted:
            raise ValueError("model output can never be marked trusted")
        return self


# --------------------------------------------------------------------------------------
# Domains
# --------------------------------------------------------------------------------------


class Domain(StrEnum):
    """The 30 domains of Roadmap v3 (markets plus the engineering, data, modeling and design
    behind them), plus core reasoning. Numbers, waves and full titles are in
    :data:`DOMAIN_INFO`. Values are stable slugs; titles may change. A slug that must
    change keeps loading through ``_RENAMED_DOMAIN_SLUGS``.
    """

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
    FIXED_INCOME_CREDIT = "fixed_income_credit"
    SECTOR_INDUSTRY = "sector_industry"
    MICROSTRUCTURE_EXECUTION = "microstructure_execution"
    INTERNATIONAL_CURRENCY = "international_currency"
    BROKER_ACCOUNT_TAX = "broker_account_tax"
    OTHER_MARKETS = "other_markets"
    SYSTEM_DESIGN = "system_design"
    SOFTWARE_SECURITY = "software_security"
    AI_LLM_ENGINEERING = "ai_llm_engineering"
    INFRA_OPERATIONS_COST = "infra_operations_cost"
    DATA_ENGINEERING = "data_engineering"
    UI_QUALITY_OF_LIFE = "ui_quality_of_life"
    MARKET_REGIMES = "market_regimes"
    ML_DATA_SCIENCE = "ml_data_science"
    MODELING_MODEL_RISK = "modeling_model_risk"
    MATH_NUMERICAL_METHODS = "math_numerical_methods"
    CORE_REASONING = "core_reasoning"
    """Logic, edge cases and assumptions. Number 0; every domain uses it."""

    @classmethod
    def _missing_(cls, value: object) -> Domain | None:
        """Accept slugs from earlier versions so stored records still load."""
        renamed = _RENAMED_DOMAIN_SLUGS.get(str(value))
        return cls(renamed) if renamed is not None else None


#: Old slug -> current slug. Add an entry whenever a slug has to change.
_RENAMED_DOMAIN_SLUGS: dict[str, str] = {
    "credit_capital_structure": "fixed_income_credit",  # v0.0.1, renamed 2026-12-03
}


class DomainInfo(QMModel):
    number: int
    """Number in Roadmap v3's domain table (core reasoning is 0)."""
    wave: int
    title: str


def _info(number: int, wave: int, title: str) -> DomainInfo:
    return DomainInfo(number=number, wave=wave, title=title)


#: Roadmap v3's domain table: number, build wave and title for every domain.
DOMAIN_INFO: dict[Domain, DomainInfo] = {
    Domain.CORE_REASONING: _info(0, 1, "Core reasoning: logic, edge cases and assumptions"),
    Domain.PROBABILITY_STATISTICS: _info(
        1, 1, "Probability, statistics, econometrics and data analysis"
    ),
    Domain.DERIVATIVES: _info(
        2, 1, "Stochastic calculus, derivatives pricing, financial engineering and trade design"
    ),
    Domain.QUANT_BACKTESTING: _info(3, 1, "Quantitative finance, research and backtesting"),
    Domain.DATA_SYSTEMS_INTEGRITY: _info(4, 1, "Data quality, integrity and systems"),
    Domain.PORTFOLIO_RISK: _info(5, 2, "Portfolio construction and risk management"),
    Domain.OWN_PROCESS: _info(6, 2, "Your own process"),
    Domain.EARNINGS_CORPORATE_EVENTS: _info(7, 2, "Earnings and corporate events"),
    Domain.OPTIONS_FLOW_POSITIONING: _info(8, 2, "Options flow and dealer positioning"),
    Domain.MACRO_ECONOMICS: _info(9, 2, "Macro and economics"),
    Domain.POLITICS_POLICY_REGULATION: _info(10, 2, "Politics, policy and regulation"),
    Domain.GAME_THEORY_BEHAVIOR: _info(11, 2, "Game theory and behavioral finance"),
    Domain.FUNDAMENTALS_ACCOUNTING: _info(12, 3, "Fundamentals and accounting"),
    Domain.VALUATION: _info(13, 3, "Valuation"),
    Domain.FLOWS_SENTIMENT_POSITIONING: _info(14, 3, "Flows, sentiment and positioning"),
    Domain.FIXED_INCOME_CREDIT: _info(
        15, 2, "Fixed income: bonds, rates, credit and capital structure"
    ),
    Domain.SECTOR_INDUSTRY: _info(16, 3, "Sector and industry dynamics"),
    Domain.MICROSTRUCTURE_EXECUTION: _info(
        17, 1, "Market structure, microstructure, high-frequency trading and execution"
    ),
    Domain.INTERNATIONAL_CURRENCY: _info(18, 3, "International and currency"),
    Domain.BROKER_ACCOUNT_TAX: _info(19, 3, "Broker, account and tax"),
    Domain.OTHER_MARKETS: _info(20, 3, "Other markets"),
    Domain.SYSTEM_DESIGN: _info(21, 2, "System design and architecture"),
    Domain.SOFTWARE_SECURITY: _info(22, 2, "Software engineering and security"),
    Domain.AI_LLM_ENGINEERING: _info(23, 2, "AI and LLM engineering"),
    Domain.INFRA_OPERATIONS_COST: _info(24, 3, "Infrastructure, operations and cost"),
    Domain.DATA_ENGINEERING: _info(25, 2, "Data engineering and data stack"),
    Domain.UI_QUALITY_OF_LIFE: _info(26, 3, "UI design and quality of life"),
    Domain.MARKET_REGIMES: _info(27, 2, "Market dynamics and regimes"),
    Domain.ML_DATA_SCIENCE: _info(28, 2, "Machine learning and data science"),
    Domain.MODELING_MODEL_RISK: _info(29, 2, "Modeling, model risk and computational methods"),
    Domain.MATH_NUMERICAL_METHODS: _info(
        30, 1, "Linear algebra, calculus, optimization and numerical methods"
    ),
}

#: Build wave per domain.
DOMAIN_WAVE: dict[Domain, int] = {d: i.wave for d, i in DOMAIN_INFO.items()}
#: Roadmap number per domain (core reasoning is 0).
DOMAIN_NUMBER: dict[Domain, int] = {d: i.number for d, i in DOMAIN_INFO.items()}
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
