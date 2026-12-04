"""Installing the scheduler: a launchd agent on macOS, a systemd user timer on Linux.

The agent runs ``python -m questionme.schedule tick`` every 5 minutes, at login and when the
computer wakes (launchd runs a missed interval on wake; the tick then catches up in code).
The files hold no secret: keys stay in the keychain. Only ``QUESTIONME_DATA_DIR`` and
``QUESTIONME_ENGINE_FACTORY`` are copied from the installing shell, plus a ``PATH`` that
finds ``terminal-notifier`` when Homebrew installed it.
"""

from __future__ import annotations

import os
import plistlib
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from questionme.config.paths import data_dir
from questionme.i18n import N_, tr

LABEL = "io.github.questionme.scheduler"
UNIT = "questionme-scheduler"
INTERVAL_SECONDS = 300
COPIED_ENV = ("QUESTIONME_DATA_DIR", "QUESTIONME_ENGINE_FACTORY")
BOOTSTRAP_TRIES = 3
SAFE_PATH = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

Runner = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]


#: Lines that ``launchctl`` and ``systemctl`` print around the real error. The launchctl
#: one is wrong advice here: the agent belongs to you, and as root it would not load.
NOISE = ("Try re-running the command as root", "Created symlink", "Removed ")
LAUNCHD_FIX = N_(
    "Check that System Settings > General > Login Items & Extensions lets it run in the "
    "background (it may be listed as python3), then run `questionme schedule install`"
)
SYSTEMD_FIX = N_("Then run `questionme schedule install`")
NO_SYSTEMD_FIX = N_(
    "This system has no systemd user services, so run `questionme schedule tick` every "
    "5 minutes another way (cron, for example)"
)
SYSTEMD_BUS_FIX = N_(
    "It needs a systemd user session: log in normally (not over plain SSH), or run "
    "`loginctl enable-linger $USER`, then run `questionme schedule install`"
)


