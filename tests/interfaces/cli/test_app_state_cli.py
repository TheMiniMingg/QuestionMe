"""``questionme app-state``: the JSON report the Mac app reads (``macos/``)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from questionme.config.settings import (
    ModelChoice,
    PriceOverride,
    ProviderConfig,
    ProviderKind,
    Settings,
    load_settings,
    save_settings,
)
from questionme.interfaces.cli.app import build_app

runner = CliRunner()


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


def state(*args: str) -> dict:
    out = cli("app-state", *args)
    assert out.exit_code == 0, out.output
    return json.loads(out.output)


def test_a_new_computer_reports_not_configured_with_the_default_limits() -> None:
    data = state()
    assert data["schema"] == 1
    assert data["configured"] is False
    assert data["model"] is None
    assert data["language"] == "en"
    assert data["waiting"] == {"open_questions": 0, "proposals": 0}
    assert data["pause"] == {"paused": False, "until": None}
    assert data["spend"] == {
        "month_usd": "0.00",
        "limits": {
            "monthly": "50.00",
            "review": "2.00",
            "call": "2.00",
            "scheduled-review": "1.00",
            "reviews-per-day": 20,
        },
        "by_kind": {
            "exams": {"usd": "0.00", "calls": 0},
            "reviews": {"usd": "0.00", "calls": 0},
            "other": {"usd": "0.00", "calls": 0},
        },
    }
    assert data["targets"] == []
    assert data["activity"] == {
        "reviews_running": [],
        "reviews_queued": 0,
        "failed_runs": 0,
        "missed_runs": 0,
        "failed_reviews": 0,
    }
    assert data["background"]["installed"] is False
    assert data["background"]["late"] is True  # never ran
    assert data["display"]["font-size"] == 15
    assert "providers" not in data  # only with --full


def test_limits_and_the_pause_follow_the_ordinary_commands() -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    assert cli("caps", "set", "monthly", "none").exit_code == 0
    assert cli("caps", "set", "review", "0.5").exit_code == 0
    assert cli("caps", "set", "reviews-per-day", "3").exit_code == 0
    assert cli("pause", "--days", "2").exit_code == 0
    data = state()
    assert data["configured"] is True
    assert data["model"] == {"provider": "mock", "model": "mock"}
    assert data["spend"]["limits"]["monthly"] is None
    assert data["spend"]["limits"]["review"] == "0.50"
    assert data["spend"]["limits"]["reviews-per-day"] == 3
    assert data["pause"]["paused"] is True
    assert data["pause"]["until"] is not None
    assert cli("resume").exit_code == 0
    assert state()["pause"] == {"paused": False, "until": None}


def test_full_report_lists_providers_but_never_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    key = "sk-ant-test-0123456789abcdef0123456789"
    monkeypatch.setenv("ANTHROPIC_API_KEY", key)
    save_settings(
        Settings(default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-x"))
    )
    out = cli("app-state", "--full")
    assert out.exit_code == 0, out.output
    assert key not in out.output
    data = json.loads(out.output)
    assert [p["id"] for p in data["providers"]] == ["anthropic", "openai", "openai_compatible"]
    assert data["model"]["key"] == {
        "needed": True,
        "stored": True,
        "source": "env",
        "env_var": "ANTHROPIC_API_KEY",
        "in_keychain": False,
    }
    assert data["model"]["price_known"] is False  # claude-x has no price
    assert data["scheduler"]["installed"] is False
    assert data["claude"]["code_installed"] is False  # tests never find a real `claude`
    assert data["mingstreet"] == {"offered": False, "connected": False, "signed_in": None}
    assert data["step_models"] == []
    assert set(data["exams"]) == {
        "questions_to_take",
        "packs_to_take",
        "estimated_usd",
        "topics_on",
        "topics_total",
    }
    # Check finding H1: no exam passed yet, so a review could question no topic; the app
    # warns before one is started.
    assert data["exams"]["topics_on"] == 0
    assert data["exams"]["topics_total"] >= 29
    assert data["exams_running"] is False


def test_exam_estimate_uses_the_models_price(tmp_path: Path) -> None:
    from decimal import Decimal

    from questionme.exams.cost import exam_estimate
    from questionme.interfaces.cli.commands.app_state import _exam_estimate

    settings = Settings(
        default_model=ModelChoice(provider=ProviderKind.OPENAI_COMPATIBLE, model="cheap"),
        providers={
            ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(base_url="https://api.example.com/v1")
        },
        prices=[
            PriceOverride(
                provider=ProviderKind.OPENAI_COMPATIBLE,
                model="cheap",
                input_per_mtok=Decimal(4),
                output_per_mtok=Decimal(20),
            )
        ],
    )
    # 920 tokens in and 2,700 out per question (measured on Opus 5.5, $24.85 for all 435):
    # $0.00368 + $0.054 a question.
    choice = settings.default_model
    assert exam_estimate(settings, [(choice, 435)]) == Decimal("25.0908")
    assert exam_estimate(settings, [(choice, 0)]) == 0
    # Nothing taken yet in this data folder: every exam, 435 questions.
    assert _exam_estimate(settings, tmp_path) == "25.09"
    unpriced = settings.model_copy(update={"prices": []})
    assert exam_estimate(unpriced, [(choice, 435)]) is None
    assert _exam_estimate(unpriced, tmp_path) is None


def test_the_report_stays_in_english_when_the_language_is_chinese() -> None:
    assert cli("settings", "set", "language", "zh-CN").exit_code == 0
    assert load_settings().display.language == "zh-CN"
    out = cli("app-state", "--full")
    assert out.exit_code == 0, out.output
    data = json.loads(out.output)
    assert data["language"] == "zh-CN"
    assert not any("一" <= ch <= "鿿" for ch in out.output)


def test_unreadable_settings_still_give_json(isolated_data_dir) -> None:
    isolated_data_dir.mkdir(parents=True, exist_ok=True)
    (isolated_data_dir / "settings.json").write_text("{not json", encoding="utf-8")
    out = cli("app-state")
    assert out.exit_code == 2
    data = json.loads(out.output)
    assert data["schema"] == 1
    assert data["version"]
    assert data["error"]


def test_it_is_hidden_from_help() -> None:
    assert "app-state" not in cli("--help").output


def test_waiting_counts_open_questions() -> None:
    from questionme.store import Store

    import factories

    with Store.open() as store:
        t = store.targets.add(factories.target())
        h = store.hypotheses.add(factories.hypothesis(t))
        store.questions.add(factories.question(t, hypothesis_id=h.id))
    assert state()["waiting"]["open_questions"] == 1


def test_a_failure_while_reading_still_gives_json_with_the_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Without the version the app would take QuestionMe for one from before the app and
    # install over it.
    from questionme import __version__
    from questionme.interfaces.cli.commands import app_state

    def broken(*args: object, **kwargs: object) -> dict:
        raise OSError("database is locked")

    monkeypatch.setattr(app_state, "collect", broken)
    out = cli("app-state")
    assert out.exit_code == 2
    data = json.loads(out.output)
    assert data == {"schema": 1, "version": __version__, "error": "OSError: database is locked"}


def test_sign_in_needs_mingstreet_connected_first() -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    out = cli("app-sign-in")
    assert out.exit_code == 2
    assert "questionme setup --mingstreet-url" in out.output
    assert "app-sign-in" not in cli("--help").output


def test_sign_in_opens_the_browser_then_checks_the_connection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from questionme.connectors import oauth
    from questionme.onboarding import mingstreet as ms

    base = Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    save_settings(ms.with_mingstreet(base, "https://mcp.example.test/mcp"))
    calls: list[str] = []

    async def fake_sign_in(cfg: object, *, open_browser: object, **kwargs: object) -> list[str]:
        calls.append("sign_in")
        return []

    async def fake_check(cfg: object) -> str:
        calls.append("check")
        return "data 2 hours old"

    monkeypatch.setattr(oauth, "sign_in", fake_sign_in)
    monkeypatch.setattr(ms, "check", fake_check)
    out = cli("app-sign-in")
    assert out.exit_code == 0, out.output
    assert calls == ["sign_in", "check"]
    assert "Mingstreet: connected (data 2 hours old)." in out.output


def test_running_exams_show_in_the_report() -> None:
    from questionme.config.paths import data_dir
    from questionme.exams.running import exams_lock

    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    with exams_lock(data_dir()):
        assert state()["exams_running"] is True  # the short report the menu bar reads
    assert state()["exams_running"] is False


def _cost(purpose: str, usd: str, *, review_id: str | None = None, tokens: int = 100):
    from decimal import Decimal

    from questionme.schemas import CostRecord

    return CostRecord(
        id=CostRecord.make_id(),
        provider="anthropic",
        model="claude-opus-5-5",
        purpose=purpose,
        review_id=review_id,
        input_tokens=tokens,
        output_tokens=tokens * 2,
        cost_usd=Decimal(usd),
    )


def test_spend_is_split_into_exams_reviews_and_the_rest() -> None:
    from questionme.store import Store

    import factories

    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    with Store.open() as store:
        t = store.targets.add(factories.target())
        rv = store.reviews.add(factories.review(t))
        for _ in range(3):
            store.cost_records.add(_cost("exam", "1.50"))
        store.cost_records.add(_cost("exam:derivatives", "0.50"))
        store.cost_records.add(_cost("investigate", "0.25", review_id=rv.id))
        store.cost_records.add(_cost("check", "0.0004"))
    spend = state()["spend"]
    assert spend["month_usd"] == "5.25"
    assert spend["by_kind"] == {
        "exams": {"usd": "5.00", "calls": 4},
        "reviews": {"usd": "0.25", "calls": 1},
        "other": {"usd": "0.0004", "calls": 1},
    }


def test_watched_targets_come_first_with_their_last_review_and_running_reviews(tmp_path) -> None:
    from questionme.review.service import resolve_target
    from questionme.schedule.watch import WatchSettings, watch
    from questionme.schemas import ReviewStatus, utcnow
    from questionme.store import Store

    import factories

    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    with Store.open() as store:
        reviewed = resolve_target(store, str(tmp_path / "a"))
        rv = store.reviews.add(factories.review(reviewed))
        store.reviews.update(
            rv.model_copy(update={"status": ReviewStatus.RUNNING, "started_at": utcnow()})
        )
        watched = resolve_target(store, str(tmp_path / "b"))
        watch(store, watched, WatchSettings(weekly=False, min_hours=12))
        resolve_target(store, str(tmp_path / "never"))  # neither reviewed nor watched
    data = state()
    names = [t["name"] for t in data["targets"]]
    assert names == ["b", "a"]  # a folder is named by its last part, not its locator
    first, second = data["targets"]
    assert first["watch"] == {"changes": True, "weekly": False, "min_hours": 12}
    assert first["last_review"] is None
    assert second["watch"] is None
    assert second["running"] is True
    assert second["last_review"]["status"] == "running"
    running = data["activity"]["reviews_running"]
    assert [r["target"] for r in running] == ["a"]


def test_a_failed_last_review_carries_its_reason_for_the_row(tmp_path) -> None:
    from questionme.review.service import resolve_target
    from questionme.schemas import (
        Finding,
        HypothesisStatus,
        ReviewStatus,
        Severity,
        StopReason,
        utcnow,
    )
    from questionme.store import Store

    import factories

    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    with Store.open() as store:
        failed = resolve_target(store, str(tmp_path / "a"))
        rv = store.reviews.add(factories.review(failed))
        store.reviews.update(
            rv.model_copy(
                update={
                    "status": ReviewStatus.FAILED,
                    "finished_at": utcnow(),
                    "error": "\n  ConnectorError: could not read it: sign in again\nTraceback...",
                }
            )
        )
        done = resolve_target(store, str(tmp_path / "b"))
        rv = store.reviews.add(factories.review(done))
        e = store.evidence.add(factories.evidence(done))
        h = store.hypotheses.add(factories.hypothesis(done))
        fine = store.findings.add(factories.finding(done, h, e.id))  # checked, not a problem
        problems = [
            store.findings.add(
                factories.finding(done, h, e.id).model_copy(
                    update={
                        "id": Finding.make_id(),
                        "outcome": HypothesisStatus.SUPPORTED,
                        "severity": severity,
                    }
                )
            )
            for severity in (Severity.HIGH, Severity.HIGH, Severity.INFO)
        ]
        store.reviews.update(
            rv.model_copy(
                update={
                    "status": ReviewStatus.DONE,
                    "finished_at": utcnow(),
                    "stop_reason": StopReason.NO_MATERIAL_CHANGE,
                    "error": "Incomplete: it could not read the target itself.\nMore.",
                    "finding_ids": [fine.id, *(f.id for f in problems)],
                }
            )
        )
    by_name = {t["name"]: t["last_review"] for t in state()["targets"]}
    assert by_name["a"]["status"] == "failed"
    assert by_name["a"]["error"] == "ConnectorError: could not read it: sign in again"
    assert by_name["a"]["problems"] == 0
    # A finished review's note says what it left undone; the row shows it too (0.4.1: a
    # review that read nothing of its target looked like a clean "done").
    assert by_name["b"]["status"] == "done"
    assert by_name["b"]["error"] == "Incomplete: it could not read the target itself."
    # Two confirmed problems (information only and "checked, fine" do not count): the row
    # says so, though the review asked no question.
    assert by_name["b"]["problems"] == 2
    assert by_name["b"]["questions"] == 0


def test_a_review_left_running_for_hours_is_not_shown_as_at_work() -> None:
    from datetime import timedelta

    from questionme.schemas import ReviewStatus, utcnow
    from questionme.store import Store

    import factories

    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    with Store.open() as store:
        t = store.targets.add(factories.target())
        rv = store.reviews.add(factories.review(t))
        store.reviews.update(
            rv.model_copy(
                update={
                    "status": ReviewStatus.RUNNING,
                    "started_at": utcnow() - timedelta(hours=5),
                }
            )
        )
    data = state()
    assert data["activity"]["reviews_running"] == []
    assert data["targets"][0]["running"] is False


def test_the_schedule_lists_enabled_jobs_and_the_next_check() -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    background = state()["background"]
    names = {j["name"]: j for j in background["jobs"]}
    assert "change_triggers" in names
    assert "morning_digest" in names
    assert "decision_sweep" not in names  # Mingstreet's: only where it is offered
    assert names["trade_check"]["active"] is False  # trade reading is off
    assert background["next"] == min(
        j["next"] for j in background["jobs"] if j["active"] and j["next"]
    )


def test_a_known_models_exam_cost_is_estimated_like_every_other() -> None:
    from questionme.interfaces.cli.commands.app_state import _model_exam_usd

    settings = Settings(
        default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-opus-5-5")
    )
    # $2 in and $10 out per million: 920 in and 2,700 out is about $0.0288 a question.
    assert _model_exam_usd(settings, "anthropic", "claude-sonnet-5-5", 100) == "2.88"
    assert _model_exam_usd(settings, "anthropic", "claude-sonnet-5-5", 0) is None
    assert _model_exam_usd(settings, "anthropic", "no-such-model", 100) is None
    assert _model_exam_usd(settings, "no-such-provider", "x", 100) is None


def test_full_report_lists_known_models_with_price_and_exam_cost() -> None:
    save_settings(
        Settings(
            default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-opus-5-5")
        )
    )
    data = state("--full")
    models = {m["id"]: m for m in data["known_models"]["anthropic"]}
    sonnet = models["claude-sonnet-5-5"]
    assert (sonnet["price_in"], sonnet["price_out"]) == ("2", "10")
    assert sonnet["exam_questions"] > 0
    assert sonnet["exam_usd"] is not None
    assert "gpt-6.2-sol" in {m["id"] for m in data["known_models"]["openai"]}


@pytest.mark.parametrize(
    ("given", "setting", "value"),
    [
        ("owner/repo", "github_repos", "owner/repo"),
        ("https://example.com/docs/page", "web_domains", "example.com"),
    ],
)
def test_app_allow_adds_what_you_picked_to_the_right_list(
    given: str, setting: str, value: str
) -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    out = cli("app-allow", given)
    assert out.exit_code == 0, out.output
    data = json.loads(out.output)
    assert (data["setting"], data["value"], data["added"]) == (setting, value, True)
    connectors = load_settings().connector_settings()
    assert value in getattr(connectors, setting)
    again = json.loads(cli("app-allow", given).output)
    assert again["added"] is False
    assert getattr(load_settings().connector_settings(), setting).count(value) == 1


def test_app_allow_adds_a_folder(tmp_path) -> None:
    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    data = json.loads(cli("app-allow", str(tmp_path)).output)
    assert data["setting"] == "files_roots"
    assert data["locator"] == f"file:{tmp_path}"
    assert str(tmp_path) in load_settings().connector_settings().files_roots


def test_app_allow_refuses_what_no_connector_reads() -> None:
    out = cli("app-allow", "mcp:somewhere/thing")
    assert out.exit_code == 2
    assert json.loads(out.output)["error"]
    assert "app-allow" not in cli("--help").output


def test_the_report_says_when_background_work_was_turned_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no check since, the app's light can tell "starting" from "stuck"."""
    from datetime import datetime

    from questionme.schedule import install

    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    assert state()["background"]["installed_at"] is None
    plist = tmp_path / "app.questionme.scheduler.plist"
    plist.write_text("<plist/>", encoding="utf-8")
    monkeypatch.setattr(install, "installed", lambda **_: plist)
    background = state()["background"]
    assert background["installed"] is True
    when = datetime.fromisoformat(background["installed_at"])
    assert when.utcoffset() is not None
    assert when.microsecond == 0
    assert abs(when.timestamp() - plist.stat().st_mtime) < 1


