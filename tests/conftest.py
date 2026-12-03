"""Test-wide safety nets.

1. Every test gets its own data folder in a temp directory (``QUESTIONME_DATA_DIR``), so no
   test touches the real one.
2. The whole run fails if any file inside the repository was created, changed or deleted
   while the tests ran: private data must never land where git can see it, and that
   includes test output.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from repo_guard import diff_trees, snapshot_tree

REPO_ROOT = Path(__file__).resolve().parents[1]

_BEFORE: dict[str, tuple[int, int]] = {}


def pytest_sessionstart(session: pytest.Session) -> None:
    _BEFORE.clear()
    _BEFORE.update(snapshot_tree(REPO_ROOT))


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    changes = diff_trees(_BEFORE, snapshot_tree(REPO_ROOT))
    if changes:
        reporter = session.config.pluginmanager.get_plugin("terminalreporter")
        lines = "\n".join(f"  {c}" for c in changes)
        message = f"\nTests wrote inside the repository at {REPO_ROOT}:\n{lines}\n"
        if reporter is not None:
            reporter.write_line(message, red=True, bold=True)
        else:  # pragma: no cover
            print(message)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


@pytest.fixture(autouse=True)
def isolated_data_dir(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """A fresh data folder for each test, outside every git repository."""
    base = tmp_path_factory.mktemp("qm-home")
    monkeypatch.setenv("QUESTIONME_DATA_DIR", str(base / "data"))
    monkeypatch.setenv("XDG_DATA_HOME", str(base / "xdg-data"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(base / "xdg-config"))
    return base / "data"
