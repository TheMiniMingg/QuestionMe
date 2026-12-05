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
    }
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
    assert set(data["exams"]) == {"questions_to_take", "packs_to_take", "estimated_usd"}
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
