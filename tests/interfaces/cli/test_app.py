from __future__ import annotations

from pathlib import Path

import typer
from typer.testing import CliRunner

from questionme import __version__
from questionme.interfaces.cli.app import build_app, builtin_registrars
from questionme.store import LATEST_VERSION, Store

from factories import target

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(build_app(plugins=False), ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_version_says_where_uv_installed_it_from(tmp_path: Path, monkeypatch) -> None:
    """0.1.2 from the release and 0.1.2 from main looked the same; the guides follow main."""
    import pytest

    from questionme.onboarding.install import installed_from

    def receipt(req: str) -> str | None:
        (tmp_path / "uv-receipt.toml").write_text(
            f'[tool]\nrequirements = [{{ name = "questionme", {req} }}]\n'
        )
        return installed_from(tmp_path)

    # The shapes uv writes for the installer's archive and for `uv tool install git+...@tag`.
    archive = 'url = "https://github.com/TheMiniMingg/QuestionMe/archive/main.tar.gz"'
    assert receipt(archive) == "main"
    assert receipt('git = "https://github.com/TheMiniMingg/QuestionMe?rev=v0.1.2"') == "v0.1.2"
    assert receipt('directory = "/fake/clone"') == "a local folder"
    (tmp_path / "uv-receipt.toml").unlink()
    assert installed_from(tmp_path) is None

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("questionme.onboarding.install.installed_from", lambda: "main")
        result = runner.invoke(build_app(plugins=False), ["--version"])
    assert result.output.strip() == f"questionme {__version__} (installed from main)"


def test_commands_are_discovered_from_the_commands_package() -> None:
    names = [name for name, _ in builtin_registrars()]
    assert "questionme.interfaces.cli.commands.info" in names


def test_extra_registrars_add_commands() -> None:
    def register(app: typer.Typer) -> None:
        @app.command("hello")
        def hello() -> None:  # pyright: ignore[reportUnusedFunction]
            typer.echo("hi")

    result = runner.invoke(build_app([("test", register)], plugins=False), ["hello"])
    assert result.exit_code == 0
    assert result.output.strip() == "hi"


def test_info_before_and_after_the_database_exists(isolated_data_dir: Path) -> None:
    app = build_app(plugins=False)
    result = runner.invoke(app, ["info"])
    assert result.exit_code == 0, result.output
    assert "not created yet" in result.output
    assert not (isolated_data_dir / "questionme.db").exists()

    with Store.open() as store:
        store.targets.add(target())
    result = runner.invoke(app, ["info"])
    assert result.exit_code == 0, result.output
    assert "targets: 1" in result.output


def test_info_refuses_a_data_folder_inside_git(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    monkeypatch.setenv("QUESTIONME_DATA_DIR", str(repo / "data"))
    result = runner.invoke(build_app(plugins=False), ["info"])
    assert result.exit_code == 2
    assert "REFUSED" in result.output


def test_an_unusable_data_folder_is_a_message_not_a_traceback(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    import pytest

    from questionme.interfaces.cli.app import main

    blocker = tmp_path / "a-file"
    blocker.write_text("x")
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    for folder, expected in ((blocker, "Cannot use"), (repo / "data", "git working tree")):
        monkeypatch.setenv("QUESTIONME_DATA_DIR", str(folder))
        with pytest.raises(SystemExit) as stopped:
            main(["questions"])
        assert stopped.value.code == 2
        err = capsys.readouterr().err
        assert expected in err
        assert "QUESTIONME_DATA_DIR" in err
        assert "Traceback" not in err


def test_a_broken_plugin_does_not_break_the_cli() -> None:
    def register(app: typer.Typer) -> None:
        raise RuntimeError("plugin bug")

    result = runner.invoke(build_app([("broken", register)], plugins=False), ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_info_is_read_only_and_reports_a_newer_schema(isolated_data_dir: Path) -> None:
    with Store.open() as store:
        store.execute(f"PRAGMA user_version = {LATEST_VERSION + 1}")
    before = (isolated_data_dir / "questionme.db").stat().st_mtime_ns
    result = runner.invoke(build_app(plugins=False), ["info"])
    assert result.exit_code == 1
    assert "newer QuestionMe" in result.output
    assert (isolated_data_dir / "questionme.db").stat().st_mtime_ns == before


#: Words that belong to Mingstreet, one person's site, and its jobs. Broker names are not
#: here: reading broker trades is a public feature.
_MINGSTREET_WORDS = ("mingstreet", "top pick", "top_pick", "decision_sweep")


def test_no_help_page_names_mingstreet_without_its_add_on(monkeypatch) -> None:
    """Every --help page of a public install, top to bottom: Mingstreet is one person's site,
    so it is only ever named where its private add-on is installed."""
    import re

    from questionme.onboarding import mingstreet

    monkeypatch.setattr(mingstreet, "addon_installed", lambda: False)
    app = build_app(plugins=False)
    root = typer.main.get_command(app)
    pages: dict[str, str] = {}

    def walk(command, path: list[str]) -> None:
        result = runner.invoke(app, [*path, "--help"], env={"COLUMNS": "200"})
        assert result.exit_code == 0, (path, result.output)
        pages[" ".join(path) or "questionme"] = re.sub(r"\x1b\[[0-9;]*m", "", result.output)
        if hasattr(command, "list_commands"):
            ctx = type(command).context_class(command)
            for name in command.list_commands(ctx):
                sub = command.get_command(ctx, name)
                if sub is not None and not getattr(sub, "hidden", False):
                    walk(sub, [*path, name])

    walk(root, [])
    assert len(pages) > 50  # every command, not just the top page
    named = {
        page: [w for w in _MINGSTREET_WORDS if w in text.lower()]
        for page, text in pages.items()
        if any(w in text.lower() for w in _MINGSTREET_WORDS)
    }
    assert not named
