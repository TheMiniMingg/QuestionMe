"""Regression tests for what the W11 audit found."""

from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Any

import httpx
import pytest

from prcheck_fakes import DIFF, REPO, FakeGitHub, event, pr_info, private_repo, provider
from questionme.prcheck.action import ActionOptions, run_action
from questionme.prcheck.comment import compose, safe_text
from questionme.prcheck.config import load_config
from questionme.prcheck.diff import DiffConnector, parse_diff
from questionme.prcheck.github_api import MAX_PAGES, GitHubClient
from questionme.prcheck.importer import import_from_github
from questionme.prcheck.payload import MAX_COMMENT_CHARS, extract, fit
from questionme.prcheck.run import run_pr_check
from questionme.store import Store


@pytest.fixture
def result(tmp_path: Path):
    work = tmp_path / "work"
    work.mkdir()
    return run_pr_check(
        pr_info(),
        DIFF.read_text(),
        load_config(private_repo(tmp_path)),
        provider=provider(),
        work_dir=work,
    )


def _noise(n: int) -> str:
    return base64.b64encode(os.urandom(n)).decode()[:n]


def _opts(tmp_path: Path, gh: FakeGitHub, **overrides: Any) -> ActionOptions:
    tmp_path.mkdir(parents=True, exist_ok=True)
    base: dict[str, Any] = {
        "config": overrides.pop("config", None) or load_config(private_repo(tmp_path)),
        "event": event("private"),
        "repo": REPO,
        "token": "fake-token-for-tests",
        "provider": provider(),
        "transport": gh.transport(),
    }
    base.update(overrides)
    return ActionOptions(**base)


def test_github_and_config_errors_end_as_failed_not_a_crash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    gh = FakeGitHub(repo="fake-owner/somewhere-else")  # every call for REPO answers 404
    out = run_action(_opts(tmp_path, gh))
    assert out.status == "failed"
    assert "404" in out.reason
    assert out.exit_code == 1

    cfg_file = private_repo(tmp_path / "b", extra_toml="")
    cfg_file.write_text(
        cfg_file.read_text().replace('knowledge = ["knowledge"]', 'knowledge = ["gone"]')
    )
    out = run_action(_opts(tmp_path / "b", FakeGitHub(), config=load_config(cfg_file)))
    assert out.status == "failed"
    assert "does not exist" in out.reason


def test_whole_comment_stays_under_githubs_limit(result) -> None:
    payload = result.payload()
    q0 = payload.questions[0]
    long_qs = [
        q0.model_copy(
            update={
                "id": f"qst_{i:032x}",
                "text": "<" * 1000,
                "why_it_matters": "<" * 2000,
                "what_would_resolve": "<" * 2000,
            }
        )
        for i in range(10)
    ]
    evidence = [e.model_copy(update={"summary": _noise(1000)}) for e in payload.evidence] * 1
    big = payload.model_copy(update={"questions": long_qs, "evidence": evidence})
    body = compose(big, notes=["n" * 500] * 10)
    assert len(body) <= MAX_COMMENT_CHARS
    back = extract(body)
    assert back is not None
    assert len(back.questions) == 10


def test_fit_falls_back_to_questions_and_what_they_link(result) -> None:
    payload = result.payload()
    e0 = payload.evidence[0]
    extra = [
        e0.model_copy(update={"id": f"evd_{i:032x}", "summary": _noise(1000)}) for i in range(150)
    ]
    crowded = payload.model_copy(update={"evidence": [*payload.evidence, *extra]})
    encoded = fit(crowded)
    assert encoded is not None
    from questionme.prcheck.payload import VISIBLE_MARKER, block

    back = extract(f"{VISIBLE_MARKER}\n{block(encoded)}")
    assert back is not None
    assert [q.id for q in back.questions] == [q.id for q in payload.questions]
    linked = {e for q in payload.questions for e in q.evidence_ids}
    assert {e.id for e in back.evidence} == linked


def test_repo_wide_listing_is_newest_first_and_reports_the_cap() -> None:
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=[{"id": i, "body": "x"} for i in range(100)])

    with GitHubClient(REPO, "t", transport=httpx.MockTransport(handle)) as gh:
        assert len(list(gh.list_comments())) == 100 * MAX_PAGES
        assert gh.truncated
    assert seen[0].url.params["sort"] == "updated"
    assert seen[0].url.params["direction"] == "desc"

    def capped(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[{"id": i, "body": "x"} for i in range(100)])

    with Store.open() as store:
        report = import_from_github(store, REPO, token="t", transport=httpx.MockTransport(capped))
    assert any("listing cap" in w for w in report.warnings)


def test_import_command_in_the_comment_has_no_markdown_escapes(result) -> None:
    payload = result.payload().model_copy(update={"repo": "my_org/my_repo", "model": "gpt_4o"})
    body = compose(payload)
    assert "--repo my_org/my_repo --pr 42" in body
    assert "`gpt_4o`" in body


def test_gh_style_issue_references_are_neutralized() -> None:
    assert "GH-42" not in safe_text("see GH-42 and gh-7")
    assert "gh-7" not in safe_text("see GH-42 and gh-7")


def test_line_counts_include_content_that_starts_with_plus_or_minus() -> None:
    text = (
        "diff --git a/q.sql b/q.sql\n--- a/q.sql\n+++ b/q.sql\n@@ -1,2 +1,2 @@\n"
        "--- old note\n-x\n+++i;\n+y\n"
    )
    (f,) = parse_diff(text).files
    assert (f.additions, f.deletions) == (2, 2)


def test_empty_comment_author_is_refused_and_planted_markers_are_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    gh = FakeGitHub()
    out = run_action(_opts(tmp_path, gh, comment_author=""))
    assert out.status == "failed"
    assert gh.writes() == []

    gh.comments.append(
        {
            "id": 5,
            "body": "<!-- questionme:pr-check -->\nplanted",
            "user": {"login": "fake-author"},
            "issue_url": f"https://api.github.com/repos/{REPO}/issues/42",
        }
    )
    out = run_action(_opts(tmp_path / "x", gh))
    assert out.status == "posted"
    assert [r.method for r in gh.writes()] == ["POST"]
    assert gh.comments[0]["body"].endswith("planted")


def test_credentials_in_the_title_are_redacted(tmp_path: Path) -> None:
    key = "sk-ant-" + "api03-" + "T" * 30
    pr = pr_info(title=f"rotate {key}")
    conn = DiffConnector(pr, parse_diff(DIFF.read_text()))
    assert key not in conn.overview()
    work = tmp_path / "w"
    work.mkdir()
    res = run_pr_check(
        pr,
        DIFF.read_text(),
        load_config(private_repo(tmp_path)),
        provider=provider(),
        work_dir=work,
    )
    assert key not in res.payload().model_dump_json()
