"""The Action's flow against a fake GitHub: where it posts, where it refuses, what it spends."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from prcheck_fakes import DIFF, REPO, FakeGitHub, event, private_repo, provider
from questionme.prcheck.action import ActionOptions, run_action, write_outputs
from questionme.prcheck.config import load_config
from questionme.prcheck.payload import VISIBLE_MARKER, extract
from review_fakes import ScriptedProvider


@pytest.fixture(autouse=True)
def _runner_temp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    work = tmp_path / "runner-temp"
    work.mkdir()
    monkeypatch.setenv("RUNNER_TEMP", str(work))


def options(tmp_path: Path, gh: FakeGitHub | None, **overrides: Any) -> ActionOptions:
    if "config" not in overrides:
        overrides["config"] = load_config(private_repo(tmp_path))
    base: dict[str, Any] = {
        "event": event("private"),
        "repo": REPO,
        "token": "fake-token-for-tests",
        "provider": provider(),
        "transport": gh.transport() if gh else None,
        "out_dir": tmp_path / "out",
    }
    base.update(overrides)
    return ActionOptions(**base)


def test_private_repo_gets_one_comment_updated_in_place(tmp_path: Path) -> None:
    gh = FakeGitHub()
    first = run_action(options(tmp_path, gh))
    assert first.status == "posted", first.reason
    assert first.questions > 0
    assert gh.diff_fetched()
    assert [r.method for r in gh.writes()] == ["POST"]
    assert len(gh.comments) == 1
    assert gh.comments[0]["body"].startswith(VISIBLE_MARKER)
    payload = extract(gh.comments[0]["body"])
    assert payload is not None
    assert payload.repo == REPO
    assert payload.number == 42

    second = run_action(options(tmp_path / "again", gh))
    assert second.status == "posted"
    assert [r.method for r in gh.writes()] == ["POST", "PATCH"]
    assert len(gh.comments) == 1, "a later push updates the same comment"


def _no_model(p: ScriptedProvider) -> bool:
    return p.requests == []


@pytest.mark.parametrize(
    ("api_private", "event_name"),
    [(False, "private"), (None, "private"), (True, "public"), (False, "public")],
)
def test_public_or_unknown_visibility_is_skipped_before_anything_is_read(
    tmp_path: Path, api_private: bool | None, event_name: str
) -> None:
    gh = FakeGitHub(private=api_private)
    p = provider()
    out = run_action(options(tmp_path, gh, event=event(event_name), provider=p))
    assert out.status == "skipped"
    assert "public" in out.reason
    assert out.exit_code == 0
    assert gh.writes() == []
    assert not gh.diff_fetched()
    assert _no_model(p)


def test_public_repo_allowed_by_config(tmp_path: Path) -> None:
    gh = FakeGitHub(private=False)
    cfg = load_config(private_repo(tmp_path, extra_toml=""))
    cfg = cfg.model_copy(update={"comment": cfg.comment.model_copy(update={"allow_public": True})})
    out = run_action(options(tmp_path, gh, event=event("public"), config=cfg))
    assert out.status == "posted"


def test_fork_pull_requests_are_skipped(tmp_path: Path) -> None:
    gh = FakeGitHub()
    ev = event("private")
    ev["pull_request"]["head"]["repo"]["full_name"] = "someone-else/fake-engine"
    p = provider()
    out = run_action(options(tmp_path, gh, event=ev, provider=p))
    assert out.status == "skipped"
    assert "fork" in out.reason
    assert gh.requests == []
    assert _no_model(p)


def test_dry_run_with_a_diff_file_makes_no_requests(tmp_path: Path) -> None:
    out = run_action(options(tmp_path, None, diff_text=DIFF.read_text(), dry_run=True))
    assert out.status == "dry_run"
    assert out.comment_file is not None
    assert out.comment_file.read_text().startswith(VISIBLE_MARKER)


def test_dry_run_trusts_only_a_private_event_offline(tmp_path: Path) -> None:
    out = run_action(
        options(tmp_path, None, diff_text=DIFF.read_text(), dry_run=True, event=event("public"))
    )
    assert out.status == "skipped"


def test_not_a_pull_request_event_fails(tmp_path: Path) -> None:
    out = run_action(options(tmp_path, FakeGitHub(), event={"push": {}}))
    assert out.status == "failed"
    assert out.exit_code == 1


def test_a_failed_review_posts_nothing(tmp_path: Path) -> None:
    gh = FakeGitHub()

    def broken(_r: Any) -> dict[str, Any]:
        raise RuntimeError("provider is down")

    p = ScriptedProvider({"frame": broken})
    out = run_action(options(tmp_path, gh, provider=p))
    assert out.status == "failed"
    assert out.exit_code == 1
    assert gh.writes() == []


def test_outputs_never_include_the_comment_text(tmp_path: Path) -> None:
    out = run_action(options(tmp_path, None, diff_text=DIFF.read_text(), dry_run=True))
    output = tmp_path / "gh-output"
    summary = tmp_path / "gh-summary"
    write_outputs(out, {"GITHUB_OUTPUT": str(output), "GITHUB_STEP_SUMMARY": str(summary)})
    text = output.read_text()
    assert "status=dry_run" in text
    assert f"questions={out.questions}" in text
    assert out.comment is not None
    first_question = out.comment.split("\n1. ", 1)[1].split("\n", 1)[0]
    assert first_question not in summary.read_text()
