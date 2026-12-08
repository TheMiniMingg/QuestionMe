"""`questionme export-questions`: writes where you say (Downloads by default), prints
Markdown or JSON with `--out -`, refuses a place git can see, and names questions as
`questionme respond` does."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from export_fakes import stored_questions
from questionme.interfaces.cli.app import build_app
from questionme.schemas import Question
from questionme.store import Store

runner = CliRunner()


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


@pytest.fixture
def qs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[Question]:
    home = tmp_path / "home"
    (home / "Downloads").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    with Store.open() as store:
        return stored_questions(store)


def test_default_goes_to_downloads(qs: list[Question], tmp_path: Path) -> None:
    result = cli("export-questions")
    assert result.exit_code == 0, result.output
    files = list((tmp_path / "home" / "Downloads").glob("questionme-questions-*.md"))
    assert len(files) == 1
    assert f"Exported {len(qs)} question(s) to {files[0]}" in result.output
    assert qs[0].text in files[0].read_text(encoding="utf-8")
    # A second export the same minute does not overwrite the first.
    assert cli("export-questions").exit_code == 0
    assert len(list((tmp_path / "home" / "Downloads").glob("questionme-questions-*.md"))) == 2


def test_stdout_and_formats(qs: list[Question]) -> None:
    md = cli("export-questions", qs[2].id, "--out", "-")
    assert md.exit_code == 0, md.output
    assert md.output.startswith("# QuestionMe question\n")
    data = cli("export-questions", "--format", "json", "--out", "-", "--status", "all")
    assert json.loads(data.output)["count"] == len(qs)
    pdf = cli("export-questions", "--format", "pdf", "--out", "-")
    assert pdf.exit_code != 0
    # Typer frames the message (colours, a box, wrapped lines) where the terminal allows it.
    plain = " ".join(re.sub(r"\x1b\[[0-9;]*m|[│╭╮╰╯─]", " ", pdf.output).split())
    assert "a PDF cannot be printed" in plain
    bad = cli("export-questions", "--format", "exe", "--out", "-")
    assert bad.exit_code != 0


def test_format_from_the_file_name(qs: list[Question], tmp_path: Path) -> None:
    out = tmp_path / "x" / "q.pdf"
    result = cli("export-questions", qs[1].id[-8:], "--out", str(out))
    assert result.exit_code == 0, result.output
    assert out.read_bytes().startswith(b"%PDF-")
    folder = tmp_path / "folder"
    folder.mkdir()
    result = cli("export-questions", qs[1].id, "--out", str(folder), "--format", "html")
    assert result.exit_code == 0, result.output
    assert (folder / f"questionme-{qs[1].id}.html").exists()


def test_refuses_a_git_repository(qs: list[Question], tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
    result = cli("export-questions", "--out", str(repo / "q.md"))
    assert result.exit_code == 1
    assert "git could see your questions" in result.output
    assert not (repo / "q.md").exists()
    result = cli("export-questions", "--out", str(repo / "q.md"), "--allow-git")
    assert result.exit_code == 0, result.output
    assert (repo / "q.md").exists()


def test_unknown_question(qs: list[Question]) -> None:
    result = cli("export-questions", "qst_doesnotexist", "--out", "-")
    assert result.exit_code != 0


def test_no_two_commands_share_a_name() -> None:
    """`questionme export` stays the data folder's zip; questions export under their own name."""
    app = build_app(plugins=False)
    names = [c.name or "" for c in app.registered_commands]
    assert len(names) == len(set(names)), sorted({n for n in names if names.count(n) > 1})
    from questionme.interfaces.cli.commands import data

    export = next(c for c in app.registered_commands if c.name == "export")
    assert export.callback is data.export
