"""Schedule settings: which jobs run, when, and how results reach the user.

Kept in ``schedule.json`` in the data folder, next to ``settings.json`` and under the same
rules: never inside a git working tree, never a secret (a key-like value is refused).
Everything has a working default, so the scheduler runs with no file at all.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from datetime import date, time
from decimal import Decimal
from pathlib import Path

from pydantic import Field, ValidationError, ValidationInfo, field_validator

from questionme.config.paths import data_dir, ensure_outside_git
from questionme.config.secrets import looks_like_secret
from questionme.i18n import N_, tr
from questionme.schemas import QMModel

SCHEDULE_FILENAME = "schedule.json"
_HHMM = r"^([01]\d|2[0-3]):[0-5]\d$"


class ScheduleSettingsError(RuntimeError):
    pass


def _clock_times(values: list[str]) -> list[str]:
    """Times of day, as ``HH:MM``. A bad one is refused when the file is read; left to the
    scheduler it failed that job at every tick and broke ``schedule status``. Accepts what
    the cadence accepts (``8``, ``8:15``)."""
    out = []
    for value in values:
        hours, _, minutes = str(value).partition(":")
        try:
            at = time(int(hours), int(minutes or 0))
        except ValueError:
            raise ValueError(f"{value!r} is not a time of day such as 08:15") from None
        out.append(at.strftime("%H:%M"))
    return out


#: What the decision sweep can read (``sweep.sources``).
SWEEP_SOURCES = ("journal", "trades", "engines", "owner_controls", "data_health")
#: How a journal call can be marked (``postmortem.journal_outcomes``).
JOURNAL_OUTCOMES = ("right", "wrong", "mixed")


def _one_of(allowed: tuple[str, ...]) -> Callable[[list[str]], list[str]]:
    """A validator for a list of names from ``allowed``. A misspelt name is refused when the
    file is read: left alone, it quietly turned that source or outcome off."""

    def check(values: list[str]) -> list[str]:
        out = []
        for value in values:
            name = str(value).strip().lower()
            if name not in allowed:
                raise ValueError(f"{value!r} is not one of {', '.join(allowed)}")
            if name not in out:
                out.append(name)
        return out

    return check


#: Validation context for settings read back from the file (see ``DigestSettings``).
SAVED = "saved"


class DigestSettings(QMModel):
    at: str = Field(default="08:45", pattern=_HHMM)
    """Time (ET) on trading days: after Mingstreet's evening build and morning audit, before
    the 09:30 open."""
    max_questions: int = Field(default=5, ge=1, le=10)
    copy_to: Path | None = None
    """Also write each digest here (for example a synced notes folder). Outside git only."""

    @field_validator("copy_to")
    @classmethod
    def _outside_git(cls, value: Path | None, info: ValidationInfo) -> Path | None:
        if value is None:
            return None
        if isinstance(info.context, dict) and info.context.get(SAVED):
            # Read from the settings file: checked again at each copy, so a folder that
            # later became part of a git tree stops the copy only, not every scheduled job.
            return value
        return ensure_outside_git(value, N_("digest folder"))


class NotificationSettings(QMModel):
    desktop: bool = True
    quiet_start: str | None = Field(default="22:00", pattern=_HHMM)
    """Local time after which only critical notifications are shown (until quiet_end)."""
    quiet_end: str | None = Field(default="07:00", pattern=_HHMM)
    critical_at_once: bool = True
    """A critical, evidence-backed question from any review is pushed at once."""
    data_problems_at_once: bool = True
    """A high or critical, evidence-backed data problem is pushed as soon as a review finds
    it, not left for the digest (held to the first tick after quiet hours)."""


class TopPicksSettings(QMModel):
    times: list[str] = Field(default_factory=lambda: ["11:00", "15:30"])
    """Mingstreet's Top Picks runs (ET, trading days)."""
    wait_minutes: int = Field(default=60, ge=5, le=240)
    """How long to keep checking for the run's results before calling it missed."""
    include_watch: bool = False
    """Also question picks in the watch group, not only actionable picks and new trades."""
    max_questions: int = Field(default=3, ge=1, le=3)

    _times = field_validator("times")(_clock_times)


