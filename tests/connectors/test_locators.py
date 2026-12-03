"""Typed targets (paths, owner/repo, GitHub links) become locators the connectors read."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from questionme.connectors import ConnectorSettings, build_registry, to_locator


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("fake-owner/fake-repo", "github:fake-owner/fake-repo"),
        ("https://github.com/fake-owner/fake-repo", "github:fake-owner/fake-repo"),
        ("https://github.com/fake-owner/fake-repo.git", "github:fake-owner/fake-repo"),
        ("https://github.com/fake-owner/fake-repo/pull/7", "github:fake-owner/fake-repo/pull/7"),
        ("https://github.com/fake-owner/fake-repo/commit/abc123",
         "github:fake-owner/fake-repo@abc123"),
        ("https://github.com/fake-owner/fake-repo/compare/main...dev",
         "github:fake-owner/fake-repo@main..dev"),
        ("https://github.com/fake-owner/fake-repo/blob/main/src/engine.py",
         "github:fake-owner/fake-repo@main:src/engine.py"),
        ("https://github.com/fake-owner/fake-repo/tree/main", "github:fake-owner/fake-repo@main"),
        ("github.com/fake-owner/fake-repo", "github:fake-owner/fake-repo"),
        ("fake-owner/fake-repo/", "github:fake-owner/fake-repo"),
        ("fake-owner/fake-repo/pull/12", "github:fake-owner/fake-repo/pull/12"),
        ("https://github.com/fake-owner/fake-repo/pull/12/files",
         "github:fake-owner/fake-repo/pull/12"),
        ("github:a/b@main:README.md", "github:a/b@main:README.md"),
        ("/no/such/fake/path.md", "file:/no/such/fake/path.md"),
        ("  mingstreet:engine/fake-engine ", "mingstreet:engine/fake-engine"),
        ("mcp:mingstreet/get_feature?feature_id=engines",
         "mcp:mingstreet/get_feature?feature_id=engines"),
        ("https://docs.example.com/page", "https://docs.example.com/page"),
        ("not a target", "not a target"),
    ],
)  # fmt: skip
def test_typed_forms(typed: str, expected: str) -> None:
    assert to_locator(typed) == expected


def test_paths_become_git_or_file_locators(tmp_path: Path) -> None:
    repo = tmp_path / "engine"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "thesis.md").write_text("FAKEA thesis.\n")
    assert to_locator(str(repo)) == f"git:{repo.resolve()}"
    assert to_locator(str(notes)) == f"file:{notes.resolve()}"
    assert to_locator(str(notes / "thesis.md")) == f"file:{(notes / 'thesis.md').resolve()}"


def test_home_paths_are_expanded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "notes").mkdir()
    assert to_locator("~/notes") == f"file:{(tmp_path / 'notes').resolve()}"


def test_a_local_folder_named_like_owner_repo_wins(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "fake-owner" / "fake-repo").mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    expected = f"file:{(tmp_path / 'fake-owner' / 'fake-repo').resolve()}"
    assert to_locator("fake-owner/fake-repo") == expected


def test_resolved_locators_are_read_by_the_allowed_connector(tmp_path: Path) -> None:
    repo = tmp_path / "engine"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    settings = ConnectorSettings(git_repos=[str(repo)], github_repos=["fake-owner/fake-repo"])
    registry = build_registry(settings, secrets=lambda name: None)
    assert registry.can_read(to_locator(str(repo)))
    assert registry.can_read(to_locator("https://github.com/fake-owner/fake-repo/pull/3"))
    assert not registry.can_read(to_locator("someone/else"))
