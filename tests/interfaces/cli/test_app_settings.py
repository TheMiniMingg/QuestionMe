"""``questionme app-settings`` / ``app-set``: every setting is in the Mac app's one Settings
page, and a change made there reaches what QuestionMe does."""

from __future__ import annotations

import json
import types
import typing
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel
from typer.testing import CliRunner

from questionme.brokers.settings import CheckSettings, PlanSourceConfig, TradeSourceConfig
from questionme.config.settings import Settings, load_settings
from questionme.connectors.mcp_client import McpServerConfig
from questionme.connectors.registry import ConnectorSettings
from questionme.interfaces.cli.app import build_app
from questionme.interfaces.cli.commands import app_settings
from questionme.schedule import delivery
from questionme.schedule.settings import ScheduleSettings, load_schedule_settings

runner = CliRunner()


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


def report() -> dict[str, Any]:
    out = cli("app-settings")
    assert out.exit_code == 0, out.output
    return json.loads(out.output)


def items() -> dict[str, dict[str, Any]]:
    return {i["key"]: i for g in report()["groups"] for i in g["items"]}


def setting(key: str, value: str) -> dict[str, Any]:
    out = cli("app-set", key, value)
    data = json.loads(out.output)
    assert (out.exit_code == 0) == data.get("saved", False), out.output
    return data


# --------------------------------------------------------------------------------------
# Every setting is there
# --------------------------------------------------------------------------------------

#: Plain-data fields of Settings and the models that check them.
_PLAIN = {
    "connectors": ConnectorSettings,
    "trades": None,  # TradeSettings: its fields are walked below
}


def _leaves(model: type[BaseModel], prefix: str) -> set[str]:
    out: set[str] = set()
    for name, info in model.model_fields.items():
        path = f"{prefix}.{name}"
        inner = _model_in(info.annotation)
        if inner is not None:
            out |= _leaves(inner, path)
        else:
            out.add(path)
    return out


