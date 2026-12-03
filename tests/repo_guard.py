"""Detect files written inside the repository during a test run."""

from __future__ import annotations

import os
from pathlib import Path

#: Folders that tools legitimately write to and git never tracks.
IGNORED_DIRS = frozenset(
    {
        ".git",
        ".venv",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
        "node_modules",
    }
)


def snapshot_tree(root: Path) -> dict[str, tuple[int, int]]:
    """Map of relative path -> (size, mtime_ns) for every file under ``root``."""
    files: dict[str, tuple[int, int]] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
        for name in filenames:
            path = Path(dirpath) / name
            try:
                stat = path.lstat()
            except FileNotFoundError:
                continue
            files[str(path.relative_to(root))] = (stat.st_size, stat.st_mtime_ns)
    return files


def diff_trees(before: dict[str, tuple[int, int]], after: dict[str, tuple[int, int]]) -> list[str]:
    """Human-readable list of created, changed and deleted files."""
    changes: list[str] = []
    for path in sorted(after.keys() - before.keys()):
        changes.append(f"created {path}")
    for path in sorted(before.keys() - after.keys()):
        changes.append(f"deleted {path}")
    for path in sorted(before.keys() & after.keys()):
        if before[path] != after[path]:
            changes.append(f"changed {path}")
    return changes
