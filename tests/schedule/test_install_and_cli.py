"""Installing the scheduler (launchd and systemd files, no secrets) and the schedule CLI."""

from __future__ import annotations

import json
import plistlib
import subprocess
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

import pytest
from typer.testing import CliRunner

from questionme.interfaces.cli.app import build_app
from questionme.schedule.calendar import MARKET_TZ
from questionme.schedule.install import (
    LABEL,
    UNIT,
    install,
    installed,
    launchd_plist,
    systemd_units,
    uninstall,
)
from questionme.schedule.learning import propose
from questionme.schemas import (
    Actor,
    ProposalStatus,
    Response,
    ResponseKind,
)
from questionme.store import Store

import factories


class FakeRun:
    def __init__(self, returncode: int = 0) -> None:
        self.calls: list[list[str]] = []
        self.returncode = returncode

    def __call__(self, argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
        self.calls.append(list(argv))
        return subprocess.CompletedProcess(list(argv), self.returncode, "", "fake failure")


@pytest.fixture
def secrets_in_env(monkeypatch: pytest.MonkeyPatch) -> str:
    fake = "sk-ant-FAKE0000000000000000000000000000000000"
    monkeypatch.setenv("ANTHROPIC_API_KEY", fake)
    monkeypatch.setenv("QUESTIONME_ENGINE_FACTORY", "fake_module:factory")
    return fake


def test_the_launchd_agent_runs_the_tick_every_five_minutes_and_holds_no_secret(
    tmp_path: Path, secrets_in_env: str
) -> None:
    run = FakeRun()
    result = install(home=tmp_path, run=run, platform="darwin", python="/fake/python")
    assert result.loaded
    raw = result.path.read_bytes()
    assert secrets_in_env.encode() not in raw
    plist = plistlib.loads(raw)
    assert plist["Label"] == LABEL
    assert plist["ProgramArguments"] == ["/fake/python", "-m", "questionme.schedule", "tick"]
    assert plist["StartInterval"] == 300
    assert plist["RunAtLoad"] is True
    assert set(plist["EnvironmentVariables"]) <= {
        "QUESTIONME_DATA_DIR",
        "QUESTIONME_ENGINE_FACTORY",
        "PATH",
    }
    assert plist["EnvironmentVariables"]["QUESTIONME_ENGINE_FACTORY"] == "fake_module:factory"
    assert [c[:2] for c in run.calls] == [["launchctl", "bootout"], ["launchctl", "bootstrap"]]
    assert installed(home=tmp_path, platform="darwin") == result.path
    assert uninstall(home=tmp_path, run=run, platform="darwin") == [result.path]
    assert installed(home=tmp_path, platform="darwin") is None


def test_a_failed_launchctl_is_reported(tmp_path: Path) -> None:
    run = FakeRun(returncode=5)
    waits: list[float] = []
    result = install(home=tmp_path, run=run, platform="darwin", sleep=waits.append)
    assert not result.loaded
    assert "fake failure" in result.message
    assert [c[1] for c in run.calls].count("bootstrap") == 3  # retried, then reported
    assert len(waits) == 2


def test_a_bootstrap_racing_the_old_copys_removal_is_retried(tmp_path: Path) -> None:
    """Running setup again: bootout returns before launchd has let go of the old agent."""
    answers = iter([0, 5, 0])  # bootout, a first bootstrap that races it, then success

    def run(argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(list(argv), next(answers), "", "5: Input/output error")

    result = install(home=tmp_path, run=run, platform="darwin", sleep=lambda _s: None)
    assert result.loaded


def test_the_systemd_timer_catches_up_after_sleep_and_holds_no_secret(
    tmp_path: Path, secrets_in_env: str
) -> None:
    run = FakeRun()
    result = install(home=tmp_path, run=run, platform="linux", python="/fake dir/python")
    assert result.loaded
    timer = (result.path.parent / f"{UNIT}.timer").read_text()
    service = (result.path.parent / f"{UNIT}.service").read_text()
    assert "Persistent=true" in timer
    assert "OnUnitActiveSec=5min" in timer
    assert 'ExecStart="/fake dir/python" -m questionme.schedule tick' in service
    assert secrets_in_env not in service + timer
    assert ["systemctl", "--user", "enable", "--now", f"{UNIT}.timer"] in run.calls
    assert len(uninstall(home=tmp_path, run=run, platform="linux")) == 2


def test_systemd_specifiers_are_escaped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUESTIONME_DATA_DIR", "/data/100%h")
    service = systemd_units(python="/py")[f"{UNIT}.service"]
    assert "QUESTIONME_DATA_DIR=/data/100%%h" in service


def test_other_platforms_are_refused(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="not supported"):
        install(home=tmp_path, run=FakeRun(), platform="win32")
    assert launchd_plist(python="/py")  # building the file itself works anywhere


# --------------------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------------------

runner = CliRunner()


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


def test_schedule_jobs_lists_the_built_in_jobs() -> None:
    result = cli("schedule", "jobs")
    assert result.exit_code == 0, result.output
    for name in ("decision_sweep", "morning_digest", "top_picks", "learning_report"):
        assert name in result.output


def test_schedule_status_json_reports_health_and_next_runs() -> None:
    result = cli("schedule", "status", "--json")
    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["installed"] is None
    assert payload["health"].startswith("Attention:")
    assert "never run" in payload["health"]
    jobs = {j["job"]: j for j in payload["jobs"]}
    assert jobs["top_picks"]["next"].endswith("ET")
    assert jobs["morning_digest"]["last"] is None


def test_running_a_job_whose_source_is_not_connected_says_so_and_records_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A fresh install has no Mingstreet. Running its job by hand used to record a failed
    # run, queue a failure notice and turn the health line to "Attention" for a day, and
    # still exit 0. Not set up is not a failure, as in the tick.
    monkeypatch.setenv("QUESTIONME_NO_DESKTOP", "1")
    result = cli("schedule", "run", "top_picks")
    assert result.exit_code == 2, result.output
    assert "not connected" in result.output
    assert "Traceback" not in result.output
    with Store.open() as store:
        assert store.job_runs.find(job="top_picks") == []
        assert store.deliveries.find() == []


def test_a_failed_manual_run_exits_non_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    from questionme.schedule.cadence import daily
    from questionme.schedule.jobs import (
        Job,
        JobContext,
        JobError,
        JobResult,
        register_job,
        unregister_job,
    )

    async def broken(ctx: JobContext) -> JobResult:
        raise JobError("the fake source is down")

    monkeypatch.setenv("QUESTIONME_NO_DESKTOP", "1")
    register_job(Job(name="fake_broken", description="", cadence=daily("09:00"), run=broken))
    try:
        result = cli("schedule", "run", "fake_broken")
    finally:
        unregister_job("fake_broken")
    assert result.exit_code == 1, result.output
    assert "fake_broken: failed. the fake source is down" in result.output


def test_digest_without_one_says_how_to_get_one() -> None:
    result = cli("digest")
    assert result.exit_code == 0, result.output
    assert "No digest yet" in result.output


def test_digest_now_builds_and_prints_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUESTIONME_NO_DESKTOP", "1")
    result = cli("digest", "--now")
    assert result.exit_code == 0, result.output
    assert "# QuestionMe digest" in result.output
    assert "**Health.**" in result.output


def test_learning_approve_from_the_cli_counts_as_the_user() -> None:
    with Store.open() as store:
        target = store.targets.add(factories.target("/tmp/fake-cli"))
        for _ in range(6):
            h = store.hypotheses.add(factories.hypothesis(target))
            q = factories.question(target, hypothesis_id=h.id).model_copy(
                update={"created_at": datetime(2026, 11, 10, tzinfo=MARKET_TZ)}
            )
            store.questions.add(q)
            store.responses.add(
                Response(
                    id=Response.make_id(),
                    question_id=q.id,
                    kind=ResponseKind.DISMISS,
                    responder=Actor.user(),
                )
            )
        (p,) = propose(store, "2026-11")
    listed = cli("learning", "list")
    assert p.id in listed.output
    assert "[proposed]" in listed.output
    result = cli("learning", "approve", p.id, "--note", "fine")
    assert result.exit_code == 0, result.output
    assert "approved" in result.output
    with Store.open() as store:
        stored = store.proposals.require(p.id)
        assert stored.status is ProposalStatus.APPROVED
        assert stored.decided_by is not None
        assert stored.decided_by.is_user
    again = cli("learning", "reject", p.id)
    assert again.exit_code != 0
