"""Parsing diffs and serving them through the read-only diff connector."""

from __future__ import annotations

import asyncio

import pytest

from prcheck_fakes import DIFF, pr_info
from questionme.connectors.base import AccessDeniedError, ConnectorError, write_like_methods
from questionme.prcheck.diff import (
    REDACTED,
    DiffConnector,
    DiffError,
    KnowledgeNote,
    parse_diff,
    root_locator,
)


def test_parses_every_kind_of_change() -> None:
    parsed = parse_diff(DIFF.read_text())
    by_path = {f.path: f for f in parsed.files}
    assert list(by_path) == [
        "engine/sizing.py",
        "engine/signals.py",
        ".env.production",
        "uv.lock",
        "docs/new.md",
        "assets/logo.png",
    ]
    sizing = by_path["engine/sizing.py"]
    assert (sizing.status, sizing.additions, sizing.deletions) == ("modified", 5, 2)
    assert sizing.served
    assert "kelly_fraction" in sizing.patch
    assert by_path["docs/new.md"].status == "renamed"
    assert by_path["docs/new.md"].old_path == "docs/old.md"
    assert by_path["assets/logo.png"].status == "binary"
    assert not by_path["assets/logo.png"].served


def test_secret_paths_are_withheld_and_their_content_is_never_kept() -> None:
    parsed = parse_diff(DIFF.read_text())
    env = next(f for f in parsed.files if f.path == ".env.production")
    assert env.status == "added"
    assert env.withheld
    assert "secret" in env.withheld
    assert env.patch == ""
    assert "do-not-read-this-value" not in repr(parsed)


def test_excluded_patterns_are_withheld() -> None:
    parsed = parse_diff(DIFF.read_text())
    lock = next(f for f in parsed.files if f.path == "uv.lock")
    assert lock.withheld == "excluded by the pattern '*.lock'"
    kept = parse_diff(DIFF.read_text(), exclude=[])
    assert next(f for f in kept.files if f.path == "uv.lock").served


def test_credentials_in_a_patch_are_redacted() -> None:
    key = "sk-ant-" + "api03-" + "Zq7" * 12
    text = (
        "diff --git a/cfg.py b/cfg.py\n--- a/cfg.py\n+++ b/cfg.py\n@@ -1 +1 @@\n"
        f"-X = 1\n+API_KEY = '{key}'\n"
    )
    (f,) = parse_diff(text).files
    assert key not in f.patch
    assert REDACTED in f.patch
    assert f.redactions == 1


def test_quoted_paths_are_unquoted() -> None:
    text = (
        'diff --git "a/caf\\303\\251 notes.py" "b/caf\\303\\251 notes.py"\n'
        '--- "a/caf\\303\\251 notes.py"\n+++ "b/caf\\303\\251 notes.py"\n@@ -1 +1 @@\n-a\n+b\n'
    )
    (f,) = parse_diff(text).files
    assert f.path == "café notes.py"


def test_caps_on_files_and_patch_size() -> None:
    one = "diff --git a/f{n}.py b/f{n}.py\n--- a/f{n}.py\n+++ b/f{n}.py\n@@ -1 +1 @@\n-a\n+{body}\n"
    text = "".join(one.format(n=i, body="x" * 5000) for i in range(5))
    parsed = parse_diff(text, max_files=3, max_patch_chars=1000)
    assert len(parsed.files) == 3
    assert parsed.truncated_files == 2
    assert all(f.truncated and len(f.patch) == 1000 for f in parsed.files)


def test_non_diff_text_is_refused_and_empty_diff_is_empty() -> None:
    with pytest.raises(DiffError):
        parse_diff("this is not a diff\n")
    assert parse_diff("   \n").files == []


def test_connector_serves_only_this_pull_request() -> None:
    pr = pr_info()
    conn = DiffConnector(
        pr, parse_diff(DIFF.read_text()), knowledge=[KnowledgeNote("n.md", "Note text.")]
    )
    assert write_like_methods(conn) == []
    root = root_locator(pr)
    assert root == "prdiff:fake-owner/fake-engine/pull/42@222222222222"
    items = asyncio.run(conn.list_items(root))
    locs = [i.locator for i in items]
    assert locs[0].endswith("/PULL_REQUEST.md")
    assert locs[1].endswith("/KNOWLEDGE.md")
    assert f"{root}/files/engine/sizing.py" in locs
    assert not any(".env" in loc or "uv.lock" in loc or "logo.png" in loc for loc in locs)

    overview = asyncio.run(conn.fetch(root)).text or ""
    assert "Cap the FAKE Kelly fraction" in overview
    assert ".env.production: added" in overview
    assert "not readable" in overview
    knowledge = asyncio.run(conn.fetch(f"{root}/KNOWLEDGE.md"))
    assert "Note text." in (knowledge.text or "")
    item = asyncio.run(conn.fetch(f"{root}/files/engine/sizing.py"))
    assert item.untrusted
    assert "min(f, cap)" in (item.text or "")

    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(f"{root}/files/.env.production"))
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch("prdiff:fake-owner/fake-engine/pull/43@x/PULL_REQUEST.md"))
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch("file:/etc/passwd"))
    with pytest.raises(ConnectorError):
        asyncio.run(conn.fetch(f"{root}/files/not/in/diff.py"))
    assert not conn.can_read(root + "x")
