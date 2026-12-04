"""Registering QuestionMe with Claude Code and the Claude desktop app."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Sequence
from pathlib import Path

from questionme.onboarding import claude as cl
from questionme.onboarding.install import ephemeral_install, questionme_argv


class FakeClaude:
    """A stand-in for the `claude` CLI that keeps one registry of MCP servers."""

    def __init__(self, registered: list[str] | None = None) -> None:
        self.registered = registered
        self.calls: list[list[str]] = []

    def __call__(self, argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
        argv = list(argv)
        self.calls.append(argv)
        sub = argv[1:3]
        if sub == ["mcp", "get"]:
            if self.registered is None:
                return subprocess.CompletedProcess(argv, 1, "", "No MCP server found")
            out = (
                "questionme:\n  Scope: User config\n  Type: stdio\n"
                f"  Command: {self.registered[0]}\n  Args: {' '.join(self.registered[1:])}\n"
            )
            return subprocess.CompletedProcess(argv, 0, out, "")
        if sub == ["mcp", "remove"]:
            self.registered = None
            return subprocess.CompletedProcess(argv, 0, "", "")
        if sub == ["mcp", "add"]:
            self.registered = argv[argv.index("--") + 1 :]
            return subprocess.CompletedProcess(argv, 0, "", "")
        raise AssertionError(argv)


def test_claude_code_gets_this_install_for_every_project() -> None:
    fake = FakeClaude()
    reg = cl.register_claude_code(claude="/usr/local/bin/claude", run=fake)
    assert reg.state == "added"
    add = fake.calls[-1]
    assert add[:6] == ["/usr/local/bin/claude", "mcp", "add", "--scope", "user", "questionme"]
    assert fake.registered == [*questionme_argv(), "mcp"]
    assert Path(questionme_argv()[0]).is_absolute()  # launchd and apps have no shell PATH
    again = cl.register_claude_code(claude="/usr/local/bin/claude", run=fake)
    assert again.state == "already"
    assert not any(c[1:3] == ["mcp", "add"] for c in fake.calls[len(fake.calls) - 1 :])


def test_an_entry_pointing_at_an_old_install_is_replaced() -> None:
    fake = FakeClaude(["/old/venv/bin/questionme", "mcp"])
    reg = cl.register_claude_code(claude="claude", run=fake)
    assert reg.state == "updated"
    assert fake.registered == [*questionme_argv(), "mcp"]


def test_no_claude_cli_is_reported_not_failed(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(cl.shutil, "which", lambda name: None)
    monkeypatch.setattr(cl, "find_claude_cli", lambda home=None: None)
    reg = cl.register_claude_code()
    assert reg.state == "not_installed"
    assert not reg.ok


def test_desktop_config_gets_one_entry_and_keeps_everything_else(tmp_path) -> None:
    path = tmp_path / "Claude" / "claude_desktop_config.json"
    path.parent.mkdir()
    path.write_text(
        json.dumps(
            {
                "mcpServers": {"other": {"command": "x"}, "questionme": {"env": {"A": "1"}}},
                "theme": "dark",
            }
        )
    )
    path.chmod(0o640)
    reg = cl.register_claude_desktop(path)
    assert reg.state == "updated"
    data = json.loads(path.read_text())
    assert data["theme"] == "dark"
    assert data["mcpServers"]["other"] == {"command": "x"}
    entry = data["mcpServers"]["questionme"]
    assert [entry["command"], *entry["args"]] == [*questionme_argv(), "mcp"]
    assert entry["env"] == {"A": "1"}
    assert path.stat().st_mode & 0o777 == 0o640
    assert cl.register_claude_desktop(path).state == "already"
    assert cl.desktop_registration(path) == (True, True)


def test_desktop_app_not_installed_or_unreadable_config_is_left_alone(tmp_path) -> None:
    missing = tmp_path / "nope" / "claude_desktop_config.json"
    assert cl.register_claude_desktop(missing).state == "not_installed"
    assert not missing.parent.exists()
    broken = tmp_path / "Claude" / "claude_desktop_config.json"
    broken.parent.mkdir()
    broken.write_text("{ not json")
    reg = cl.register_claude_desktop(broken)
    assert reg.state == "failed"
    assert broken.read_text() == "{ not json"


def test_a_fresh_desktop_config_is_private(tmp_path) -> None:
    path = tmp_path / "Claude" / "claude_desktop_config.json"
    path.parent.mkdir()
    assert cl.register_claude_desktop(path).state == "added"
    assert path.stat().st_mode & 0o777 == 0o600


def test_uvx_environments_count_as_ephemeral() -> None:
    assert ephemeral_install("/Users/x/.cache/uv/archive-v0/abc/bin/python")
    assert ephemeral_install("/Users/x/Library/Caches/uv/builds-v0/.tmp/bin/python")
    assert not ephemeral_install("/Users/x/.local/share/uv/tools/questionme/bin/python")
    assert not ephemeral_install("/Users/x/code/QuestionMe/.venv/bin/python")


# -- questionme uninstall --------------------------------------------------------------------


def test_unregistering_removes_only_questionme(tmp_path: Path) -> None:
    fake = FakeClaude([*questionme_argv(), "mcp"])
    reg = cl.unregister_claude_code(claude="claude", run=fake)
    assert reg.state == "updated"
    assert fake.registered is None
    assert ["claude", "mcp", "remove", "--scope", "user", "questionme"] in fake.calls
    assert cl.unregister_claude_code(claude="claude", run=fake).state == "already"

    path = tmp_path / "claude_desktop_config.json"
    path.write_text(
        json.dumps({"mcpServers": {"questionme": {"command": "/x"}, "other": {"command": "/y"}}})
    )
    assert cl.unregister_claude_desktop(path).state == "updated"
    assert json.loads(path.read_text()) == {"mcpServers": {"other": {"command": "/y"}}}
    assert cl.unregister_claude_desktop(path).state == "already"
    assert (
        cl.unregister_claude_desktop(tmp_path / "missing" / "config.json").state == "not_installed"
    )


def test_uninstall_removes_what_setup_added_and_keeps_the_data(
    isolated_data_dir: Path, monkeypatch
) -> None:
    import sys

    from typer.testing import CliRunner

    from questionme.data import schedule as backup_schedule
    from questionme.interfaces.cli.app import build_app
    from questionme.schedule import install as scheduler

    home = Path.home()  # the tests' own home folder (conftest)
    if sys.platform == "darwin":
        agent = scheduler.launchd_path(home)
        agent.parent.mkdir(parents=True, exist_ok=True)
        agent.write_text("<plist/>")
    else:
        unit_dir = scheduler.systemd_dir(home)
        unit_dir.mkdir(parents=True, exist_ok=True)
        for name, text in scheduler.systemd_units().items():
            (unit_dir / name).write_text(text)
    assert scheduler.installed(home=home) is not None
    desktop = cl.desktop_config_path(home)
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_text(json.dumps({"mcpServers": {"questionme": {"command": "/x"}}}))
    fake = FakeClaude([*questionme_argv(), "mcp"])
    monkeypatch.setattr(cl, "find_claude_cli", lambda home=None: "claude")
    monkeypatch.setattr(cl, "_run", fake)

    runner = CliRunner()
    app = build_app(plugins=False)
    refused = runner.invoke(app, ["uninstall"], input="n\n")
    assert refused.exit_code == 1
    assert "Nothing was removed" in refused.output
    assert scheduler.installed(home=home) is not None

    out = runner.invoke(app, ["uninstall", "--yes"])
    assert out.exit_code == 0, out.output
    assert scheduler.installed(home=home) is None
    assert backup_schedule.installed(home=home) is None
    assert fake.registered is None
    assert json.loads(desktop.read_text()) == {"mcpServers": {}}
    assert "Scheduler: removed" in out.output
    assert "Scheduled backups: were not set up" in out.output
    assert "Claude desktop app: removed; restart the app" in out.output
    assert str(isolated_data_dir) in out.output  # the data folder is kept, and named
    assert "Last step, which removes the command itself:" in out.output
