"""``questionme examples`` and ``questionme exams``, offline with the mock provider."""

from __future__ import annotations

import shlex
from pathlib import Path

from typer.testing import CliRunner

from questionme.config.settings import ModelChoice, ProviderKind, Settings, save_settings
from questionme.interfaces.cli.app import build_app
from questionme.store import Store

runner = CliRunner()


def invoke(*args: str, input: str | None = None):
    return runner.invoke(build_app(plugins=False), list(args), input=input)


def use_mock_model() -> None:
    # The exact version the mock reports, so its exam results count for this model.
    choice = ModelChoice(provider=ProviderKind.MOCK, model="mock-1.0.0")
    save_settings(Settings(default_model=choice))


def test_examples_list_copy_and_answers(tmp_path: Path) -> None:
    listed = invoke("examples")
    assert listed.exit_code == 0, listed.output
    for name in ("trade-journal", "backtest-repo", "thesis"):
        assert name in listed.output

    dest = tmp_path / "journal"
    copied = invoke("examples", "copy", "trade-journal", str(dest), "--no-allow")
    assert copied.exit_code == 0, copied.output
    assert (dest / "journal.csv").is_file()
    assert not (dest / "example.toml").exists()
    # The printed command is a working review command line for the copy.
    line = next(x for x in copied.output.splitlines() if x.strip().startswith("questionme review"))
    args = shlex.split(line)
    assert args[1:3] == ["review", str(dest.resolve())]
    assert args[args.index("--kind") + 1] == "document"
    assert "journal" in [args[i + 1] for i, a in enumerate(args) if a == "--tag"]

    again = invoke("examples", "copy", "trade-journal", str(dest))
    assert again.exit_code == 2
    assert "already exists" in again.output

    answers = invoke("examples", "answers", "trade-journal")
    assert answers.exit_code == 0
    assert "FIN-OP-001" in answers.output
    assert invoke("examples", "answers", "nope").exit_code == 2


def test_exams_need_a_model_first() -> None:
    out = invoke("exams")
    assert out.exit_code == 2
    assert "questionme setup" in out.output


def test_exams_run_and_status_with_the_mock_model() -> None:
    use_mock_model()
    before = invoke("exams")
    assert before.exit_code == 0, before.output
    assert "own_process" in before.output
    assert "not taken" in before.output

    ran = invoke("exams", "run", "own_process", "--items", "2", "--seed", "7", "--yes")
    assert ran.exit_code == 0, ran.output
    # --yes (what the Mac app runs) asks nothing, so it does not argue for the exams either.
    assert "Why take them:" not in ran.output
    assert "own_process" in ran.output
    # Exams count toward the monthly cap, so the run says where the month stands and what
    # each exam cost (the mock's made-up price rounds to $0.00).
    assert "Model spend this month: $0.00 of your $50.00 cap" in ran.output
    line = next(x for x in ran.output.splitlines() if "own_process" in x)
    assert ". Cost $0.00" in line
    # A two-item try-out never switches the topic on.
    assert line.endswith("Topic off")
    assert "Spent $0.00." in ran.output
    with Store.open() as store:
        results = store.exam_results.find(provider="mock")
        assert len(results) == 1
        result = results[0]
        assert result.items_total == 2
        assert result.seed == 7
        # Every call went through the model layer, and the result cites those records.
        assert len(result.cost_record_ids) == 2
        for cid in result.cost_record_ids:
            assert store.cost_records.require(cid).purpose == "exam"

    after = invoke("exams")
    assert "own_process" in after.output
    assert "not taken" not in after.output.split("own_process", 1)[1].splitlines()[0]


def test_exam_results_count_for_the_mock_name_setup_saves() -> None:
    # `questionme setup --provider mock` saves the model as "mock"; the mock answers as
    # "mock-1.0.0". A run must then show as taken, not "not taken" again.
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    ran = invoke("exams", "run", "own_process", "--items", "2", "--seed", "7", "--yes")
    assert ran.exit_code == 0, ran.output
    status = invoke("exams")
    line = next(x for x in status.output.splitlines() if "own_process" in x)
    assert "not taken" not in line
    assert "/2 right (needs 80%)" in line
    # Two items are a try-out: they are shown, but only a full run counts.
    assert "no full run yet (1 try-out)" in line
    assert "a try-out: only a full run of" in line