def _model_in(annotation: Any) -> type[BaseModel] | None:
    """The model a field holds (itself, in a list, as dict values, or optional)."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return annotation
    origin = typing.get_origin(annotation)
    if origin in (list, dict, typing.Union, types.UnionType):
        for arg in typing.get_args(annotation):
            found = _model_in(arg)
            if found is not None:
                return found
    return None


def every_setting() -> set[str]:
    from questionme.brokers.settings import TradeSettings

    found = _leaves(Settings, "settings") | _leaves(ScheduleSettings, "schedule")
    found -= {"settings.connectors", "settings.trades"}
    found |= _leaves(ConnectorSettings, "settings.connectors")
    found |= _leaves(TradeSettings, "settings.trades")
    return found


def covered() -> set[str]:
    out: set[str] = set()
    for group in app_settings.catalog():
        for item in group.items:
            path = ".".join(p for p in item.path if p != "{provider}")
            where = "schedule" if item.where == "schedule" else "settings"
            if item.key.startswith("jobs."):
                path, where = "enabled", "schedule"
            out.add(f"{where}.{path}")
            out |= {f"{where}.{path}.{f.key}" for f in item.fields}
    return out | set(app_settings.COVERED_BY_APP)


def test_every_field_of_both_settings_files_is_in_the_app() -> None:
    missing = sorted(
        leaf
        for leaf in every_setting()
        if not any(leaf == c or leaf.startswith(c + ".") for c in covered())
    )
    assert not missing, "add these to app_settings.catalog or COVERED_BY_APP:\n" + "\n".join(
        missing
    )
    # The records list every field of their models, except what QuestionMe keeps itself.
    for model, key in (
        (McpServerConfig, "connectors.mcp_servers"),
        (TradeSourceConfig, "trades.sources"),
        (PlanSourceConfig, "trades.plans"),
    ):
        item = app_settings.find(key)
        fields = {f.key for f in item.fields} | {"consented_at"}
        assert set(model.model_fields) <= fields, (key, set(model.model_fields) - fields)
    assert {f"trades.checks.{n}" for n in CheckSettings.model_fields} <= set(items())


def test_every_kind_in_the_report_is_one_the_app_knows() -> None:
    for group in report()["groups"]:
        assert group["title"]
        for item in group["items"]:
            assert item["kind"] in app_settings.KINDS, item
            assert item["label"], item
            for f in item.get("fields", []):
                assert f["kind"] in app_settings.KINDS, f


def test_the_public_report_never_names_mingstreet() -> None:
    text = json.dumps(report()).lower()
    for word in ("mingstreet", "top pick", "top_pick", "decision_sweep", "sweep."):
        assert word not in text, word


def test_where_mingstreet_is_offered_its_settings_join(monkeypatch) -> None:
    monkeypatch.setattr(app_settings, "_offered", lambda base: True)
    keys = set(items())
    assert {"top_picks.times", "sweep.sources", "postmortem.engine_loss_pct"} <= keys
    assert setting("top_picks.wait_minutes", "90")["saved"]
    assert load_schedule_settings().top_picks.wait_minutes == 90


def test_private_settings_cannot_be_set_where_mingstreet_is_not_offered() -> None:
    assert "error" in setting("top_picks.wait_minutes", "90")


def test_labels_follow_the_language() -> None:
    assert cli("settings", "set", "language", "zh-CN").exit_code == 0
    titles = [g["title"] for g in report()["groups"]]
    assert "通知" in titles
    assert all(not t.isascii() for t in titles), titles


# --------------------------------------------------------------------------------------
# Changing them
# --------------------------------------------------------------------------------------


def test_switches_times_and_numbers_are_saved() -> None:
    setting("notifications.desktop", "off")
    setting("notifications.quiet_start", "21:30")
    setting("notifications.quiet_end", "7")
    setting("digest.at", "9:05")
    setting("digest.max_questions", "3")
    setting("review.preview", "off")
    setting("backup.every_hours", "6")
    sched = load_schedule_settings()
    assert sched.notifications.desktop is False
    assert (sched.notifications.quiet_start, sched.notifications.quiet_end) == ("21:30", "07:00")
    assert (sched.digest.at, sched.digest.max_questions) == ("09:05", 3)
    s = load_settings()
    assert s.review.preview is False
    assert s.backup.every_hours == 6
    shown = items()
    assert shown["notifications.desktop"]["value"] is False
    assert shown["digest.at"]["value"] == "09:05"


def test_empty_quiet_hours_mean_none() -> None:
    setting("notifications.quiet_start", "")
    setting("notifications.quiet_end", "")
    n = load_schedule_settings().notifications
    assert n.quiet_start is None
    assert n.quiet_end is None
    assert not delivery.in_quiet_hours(n, datetime(2026, 12, 5, 3, 0).astimezone())


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("digest.max_questions", "11"),
        ("digest.at", "25:00"),
        ("notifications.desktop", "maybe"),
        ("review.skip_domains", '["nope"]'),
        ("priorities", '[{"name": ""}]'),
        ("step_models", '{"review": "no-slash"}'),
        ("nope", "1"),
        ("trades.enabled", "on"),  # no source yet
        ("sec_edgar", "jane@example.com"),
    ],
)
def test_a_bad_value_is_refused_and_nothing_changes(key: str, value: str) -> None:
    before = (load_settings().model_dump(), load_schedule_settings().model_dump())
    out = setting(key, value)
    assert out["error"], out
    assert len(out["error"]) < 300
    assert (load_settings().model_dump(), load_schedule_settings().model_dump()) == before


def test_lists_choices_records_and_maps() -> None:
    setting("review.skip_domains", '["valuation", "derivatives"]')
    setting("review.skip_paths", '["node_modules/*", "*.ipynb"]')
    setting("packs.off", '["backtesting"]')
    setting(
        "priorities",
        '[{"name": "Data", "keywords": ["data feed"], "domains": ["data_engineering"],'
        ' "min_severity": "medium"}]',
    )
    setting("step_models", '{"review:ask": "anthropic/claude-sonnet-5-5", "review": ""}')
    setting("source_policies", '{"file": "local_only"}')
    setting("free_data.disabled", '["bea"]')
    setting("sec_edgar", "Jane Doe jane@example.com")
    setting("extra_closures", '["2026-12-24"]')
    s = load_settings()
    assert [d.value for d in s.review.skip_domains] == ["valuation", "derivatives"]
    assert s.review.skip_paths == ["node_modules/*", "*.ipynb"]
    assert s.packs.off == ["backtesting"]
    assert s.priorities[0].name == "Data"
    assert s.priorities[0].min_severity.value == "medium"
    assert {k: v.model for k, v in s.step_models.items()} == {"review:ask": "claude-sonnet-5-5"}
    assert s.source_policies == {"file": "local_only"}
    assert s.free_data.disabled == ["bea"]
    assert s.sec_edgar is not None
    assert s.sec_edgar.email == "jane@example.com"
    assert str(load_schedule_settings().extra_closures[0]) == "2026-12-24"
    shown = items()
    assert shown["step_models"]["value"] == {"review:ask": "anthropic/claude-sonnet-5-5"}
    assert shown["sec_edgar"]["value"] == "Jane Doe jane@example.com"
    setting("sec_edgar", "")
    assert load_settings().sec_edgar is None


def test_one_job_can_be_switched_off() -> None:
    setting("jobs.learning_report", "off")
    assert load_schedule_settings().enabled == {"learning_report": False}
    assert items()["jobs.learning_report"]["value"] is False
    assert items()["jobs.change_triggers"]["value"] is True


def test_mcp_servers_keep_their_environment_as_name_value_lines() -> None:
    record = {
        "name": "mydata",
        "transport": "stdio",
        "command": "/usr/local/bin/mydata",
        "env_secrets": ["API_KEY=MYDATA_KEY"],
        "allowed_tools": ["get_series"],
    }
    setting("connectors.mcp_servers", json.dumps([record]))
    server = load_settings().connector_settings().mcp_servers[0]
    assert server.env_secrets == {"API_KEY": "MYDATA_KEY"}
    shown = items()["connectors.mcp_servers"]["value"][0]
    assert shown["env_secrets"] == ["API_KEY=MYDATA_KEY"]
    assert "error" in setting(
        "connectors.mcp_servers", json.dumps([{**record, "env_secrets": ["no equals"]}])
    )


def test_a_trade_source_added_in_the_app_is_agreed_to_and_kept(tmp_path: Path) -> None:
    exports = tmp_path / "exports"
    exports.mkdir()
    source = {"name": "csvs", "kind": "file", "enabled": True, "path": str(exports)}
    setting("trades.sources", json.dumps([source]))
    setting("trades.enabled", "on")
    trade = load_settings().trade_settings()
    assert trade.enabled
    assert trade.sources[0].consented_at is not None
    agreed = trade.sources[0].consented_at
    # Saving it again (an edit) keeps when it was agreed to.
    shown = items()["trades.sources"]["value"]
    shown[0]["account"] = "Main"
    setting("trades.sources", json.dumps(shown))
    again = load_settings().trade_settings().sources[0]
    assert (again.account, again.consented_at) == ("Main", agreed)
    setting("trades.enabled", "off")
    assert load_settings().trade_settings().enabled is False
    setting("trades.sources", "[]")
    assert load_settings().trade_settings().sources == []


def test_a_webull_source_added_in_the_app_gets_webulls_key_names_and_a_sign_in(
    ring, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("WEBULL_APP_KEY", raising=False)
    monkeypatch.delenv("WEBULL_APP_SECRET", raising=False)

    def actions() -> list[str]:
        (group,) = [g for g in report()["groups"] if g["id"] == "trades"]
        return [a["id"] for a in group["actions"]]

    assert "trades-webull-signin" not in actions()  # no Webull source: no sign-in button
    # The Kind and a name are all the app asks for; the key names are Webull's own.
    setting("trades.sources", json.dumps([{"name": "webull", "kind": "webull_mcp"}]))
    (source,) = load_settings().trade_settings().sources
    assert (source.key_secret, source.secret_secret) == ("WEBULL_APP_KEY", "WEBULL_APP_SECRET")
    assert source.consented_at is not None
    # Its key and secret are asked for right there, under Trade reading (once each, so the
    # app's form never has two rows with one id), and stored in the keychain.
    groups = {g["id"]: g for g in report()["groups"]}
    trade_items = {i["key"]: i for i in groups["trades"]["items"]}
    assert trade_items["secret.WEBULL_APP_KEY"]["label"] == "Webull app key"
    assert trade_items["secret.WEBULL_APP_SECRET"]["label"] == "Webull app secret"
    assert trade_items["secret.WEBULL_APP_KEY"]["kind"] == "secret"
    assert "kept in your keychain as WEBULL_APP_KEY" in trade_items["secret.WEBULL_APP_KEY"]["help"]
    every = [i["key"] for g in report()["groups"] for i in g["items"]]
    assert every.count("secret.WEBULL_APP_KEY") == 1
    assert len(every) == len(set(every))
    stored = runner.invoke(
        build_app(plugins=False), ["app-secret", "WEBULL_APP_KEY"], input="NEWKEY123456\n"
    )
    assert json.loads(stored.output) == {"key": "secret.WEBULL_APP_KEY", "saved": True}, (
        stored.output
    )
    assert ring.data[("questionme", "WEBULL_APP_KEY")] == "NEWKEY123456"
    assert "NEWKEY123456" not in json.dumps(report())  # never shown again
    (signin,) = [
        a for g in report()["groups"] for a in g["actions"] if a["id"] == "trades-webull-signin"
    ]
    assert signin["args"] == ["trades", "webull-signin"]
    assert "Webull app" in signin["help"]
    # Paper trading keys: a switch on the source, read in Webull's test environment.
    fields = {f["key"]: f for f in trade_items["trades.sources"]["fields"]}
    assert fields["webull_paper"]["label"] == "Paper trading keys (Webull)"
    # A source added in the app starts live, as `trades enable` does (the app's Add sheet
    # turns an on/off field on unless the field says what it starts with).
    assert fields["webull_paper"]["value"] is False
    assert "value" not in fields["enabled"]
    setting(
        "trades.sources",
        json.dumps([{"name": "webull", "kind": "webull_mcp", "webull_paper": True}]),
    )
    assert load_settings().trade_settings().sources[0].webull_paper
    # Names you chose are kept.
    setting(
        "trades.sources",
        json.dumps([{"name": "webull", "kind": "webull_mcp", "key_secret": "MY_WB_KEY"}]),
    )
    (source,) = load_settings().trade_settings().sources
    assert (source.key_secret, source.secret_secret) == ("MY_WB_KEY", "WEBULL_APP_SECRET")


def test_the_model_connection_follows_the_model_in_use() -> None:
    assert "provider.max_retries" not in items()  # no model yet
    out = cli(
        "setup", "--yes", "--provider", "mock", "--model", "mock", "--no-claude",
        "--no-schedule", "--no-exams", "--no-mingstreet", "--no-check",
    )  # fmt: skip
    assert out.exit_code == 0, out.output
    setting("provider.max_retries", "4")
    assert load_settings().providers[load_settings().default_model.provider].max_retries == 4  # type: ignore[union-attr]
    assert items()["provider.max_retries"]["value"] == 4


def test_the_claude_hook_switch_adds_and_removes_the_hook(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    (tmp_path / "claude").mkdir()
    setting("claude_hook.enabled", "on")
    hooks = json.loads((tmp_path / "claude" / "settings.json").read_text())
    assert "questionme" in json.dumps(hooks)
    assert load_settings().claude_hook.enabled
    setting("claude_hook.enabled", "off")
    assert "questionme" not in (tmp_path / "claude" / "settings.json").read_text()
    assert not load_settings().claude_hook.enabled


# --------------------------------------------------------------------------------------
# Notifications follow the switch
# --------------------------------------------------------------------------------------


def test_notifications_off_in_the_app_means_nothing_reaches_the_desktop(monkeypatch) -> None:
    monkeypatch.delenv("QUESTIONME_NO_DESKTOP", raising=False)
    monkeypatch.setattr(delivery.sys, "platform", "darwin")
    setting("notifications.desktop", "on")
    assert isinstance(
        delivery.default_notifier(load_schedule_settings().notifications), delivery.MacNotifier
    )
    setting("notifications.desktop", "off")
    assert isinstance(
        delivery.default_notifier(load_schedule_settings().notifications), delivery.NullNotifier
    )


def test_quiet_hours_set_in_the_app_hold_notifications() -> None:
    setting("notifications.quiet_start", "22:00")
    setting("notifications.quiet_end", "07:00")
    n = load_schedule_settings().notifications
    late = datetime(2026, 12, 5, 23, 30).astimezone()
    noon = datetime(2026, 12, 5, 12, 0).astimezone()
    assert delivery.in_quiet_hours(n, late)
    assert not delivery.in_quiet_hours(n, noon)


def test_the_test_notification_says_when_notifications_are_off(monkeypatch) -> None:
    setting("notifications.desktop", "off")
    out = cli("app-notify-test")
    assert out.exit_code == 0
    assert json.loads(out.output) == {"sent": False, "why": "off"}


def test_the_test_notification_goes_the_way_background_work_sends(monkeypatch) -> None:
    sent: list[tuple[str, str]] = []

    class Fake:
        name = "desktop"
        terminal_notifier = ""

        def send(self, title: str, message: str, **_: Any) -> None:
            sent.append((title, message))

    monkeypatch.setattr(delivery, "default_notifier", lambda settings: Fake())
    out = cli("app-notify-test")
    assert out.exit_code == 0, out.output
    assert json.loads(out.output) == {"sent": True, "via": "osascript"}
    assert sent
    assert sent[0][0] == "QuestionMe"


# --------------------------------------------------------------------------------------
# Keys and tokens
# --------------------------------------------------------------------------------------


@pytest.fixture
def ring(monkeypatch: pytest.MonkeyPatch):
    from questionme.config.secrets import SecretStore

    from fakes import MemoryKeyring

    memory = MemoryKeyring()
    for name in ("GITHUB_TOKEN", "QUESTIONME_GITHUB_TOKEN", "FRED_API_KEY", "MY_MCP_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(
        app_settings,
        "_secret_store",
        lambda: SecretStore(keyring_backend=memory, use_keyring=True),
    )
    return memory


def test_keys_lists_data_keys_and_the_ones_your_settings_name(ring) -> None:
    s = load_settings()
    s.connectors = {
        "mcp_servers": [
            {
                "name": "files",
                "transport": "stdio",
                "command": "srv",
                "env_secrets": {"API_KEY": "MY_MCP_KEY"},
            }
        ]
    }
    from questionme.config.settings import save_settings

    save_settings(s)
    group = next(g for g in report()["groups"] if g["id"] == "keys")
    keys = [i["key"] for i in group["items"]]
    assert keys[:6] == [
        "secret.fred_api_key",
        "secret.bls_api_key",
        "secret.bea_api_key",
        "secret.finra_client_id",
        "secret.finra_client_secret",
        "secret.github_token",
    ]
    assert "secret.MY_MCP_KEY" in keys
    # Never the model's key or a sign-in: those have their own places.
    assert not any("anthropic" in k or "mingstreet" in k for k in keys)
    mine = next(i for i in group["items"] if i["key"] == "secret.MY_MCP_KEY")
    assert mine["value"] == {"stored": False, "source": None, "env_var": None}
    assert "files" in mine["help"]


def test_a_key_goes_in_on_standard_input_and_out_with_an_empty_one(ring) -> None:
    out = runner.invoke(build_app(plugins=False), ["app-secret", "fred_api_key"], input="abc123\n")
    assert out.exit_code == 0, out.output
    assert json.loads(out.output) == {"key": "secret.fred_api_key", "saved": True}
    assert ring.data[("questionme", "fred_api_key")] == "abc123"
    assert items()["secret.fred_api_key"]["value"] == {
        "stored": True,
        "source": "keychain",
        "env_var": None,
    }
    assert "abc123" not in json.dumps(report())  # never shown again
    out = runner.invoke(build_app(plugins=False), ["app-secret", "fred_api_key"], input="")
    assert json.loads(out.output) == {"key": "secret.fred_api_key", "deleted": True}
    assert ("questionme", "fred_api_key") not in ring.data


def test_keys_are_never_arguments_and_only_listed_ones_are_written(ring) -> None:
    data = cli("app-set", "secret.fred_api_key", "abc123")
    assert data.exit_code == 2
    assert "standard input" in json.loads(data.output)["error"]
    for name in ("anthropic_api_key", "mingstreet_token", "anything"):
        out = runner.invoke(build_app(plugins=False), ["app-secret", name], input="x\n")
        assert out.exit_code == 2, name
    assert ring.data == {}


def test_a_negative_value_after_double_dash_is_a_value() -> None:
    """The app passes `--` first, so -30 is not read as an option."""
    out = cli("app-set", "--", "postmortem.log_problem_loss_pct", "-30")
    assert out.exit_code == 0, out.output
    assert json.loads(out.output)["saved"] is True
    items = {
        i["key"]: i["value"]
        for g in json.loads(cli("app-settings").output)["groups"]
        for i in g["items"]
    }
    assert items["postmortem.log_problem_loss_pct"] == -30
