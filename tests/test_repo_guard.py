from __future__ import annotations

from pathlib import Path

from repo_guard import diff_trees, snapshot_tree


def test_guard_sees_new_files_folders_and_data_in_cache_folders(tmp_path: Path) -> None:
    (tmp_path / "src" / "__pycache__").mkdir(parents=True)
    (tmp_path / ".venv").mkdir()
    before = snapshot_tree(tmp_path)

    (tmp_path / "src" / "data").mkdir()
    (tmp_path / "src" / "__pycache__" / "mod.cpython-312.pyc").write_bytes(b"x")
    (tmp_path / "src" / "__pycache__" / "qm.db").write_bytes(b"x")
    (tmp_path / "src" / "node_modules").mkdir()
    (tmp_path / ".venv" / "ignored.txt").write_text("x")

    assert diff_trees(before, snapshot_tree(tmp_path)) == [
        "created src/__pycache__/qm.db",
        "created src/data/",
        "created src/node_modules/",
    ]
