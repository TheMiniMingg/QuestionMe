"""``questionme scan``: the list on a terminal, ``--json`` for scripts, ``--watch`` to pick."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from questionme.config.settings import ModelChoice, ProviderKind, Settings, save_settings
from questionme.interfaces.cli.app import build_app
from questionme.schedule.watch import watch_settings
from questionme.store import Store

runner = CliRunner()


def cli(*args: str, stdin: str | None = None):
    return runner.invoke(build_app(plugins=False), list(args), input=stdin)


@pytest.fixture
def code(tmp_path: Path) -> Path:
    root = tmp_path / "code"
    (root / "alpha" / ".git").mkdir(parents=True)
    (root / "beta").mkdir()
    (root / "beta" / "package.json").write_text("{}")
    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"),
            connectors={"files_roots": [str(root)], "github_repos": ["fake-owner/fake-repo"]},
        )
    )
    return root.resolve()


def watched() -> list[str]:
    with Store.open() as store:
        return sorted(t.locator for t in store.targets.find() if watch_settings(t))


def test_json_lists_the_groups_in_english(code: Path) -> None:
    out = cli("scan", "--json", "--offline")
    assert out.exit_code == 0, out.output
    data = json.loads(out.output)
    assert data["schema"] == 1
    assert data["offline"] is True
    assert [g["id"] for g in data["groups"]] == ["folders", "github"]
    folders = data["groups"][0]["items"]
    assert [i["name"] for i in folders] == ["code", "alpha", "beta"]
    assert folders[0]["state"] == "new"
    assert folders[0]["cost_low"] is not None
    assert data["costs"]["scheduled_cap"] == "1.00"


def test_without_a_terminal_it_prints_the_list_and_how_to_pick(code: Path) -> None:
    out = cli("scan", "--offline")
    assert out.exit_code == 0, out.output
    assert "What QuestionMe can see" in out.output
    assert "  1. code" in out.output
    assert "  4. fake-owner/fake-repo" in out.output
    assert f"file:{code / 'beta'}" in out.output
    assert "Watch one with: questionme scan --watch <locator>" in out.output
    assert "mingstreet" not in out.output.lower()
    assert watched() == []


def test_on_a_terminal_it_asks_which_numbers(code: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("questionme.interfaces.cli.commands.scan._asks", lambda: True)
    out = cli("scan", "--offline", stdin="3, 4 3\n")
    assert out.exit_code == 0, out.output
    assert "2 picked: about $" in out.output
    assert "Watching beta" in out.output
    assert "Watching fake-owner/fake-repo" in out.output
    assert "The scheduler runs the checks: questionme schedule install" in out.output
    assert watched() == [f"file:{code / 'beta'}", "github:fake-owner/fake-repo"]
    # Enter watches nothing; a number not on the list is refused.
    assert "Nothing watched." in cli("scan", "--offline", stdin="\n").output
    bad = cli("scan", "--offline", stdin="9\n")
    assert bad.exit_code == 2
    assert "Not a number from the list: 9" in bad.output
    # A range picks each number in it.
    ranged = cli("scan", "--offline", stdin="1-2\n")
    assert ranged.exit_code == 0, ranged.output
    assert "Watching code" in ranged.output
    assert "Watching alpha" in ranged.output


def test_watch_picks_without_asking_and_reports_errors(code: Path) -> None:
    out = cli("scan", "--watch", str(code / "alpha"), "--watch", "fake-owner/other")
    assert out.exit_code == 0, out.output
    assert "QuestionMe may now read github:fake-owner/other." in out.output
    # A typed path means what `questionme review <path>` means: a git folder as git:.
    assert watched() == [f"git:{code / 'alpha'}", "github:fake-owner/other"]
    listed = json.loads(cli("scan", "--offline", "--json").output)["groups"][0]["items"]
    alpha = next(i for i in listed if i["name"] == "alpha")
    assert (alpha["locator"], alpha["state"]) == (f"git:{code / 'alpha'}", "watched")
    again = cli("scan", "--watch", str(code / "alpha"), "--json")
    assert again.exit_code == 0
    assert json.loads(again.output)["picked"][0]["already"] is True
    bad = cli("scan", "--watch", "trades:webull", "--json")
    assert bad.exit_code == 2
    assert json.loads(bad.output)["picked"][0]["error"] == "QuestionMe cannot watch this kind"


def test_everything_watched_says_so(code: Path) -> None:
    for loc in (str(code), str(code / "alpha"), str(code / "beta"), "fake-owner/fake-repo"):
        assert cli("scan", "--watch", loc).exit_code == 0
    out = cli("scan", "--offline")
    assert "Nothing to pick: everything QuestionMe can see is watched already." in out.output


def test_chinese_on_a_terminal_and_english_in_json(code: Path) -> None:
    from questionme.config.display import load_display, save_display

    save_display(load_display().model_copy(update={"language": "zh-CN"}))
    out = cli("scan", "--offline")
    assert "QuestionMe 能看到的内容" in out.output
    assert "文件夹" in out.output
    data = json.loads(cli("scan", "--offline", "--json").output)
    assert data["groups"][0]["items"][0]["state"] == "new"


def test_numbers_take_lists_and_ranges() -> None:
    import typer

    from questionme.interfaces.cli.commands.scan import _numbers

    assert _numbers("1 3, 5-7", 9) == [1, 3, 5, 6, 7]
    for bad in ("0", "2-1", "4-10", "a", "3-", "-2"):
        with pytest.raises(typer.Exit):
            _numbers(bad, 9)


def test_a_limit_warning_asks_before_watching(code: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("questionme.interfaces.cli.commands.scan._asks", lambda: True)
    assert cli("caps", "set", "reviews-per-day", "1").exit_code == 0
    out = cli("scan", "--offline", stdin="1 2\nn\n")
    assert out.exit_code == 0, out.output
    assert "over your limit of 1 scheduled reviews a day" in out.output
    assert "Watch them anyway?" in out.output
    assert "Nothing watched." in out.output
    assert watched() == []
    out = cli("scan", "--offline", stdin="1 2\n\n")  # Enter: yes
    assert "Watching code" in out.output
    assert len(watched()) == 2
