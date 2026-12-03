from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from questionme.config import paths
from questionme.config.paths import (
    UnsafeLocationError,
    data_dir,
    default_data_dir,
    ensure_outside_git,
    find_git_worktree,
)

HAS_GIT = shutil.which("git") is not None


def _git_init(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    return path


def test_plain_folder_is_accepted(tmp_path: Path) -> None:
    assert ensure_outside_git(tmp_path / "data") == (tmp_path / "data").resolve()


def test_folder_with_dot_git_dir_is_refused_without_calling_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(paths, "_git_toplevel", lambda _start: None)
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    with pytest.raises(UnsafeLocationError, match="inside the git working tree"):
        ensure_outside_git(repo / "deep" / "not" / "created" / "yet")


def test_worktree_style_dot_git_file_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(paths, "_git_toplevel", lambda _start: None)
    repo = tmp_path / "worktree"
    repo.mkdir()
    (repo / ".git").write_text("gitdir: /elsewhere/.git/worktrees/x\n")
    assert find_git_worktree(repo / "data") == repo.resolve()


@pytest.mark.skipif(not HAS_GIT, reason="git not installed")
def test_real_git_repo_is_refused(tmp_path: Path) -> None:
    repo = _git_init(tmp_path / "real")
    with pytest.raises(UnsafeLocationError) as info:
        ensure_outside_git(repo / "data", purpose="backup folder")
    assert info.value.worktree == repo.resolve()
    assert "backup folder" in str(info.value)


@pytest.mark.skipif(not HAS_GIT, reason="git not installed")
def test_symlink_into_a_repo_is_refused(tmp_path: Path) -> None:
    repo = _git_init(tmp_path / "real")
    (repo / "inner").mkdir()
    link = tmp_path / "innocent-looking"
    link.symlink_to(repo / "inner")
    with pytest.raises(UnsafeLocationError):
        ensure_outside_git(link)


@pytest.mark.skipif(not HAS_GIT, reason="git not installed")
def test_git_is_consulted_when_there_is_no_dot_git_on_the_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _git_init(tmp_path / "real")
    (repo / "sub").mkdir()
    # Hide the .git entry from the parent walk; git itself still knows.
    real_exists = Path.exists
    monkeypatch.setattr(
        Path, "exists", lambda self: False if self.name == ".git" else real_exists(self)
    )
    assert find_git_worktree(repo / "sub") == repo.resolve()


@pytest.mark.skipif(not HAS_GIT, reason="git not installed")
def test_git_env_variables_do_not_change_the_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = _git_init(tmp_path / "real")
    monkeypatch.setenv("GIT_DIR", str(repo / ".git"))
    monkeypatch.delenv("GIT_WORK_TREE", raising=False)
    outside = tmp_path / "outside"
    outside.mkdir()
    assert find_git_worktree(outside) is None
    assert find_git_worktree(repo / "x") == repo.resolve()


def test_data_dir_uses_env_and_creates_private_folder(isolated_data_dir: Path) -> None:
    folder = data_dir()
    assert folder == isolated_data_dir.resolve()
    assert folder.is_dir()
    if sys.platform != "win32":
        assert folder.stat().st_mode & 0o077 == 0


def test_data_dir_refuses_env_pointing_into_a_repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    monkeypatch.setenv("QUESTIONME_DATA_DIR", str(repo / "qm"))
    with pytest.raises(UnsafeLocationError):
        data_dir()
    assert not (repo / "qm").exists()


def test_this_repository_is_refused() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    if not (repo_root / ".git").exists():
        pytest.skip("not running from a git checkout")
    with pytest.raises(UnsafeLocationError):
        ensure_outside_git(repo_root / ".questionme")


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS default location")
def test_macos_default_is_application_support(monkeypatch: pytest.MonkeyPatch) -> None:
    # platformdirs honours XDG_DATA_HOME on macOS too; the default is without it.
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    assert default_data_dir() == Path.home() / "Library" / "Application Support" / "questionme"
