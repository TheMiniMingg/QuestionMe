"""Settings: everything QuestionMe is configured with, except secrets.

Settings live in ``settings.json`` in the data folder (never in a repository; the data folder
refuses git working trees). Secrets live in the keychain or environment
(:mod:`questionme.config.secrets`); :func:`save_settings` refuses to write anything that
looks like a key, so a pasted key can never end up in this file.

Spend caps here are enforced in code by the model client (:mod:`questionme.models.client`),
not by instructions to a model.
"""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Self
from urllib.parse import urlsplit

from pydantic import Field, StrictFloat, ValidationError, field_validator, model_validator

from questionme.config.display import DisplaySettings
from questionme.config.paths import data_dir, ensure_outside_git
from questionme.config.priorities import Priority, validate_priorities
from questionme.config.secrets import SecretName, contains_known_secret, looks_like_secret
from questionme.i18n import N_, list_sep, tr
from questionme.schemas import Domain, QMModel, ReviewScope

if TYPE_CHECKING:
    from questionme.brokers.settings import TradeSettings
    from questionme.connectors.registry import ConnectorSettings

#: A check id (``FIN-FA-002``) and a threshold key (``buyback_share_of_fcf``).
CHECK_ID = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+$")
THRESHOLD_KEY = re.compile(r"^[a-z_][a-z0-9_]*$")


def clean_thresholds(
    value: dict[str, dict[str, float]], where: str = "thresholds"
) -> dict[str, dict[str, float]]:
    """Check the shape of a thresholds map (check id, then key, then a finite number) and
    drop checks with no values. Whether each check and key exists is checked against the
    packs, by ``questionme.packs.thresholds.override_problems``."""
    out: dict[str, dict[str, float]] = {}
    for check_id, values in value.items():
        if not CHECK_ID.match(check_id):
            raise ValueError(f"{where}: {check_id!r} is not a check id (like FIN-FA-002)")
        for key, number in values.items():
            if not THRESHOLD_KEY.match(key):
                raise ValueError(
                    f"{where}: {check_id} {key!r} is not a threshold key "
                    "(`questionme thresholds list` shows them)"
                )
            if not math.isfinite(number):
                raise ValueError(f"{where}: {check_id} {key} must be a finite number")
        if values:
            out[check_id] = dict(values)
    return out


SETTINGS_FILENAME = "settings.json"
SETTINGS_FORMAT_VERSION = 1
#: ``question_style``: at most this many entries, each at most this many characters.
MAX_STYLE_LINES = 20
MAX_STYLE_CHARS = 300


class SettingsError(RuntimeError):
    pass


