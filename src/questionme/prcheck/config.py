"""Settings for the PR check, read from a TOML file in the private repo.

The file holds no secrets: the model key comes from a GitHub secret passed as an environment
variable (see ``docs/pr-check.md``). Relative paths are resolved against the file's folder,
and every path must stay inside it, so a config cannot point the check at files elsewhere on
the runner.

Example (``questionme-pr-check.toml`` in the private repo)::

    [model]
    provider = "anthropic"
    model = "claude-sonnet-5-5"

    [review]
    depth = "quick"
    max_questions = 5
    max_cost_usd = "1.00"           # every call is checked against it before it is sent
    exam_results = "exam-results.json"

    [packs]
    dirs = ["packs"]
    knowledge = ["knowledge"]

    [packs.thresholds]
    FIN-FA-002 = { buyback_share_of_fcf = 0.3 }

    [comment]
    allow_public = false
"""

from __future__ import annotations

import tomllib
from decimal import Decimal
from pathlib import Path
from typing import Self

from pydantic import Field, StrictFloat, ValidationError, field_validator, model_validator

from questionme.config.secrets import looks_like_secret
from questionme.config.settings import ProviderKind, clean_thresholds
from questionme.prcheck.diff import DEFAULT_EXCLUDE
from questionme.schemas import QMModel, ReviewDepth

DEFAULT_CONFIG_NAME = "questionme-pr-check.toml"


class PRCheckConfigError(ValueError):
    pass


class ModelSection(QMModel):
    provider: ProviderKind = ProviderKind.MOCK
    model: str = Field(default="mock-1.0.0", min_length=1, max_length=200)
    base_url: str | None = Field(default=None, max_length=500)
    """Only for ``openai_compatible``; must be https."""
    price_in: Decimal | None = Field(default=None, ge=0, le=1000)
    """The model's price per million input tokens, from the provider's price page. Needed
    for a model QuestionMe has no price for (most ``openai_compatible`` ones): without it
    every call is costed at the highest rate, and ``max_cost_usd`` stops the check early."""
    price_out: Decimal | None = Field(default=None, ge=0, le=1000)
    """The model's price per million output tokens (see ``price_in``)."""

    @field_validator("base_url")
    @classmethod
    def _https(cls, value: str | None) -> str | None:
        if value is not None and not value.startswith("https://"):
            raise ValueError("base_url must use https")
        return value

    @model_validator(mode="after")
    def _both_prices(self) -> Self:
        if (self.price_in is None) != (self.price_out is None):
            raise ValueError("set price_in and price_out together")
        return self


class ReviewSection(QMModel):
    depth: ReviewDepth = ReviewDepth.QUICK
    max_questions: int = Field(default=5, ge=1, le=10)
    """A PR comment stays short: at most 10 questions."""
    max_cost_usd: Decimal = Field(default=Decimal("1.00"), ge=0, le=50)
    max_seconds: int = Field(default=600, ge=30, le=3600)
    max_tool_calls: int = Field(default=80, ge=1, le=500)
    require_exams: bool = True
    """Only switch on domains whose exam the model passed (the competence gate)."""
    exam_results: str | None = None
    """JSON file of passed exam results, from ``questionme pr-check export-exams``."""
    published_exams: bool = True
    """Also count the exam runs published with QuestionMe for this provider, model and
    server (:mod:`questionme.exams.published`)."""


class PacksSection(QMModel):
    builtin: bool = True
    """Load the packs shipped with QuestionMe."""
    dirs: list[str] = Field(default_factory=list)
    """Private pack folders (W7 format), or folders holding several of them."""
    knowledge: list[str] = Field(default_factory=list)
    """Folders of Markdown knowledge notes shown to the review as context."""
    max_knowledge_chars: int = Field(default=40_000, ge=0, le=200_000)
    thresholds: dict[str, dict[str, StrictFloat]] = Field(default_factory=dict)
    """The repository's own trigger thresholds, keyed by check id and then threshold key
    (as in settings, see docs/thresholds.md). One that no loaded check has stops the check
    with a clear error rather than being skipped."""

    @field_validator("thresholds")
    @classmethod
    def _valid_thresholds(cls, value: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
        return clean_thresholds(value, "packs.thresholds")


class DiffSection(QMModel):
    exclude: list[str] = Field(default_factory=lambda: list(DEFAULT_EXCLUDE))
    extra_exclude: list[str] = Field(default_factory=list)
    max_files: int = Field(default=300, ge=1, le=3000)
    max_patch_chars: int = Field(default=60_000, ge=1000, le=1_000_000)

    @property
    def patterns(self) -> list[str]:
        return [*self.exclude, *self.extra_exclude]


class CommentSection(QMModel):
    allow_public: bool = False
    """Post on a public repository too. Off by default: a PR comment is visible to everyone
    who can see the repository."""
    show_findings: bool = True
    """List what the check settled itself, in a collapsed section."""


class PRCheckConfig(QMModel):
    model: ModelSection = Field(default_factory=ModelSection)
    review: ReviewSection = Field(default_factory=ReviewSection)
    packs: PacksSection = Field(default_factory=PacksSection)
    diff: DiffSection = Field(default_factory=DiffSection)
    comment: CommentSection = Field(default_factory=CommentSection)
    base_dir: Path | None = Field(default=None, exclude=True)
    """Folder relative paths resolve against (the config file's folder)."""

    def resolve(self, relative: str) -> Path:
        """``relative`` resolved inside ``base_dir``; anything that escapes it is refused."""
        base = (self.base_dir or Path.cwd()).resolve()
        path = (base / relative).resolve()
        if path != base and base not in path.parents:
            raise PRCheckConfigError(f"{relative!r} is outside the config folder {base}")
        return path


def load_config(path: Path | str | None) -> PRCheckConfig:
    """Read the config file; ``None`` gives the defaults (mock provider)."""
    if path is None:
        return PRCheckConfig()
    file = Path(path)
    try:
        text = file.read_text(encoding="utf-8")
        raw = tomllib.loads(text)
    except FileNotFoundError as exc:
        raise PRCheckConfigError(f"config file {file} not found") from exc
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise PRCheckConfigError(f"{file}: {exc}") from exc
    if looks_like_secret(text):
        raise PRCheckConfigError(
            f"{file} contains something that looks like a key; keys belong in GitHub secrets"
        )
    try:
        config = PRCheckConfig.model_validate(raw)
    except ValidationError as exc:
        raise PRCheckConfigError(f"{file}: {exc}") from exc
    return config.model_copy(update={"base_dir": file.resolve().parent})
