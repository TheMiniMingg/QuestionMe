"""Trade reading settings: off unless the user turns it on, source by source.

Nothing in :mod:`questionme.brokers` reads a trade, a file or a broker account until the
user has run ``questionme trades enable`` and agreed to the consent text shown for that
source. :meth:`TradeSettings.active_sources` is
the only way code gets sources to read, and it returns nothing while trade reading is off.

Settings hold names of secrets (an environment variable or keychain item), never secrets.
"""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Literal, Self

from pydantic import AwareDatetime, Field, field_validator, model_validator

from questionme.i18n import N_, tr
from questionme.schemas import QMModel

SourceKind = Literal["file", "webull_mcp", "alpaca_api", "ibkr_flex"]
SOURCE_KINDS: tuple[str, ...] = ("file", "webull_mcp", "alpaca_api", "ibkr_flex")

_NAME = r"^[a-z0-9][a-z0-9_-]{0,39}$"
#: Named like an environment variable (WEBULL_APP_KEY), which no broker key looks like (they
#: have no underscore, or mix cases), so a key pasted where its name goes is refused rather
#: than saved in settings.json.
_SECRET_NAME = re.compile(r"^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+$")


#: Secret names used when ``enable`` is not given any: the brokers' own environment
#: variable names, read from the environment or the keychain item of that name.
DEFAULT_SECRET_NAMES: dict[str, tuple[str, str | None]] = {
    "webull_mcp": ("WEBULL_APP_KEY", "WEBULL_APP_SECRET"),
    "alpaca_api": ("APCA_API_KEY_ID", "APCA_API_SECRET_KEY"),
    "ibkr_flex": ("IBKR_FLEX_TOKEN", None),
}
SECRET_LABELS: dict[str, tuple[str, str | None]] = {
    "webull_mcp": (N_("Webull app key"), N_("Webull app secret")),
    "alpaca_api": (N_("Alpaca API key id"), N_("Alpaca API secret key")),
    "ibkr_flex": (N_("IBKR Flex Web Service token"), None),
}


def consent_text(kind: str, *, path: str | None = None) -> str:
    """What turning a source on lets QuestionMe read, shown before the user agrees."""
    common = tr(
        "QuestionMe keeps the trades it reads in its own data folder on this computer "
        "(never in a repository), uses them only to compare your trades with your plans, "
        "and never places, changes or cancels an order. Turn it off with `questionme trades "
        "disable`; delete what it read with `questionme trades forget`."
    )
    if kind == "file":
        ask = (
            tr(
                "Allow QuestionMe to read the broker exports at {path} (trades, prices, sizes, "
                "times and a masked account number)?",
                path=path,
            )
            if path
            else tr(
                "Allow QuestionMe to read the broker exports you import (trades, prices, sizes, "
                "times and a masked account number)?"
            )
        )
    else:
        ask = {
            "webull_mcp": lambda: tr(
                "Allow QuestionMe to read your Webull order history, open orders, positions and "
                "balances, through Webull's official MCP server, using only its read tools?"
            ),
            "alpaca_api": lambda: tr(
                "Allow QuestionMe to read your Alpaca fills and option expirations, assignments "
                "and exercises (GET /v2/account/activities), with read-only requests?"
            ),
            "ibkr_flex": lambda: tr(
                "Allow QuestionMe to read the Interactive Brokers Flex Query you name, through "
                "IBKR's read-only Flex Web Service?"
            ),
        }[kind]()
    return f"{ask} {common}"