def test_exams_run_rejects_unknown_packs_and_can_be_declined() -> None:
    use_mock_model()
    bad = invoke("exams", "run", "no_such_pack", "--yes")
    assert bad.exit_code != 0
    assert "no exam for no_such_pack" in bad.output
    declined = invoke("exams", "run", "own_process", "--items", "1", input="n\n")
    assert declined.exit_code == 1
    # Asked, it says why the exams are worth taking.
    assert "Why take them:" in declined.output
    with Store.open() as store:
        assert store.exam_results.find(provider="mock") == []


def test_exams_run_says_when_the_model_answers_under_another_name() -> None:
    # A router (OpenRouter) or a local server can answer under another name than the one
    # in settings. The passes are stored for that name and the status would show "not
    # taken", so the run says how to make the names match.
    save_settings(
        Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="router-auto"))
    )
    ran = invoke("exams", "run", "own_process", "--items", "2", "--seed", "7", "--yes")
    assert ran.exit_code == 0, ran.output
    assert "answered as 'mock-router-auto', not 'router-auto'" in ran.output
    assert "questionme setup --model mock-router-auto" in ran.output


def _pass(pack_ids: set[str] | None = None) -> int:
    """Store a pass for the mock model on every exam (or the named ones); returns how many."""
    from questionme.exams.framework import PackExam
    from questionme.exams.standing import exam_version
    from questionme.packs.loader import load_packs
    from questionme.schemas.review import ExamResult

    n = 0
    with Store.open() as store:
        for p in load_packs():
            exam = p.exam()
            if not isinstance(exam, PackExam) or (pack_ids is not None and p.id not in pack_ids):
                continue
            store.exam_results.add(
                ExamResult(
                    id=ExamResult.make_id(),
                    domain=exam.domain,
                    pack_ref=exam.pack_ref,
                    provider="mock",
                    model="mock-1.0.0",
                    seed=1,
                    items_total=5,
                    items_correct=5,
                    pass_threshold=0.8,
                    passed=True,
                    exam_version=exam_version(exam),
                )
            )
            n += 1
    return n


def test_exams_run_takes_only_the_exams_not_passed_yet() -> None:
    # Setup offers "N questions" for the exams not passed yet and then runs `exams run
    # --yes`; that run used to take every exam again, passed ones included.
    from questionme.exams.framework import PackExam
    from questionme.packs.loader import load_packs

    use_mock_model()
    exams = [p.id for p in load_packs() if isinstance(p.exam(), PackExam)]
    passed = _pass(set(exams) - {"own_process"})
    ran = invoke("exams", "run", "--items", "1", "--seed", "7", "--yes")
    assert ran.exit_code == 0, ran.output
    assert f"Skipping the {passed} exam(s) this model has passed" in ran.output
    assert "1 exam(s), 1 questions" in ran.output
    assert "own_process" in ran.output

    _pass({"own_process"})
    done = invoke("exams", "run", "--yes")
    assert done.exit_code == 0, done.output
    assert "has passed every exam" in done.output
    assert "--all" in done.output

    again = invoke("exams", "run", "--all", "--items", "1", "--seed", "7", "--yes")
    assert again.exit_code == 0, again.output
    assert f"{len(exams)} exam(s), {len(exams)} questions" in again.output


def test_exams_run_says_when_the_answers_could_not_be_read(monkeypatch) -> None:
    # A local model or server without JSON output scores 0 on every exam; the run now says
    # why instead of only "not passed (0/2)".
    from questionme.exams import runner
    from questionme.exams.framework import NO_ANSWER
    from questionme.packs.base import ExamGrade

    real = runner.run_exam

    async def unreadable(*args, **kwargs):
        run = await real(*args, **kwargs)
        run.grades = [
            ExamGrade(item_id=g.item_id, correct=False, detail=NO_ANSWER) for g in run.grades
        ]
        return run

    monkeypatch.setattr(runner, "run_exam", unreadable)
    use_mock_model()
    ran = invoke("exams", "run", "own_process", "--items", "2", "--seed", "7", "--yes")
    assert ran.exit_code == 0, ran.output
    assert "2 answer(s) could not be read" in ran.output
    assert "2 of 2 answers could not be read" in ran.output
    assert "JSON" in ran.output


