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


def _run(argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed programs, no shell
        list(argv), capture_output=True, text=True, timeout=30, check=False
    )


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
    run: Runner = _run,
    platform: str | None = None,
    python: str | None = None,
    base: Path | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> InstallResult:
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
            else tr("launchctl bootstrap failed: {error}", error=result.stderr.strip()[:300])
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
        msg = (
            N_("enabled")
            if ok
            else tr("systemctl failed: {error}", error=result.stderr.strip()[:300])
        )
        return InstallResult(folder / f"{UNIT}.timer", ok, msg)
    raise RuntimeError(
        tr("scheduling is not supported on {platform} yet (macOS and Linux are)", platform=platform)
    )


def uninstall(
    *, home: Path | None = None, run: Runner = _run, platform: str | None = None
) -> list[Path]:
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


def installed(*, home: Path | None = None, platform: str | None = None) -> Path | None:
    platform = platform or sys.platform
    if platform == "darwin":
        path = launchd_path(home)
    elif platform.startswith("linux"):
        path = systemd_dir(home) / f"{UNIT}.timer"
    else:
        return None
    return path if path.exists() else None
