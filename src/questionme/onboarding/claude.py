"""Registering QuestionMe's MCP server with Claude Code and the Claude desktop app.

Both are pointed at this exact install (an absolute path), so they keep working whatever
PATH the app starts with. Claude Code is changed only through its own ``claude mcp``
commands. The desktop app's config file gets one entry, ``mcpServers.questionme``; nothing
else in it is touched, and a file that does not parse is left alone.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from questionme.i18n import N_, tr
from questionme.onboarding.install import questionme_argv

SERVER_NAME = "questionme"

Runner = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]
State = Literal["added", "updated", "already", "missing", "not_installed", "failed"]


def _run(argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed program and arguments, no shell
        list(argv), capture_output=True, text=True, timeout=60, check=False
    )


@dataclass(frozen=True)
class Registration:
    app: str
    state: State
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.state in ("added", "updated", "already")


def server_argv() -> list[str]:
    """The command Claude runs to start QuestionMe's MCP server."""
    return [*questionme_argv(), "mcp"]


# --------------------------------------------------------------------------------------
# Claude Code
# --------------------------------------------------------------------------------------


def find_claude_cli(home: Path | None = None) -> str | None:
    """The ``claude`` command, on PATH or where its installers put it."""
    found = shutil.which("claude")
    if found:
        return found
    home = home or Path.home()
    for candidate in (
        home / ".claude" / "local" / "claude",
        home / ".local" / "bin" / "claude",
        Path("/opt/homebrew/bin/claude"),
        Path("/usr/local/bin/claude"),
    ):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def _parse_get(output: str) -> list[str] | None:
    """``Command:`` and ``Args:`` from ``claude mcp get``, as one argv."""
    command: str | None = None
    args: list[str] = []
    for line in output.splitlines():
        key, sep, value = line.strip().partition(":")
        if not sep:
            continue
        if key == "Command":
            command = value.strip()
        elif key == "Args":
            args = value.split()
    return [command, *args] if command else None


def claude_code_registration(
    *, claude: str | None = None, run: Runner = _run
) -> tuple[bool, list[str] | None]:
    """(registered, the argv it runs) for QuestionMe in Claude Code."""
    claude = claude or find_claude_cli()
    if claude is None:
        return False, None
    try:
        out = run([claude, "mcp", "get", SERVER_NAME])
    except (OSError, subprocess.SubprocessError):
        return False, None
    if out.returncode != 0:
        return False, None
    return True, _parse_get(out.stdout)


def register_claude_code(*, claude: str | None = None, run: Runner = _run) -> Registration:
    """Add QuestionMe to Claude Code for every project (user scope), or point an older
    entry at this install."""
    claude = claude or find_claude_cli()
    if claude is None:
        return Registration("Claude Code", "not_installed", "the `claude` command was not found")
    want = server_argv()
    registered, current = claude_code_registration(claude=claude, run=run)
    if registered and current == want:
        return Registration("Claude Code", "already", "QuestionMe is already added")
    state: State = "added"
    if registered:
        state = "updated"
    try:
        if registered:
            for scope in ("user", "local", "project"):
                # Whichever scope held the old entry; the others answer "not found".
                run([claude, "mcp", "remove", "--scope", scope, SERVER_NAME])
        out = run([claude, "mcp", "add", "--scope", "user", SERVER_NAME, "--", *want])
    except (OSError, subprocess.SubprocessError) as exc:
        return Registration("Claude Code", "failed", f"{type(exc).__name__}: {exc}")
    if out.returncode != 0:
        detail = (out.stderr or out.stdout).strip()[:300]
        return Registration("Claude Code", "failed", detail or f"exit {out.returncode}")
    return Registration("Claude Code", state, N_("for all your projects"))


# --------------------------------------------------------------------------------------
# Claude desktop app
# --------------------------------------------------------------------------------------


def desktop_config_path(home: Path | None = None, platform: str | None = None) -> Path:
    home = home or Path.home()
    platform = platform or sys.platform
    if platform == "darwin":
        return home / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
    return home / ".config" / "Claude" / "claude_desktop_config.json"


def _desktop_entry() -> dict[str, object]:
    argv = server_argv()
    return {"command": argv[0], "args": argv[1:]}


def desktop_registration(path: Path | None = None) -> tuple[bool, bool]:
    """(the app is installed, QuestionMe is registered and points at this install)."""
    path = path or desktop_config_path()
    if not path.parent.is_dir():
        return False, False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True, False
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    entry = servers.get(SERVER_NAME) if isinstance(servers, dict) else None
    return True, isinstance(entry, dict) and _same(entry, _desktop_entry())