class ProviderKind(StrEnum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    OPENAI_COMPATIBLE = "openai_compatible"
    """Any server speaking the OpenAI Chat Completions API (Ollama, LM Studio, vLLM...)."""
    MOCK = "mock"
    """Deterministic offline provider for tests and demos. Costs are simulated."""


#: Which secret holds each provider's key (``None``: the provider needs no key).
PROVIDER_SECRET: dict[ProviderKind, SecretName | None] = {
    ProviderKind.ANTHROPIC: SecretName.ANTHROPIC_API_KEY,
    ProviderKind.OPENAI: SecretName.OPENAI_API_KEY,
    ProviderKind.OPENAI_COMPATIBLE: SecretName.OPENAI_COMPATIBLE_API_KEY,
    ProviderKind.MOCK: None,
}

#: Suggested model per provider for a first setup. Users can pick any model.
DEFAULT_MODELS: dict[ProviderKind, str] = {
    ProviderKind.ANTHROPIC: "claude-opus-5-5",
    ProviderKind.OPENAI: "gpt-6.2-sol",
    ProviderKind.MOCK: "mock",
}


class ModelChoice(QMModel):
    provider: ProviderKind
    model: str = Field(min_length=1, max_length=200)

    @property
    def label(self) -> str:
        return f"{self.provider.value} {self.model}"


#: The model steps of a review, in the order a review runs them, with what each does. Each
#: can have its own model (``step_models["review:<step>"]``); the rest use the review model.
REVIEW_STEPS: dict[str, str] = {
    "frame": N_("reads the target and maps what it claims"),
    "select_checks": N_("picks which knowledge-pack checks apply"),
    "hypothesize": N_("proposes what could be wrong or assumed"),
    "investigate": N_("plans the read-only lookups that test each concern"),
    "extract_facts": N_("pulls the numbers a pack check needs from what was read"),
    "evaluate": N_("judges whether the evidence settles a concern"),
    "ask": N_("writes the questions"),
    "self_answer": N_("checks whether QuestionMe could answer a question itself"),
    "sharpen": N_("rewrites a vague question to name what is involved"),
    "clarify": N_("words a question when the target itself is unclear"),
}
REVIEW_STEP_PREFIX = "review:"


class ProviderConfig(QMModel):
    base_url: str | None = Field(default=None, max_length=500)
    """Required for ``openai_compatible``; optional for the others (a proxy or gateway)."""
    max_retries: int = Field(default=2, ge=0, le=10)
    """Retries done by the provider SDK on rate limits, overloads and network errors."""
    timeout_s: float = Field(default=600, gt=0, le=3600)

    @field_validator("base_url")
    @classmethod
    def _plain_http_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parts = urlsplit(value)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise ValueError("base_url must be an http(s) URL")
        if parts.username or parts.password or parts.query or parts.fragment:
            raise ValueError(
                "base_url must not carry credentials, a query or a fragment; keys belong in "
                "the keychain"
            )
        return value.rstrip("/")


class SpendCaps(QMModel):
    """Dollar limits checked before every model call, against worst-case cost."""

    per_review_usd: Decimal = Field(default=Decimal("2.00"), ge=0)
    """Used when a review has no budget of its own."""
    monthly_usd: Decimal | None = Field(default=Decimal("50.00"), ge=0)
    """Calendar month in UTC. ``None`` means no monthly cap."""
    per_call_usd: Decimal | None = Field(default=Decimal("2.00"), ge=0)
    """Worst-case cost of a single call. ``None`` means no per-call cap."""


class PriceOverride(QMModel):
    """A price for a model the built-in table lacks or has wrong (dollars per 1M tokens)."""

    provider: ProviderKind
    model: str = Field(min_length=1, max_length=200)
    input_per_mtok: Decimal = Field(ge=0)
    output_per_mtok: Decimal = Field(ge=0)
    cached_input_per_mtok: Decimal | None = Field(default=None, ge=0)
    cache_write_per_mtok: Decimal | None = Field(default=None, ge=0)


_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SecEdgarContact(QMModel):
    """The name and email SEC EDGAR asks every automated client to declare."""

    name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=320)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        if not _EMAIL.match(value):
            raise ValueError("not an email address")
        return value

    def user_agent(self) -> str:
        return f"{self.name} {self.email}"


class BackupSettings(QMModel):
    folder: Path | None = None
    """Where scheduled backups go. Must be outside every git working tree."""
    every_hours: int = Field(default=24, ge=1, le=24 * 31)
    keep: int = Field(default=14, ge=1, le=1000)

    @field_validator("folder")
    @classmethod
    def _outside_git(cls, value: Path | None) -> Path | None:
        if value is None:
            return None
        return ensure_outside_git(value, N_("backup folder"))


class SandboxSettings(QMModel):
    model_code: bool = True
    """Let reviews write short calculations of their own when no tested function fits. They
    run only under OS isolation (macOS sandbox-exec, Linux user namespaces or Docker) in
    strict mode, and their numbers are labelled "computed ad hoc" wherever they appear."""


class ReviewDefaults(QMModel):
    """How every review runs unless the user says otherwise (Roadmap v3 operator controls:
    Preview and Scope)."""

    preview: bool = True
    """Before a review you start from the command line, show its scope, what it may read
    and its estimated cost, and ask before it runs. Scheduled reviews rely on the spend
    caps instead; ``questionme review --yes`` skips the question once."""
    skip_domains: list[Domain] = Field(default_factory=list, max_length=40)
    """Topics no review questions (``questionme review --skip-domain`` adds to these)."""
    skip_paths: list[str] = Field(default_factory=list, max_length=50)
    """File patterns no review reads, such as ``node_modules/*`` or ``*.ipynb``."""
    published_exams: bool = True
    """Count the exam runs published with QuestionMe (signed, on the same exam, model and
    server; :mod:`questionme.exams.published`) as if you had taken them, so a popular model
    needs no exams of your own. Off: only your own runs switch topics on."""

    @field_validator("skip_paths")
    @classmethod
    def _clean_paths(cls, values: list[str]) -> list[str]:
        return ReviewScope(skip_paths=values).skip_paths

    def scope(self) -> ReviewScope:
        """These defaults as a scope, to merge with what one review asks for."""
        return ReviewScope(skip_domains=self.skip_domains, skip_paths=self.skip_paths)