def test_only_one_exam_run_at_a_time() -> None:
    # Setup, the Mac app and a terminal can each start the exams; a second run while one
    # works would take every exam twice and pay twice.
    from questionme.config.paths import data_dir
    from questionme.exams.running import exams_lock, exams_running

    use_mock_model()
    base = data_dir()
    assert not exams_running(base)
    with exams_lock(base) as free:
        assert free
        assert exams_running(base)
        ran = invoke("exams", "run", "own_process", "--items", "2", "--seed", "7", "--yes")
        assert ran.exit_code == 0, ran.output
        assert "already running" in ran.output
        assert "questions, one model call each" not in ran.output
    assert not exams_running(base)
    assert "not taken" in invoke("exams").output  # the refused run took nothing
    ran = invoke("exams", "run", "own_process", "--items", "2", "--seed", "7", "--yes")
    assert ran.exit_code == 0, ran.output
    assert "already running" not in ran.output


def test_exams_stop_with_nothing_running() -> None:
    ran = invoke("exams", "stop")
    assert ran.exit_code == 0, ran.output
    assert "No exams are running." in ran.output


def test_exams_stop_ends_the_run_that_holds_the_lock() -> None:
    """Check finding M7: an exam run (started by setup or the Mac app, detached) can be
    stopped; the lock is free afterwards, so the light and `exams run` see it ended."""
    import subprocess
    import sys

    from questionme.config.paths import data_dir
    from questionme.exams.running import exams_running

    base = data_dir()
    base.mkdir(parents=True, exist_ok=True)
    # A stand-in for `questionme exams run`: holds the lock and writes its pid the same way.
    holder = (
        "import sys, time, pathlib; from questionme.exams.running import exams_lock\n"
        "from questionme.interfaces.cli.commands.exams import _stoppable\n"
        "base = pathlib.Path(sys.argv[1])\n"
        "with exams_lock(base) as free, _stoppable(base):\n"
        "    print('holding', flush=True); time.sleep(60)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", holder, str(base)], stdout=subprocess.PIPE, text=True
    )
    try:
        assert proc.stdout is not None
        assert proc.stdout.readline().strip() == "holding"
        assert exams_running(base)
        ran = invoke("exams", "stop")
        assert ran.exit_code == 0, ran.output
        assert "Stopped the exams." in ran.output
        assert not exams_running(base)
        proc.wait(timeout=10)
        assert not (base / "exams.pid").exists()
    finally:
        if proc.poll() is None:
            proc.kill()


def test_a_stale_pid_file_never_stops_another_program(tmp_path) -> None:
    import os

    from questionme.interfaces.cli.commands.exams import _running_pid

    (tmp_path / "exams.pid").write_text(str(os.getppid()))  # pytest's parent: not QuestionMe
    assert _running_pid(tmp_path) in (None, os.getppid())
    (tmp_path / "exams.pid").write_text("999999999")
    assert _running_pid(tmp_path) is None
    (tmp_path / "exams.pid").write_text("not a pid")
    assert _running_pid(tmp_path) is None


def test_sigterm_stops_an_exam_run_like_ctrl_c(tmp_path) -> None:
    import os
    import signal

    import pytest

    from questionme.interfaces.cli.commands.exams import _stoppable

    seen = []

    def run() -> None:
        with _stoppable(tmp_path):
            seen.append((tmp_path / "exams.pid").read_text())
            os.kill(os.getpid(), signal.SIGTERM)

    with pytest.raises(KeyboardInterrupt):
        run()
    assert seen == [str(os.getpid())]
    assert not (tmp_path / "exams.pid").exists()
    assert signal.getsignal(signal.SIGTERM) is not None


def test_a_stopped_run_says_so_and_counts_what_it_spent(monkeypatch) -> None:
    """Audit of the M7 fix: a run stopped part way (`exams stop`, Ctrl+C) ends with the
    stopped line, exit 130, and the spend of the calls it made (not $0.00)."""
    from decimal import Decimal

    from questionme.config.paths import data_dir
    from questionme.exams.running import exams_running
    from questionme.interfaces.cli.commands import exams as exams_cmd

    seen: list[object] = []

    def stopped_part_way(store, client, *args, **kwargs) -> None:
        seen.append(client.ledger)
        # The calls made before the stop cost something (the mock model is free).
        client.ledger.recorded_since = lambda since: Decimal("1.25")
        raise KeyboardInterrupt

    monkeypatch.setattr(exams_cmd, "_take_each", stopped_part_way)
    use_mock_model()
    ran = invoke("exams", "run", "own_process", "--items", "2", "--seed", "7", "--yes")
    assert ran.exit_code == 130, ran.output
    assert "Stopped. Exams that finished keep their results" in ran.output
    assert "Spent $1.25" in ran.output
    assert seen  # the run reached the exams before it was stopped
    assert not exams_running(data_dir())
    assert not (data_dir() / "exams.pid").exists()