def desktop_mentions(path: Path) -> bool:
    """True when the desktop config has a QuestionMe entry at all (even a stale one)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    return isinstance(servers, dict) and SERVER_NAME in servers


def _same(entry: dict[str, object], want: dict[str, object]) -> bool:
    return entry.get("command") == want["command"] and entry.get("args") == want["args"]


def register_claude_desktop(path: Path | None = None) -> Registration:
    """Add (or update) ``mcpServers.questionme`` in the desktop app's config file."""
    path = path or desktop_config_path()
    if not path.parent.is_dir():
        return Registration("Claude desktop app", "not_installed", "not installed here")
    data: dict[str, object] = {}
    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8") or "{}")
        except (OSError, ValueError) as exc:
            return Registration(
                "Claude desktop app",
                "failed",
                tr(
                    "{path} could not be read ({error}); left it unchanged",
                    path=path,
                    error=type(exc).__name__,
                ),
            )
        if not isinstance(loaded, dict):
            return Registration(
                "Claude desktop app", "failed", tr("{path} is not a JSON object", path=path)
            )
        data = loaded
    servers = data.get("mcpServers")
    if servers is None:
        servers = {}
    if not isinstance(servers, dict):
        return Registration(
            "Claude desktop app", "failed", tr("{path} is not a JSON object", path="mcpServers")
        )
    want = _desktop_entry()
    current = servers.get(SERVER_NAME)
    if isinstance(current, dict) and _same(current, want):
        return Registration("Claude desktop app", "already", "QuestionMe is already added")
    state: State = "updated" if current is not None else "added"
    entry = dict(current) if isinstance(current, dict) else {}
    entry.update(want)  # keep anything else the user set on the entry (env, for example)
    servers[SERVER_NAME] = entry
    data["mcpServers"] = servers
    try:
        _write_json(path, data)
    except OSError as exc:
        return Registration(
            "Claude desktop app",
            "failed",
            tr("could not write {path}: {error}", path=path, error=exc),
        )
    return Registration("Claude desktop app", state, N_("restart the app to load it"))


def unregister_claude_code(*, claude: str | None = None, run: Runner | None = None) -> Registration:
    """Remove the entry setup added to Claude Code (user scope)."""
    run = run or _run  # looked up now, so a test can replace it
    claude = claude or find_claude_cli()
    if claude is None:
        return Registration("Claude Code", "not_installed", "the `claude` command was not found")
    registered, _argv = claude_code_registration(claude=claude, run=run)
    if not registered:
        return Registration("Claude Code", "already", N_("QuestionMe was not added"))
    try:
        run([claude, "mcp", "remove", "--scope", "user", SERVER_NAME])
    except (OSError, subprocess.SubprocessError) as exc:
        return Registration("Claude Code", "failed", f"{type(exc).__name__}: {exc}")
    if claude_code_registration(claude=claude, run=run)[0]:
        # Added in a project or local scope by hand; those are the user's to remove.
        return Registration(
            "Claude Code",
            "failed",
            tr("still added in another scope: `claude mcp remove {name}`", name=SERVER_NAME),
        )
    return Registration("Claude Code", "updated", N_("removed"))


def unregister_claude_desktop(path: Path | None = None) -> Registration:
    """Remove ``mcpServers.questionme`` from the desktop app's config file."""
    path = path or desktop_config_path()
    if not path.parent.is_dir():
        return Registration("Claude desktop app", "not_installed", N_("not installed here"))
    if not desktop_mentions(path):
        return Registration("Claude desktop app", "already", N_("QuestionMe was not added"))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["mcpServers"][SERVER_NAME]
        _write_json(path, data)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return Registration(
            "Claude desktop app",
            "failed",
            tr("could not write {path}: {error}", path=path, error=type(exc).__name__),
        )
    return Registration("Claude desktop app", "updated", N_("removed; restart the app"))


def _write_json(path: Path, data: dict[str, object]) -> None:
    """Write atomically, keeping the file's permissions."""
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
    fd, tmp = tempfile.mkstemp(prefix=".questionme-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
            fh.write("\n")
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def register_everywhere(
    *, claude: str | None = None, run: Runner = _run, desktop_path: Path | None = None
) -> list[Registration]:
    """Claude Code and the desktop app, where each is installed."""
    return [
        register_claude_code(claude=claude, run=run),
        register_claude_desktop(desktop_path),
    ]