class PackSettings(QMModel):
    """Which packs reviews use (Roadmap v3 operator controls: "Packs: turn on or off; edit
    knowledge and checks"). See :mod:`questionme.packs.configured` and ``questionme packs``."""

    off: list[str] = Field(default_factory=list, max_length=500)
    """Pack ids (``backtesting``) or single check ids (``FIN-BT-003``) reviews leave out."""
    dirs: list[str] = Field(default_factory=list, max_length=20)
    """Folders with packs of the user's own: one pack (it has a ``pack.toml``) or packs one
    level down. A pack whose id is a built-in one replaces it."""

    @field_validator("off")
    @classmethod
    def _clean_off(cls, values: list[str]) -> list[str]:
        out: list[str] = []
        for value in values:
            name = value.strip()
            if not name:
                continue
            if len(name) > 100 or any(c.isspace() for c in name):
                raise ValueError(f"{name[:40]!r} is not a pack or check id")
            if name not in out:
                out.append(name)
        return out

    @field_validator("dirs")
    @classmethod
    def _clean_dirs(cls, values: list[str]) -> list[str]:
        out: list[str] = []
        for value in values:
            folder = value.strip()
            if not folder:
                continue
            if len(folder) > 1000:
                raise ValueError("a pack folder path is too long")
            if folder not in out:
                out.append(folder)
        return out


#: What counts as engine or data code for the Claude Code hook (matched against the path
#: inside the repository, lower case).
CLAUDE_HOOK_PATHS = (
    "*engine*",
    "*backtest*",
    "*strateg*",
    "*signal*",
    "*pricing*",
    "*portfolio*",
    "*position*",
    "*risk*",
    "*data*",
    "*pipeline*",
    "*etl*",
    "*ingest*",
    "*.sql",
)
#: Never engine or data code, whatever the folder (docs and lock files).
CLAUDE_HOOK_SKIP = ("*.md", "*.rst", "*.txt", "*.lock", "*.png", "*.jpg", "*.svg")


class ClaudeHookSettings(QMModel):
    """The optional Claude Code hook (Roadmap v3: "an optional hook (off by default) when
    Claude finishes a task that touches engine or data code"). See ``questionme hook`` and
    :mod:`questionme.onboarding.claude_hook`."""

    enabled: bool = False
    paths: list[str] = Field(default_factory=lambda: list(CLAUDE_HOOK_PATHS), max_length=100)
    """Patterns for engine or data code, matched against the changed file's path inside the
    repository (``fnmatch``, lower case)."""
    skip: list[str] = Field(default_factory=lambda: list(CLAUDE_HOOK_SKIP), max_length=100)
    """Patterns never raised (matched against the path or the file name)."""
    repos: list[str] = Field(default_factory=list, max_length=50)
    """Only these repositories (their top folders). Empty: any repository Claude works in."""

    @field_validator("paths", "skip")
    @classmethod
    def _clean_patterns(cls, values: list[str]) -> list[str]:
        out: list[str] = []
        for value in values:
            pattern = value.strip().lower()
            if not pattern:
                continue
            if len(pattern) > 200:
                raise ValueError("a pattern is too long")
            if pattern not in out:
                out.append(pattern)
        return out

    @field_validator("repos")
    @classmethod
    def _clean_repos(cls, values: list[str]) -> list[str]:
        out: list[str] = []
        for value in values:
            folder = value.strip()
            if not folder:
                continue
            if len(folder) > 1000:
                raise ValueError("a repository path is too long")
            if folder not in out:
                out.append(folder)
        return out


#: Free-data connector names a user can switch off (see ``connectors/free_data``).
FREE_DATA_NAMES = ("fred", "edgar", "treasury", "bls", "bea", "cftc", "finra", "fedreg")


