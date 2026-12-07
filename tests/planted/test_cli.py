"""``questionme planted``, offline: listing, answers, the cost shown before a run, declining,
a run on the mock model, the report, the scorecard and the pages."""

from __future__ import annotations

import json

from typer.testing import CliRunner

from questionme.config.settings import ModelChoice, ProviderKind, Settings, save_settings
from questionme.interfaces.cli.app import build_app

runner = CliRunner()


def invoke(*args: str, input: str | None = None):
    return runner.invoke(build_app(plugins=False), list(args), input=input)


def use_mock_model() -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))


def test_list_counts_cases_and_rarities() -> None:
    out = invoke("planted")
    assert out.exit_code == 0, out.output
    assert "flows-signal" in out.output
    assert "planted problem(s)" in out.output
    assert "control case(s)" in out.output
    sample = invoke("planted", "list", "--sample", "10", "--json")
    assert sample.exit_code == 0, sample.output
    rows = json.loads(sample.output)
    assert len(rows) == 10
    assert sum(1 for r in rows if r["control"]) == 1


def test_answers_show_what_was_planted_and_its_sources() -> None:
    out = invoke("planted", "answers", "flows-signal")
    assert out.exit_code == 0, out.output
    assert "FIN-FS-006" in out.output
    assert "If missed live" in out.output
    assert "Stephens" in out.output  # a cited reference
    control = invoke("planted", "answers", "clean-pipeline")
    assert "nothing is planted" in control.output
    assert invoke("planted", "answers", "no-such-case").exit_code == 2


def test_estimate_prices_models_before_anything_runs() -> None:
    out = invoke(
        "planted",
        "estimate",
        "--sample",
        "10",
        "--model",
        "anthropic:claude-haiku-5-5",
        "--model",
        "anthropic:claude-opus-5-5",
    )
    assert out.exit_code == 0, out.output
    assert "claude-haiku-5-5" in out.output
    assert "claude-opus-5-5" in out.output
    assert "All together" in out.output
    assert "10 case(s)" in out.output
    assert invoke("planted", "estimate", "--model", "nonsense:x").exit_code != 0


def test_a_run_shows_its_cost_and_can_be_declined() -> None:
    use_mock_model()
    out = invoke("planted", "run", "--sample", "3", "--max-total", "5", input="n\n")
    assert out.exit_code == 1
    assert "Blind review of 3 case(s)" in out.output
    assert "The run stops before it could pass $5" in out.output
    assert "Start?" in out.output
    assert "No runs yet" in invoke("planted", "runs").output
    both = invoke("planted", "run", "--sample", "3", "--case", "dcf", "--yes")
    assert both.exit_code != 0


def test_a_run_on_the_mock_model_is_saved_and_reported() -> None:
    use_mock_model()
    ran = invoke("planted", "run", "--case", "clean-pipeline", "--yes")
    assert ran.exit_code == 0, ran.output
    assert "Run pl-" in ran.output
    runs = invoke("planted", "runs")
    assert "1/1 case(s)" in runs.output
    report = invoke("planted", "report", "--json")
    assert report.exit_code == 0, report.output
    data = json.loads(report.output)
    assert data["case_ids"] == ["clean-pipeline"]
    assert data["summary"]["overall"]["planted"] == 0


def test_scorecard_and_pages() -> None:
    card = invoke("planted", "scorecard")
    assert card.exit_code == 0
    assert "Planted-problems scorecard" in card.output
    doc = invoke("planted", "doc")
    assert doc.exit_code == 0
    assert doc.output.startswith("# Planted-problems catalogue")


def test_help_lists_the_suite_next_to_exams() -> None:
    out = invoke("--help")
    assert "planted" in out.output


def test_resume_reviews_a_changed_case_again_and_keeps_the_rest() -> None:
    from questionme.config.paths import data_dir
    from questionme.planted.run import load_runs, save_run

    use_mock_model()
    ran = invoke("planted", "run", "--case", "clean-pipeline", "--case", "dcf", "--yes")
    assert ran.exit_code == 0, ran.output
    run = load_runs(data_dir())[0]
    run.case_fingerprints["dcf"] = "0" * 16  # as if dcf's files changed after its review
    save_run(run, data_dir())
    again = invoke("planted", "run", "--resume", run.id, "--yes")
    assert again.exit_code == 0, again.output
    assert "1 case(s) changed since this run reviewed them, so they are reviewed again: dcf" in (
        " ".join(again.output.split())
    )
    assert "Blind review of 1 case(s)" in again.output
    after = load_runs(data_dir())[0]
    assert sorted(c.case_id for c in after.cases) == ["clean-pipeline", "dcf"]
    assert after.changed_cases() == []
    assert all(c.questionme_version for c in after.cases)


def test_resume_reviews_a_failed_case_again_and_counts_what_it_cost() -> None:
    from decimal import Decimal

    from questionme.config.paths import data_dir
    from questionme.planted.run import CaseRun, load_runs, save_run

    use_mock_model()
    ran = invoke("planted", "run", "--case", "clean-pipeline", "--case", "dcf", "--yes")
    assert ran.exit_code == 0, ran.output
    run = load_runs(data_dir())[0]
    # As if dcf's review had broken off with an error after spending 36 cents.
    run.cases = [c for c in run.cases if c.case_id != "dcf"] + [
        CaseRun(case_id="dcf", status="failed", error="boom", cost_usd=Decimal("0.36"))
    ]
    before = run.cost_usd
    save_run(run, data_dir())
    again = invoke("planted", "run", "--resume", run.id, "--yes")
    assert again.exit_code == 0, again.output
    assert "1 case(s) failed with an error last time, so they are reviewed again: dcf" in (
        " ".join(again.output.split())
    )
    after = load_runs(data_dir())[0]
    assert after.failed_ids == []
    assert after.redone_cost_usd == Decimal("0.36")
    assert after.cost_usd >= before


def test_resume_again_reviews_a_named_case_again() -> None:
    from questionme.config.paths import data_dir
    from questionme.planted.run import load_runs

    use_mock_model()
    ran = invoke("planted", "run", "--case", "clean-pipeline", "--case", "dcf", "--yes")
    assert ran.exit_code == 0, ran.output
    run = load_runs(data_dir())[0]
    first = run.cost_usd
    unknown = invoke("planted", "run", "--resume", run.id, "--again", "nope", "--yes")
    assert unknown.exit_code == 2
    again = invoke("planted", "run", "--resume", run.id, "--again", "dcf", "--yes")
    assert again.exit_code == 0, again.output
    assert "1 case(s) you named are reviewed again: dcf" in " ".join(again.output.split())
    after = load_runs(data_dir())[0]
    assert sorted(c.case_id for c in after.cases) == ["clean-pipeline", "dcf"]
    assert after.cost_usd >= first
