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
    assert "own_process" in ran.output
    # Exams count toward the monthly cap, so the run says where the month stands and what
    # each exam cost (the mock's made-up price rounds to $0.00).
    assert "Model spend this month: $0.00 of your $50.00 cap" in ran.output
    assert ". Cost $0.00" in next(x for x in ran.output.splitlines() if "own_process" in x)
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
    assert "2, needs" in line
    # Two items are a try-out: they are shown, but only a full run can pass.
    assert "a try-out: only a full run of" in line


def test_exams_run_rejects_unknown_packs_and_can_be_declined() -> None:
    use_mock_model()
    bad = invoke("exams", "run", "no_such_pack", "--yes")
    assert bad.exit_code != 0
    assert "no exam for no_such_pack" in bad.output
    declined = invoke("exams", "run", "own_process", "--items", "1", input="n\n")
    assert declined.exit_code == 1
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