class SweepSettings(QMModel):
    times: list[str] = Field(default_factory=lambda: ["08:15", "12:30", "16:30"])
    """When decision sources are swept (ET, trading days). The 08:15 sweep feeds the digest."""
    sources: list[str] = Field(default_factory=lambda: list(SWEEP_SOURCES))
    journal_authors: list[str] = Field(default_factory=list)
    """Only journal entries by these authors (part of the name). Empty means every author."""
    review_new_journal_calls: bool = True
    review_new_trades: bool = True
    first_lookback_days: int = Field(default=3, ge=1, le=14)
    """How far back the very first sweep looks."""
    position_events: bool = True
    """Read the events ahead for every name in your open book (earnings, company events, and
    big news the price has not taken in yet) and queue a quick review for each new one, at
    most three per sweep (Roadmap v3: "open positions with events ahead", "earnings on a
    held name")."""
    events_ahead_days: int = Field(default=7, ge=1, le=30)
    """How many days ahead an event counts."""
    tests_due: bool = True
    """Read the Owner Lab evidence board and queue a quick review when a test is ready to
    read, comes due within ``tests_due_days`` or is past its due date (Roadmap v3: "tests
    coming due", "a test reaching its read date")."""
    tests_due_days: int = Field(default=3, ge=0, le=30)

    _times = field_validator("times")(_clock_times)
    _sources = field_validator("sources")(_one_of(SWEEP_SOURCES))


class PostmortemSettings(QMModel):
    top_picks: bool = True
    """A postmortem review for every closed Top Pick."""
    engine_loss_pct: float = Field(default=-25.0, le=0)
    """A postmortem review for an engine trade that closed at or below this result."""
    journal_outcomes: list[str] = Field(default_factory=lambda: ["wrong", "mixed"])
    """A postmortem review for a journal call marked with one of these. A call marked wrong
    is logged as a problem either way."""
    log_problem_loss_pct: float = Field(default=-25.0, le=0)
    """A closed trade at or below this result is logged as a problem (with suggested earlier
    questions for you to confirm), so the caught-before rate counts it. This holds whatever
    the review settings above say: they only choose which outcomes also get a review."""

    _outcomes = field_validator("journal_outcomes")(_one_of(JOURNAL_OUTCOMES))


class LearningSettings(QMModel):
    day: int = Field(default=1, ge=1, le=28)
    at: str = Field(default="18:00", pattern=_HHMM)
    min_questions: int = Field(default=5, ge=1)
    """A check needs at least this many answered questions before a change is proposed."""


class ScheduleSettings(QMModel):
    enabled: dict[str, bool] = Field(default_factory=dict)
    """Turn a job on or off by name; jobs not listed use their own default."""
    digest: DigestSettings = Field(default_factory=DigestSettings)
    notifications: NotificationSettings = Field(default_factory=NotificationSettings)
    top_picks: TopPicksSettings = Field(default_factory=TopPicksSettings)
    sweep: SweepSettings = Field(default_factory=SweepSettings)
    postmortem: PostmortemSettings = Field(default_factory=PostmortemSettings)
    learning: LearningSettings = Field(default_factory=LearningSettings)
    review_cost_usd: Decimal = Field(default=Decimal("1.00"), ge=0)
    """Budget per scheduled review (spend caps in settings.json still apply on top)."""
    max_reviews_per_day: int = Field(default=20, ge=0, le=500)
    """Scheduled reviews queued per day, across all jobs. Over it, items wait for the digest."""
    max_running_reviews: int = Field(default=2, ge=1, le=8)
    extra_closures: list[date] = Field(default_factory=list)
    """Unscheduled market closures (the calendar knows the regular holidays)."""


def schedule_settings_path(base: Path | None = None) -> Path:
    return (base if base is not None else data_dir()) / SCHEDULE_FILENAME


def load_schedule_settings(base: Path | None = None) -> ScheduleSettings:
    path = schedule_settings_path(base)
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ScheduleSettings()
    try:
        return ScheduleSettings.model_validate_json(raw, context={SAVED: True})
    except ValidationError as exc:
        raise ScheduleSettingsError(
            tr("{path} is not valid schedule settings:", path=path) + f"\n{exc}"
        ) from exc


def save_schedule_settings(settings: ScheduleSettings, base: Path | None = None) -> Path:
    text = settings.model_dump_json(indent=2)
    if looks_like_secret(text):
        raise ScheduleSettingsError(
            tr("Refusing to save schedule settings: a value looks like a key or token.")
        )
    folder = ensure_outside_git(base if base is not None else data_dir(), N_("settings folder"))
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".schedule-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, folder / SCHEDULE_FILENAME)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return folder / SCHEDULE_FILENAME
