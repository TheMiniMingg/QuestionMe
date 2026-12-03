"""Detect files and folders written inside the repository during a test run."""

from __future__ import annotations

import os
from pathlib import Path

#: Top-level folders that tools legitimately write to and git never tracks.
IGNORED_ROOT_DIRS = frozenset(
    {".git", ".venv", ".pytest_cache", ".ruff_cache", ".mypy_cache", "node_modules"}
)

_DIR = (-1, -1)


def _is_bytecode(path: Path) -> bool:
    """Python's own bytecode cache, written on import anywhere in the tree."""
    return path.parent.name == "__pycache__" and path.suffix == ".pyc"


def snapshot_tree(root: Path) -> dict[str, tuple[int, int]]:
    """Map of relative path -> (size, mtime_ns) for every file and folder under ``root``.

    Folders are recorded by existence only. Python bytecode caches are skipped; anything
    else in a ``__pycache__`` folder is still recorded.
    """
    entries: dict[str, tuple[int, int]] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        if here == root:
            dirnames[:] = [d for d in dirnames if d not in IGNORED_ROOT_DIRS]
        for name in dirnames:
            if name != "__pycache__":
                entries[str((here / name).relative_to(root)) + "/"] = _DIR
        for name in filenames:
            path = here / name
            if _is_bytecode(path):
                continue
            try:
                stat = path.lstat()
            except FileNotFoundError:
                continue
            entries[str(path.relative_to(root))] = (stat.st_size, stat.st_mtime_ns)
    return entries


def diff_trees(before: dict[str, tuple[int, int]], after: dict[str, tuple[int, int]]) -> list[str]:
    """Human-readable list of created, changed and deleted files and folders."""
    changes: list[str] = []
    for path in sorted(after.keys() - before.keys()):
        changes.append(f"created {path}")
    for path in sorted(before.keys() - after.keys()):
        changes.append(f"deleted {path}")
    for path in sorted(before.keys() & after.keys()):
        if before[path] != after[path]:
            changes.append(f"changed {path}")
    return changes
