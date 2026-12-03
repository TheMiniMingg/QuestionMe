from __future__ import annotations

from pathlib import Path

import typer
from typer.testing import CliRunner

from questionme import __version__
from questionme.interfaces.cli.app import build_app, builtin_registrars
from questionme.store import Store

from factories import target

runner = CliRunner()


def test_version() -> None:
    result = runner.invoke(build_app(plugins=False), ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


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