def test_a_failure_that_later_runs_fixed_no_longer_counts() -> None:
    """One passing network error must not keep the app's light red for a day."""
    from datetime import timedelta

    from questionme.schemas import JobRun, JobRunStatus, ReviewStatus, StopReason, utcnow
    from questionme.store import Store

    import factories

    save_settings(Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")))
    now = utcnow()
    with Store.open() as store:
        for job, slot, status in (
            ("morning_digest", now - timedelta(hours=5), JobRunStatus.FAILED),
            ("morning_digest", now - timedelta(hours=1), JobRunStatus.DONE),
            ("change_triggers", now - timedelta(hours=2), JobRunStatus.FAILED),
        ):
            error = "network" if status == JobRunStatus.FAILED else None
            store.job_runs.add(
                JobRun.for_slot(job, slot, status=status, finished_at=slot, error=error)
            )
        fixed = store.targets.add(factories.target())
        broken = store.targets.add(factories.target("/tmp/other-engine"))
        for target, statuses in ((fixed, ("failed", "done")), (broken, ("failed",))):
            for i, status in enumerate(statuses):
                review = factories.review(target).model_copy(
                    update={
                        "status": ReviewStatus(status),
                        "finished_at": now - timedelta(hours=3 - i),
                        "stop_reason": StopReason.BUDGET,
                    }
                )
                store.reviews.add(review)
    activity = state()["activity"]
    assert activity["failed_runs"] == 1  # change_triggers; the digest ran well since
    assert activity["failed_reviews"] == 1  # the other one; the first was reviewed well since


def test_app_help_lists_what_add_ons_add_to_the_manual(monkeypatch) -> None:
    """The Mac app carries the manual itself and asks the command only for add-ons' sections."""
    from questionme import help as manual_text

    out = cli("app-help")
    assert out.exit_code == 0, out.output
    data = json.loads(out.output)
    assert data == {"schema": 1, "addons": {"en": "", "zh-CN": ""}}

    monkeypatch.setattr(
        manual_text,
        "addon_markdown",
        lambda lang: "## Extra {#extra}\n\n" + ("多" if lang == "zh-CN" else "More"),
    )
    data = json.loads(cli("app-help").output)
    assert data["addons"]["zh-CN"].endswith("多")
    assert data["addons"]["en"].endswith("More")
