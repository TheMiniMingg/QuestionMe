"""Test-wide safety nets.

1. Every test gets its own data folder in a temp directory (``QUESTIONME_DATA_DIR``), so no
   test touches the real one.
2. No test reads the real keychain or a developer's real keys from the environment.
3. The whole run fails if any file inside the repository was created, changed or deleted
   while the tests ran: private data must never land where git can see it, and that
   includes test output.
4. No test sees the exam results that ship with QuestionMe: they pass exams for the models
   they cover, so a test of a user with no exams passed would depend on which files ship.
   The tests of the shipped files ask for them (``tests/exams/test_published.py``).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from questionme.config.secrets import ENV_VARS
from questionme.i18n import set_language

from repo_guard import diff_trees, snapshot_tree

REPO_ROOT = Path(__file__).resolve().parents[1]

_BEFORE: dict[str, tuple[int, int]] = {}

SECRET_ENV_VARS = sorted({var for names in ENV_VARS.values() for var in names})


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
    # Never touch the real keychain, and never pick up a developer's real keys.
    monkeypatch.setenv("QUESTIONME_NO_KEYRING", "1")
    for var in SECRET_ENV_VARS:
        monkeypatch.delenv(var, raising=False)
    # Never change the machine's real Claude apps, scheduler agent or Homebrew: setup's
    # system steps find nothing to change (tests of those steps pass fakes explicitly).
    monkeypatch.setenv("HOME", str(base / "home"))
    monkeypatch.setattr("questionme.onboarding.claude.find_claude_cli", _no_claude)
    monkeypatch.setattr("questionme.schedule.install._run", _refused)
    monkeypatch.setattr("questionme.onboarding.steps._run", _refused)
    monkeypatch.setattr("questionme.data.schedule._run", lambda argv: 1)  # the backup job
    monkeypatch.setattr("questionme.onboarding.steps.brew_can_install_notifier", lambda: False)
    # `doctor --online` asks GitHub for the newest release; tests never do.
    monkeypatch.setattr("questionme.onboarding.install.latest_release", lambda *a, **k: None)
    # English, whatever language the machine running the tests is set to.
    monkeypatch.delenv("QUESTIONME_LANG", raising=False)
    monkeypatch.setattr("questionme.i18n.system_language", lambda: None)
    set_language("en")  # a language one test chose never carries over to the next
    # No shipped exam results (4 above): an empty folder of published files.
    monkeypatch.setattr("questionme.exams.published.RUNS_DIR", base / "published_runs")
    return base / "data"


def _no_claude(home: Path | None = None) -> None:
    return None


def _refused(argv: object) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(argv, 1, "", "not run in tests")  # type: ignore[arg-type]
