"""The steps ``questionme setup`` runs after the model is chosen.

Each step is safe to run again: it notices what is already done and leaves it alone. Each
returns one line for setup's summary. Steps that change something outside the data folder
(Claude's settings, the scheduler agent, Homebrew) say exactly what they changed.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from questionme.i18n import N_, labelled, tr

Runner = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]


def _run(argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed programs and arguments, no shell
        list(argv), capture_output=True, text=True, timeout=600, check=False
    )


@dataclass(frozen=True)
class StepResult:
    name: str
    ok: bool
    detail: str

    def line(self) -> str:
        return f"  {'✓' if self.ok else '!'} {labelled(tr(self.name), self.detail)}"


#: Step names, translated when shown.
NAMES = (N_("Claude"), N_("Claude Code"), N_("Claude desktop app"), N_("Exams"))


# --------------------------------------------------------------------------------------
# Claude
# --------------------------------------------------------------------------------------


def register_with_claude() -> list[StepResult]:
    from questionme.onboarding import claude

    out: list[StepResult] = []
    for reg in claude.register_everywhere():
        if reg.state == "not_installed":
            continue
        verb = {
            "added": tr("added"),
            "updated": tr("updated to this install"),
            "already": tr("already added"),
        }
        detail = verb.get(reg.state, reg.detail)
        if reg.state in ("added", "updated") and reg.detail:
            detail += tr(" ({detail})", detail=tr(reg.detail))
        failed = tr("failed: {detail}", detail=reg.detail)
        out.append(StepResult(reg.app, reg.ok, detail if reg.ok else failed))
    if not out:
        out.append(
            StepResult(
                "Claude",
                False,
                tr(
                    "neither Claude Code nor the Claude desktop app was found; add QuestionMe "
                    "later with `claude mcp add --scope user questionme -- {argv}`",
                    argv=" ".join(claude.server_argv()),
                ),
            )
        )
    return out


# --------------------------------------------------------------------------------------
# Scheduler
# --------------------------------------------------------------------------------------


def install_scheduler() -> StepResult:
    from questionme.schedule.install import install

    try:
        result = install()
    except RuntimeError as exc:
        return StepResult("Scheduler", False, str(exc))
    if not result.loaded:
        return StepResult("Scheduler", False, result.message)
    return StepResult(
        "Scheduler",
        True,
        tr(
            "runs every 5 minutes in the background and catches up after sleep "
            "(digest 08:45 ET on trading days; only critical items pop up)"
        ),
    )


# --------------------------------------------------------------------------------------
# Notifications
# --------------------------------------------------------------------------------------


def clickable_notifications(*, install: bool, run: Runner | None = None) -> StepResult | None:
    """On macOS, ``terminal-notifier`` makes a notification click open your questions.
    Installs it with Homebrew only when ``install`` is true (you said yes)."""
    if sys.platform != "darwin" or shutil.which("terminal-notifier"):
        return None
    brew = shutil.which("brew") or next(
        (p for p in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew") if Path(p).is_file()),
        None,
    )
    if not install or brew is None:
        return StepResult(
            "Notifications",
            False,
            tr("they show, but a click opens nothing; `brew install terminal-notifier` fixes that"),
        )
    run = run or _run  # looked up now, so a test can replace it
    out = run([brew, "install", "terminal-notifier"])
    if out.returncode != 0:
        return StepResult(
            "Notifications",
            False,
            tr(
                "`brew install terminal-notifier` failed: {error}",
                error=(out.stderr or out.stdout).strip()[:200],
            ),
        )
    return StepResult("Notifications", True, tr("a click opens your questions"))


def brew_can_install_notifier() -> bool:
    return (
        sys.platform == "darwin"
        and shutil.which("terminal-notifier") is None
        and (
            shutil.which("brew") is not None
            or any(Path(p).is_file() for p in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew"))
        )
    )


# --------------------------------------------------------------------------------------
# Exams
# --------------------------------------------------------------------------------------


def exams_to_take(settings: Any, base: Path | None = None) -> dict[str, int]:
    """The exams the review model has not passed yet: pack id to its number of questions
    (empty: nothing to do)."""
    from questionme.exams.framework import PackExam
    from questionme.packs.loader import load_packs
    from questionme.review.loop import is_version_of
    from questionme.store import Store

    if settings.default_model is None:
        return {}
    choice = settings.model_for("review")
    if choice.provider.value == "mock":
        return {}
    with Store.open(base) as store:
        passed = {
            r.domain
            for r in store.exam_results.find(provider=choice.provider.value)
            if r.passed and is_version_of(r.model, choice.model)
        }
    todo: dict[str, int] = {}
    for pack in load_packs():
        exam = pack.exam()
        if isinstance(exam, PackExam) and pack.domain not in passed:
            todo[pack.id] = exam.items_per_run
    return todo


def start_exams_in_background(packs: Iterable[str], base: Path | None = None) -> StepResult:
    """``questionme exams run --yes <packs>`` in the background; its output goes to the logs.

    Only ``packs`` (the exams not passed yet) are taken: running setup again must not pay
    for every exam the model has already passed."""
    from questionme.config.paths import data_dir
    from questionme.onboarding.install import questionme_argv

    logs = (base or data_dir()) / "logs"
    logs.mkdir(mode=0o700, parents=True, exist_ok=True)
    log_path = logs / "exams.log"
    with open(log_path, "a", encoding="utf-8") as log:
        subprocess.Popen(  # noqa: S603 - our own program, fixed arguments
            [*questionme_argv(), "exams", "run", "--yes", *packs],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            close_fds=True,
        )
    return StepResult(
        "Exams",
        True,
        tr(
            "running in the background (progress: {log}; `questionme exams` shows results)",
            log=log_path,
        ),
    )