class TradeSourceConfig(QMModel):
    """One place trades come from. Turned on only with the user's consent."""

    name: str = Field(pattern=_NAME)
    kind: SourceKind
    enabled: bool = True
    consented_at: AwareDatetime
    """When the user agreed to :func:`consent_text` for this source."""
    account: str | None = Field(default=None, max_length=60)
    """A name for the account (``webull-main``); fills carry it instead of a masked number."""
    tz: str | None = Field(default=None, max_length=60)
    """Time zone for times the source writes without one (default US Eastern)."""
    # file
    path: Path | None = None
    """file: an export file, or a folder whose exports are re-read when they change."""
    importer: str = Field(default="auto", max_length=40)
    mapping: Path | None = None
    """file: a mapping TOML for brokers without a built-in importer."""
    first_sync_days: int | None = Field(default=None, ge=1, le=3650)
    """API sources: how far back the first read goes (default 30 days). Reading further
    back lets a later sale or close be matched with the trade that opened it."""
    # webull_mcp
    command: str | None = Field(default=None, max_length=300)
    """webull_mcp: the program that starts Webull's MCP server (default ``uvx``)."""
    args: list[str] = Field(default_factory=list)
    key_secret: str | None = None
    """webull_mcp: secret holding WEBULL_APP_KEY. alpaca_api: the API key id.
    ibkr_flex: the Flex Web Service token."""
    secret_secret: str | None = None
    """webull_mcp: secret holding WEBULL_APP_SECRET. alpaca_api: the API secret key."""
    region: str = Field(default="us", pattern=r"^[a-z]{2}$")
    account_ids: list[str] = Field(default_factory=list)
    """webull_mcp: account ids to read (default: every account the key can see)."""
    webull_paper: bool = False
    """webull_mcp: the key is a paper trading key, read in Webull's test environment
    (``uat``); off, a live key in ``prod``. Its own field, not ``paper``: that one is
    Alpaca's, saved as true on every source, so reusing it would move live Webull sources."""
    # alpaca_api
    paper: bool = True
    """alpaca_api: read the paper account (``paper-api.alpaca.markets``)."""
    # ibkr_flex
    query_id: str | None = Field(default=None, pattern=r"^[0-9]{1,20}$")

    @field_validator("key_secret", "secret_secret")
    @classmethod
    def _secret_name(cls, value: str | None) -> str | None:
        if value is not None and (len(value) > 100 or not _SECRET_NAME.match(value)):
            raise ValueError(
                "give the name of the secret (an environment variable or keychain item, such as "
                "WEBULL_APP_KEY), not the key itself"
            )
        return value

    @model_validator(mode="after")
    def _kind_fields(self) -> Self:
        if self.kind == "file" and self.path is None:
            raise ValueError("a file source needs a path")
        if self.kind == "ibkr_flex" and not (self.query_id and self.key_secret):
            raise ValueError("an ibkr_flex source needs query_id and key_secret (the token)")
        if self.kind == "alpaca_api" and not (self.key_secret and self.secret_secret):
            raise ValueError("an alpaca_api source needs key_secret and secret_secret")
        if self.kind == "webull_mcp" and not (self.key_secret and self.secret_secret):
            raise ValueError("a webull_mcp source needs key_secret and secret_secret")
        return self

    @property
    def broker(self) -> str:
        return {
            "webull_mcp": "webull",
            "alpaca_api": "alpaca",
            "ibkr_flex": "ibkr",
        }.get(self.kind, "file")


class PlanSourceConfig(QMModel):
    """Where plans, signals and journal notes come from (see :mod:`questionme.brokers.plans`)."""

    name: str = Field(pattern=_NAME)
    kind: str = Field(pattern=r"^[a-z0-9][a-z0-9_.-]{0,59}$")
    """``file`` (a TOML or JSON plans file) or the name of an installed plan source plugin,
    such as ``mingstreet``."""
    enabled: bool = True
    path: Path | None = None
    options: dict[str, str | int | bool | float] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _file_needs_path(self) -> Self:
        if self.kind == "file" and self.path is None:
            raise ValueError("a file plan source needs a path")
        return self


class CheckSettings(QMModel):
    """How close a fill must be to its plan before it is questioned."""

    price_tolerance_pct: Decimal = Field(default=Decimal(2), ge=0, le=100)
    """A fill this far outside the plan's price range is still within it."""
    size_tolerance_pct: Decimal = Field(default=Decimal(10), ge=0, le=1000)
    match_before_hours: int = Field(default=24, ge=0, le=24 * 30)
    """A fill matches a plan made up to this long after it (a plan written just after)."""
    match_after_days: int = Field(default=10, ge=1, le=365)
    """A fill matches a plan made up to this long before it, when the plan gives no deadline."""
    late_grace_minutes: int = Field(default=15, ge=0, le=24 * 60)
    """A fill this soon after the plan's deadline is not called late."""
    journal_hours: int = Field(default=48, ge=1, le=24 * 30)
    """A journal note this long before (or a day after) an entry counts as its note."""
    signal_hours: int = Field(default=72, ge=1, le=24 * 30)
    """A signal this long before an entry is the one the entry is checked against."""
    lookback_days: int = Field(default=30, ge=1, le=3650)
    """Each check run looks at positions opened in this many days."""
    max_questions: int = Field(default=5, ge=1, le=50)
    """At most this many new questions per run (the most severe first)."""


class TradeSettings(QMModel):
    enabled: bool = False
    """The switch for all trade reading. Off until the user turns it on."""
    sources: list[TradeSourceConfig] = Field(default_factory=list)
    plans: list[PlanSourceConfig] = Field(default_factory=list)
    checks: CheckSettings = Field(default_factory=CheckSettings)
    last_changed: AwareDatetime | None = None

    @model_validator(mode="after")
    def _unique_names(self) -> Self:
        for label, names in (
            ("source", [s.name for s in self.sources]),
            ("plan source", [p.name for p in self.plans]),
        ):
            dupes = sorted({n for n in names if names.count(n) > 1})
            if dupes:
                raise ValueError(f"two {label}s are named {dupes[0]!r}")
        return self

    def active_sources(self) -> list[TradeSourceConfig]:
        """Sources QuestionMe may read now: none unless trade reading is on."""
        if not self.enabled:
            return []
        return [s for s in self.sources if s.enabled]

    def active_plans(self) -> list[PlanSourceConfig]:
        if not self.enabled:
            return []
        return [p for p in self.plans if p.enabled]

    def source(self, name: str) -> TradeSourceConfig | None:
        return next((s for s in self.sources if s.name == name), None)

    def with_source(self, source: TradeSourceConfig, *, now: datetime) -> TradeSettings:
        others = [s for s in self.sources if s.name != source.name]
        return self.model_copy(
            update={"enabled": True, "sources": [*others, source], "last_changed": now}
        )