def error_text(result: subprocess.CompletedProcess[str], limit: int = 300) -> str:
    """The error a failed command printed, without the lines around it that hide it."""
    lines = [
        line.strip()
        for line in (result.stderr or result.stdout or "").splitlines()
        if line.strip() and not line.strip().startswith(NOISE)
    ]
    text = " ".join(lines).rstrip(".") or tr("exit status {code}", code=result.returncode)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def run_program(argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """Run a fixed program. A missing program (no systemd, as on WSL 1 or in a container)
    or one that hangs is a failed result, never an exception that ends setup."""
    try:
        return subprocess.run(  # noqa: S603 - fixed programs, no shell
            list(argv), capture_output=True, text=True, timeout=30, check=False
        )
    except FileNotFoundError:
        return subprocess.CompletedProcess(list(argv), 127, "", f"{argv[0]} was not found")
    except (OSError, subprocess.SubprocessError) as exc:
        return subprocess.CompletedProcess(list(argv), 1, "", f"{argv[0]}: {exc}")


_run = run_program  # what install() and friends call; tests replace it


@dataclass
class InstallResult:
    path: Path
    loaded: bool
    message: str


def program_arguments(python: str | None = None) -> list[str]:
    return [python or sys.executable, "-m", "questionme.schedule", "tick"]


def environment() -> dict[str, str]:
    env = {k: os.environ[k] for k in COPIED_ENV if os.environ.get(k)}
    env["PATH"] = SAFE_PATH
    return env


def logs_dir(base: Path | None = None) -> Path:
    folder = (base or data_dir()) / "logs"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder


def launchd_plist(*, python: str | None = None, base: Path | None = None) -> bytes:
    logs = logs_dir(base)
    plist = {
        "Label": LABEL,
        "ProgramArguments": program_arguments(python),
        "StartInterval": INTERVAL_SECONDS,
        "RunAtLoad": True,
        "ProcessType": "Background",
        "LowPriorityIO": True,
        "EnvironmentVariables": environment(),
        "StandardOutPath": str(logs / "scheduler.log"),
        "StandardErrorPath": str(logs / "scheduler.log"),
    }
    return plistlib.dumps(plist)


def launchd_path(home: Path | None = None) -> Path:
    return (home or Path.home()) / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def systemd_units(*, python: str | None = None) -> dict[str, str]:
    args = " ".join(_quote(a) for a in program_arguments(python))
    env = "\n".join(f"Environment={_quote(f'{k}={v}')}" for k, v in environment().items())
    service = (
        "[Unit]\nDescription=QuestionMe scheduler tick\n\n"
        f"[Service]\nType=oneshot\nExecStart={args}\n{env}\nNice=10\n"
    )
    timer = (
        "[Unit]\nDescription=Run the QuestionMe scheduler every 5 minutes\n\n"
        "[Timer]\nOnBootSec=2min\nOnUnitActiveSec=5min\nPersistent=true\n\n"
        "[Install]\nWantedBy=timers.target\n"
    )
    return {f"{UNIT}.service": service, f"{UNIT}.timer": timer}


def _quote(value: str) -> str:
    value = value.replace("%", "%%")  # systemd expands %-specifiers
    if value and all(c.isalnum() or c in "/._-=:%" for c in value):
        return value
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def systemd_dir(home: Path | None = None) -> Path:
    return (home or Path.home()) / ".config" / "systemd" / "user"


def install(
    *,
    home: Path | None = None,
    run: Runner | None = None,
    platform: str | None = None,
    python: str | None = None,
    base: Path | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> InstallResult:
    run = run or _run  # looked up now, so a test can replace it
    platform = platform or sys.platform
    if platform == "darwin":
        path = launchd_path(home)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(launchd_plist(python=python, base=base))
        os.chmod(path, 0o644)
        domain = f"gui/{os.getuid()}"
        run(["launchctl", "bootout", f"{domain}/{LABEL}"])  # an older copy, if loaded
        # bootout returns before launchd has finished removing the old copy, so a bootstrap
        # straight after it (setup run a second time) can fail with "5: Input/output error".
        for attempt in range(BOOTSTRAP_TRIES):
            result = run(["launchctl", "bootstrap", domain, str(path)])
            if result.returncode == 0:
                break
            if attempt + 1 < BOOTSTRAP_TRIES:
                sleep(1.0 + attempt)
        ok = result.returncode == 0
        msg = (
            N_("loaded")
            if ok
            else tr(
                "launchctl bootstrap failed: {error}. {fix}",
                error=error_text(result),
                fix=tr(LAUNCHD_FIX),
            )
        )
        return InstallResult(path, ok, msg)
    if platform.startswith("linux"):
        folder = systemd_dir(home)
        folder.mkdir(parents=True, exist_ok=True)
        for name, text in systemd_units(python=python).items():
            (folder / name).write_text(text, encoding="utf-8")
        run(["systemctl", "--user", "daemon-reload"])
        result = run(["systemctl", "--user", "enable", "--now", f"{UNIT}.timer"])
        ok = result.returncode == 0
        error = error_text(result)
        fix = (
            NO_SYSTEMD_FIX
            if result.returncode == 127
            else SYSTEMD_BUS_FIX
            if "bus" in error.lower()
            else SYSTEMD_FIX
        )
        msg = (
            N_("enabled")
            if ok
            else tr("systemctl failed: {error}. {fix}", error=error, fix=tr(fix))
        )
        return InstallResult(folder / f"{UNIT}.timer", ok, msg)
    raise RuntimeError(
        tr("scheduling is not supported on {platform} yet (macOS and Linux are)", platform=platform)
    )


def uninstall(
    *, home: Path | None = None, run: Runner | None = None, platform: str | None = None
) -> list[Path]:
    run = run or _run  # looked up now, so a test can replace it
    platform = platform or sys.platform
    removed: list[Path] = []
    if platform == "darwin":
        run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"])
        path = launchd_path(home)
        if path.exists():
            path.unlink()
            removed.append(path)
    elif platform.startswith("linux"):
        run(["systemctl", "--user", "disable", "--now", f"{UNIT}.timer"])
        for name in systemd_units():
            path = systemd_dir(home) / name
            if path.exists():
                path.unlink()
                removed.append(path)
        run(["systemctl", "--user", "daemon-reload"])
    return removed


def loaded(*, run: Runner | None = None, platform: str | None = None) -> bool | None:
    """Whether launchd or systemd has the scheduler loaded now; None when that cannot be
    told (no ``launchctl`` or ``systemctl`` to ask)."""
    run = run or _run  # looked up now, so a test can replace it
    platform = platform or sys.platform
    try:
        if platform == "darwin":
            return run(["launchctl", "print", f"gui/{os.getuid()}/{LABEL}"]).returncode == 0
        if platform.startswith("linux"):
            out = run(["systemctl", "--user", "is-active", f"{UNIT}.timer"])
            return out.stdout.strip() == "active"
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def installed(*, home: Path | None = None, platform: str | None = None) -> Path | None:
    platform = platform or sys.platform
    if platform == "darwin":
        path = launchd_path(home)
    elif platform.startswith("linux"):
        path = systemd_dir(home) / f"{UNIT}.timer"
    else:
        return None
    return path if path.exists() else None