class FreeDataSettings(QMModel):
    """Which free public-data sources reviews may look things up in.

    Sources that need a key or contact join once it is set; the keyless ones are on unless
    named here. A lookup tells that source which series or symbol you are looking at.
    """

    disabled: list[str] = Field(default_factory=list)

    @field_validator("disabled")
    @classmethod
    def _known(cls, value: list[str]) -> list[str]:
        unknown = sorted(set(value) - set(FREE_DATA_NAMES))
        if unknown:
            raise ValueError(f"unknown free-data sources {unknown}; known: {FREE_DATA_NAMES}")
        return sorted(set(value))


#: The kinds of source a ``source_policies`` key can name (the part before ``:``).
POLICY_SCHEMES = frozenset(
    {"file", "git", "github", "mcp", "mingstreet", "http", "https", "alfred", *FREE_DATA_NAMES}
)


class SourcePolicy(StrEnum):
    """Whether content from a source may be sent to a model."""

    ANY_MODEL = "any_model"
    LOCAL_ONLY = "local_only"
    """Only to a model running on this machine."""
    NEVER = "never"


class Settings(QMModel):
    format_version: int = SETTINGS_FORMAT_VERSION
    default_model: ModelChoice | None = None
    step_models: dict[str, ModelChoice] = Field(default_factory=dict)
    """Model per step. ``review`` is the model for every step of a review, and
    ``review:<step>`` (a name from :data:`REVIEW_STEPS`) one step's own. Other keys are a
    request purpose or a purpose prefix ending in ``:`` (``setup:`` matches
    ``setup:check``); the longest match wins. Exams examine every model a review uses."""
    providers: dict[ProviderKind, ProviderConfig] = Field(default_factory=dict)
    spend: SpendCaps = Field(default_factory=SpendCaps)
    prices: list[PriceOverride] = Field(default_factory=list)
    sec_edgar: SecEdgarContact | None = None
    free_data: FreeDataSettings = Field(default_factory=FreeDataSettings)
    backup: BackupSettings = Field(default_factory=BackupSettings)
    sandbox: SandboxSettings = Field(default_factory=SandboxSettings)
    review: ReviewDefaults = Field(default_factory=ReviewDefaults)
    """The preview before a review starts, and topics and files every review leaves out."""
    packs: PackSettings = Field(default_factory=PackSettings)
    """Packs and checks turned off, and folders with packs of the user's own."""
    claude_hook: ClaudeHookSettings = Field(default_factory=ClaudeHookSettings)
    """The optional Claude Code hook: off unless the user runs ``questionme hook on``."""
    source_policies: dict[str, SourcePolicy] = Field(default_factory=dict)
    """Keyed by source name, such as ``mcp:mingstreet`` or ``file``. A key also covers
    names under it (``mcp:mingstreet`` covers ``mcp:mingstreet/get_journal``). Sources
    without a policy may go to any configured model."""
    priorities: list[Priority] = Field(default_factory=list)
    """What matters most to the user (data, trade decisions, budget, ...): a question touching
    one is shown at its ``min_severity`` or higher and says so. See
    :mod:`questionme.config.priorities`."""
    display: DisplaySettings = Field(default_factory=DisplaySettings)
    """Language, theme, font, text size and spacing: see :mod:`questionme.config.display`."""
    question_style: list[str] = Field(default_factory=list)
    """How the user wants questions written, in their own words (for example "Name the
    models and trades involved" or "Ask what a choice was meant to achieve"). Shown to the
    steps that write questions, with what the user's answers and taps say; it shapes
    wording and emphasis, never the rules on evidence and numbers."""
    thresholds: dict[str, dict[str, StrictFloat]] = Field(default_factory=dict)
    """The user's own trigger thresholds, keyed by check id and then by threshold key
    (``{"FIN-FA-002": {"buyback_share_of_fcf": 0.3}}``). Every threshold, its key and its
    default are in docs/thresholds.md and ``questionme thresholds list``; one that no check
    has is skipped by reviews and flagged by ``questionme doctor``."""
    connectors: dict[str, Any] = Field(default_factory=dict)
    """What the user allowed QuestionMe to read: the fields of
    ``questionme.connectors.ConnectorSettings`` (names of secrets, never secrets). Kept as
    plain data so loading settings does not import every connector; validated on load."""
    trades: dict[str, Any] = Field(default_factory=dict)
    """Reading the user's own trades (``questionme.brokers.settings.TradeSettings``): off,
    and empty, until the user turns it on with ``questionme trades enable``. Plain data, like
    ``connectors``, so loading settings does not import the broker code."""

    @field_validator("priorities")
    @classmethod
    def _valid_priorities(cls, value: list[Priority]) -> list[Priority]:
        return validate_priorities(value)

    @field_validator("question_style")
    @classmethod
    def _valid_question_style(cls, value: list[str]) -> list[str]:
        out: list[str] = []
        for v in value:
            line = " ".join(v.split())
            if not line:
                continue
            if len(line) > MAX_STYLE_CHARS:
                raise ValueError(
                    f"question_style: each entry is at most {MAX_STYLE_CHARS} characters"
                )
            if line.lower() not in (o.lower() for o in out):
                out.append(line)
        if len(out) > MAX_STYLE_LINES:
            raise ValueError(f"question_style: at most {MAX_STYLE_LINES} entries")
        return out

    @field_validator("thresholds")
    @classmethod
    def _valid_thresholds(cls, value: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
        return clean_thresholds(value, "thresholds")

    @field_validator("step_models")
    @classmethod
    def _known_review_steps(cls, value: dict[str, ModelChoice]) -> dict[str, ModelChoice]:
        # A misspelt step would silently use the review model, so it is refused.
        for key in value:
            if key.startswith(REVIEW_STEP_PREFIX) and (
                key.removeprefix(REVIEW_STEP_PREFIX) not in REVIEW_STEPS
            ):
                raise ValueError(
                    f"step_models: {key!r} names no review step; the steps are "
                    + ", ".join(REVIEW_STEP_PREFIX + s for s in REVIEW_STEPS)
                )
        return value

    @field_validator("connectors")
    @classmethod
    def _valid_connectors(cls, value: dict[str, Any]) -> dict[str, Any]:
        if not value:
            return value
        from questionme.connectors.registry import ConnectorSettings

        return ConnectorSettings.model_validate(value).model_dump(mode="json")

    @field_validator("trades")
    @classmethod
    def _valid_trades(cls, value: dict[str, Any]) -> dict[str, Any]:
        if not value:
            return value
        from questionme.brokers.settings import TradeSettings

        return TradeSettings.model_validate(value).model_dump(mode="json")

    def trade_settings(self) -> TradeSettings:
        from questionme.brokers.settings import TradeSettings

        return TradeSettings.model_validate(self.trades)

    def connector_settings(self) -> ConnectorSettings:
        from questionme.connectors.registry import ConnectorSettings

        return ConnectorSettings.model_validate(self.connectors)

    @model_validator(mode="after")
    def _compatible_needs_url(self) -> Self:
        uses_compatible = any(
            c.provider is ProviderKind.OPENAI_COMPATIBLE
            for c in [self.default_model, *self.step_models.values()]
            if c is not None
        )
        cfg = self.providers.get(ProviderKind.OPENAI_COMPATIBLE)
        if uses_compatible and (cfg is None or cfg.base_url is None):
            raise ValueError(
                "the openai_compatible provider needs providers.openai_compatible.base_url"
            )
        return self

    def provider_config(self, kind: ProviderKind) -> ProviderConfig:
        return self.providers.get(kind, ProviderConfig())

    def model_for(self, purpose: str) -> ModelChoice:
        """The model configured for a step, falling back to the default model."""
        if purpose in self.step_models:
            return self.step_models[purpose]
        best: tuple[int, ModelChoice] | None = None
        for key, choice in self.step_models.items():
            if (
                key.endswith(":")
                and purpose.startswith(key)
                and (best is None or len(key) > best[0])
            ):
                best = (len(key), choice)
        if best is not None:
            return best[1]
        if self.default_model is None:
            raise SettingsError(tr("No model is configured. Run `questionme setup`."))
        return self.default_model

    def review_model_for(self, step: str) -> ModelChoice:
        """The model one review step uses: its own (``review:<step>``), else the review
        model (``review``, else the default)."""
        own = self.step_models.get(REVIEW_STEP_PREFIX + step)
        return own if own is not None else self.model_for("review")

    def review_models(self) -> list[ModelChoice]:
        """Every model a review uses, the one most steps use first. Each must pass a topic's
        exam for reviews to inspect that topic."""
        counts: dict[tuple[ProviderKind, str], int] = {}
        choices: dict[tuple[ProviderKind, str], ModelChoice] = {}
        for step in REVIEW_STEPS:
            choice = self.review_model_for(step)
            key = (choice.provider, choice.model)
            counts[key] = counts.get(key, 0) + 1
            choices.setdefault(key, choice)
        order = sorted(counts, key=lambda k: -counts[k])  # stable: ties keep step order
        return [choices[k] for k in order]

    def unmatched_source_policies(self) -> list[str]:
        """Keys of ``source_policies`` that name no source QuestionMe can read here: an
        unknown kind of source, or an MCP server that is not set up. Such a policy keeps
        nothing back, so content it was meant to protect goes to any model."""
        servers = {s.name for s in self.connector_settings().mcp_servers}
        out = []
        for key in self.source_policies:
            scheme, _, rest = key.partition(":")
            server = rest.split("/", 1)[0].split("@", 1)[0]
            if scheme not in POLICY_SCHEMES or (scheme == "mcp" and rest and server not in servers):
                out.append(key)
        return out

    def source_policy(self, source: str) -> SourcePolicy:
        best: tuple[int, SourcePolicy] | None = None
        for key, policy in self.source_policies.items():
            covers = source == key or source.startswith((key + "/", key + ":", key + "@"))
            if covers and (best is None or len(key) > best[0]):
                best = (len(key), policy)
        return best[1] if best else SourcePolicy.ANY_MODEL


def settings_path(base: Path | None = None) -> Path:
    return (base if base is not None else data_dir()) / SETTINGS_FILENAME


def load_settings(base: Path | None = None) -> Settings:
    """Settings from the data folder, or defaults when none are saved yet.

    A file that cannot be read or parsed is a :class:`SettingsError` that says how to get
    out of it: ``questionme setup`` reads the same file, so it cannot repair it in place.
    """
    path = settings_path(base)
    fix = "\n" + tr(
        "Fix the file by hand, or move it aside (for example to {name}) and run "
        "`questionme setup` to write a new one.",
        name=f"{path.name}.broken",
    )
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return Settings()
    except (OSError, UnicodeDecodeError) as exc:
        raise SettingsError(
            tr("{path} could not be read ({error}).", path=path, error=type(exc).__name__) + fix
        ) from exc
    try:
        return Settings.model_validate_json(raw)
    except ValidationError as exc:
        unknown = sorted(
            {
                str(err["loc"][0])
                for err in exc.errors()
                if err["type"] == "extra_forbidden" and len(err["loc"]) == 1
            }
        )
        newer = (
            "\n"
            + tr(
                N_(
                    "This version of QuestionMe ({version}) does not know {keys}. If a guide told "
                    "you to add it, it may describe a newer version than yours: update QuestionMe "
                    "(docs/install.md says how), or remove the setting."
                )
                if len(unknown) == 1
                else N_(
                    "This version of QuestionMe ({version}) does not know {keys}. If a guide told "
                    "you to add them, it may describe a newer version than yours: update "
                    "QuestionMe (docs/install.md says how), or remove the setting."
                ),
                version=_version(),
                keys=list_sep().join(repr(k) for k in unknown),
            )
            if unknown
            else ""
        )
        raise SettingsError(
            tr("{path} is not valid QuestionMe settings:", path=path) + f"\n{exc}{newer}{fix}"
        ) from exc


def _version() -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("questionme")
    except PackageNotFoundError:
        return tr("unknown version")


def check_no_secrets(settings: Settings, known_secrets: list[str] | None = None) -> str:
    """Serialise settings, refusing if anything in them looks like a key."""
    text = settings.model_dump_json(indent=2)
    if contains_known_secret(text, known_secrets or []) or looks_like_secret(text):
        raise SettingsError(
            tr(
                "Refusing to save settings: a value looks like a key or token. Keys go in the "
                "keychain (`questionme setup`) or an environment variable, never in settings."
            )
        )
    return text


def save_settings(
    settings: Settings, base: Path | None = None, *, known_secrets: list[str] | None = None
) -> Path:
    """Write settings atomically, readable only by this user. Refuses key-like values."""
    text = check_no_secrets(settings, known_secrets)
    folder = ensure_outside_git(base if base is not None else data_dir(), N_("settings folder"))
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / SETTINGS_FILENAME
    fd, tmp = tempfile.mkstemp(prefix=".settings-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return path


def settings_as_dict(settings: Settings) -> dict[str, object]:
    return json.loads(settings.model_dump_json())
