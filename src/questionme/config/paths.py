"""Where QuestionMe keeps private data, and the rule that git must never see it.

The data folder holds the database of questions and answers, snapshots, logs and cache. It
defaults to the OS's per-user data location (``~/Library/Application Support/questionme``
on macOS, ``~/.local/share/questionme`` on Linux) and can be moved with the
``QUESTIONME_DATA_DIR`` environment variable. Wherever it is, it must not sit inside a git
working tree: :func:`ensure_outside_git` refuses such paths, and every writer calls it.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import platformdirs

from questionme.i18n import N_, tr

APP_NAME = "questionme"
DATA_DIR_ENV = "QUESTIONME_DATA_DIR"
DB_FILENAME = "questionme.db"


class UnsafeLocationError(RuntimeError):
    """Raised when private data would be written somewhere git can see it."""

    def __init__(self, path: Path, worktree: Path, purpose: str) -> None:
        self.path = path
        self.worktree = worktree
        self.purpose = purpose
        super().__init__(
            tr(
                "Refusing to use {path} as the {purpose}: it is inside the git working tree at "
                "{worktree}, so git could see private data. Choose a folder outside every git "
                "repository (for example the default, {default}), or set {env} to one.",
                path=path,
                purpose=tr(purpose),
                worktree=worktree,
                default=default_data_dir(),
                env=DATA_DIR_ENV,
            )
        )


class DataFolderError(OSError):
    """Raised when the data folder cannot be created (a file is in the way, no permission)."""

    def __str__(self) -> str:
        return self.strerror or super().__str__()


def default_data_dir() -> Path:
    """The OS's per-user data folder for QuestionMe (not created)."""
    return Path(platformdirs.user_data_dir(APP_NAME, appauthor=False))


def _normalize(path: str | os.PathLike[str]) -> Path:
    return Path(path).expanduser().resolve(strict=False)


#: Variables that make git ignore where it is run from (GIT_DIR without GIT_WORK_TREE makes
#: the current folder the working tree) or stop its search early. They are removed so git
#: answers about the folder itself.
_GIT_ENV_OVERRIDES = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_CEILING_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_PREFIX",
)


def _git_toplevel(start: Path) -> Path | None:
    """Ask git itself, which also covers worktrees, submodules and other layouts."""
    env = {k: v for k, v in os.environ.items() if k not in _GIT_ENV_OVERRIDES}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        result = subprocess.run(  # noqa: S603 - fixed argv, no shell
            ["git", "-C", str(start), "rev-parse", "--show-toplevel"],  # noqa: S607
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
            env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    out = result.stdout.strip()
    if result.returncode != 0 or not out:
        return None
    top = _normalize(out)
    resolved = _normalize(start)
    if resolved != top and top not in resolved.parents:
        return None  # git answered about some other tree; not ours
    return top


def find_git_worktree(path: str | os.PathLike[str]) -> Path | None:
    """Return the root of the git working tree containing ``path``, or ``None``.

    ``path`` need not exist; its nearest existing ancestor is checked. Two independent
    checks run and either one is enough to report a working tree: walking up the parents
    looking for a ``.git`` entry (a folder, or a file for worktrees and submodules), and
    ``git rev-parse --show-toplevel`` when git is installed.
    """
    target = _normalize(path)
    existing = target
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent

    for candidate in (existing, *existing.parents):
        if (candidate / ".git").exists():
            return candidate

    start = existing if existing.is_dir() else existing.parent
    return _git_toplevel(start)


def ensure_outside_git(path: str | os.PathLike[str], purpose: str = N_("data folder")) -> Path:
    """Return ``path`` normalised, or raise :class:`UnsafeLocationError` if git can see it."""
    normalized = _normalize(path)
    worktree = find_git_worktree(normalized)
    if worktree is not None:
        raise UnsafeLocationError(normalized, worktree, purpose)
    return normalized


def data_dir(*, create: bool = True) -> Path:
    """The data folder to use now: ``$QUESTIONME_DATA_DIR`` or the OS default.

    Always checked with :func:`ensure_outside_git`. When ``create`` is true the folder is
    created readable only by the current user.
    """
    configured = os.environ.get(DATA_DIR_ENV)
    path = ensure_outside_git(configured if configured else default_data_dir())
    if create:
        try:
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
        except OSError as exc:
            raise DataFolderError(
                exc.errno,
                tr(
                    "Cannot use {path} as the data folder ({error}). Choose a folder you can "
                    "write to, outside every git repository, and set {env} to it.",
                    path=path,
                    error=exc.strerror or type(exc).__name__,
                    env=DATA_DIR_ENV,
                ),
            ) from exc
    return path


def db_path(base: Path | None = None) -> Path:
    """Path of the SQLite database inside the data folder."""
    return (base if base is not None else data_dir()) / DB_FILENAME
