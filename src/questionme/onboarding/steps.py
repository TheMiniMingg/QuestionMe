"""The steps ``questionme setup`` runs after the model is chosen.

Each step is safe to run again: it notices what is already done and leaves it alone. Each
returns one line for setup's summary. Steps that change something outside the data folder
(Claude's settings, the scheduler agent, Homebrew) say exactly what they changed.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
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
                    "neither Claude Code nor the Claude desktop app was found, so use "
                    "QuestionMe from the command line or its web page (`questionme open`). "
                    "After installing one, run `questionme setup` again; for Claude Code "
                    "installed where setup cannot see it: "
                    "`claude mcp add --scope user questionme -- {argv}`",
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
    """The exams that have not switched their topic on for every model a review uses yet
    (never taken, taken only on an earlier version of the exam, or below the pass mark):
    pack id to the number of questions all those models still have to answer (empty:
    nothing to do)."""
    from questionme.exams.framework import PackExam
    from questionme.exams.standing import current_exams, on_for
    from questionme.packs.configured import exam_packs, load_installed
    from questionme.store import Store

    if settings.default_model is None:
        return {}
    choices = [c for c in settings.review_models() if c.provider.value != "mock"]
    if not choices:
        return {}
    packs = [p for p in exam_packs(load_installed(settings)) if isinstance(p.exam(), PackExam)]
    exams = current_exams(packs)
    todo: dict[str, int] = {}
    with Store.open(base) as store:
        for choice in choices:
            on = on_for(store, choice.provider.value, choice.model, exams, settings)
            for p in packs:
                if p.domain not in on:
                    todo[p.id] = todo.get(p.id, 0) + exams[p.domain].items_per_run
    return {p.id: todo[p.id] for p in packs if p.id in todo}


def published_spare(settings: Any, base: Path | None = None) -> bool:
    """Whether runs published with QuestionMe leave the models reviews use no exams to take,
    where they would otherwise still have some."""
    if settings.default_model is None or not settings.review.published_exams:
        return False
    own_only = settings.model_copy(
        update={"review": settings.review.model_copy(update={"published_exams": False})}
    )
    return not exams_to_take(settings, base) and bool(exams_to_take(own_only, base))


def start_exams_in_background(base: Path | None = None) -> StepResult:
    """``questionme exams run --yes`` in the background; its output goes to the logs.

    Without pack ids it takes only the exams not passed yet, for each model a review uses
    (:func:`exams_to_take` lists them): running setup again must not pay for an exam a model
    has already passed, and pack ids would make every model take them."""
    from questionme.config.paths import data_dir
    from questionme.onboarding.install import questionme_argv

    logs = (base or data_dir()) / "logs"
    logs.mkdir(mode=0o700, parents=True, exist_ok=True)
    log_path = logs / "exams.log"
    with open(log_path, "a", encoding="utf-8") as log:
        subprocess.Popen(  # noqa: S603 - our own program, fixed arguments
            [*questionme_argv(), "exams", "run", "--yes"],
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
