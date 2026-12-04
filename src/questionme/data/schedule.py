"""Install the scheduled backup with the operating system's own scheduler.

* macOS: a launchd agent in ``~/Library/LaunchAgents`` that runs ``questionme backup run
  --if-due`` every hour and at login. launchd runs a missed interval when the Mac wakes,
  and ``--if-due`` makes the hourly run a no-op until a backup is actually due, so backups
  catch up after sleep without piling up.
* Linux: a systemd user timer (hourly, ``Persistent=true`` so missed runs catch up).

The job pins ``QUESTIONME_DATA_DIR`` to the data folder in use when it was installed.
"""

from __future__ import annotations

import os
import plistlib
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from questionme.config.paths import DATA_DIR_ENV, data_dir
from questionme.i18n import tr
from questionme.onboarding.install import INSTALL_COMMAND

LABEL = "io.questionme.backup"
SYSTEMD_UNIT = "questionme-backup"

Runner = Callable[[Sequence[str]], int]


def _run(argv: Sequence[str]) -> int:
    try:
        return subprocess.run(list(argv), check=False, capture_output=True, timeout=30).returncode  # noqa: S603
    except (OSError, subprocess.SubprocessError):
        return 1


@dataclass
class ScheduleResult:
    platform: str
    files: list[Path] = field(default_factory=list)
    commands: list[list[str]] = field(default_factory=list)
    failed: list[list[str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def questionme_command() -> tuple[list[str], list[str]]:
    """The command a scheduler should run, plus warnings about it."""
    warnings: list[str] = []
    exe = shutil.which("questionme")
    if exe:
        resolved = str(Path(exe).resolve())
        if "/.cache/uv/" in resolved or "/uv/archive-" in resolved:
            warnings.append(
                tr(
                    "questionme is running from a temporary uvx environment, so a scheduled job "
                    "would stop working. {hint}",
                    hint=tr(
                        "Install it to a lasting place first, for example with `{command}` "
                        "(or `uv sync` in a clone, then `uv run questionme setup`).",
                        command=INSTALL_COMMAND,
                    ),
                )
            )
        return [resolved], warnings
    return [sys.executable, "-m", "questionme.interfaces.cli.app"], warnings


def _platform(name: str | None) -> str:
    name = name or sys.platform
    if name == "darwin":
        return "macos"
    if name.startswith("linux"):
        return "linux"
    return name


def install(
    *,
    home: Path | None = None,
    platform: str | None = None,
    runner: Runner | None = None,
    dry_run: bool = False,
) -> ScheduleResult:
    runner = runner or _run  # looked up now, so a test can replace it
    home = home or Path.home()
    plat = _platform(platform)
    base = data_dir()
    cmd, warnings = questionme_command()
    argv = [*cmd, "backup", "run", "--if-due"]
    result = ScheduleResult(plat, warnings=warnings)
    logs = base / "logs"

    if plat == "macos":
        plist = home / "Library" / "LaunchAgents" / f"{LABEL}.plist"
        content = plistlib.dumps(
            {
                "Label": LABEL,
                "ProgramArguments": argv,
                "StartInterval": 3600,
                "RunAtLoad": True,
                "ProcessType": "Background",
                "EnvironmentVariables": {DATA_DIR_ENV: str(base)},
                "StandardOutPath": str(logs / "backup.log"),
                "StandardErrorPath": str(logs / "backup.log"),
            }
        )
        domain = f"gui/{os.getuid()}"
        commands = [
            ["launchctl", "bootout", f"{domain}/{LABEL}"],
            ["launchctl", "bootstrap", domain, str(plist)],
        ]
        result.files.append(plist)
        if not dry_run:
            logs.mkdir(mode=0o700, parents=True, exist_ok=True)
            plist.parent.mkdir(parents=True, exist_ok=True)
            plist.write_bytes(content)
            runner(commands[0])  # fails harmlessly when not loaded yet
            if runner(commands[1]) != 0:
                result.failed.append(commands[1])
        result.commands = commands
        return result

    if plat == "linux":
        unit_dir = home / ".config" / "systemd" / "user"
        service = unit_dir / f"{SYSTEMD_UNIT}.service"
        timer = unit_dir / f"{SYSTEMD_UNIT}.timer"
        exec_start = " ".join(_systemd_quote(a) for a in argv)
        service_text = (
            "[Unit]\nDescription=QuestionMe backup\n\n[Service]\nType=oneshot\n"
            f"Environment={_systemd_quote(f'{DATA_DIR_ENV}={base}')}\nExecStart={exec_start}\n"
        )
        timer_text = (
            "[Unit]\nDescription=QuestionMe backup (hourly check)\n\n[Timer]\n"
            "OnCalendar=hourly\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n"
        )
        commands = [
            ["systemctl", "--user", "daemon-reload"],
            ["systemctl", "--user", "enable", "--now", f"{SYSTEMD_UNIT}.timer"],
        ]
        result.files += [service, timer]
        if not dry_run:
            unit_dir.mkdir(parents=True, exist_ok=True)
            service.write_text(service_text)
            timer.write_text(timer_text)
            for c in commands:
                if runner(c) != 0:
                    result.failed.append(c)
        result.commands = commands
        return result

    result.warnings.append(
        tr(
            "Scheduling is not supported on {platform} yet; run "
            "`questionme backup run --if-due` from your own scheduler.",
            platform=plat,
        )
    )
    return result


def uninstall(
    *, home: Path | None = None, platform: str | None = None, runner: Runner | None = None
) -> ScheduleResult:
    runner = runner or _run  # looked up now, so a test can replace it
    home = home or Path.home()
    plat = _platform(platform)
    result = ScheduleResult(plat)
    if plat == "macos":
        plist = home / "Library" / "LaunchAgents" / f"{LABEL}.plist"
        cmd = ["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"]
        runner(cmd)
        result.commands.append(cmd)
        if plist.exists():
            plist.unlink()
            result.files.append(plist)
    elif plat == "linux":
        unit_dir = home / ".config" / "systemd" / "user"
        cmd = ["systemctl", "--user", "disable", "--now", f"{SYSTEMD_UNIT}.timer"]
        runner(cmd)
        result.commands.append(cmd)
        for name in (f"{SYSTEMD_UNIT}.service", f"{SYSTEMD_UNIT}.timer"):
            path = unit_dir / name
            if path.exists():
                path.unlink()
                result.files.append(path)
    return result


def installed(*, home: Path | None = None, platform: str | None = None) -> Path | None:
    home = home or Path.home()
    plat = _platform(platform)
    if plat == "macos":
        path = home / "Library" / "LaunchAgents" / f"{LABEL}.plist"
    elif plat == "linux":
        path = home / ".config" / "systemd" / "user" / f"{SYSTEMD_UNIT}.timer"
    else:
        return None
    return path if path.exists() else None


def _systemd_quote(arg: str) -> str:
    """Quote one value for a unit file. ``%`` is doubled: systemd expands ``%x`` specifiers
    even inside quotes."""
    arg = arg.replace("%", "%%")
    if arg and all(c.isalnum() or c in "/._-=:%" for c in arg):
        return arg
    return '"' + arg.replace("\\", "\\\\").replace('"', '\\"') + '"'
