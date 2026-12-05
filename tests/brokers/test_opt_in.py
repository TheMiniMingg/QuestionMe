"""Off until the user turns it on: nothing broker-related runs, reads or connects before that.

Also the whole path once it is on: enable with consent, sync, check, the scheduled job,
doctor, disable and forget, through the service and through the CLI.
"""

from __future__ import annotations

import asyncio
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

import questionme.brokers.importers as importers
from broker_fakes import FIXTURES, et
from questionme.brokers import service
from questionme.brokers.job import TRADE_CHECK
from questionme.brokers.settings import (
    PlanSourceConfig,
    TradeSettings,
    TradeSourceConfig,
    consent_text,
)
from questionme.brokers.store import TradeStore, trades_dir
from questionme.config.paths import data_dir
from questionme.config.settings import Settings, load_settings
from questionme.interfaces.cli.app import build_app
from questionme.onboarding import doctor
from questionme.schedule.runner import run_now
from questionme.schedule.settings import ScheduleSettings
from questionme.schemas import DeliveryKind, JobRunStatus, utcnow
from questionme.store import Store

NOW = et(4, 12, 50)
runner = CliRunner()
app = build_app()


@pytest.fixture(autouse=True)
def no_broker_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "WEBULL_APP_KEY",
        "WEBULL_APP_SECRET",
        "APCA_API_KEY_ID",
        "APCA_API_SECRET_KEY",
        "IBKR_FLEX_TOKEN",
    ):
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def tripwires(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Records (and refuses) any broker file read or network request."""
    hits: list[str] = []

    def no_import(*args: Any, **kwargs: Any) -> Any:
        hits.append("import")
        raise AssertionError("a broker file was read")

    def no_network(self: Any, request: httpx.Request, **kwargs: Any) -> Any:
        hits.append(f"http {request.url}")
        raise AssertionError("a broker was contacted")

    monkeypatch.setattr(importers, "import_bytes", no_import)
    monkeypatch.setattr(importers, "import_file", no_import)
    monkeypatch.setattr(service, "import_bytes", no_import, raising=False)
    monkeypatch.setattr(service, "import_file", no_import, raising=False)
    monkeypatch.setattr(httpx.Client, "send", no_network)
    monkeypatch.setattr(httpx.AsyncClient, "send", no_network)
    return hits


def _exports(tmp_path: Path) -> Path:
    folder = tmp_path / "exports"
    folder.mkdir()
    shutil.copy(FIXTURES / "webull_orders.csv", folder / "webull_orders.csv")
    return folder


def _file_source(path: Path, name: str = "webull") -> TradeSourceConfig:
    return TradeSourceConfig(name=name, kind="file", path=path, consented_at=utcnow())


def _enable_with_plans(tmp_path: Path) -> None:
    service.enable_source(_file_source(_exports(tmp_path)), agreed=True)
    trade = service.load_trade_settings()
    plans = PlanSourceConfig(name="myplans", kind="file", path=FIXTURES / "plans.toml")
    service.save_trade_settings(trade.model_copy(update={"plans": [plans]}))


def _run_job(store: Store, now: datetime = NOW):  # type: ignore[no-untyped-def]
    return run_now(
        store, TRADE_CHECK.name, now=now, jobs=[TRADE_CHECK], settings=ScheduleSettings()
    )


# -- off by default ----------------------------------------------------------------------


def test_trade_reading_is_off_by_default() -> None:
    trade = Settings().trade_settings()
    assert trade.enabled is False
    assert trade.sources == []
    assert trade.active_sources() == []
    assert TradeSettings().model_dump()["enabled"] is False


def test_sources_listed_while_off_are_not_active(tmp_path: Path) -> None:
    trade = TradeSettings(enabled=False, sources=[_file_source(tmp_path)])
    assert trade.active_sources() == []
    assert trade.active_plans() == []


def test_nothing_runs_while_off(tmp_path: Path, tripwires: list[str]) -> None:
    assert asyncio.run(service.sync()) == []
    with pytest.raises(service.TradesDisabledError):
        asyncio.run(service.sync(only="webull"))
    with Store.open() as store, pytest.raises(service.TradesDisabledError):
        asyncio.run(service.check(store))
    with pytest.raises(service.TradesDisabledError):
        service.import_into("webull", FIXTURES / "webull_orders.csv")
    assert tripwires == []
    assert not trades_dir().exists()


def test_the_scheduled_job_is_skipped_and_touches_nothing(tripwires: list[str]) -> None:
    with Store.open() as store:
        run = _run_job(store)
        assert run.status is JobRunStatus.SKIPPED
        assert "off" in (run.summary or "")
        assert store.deliveries.find() == []
    assert tripwires == []
    assert not trades_dir().exists()


def test_after_disable_the_job_is_skipped_again(tmp_path: Path, tripwires: list[str]) -> None:
    service.enable_source(_file_source(_exports(tmp_path)), agreed=True)
    service.disable()
    with Store.open() as store:
        assert _run_job(store).status is JobRunStatus.SKIPPED
    assert tripwires == []


def test_turning_a_source_on_needs_agreement() -> None:
    with pytest.raises(service.TradesDisabledError):
        service.enable_source(_file_source(FIXTURES), agreed=False)
    assert service.load_trade_settings().enabled is False


@pytest.mark.parametrize("kind", ["file", "webull_mcp", "alpaca_api", "ibkr_flex"])
def test_the_consent_text_says_what_is_read_and_that_no_order_is_placed(kind: str) -> None:
    text = consent_text(kind, path="/x")
    assert text.startswith("Allow QuestionMe to read")
    assert "never places, changes or cancels an order" in text
    assert "questionme trades disable" in text
    assert "questionme trades forget" in text


def test_doctor_shows_whether_trade_reading_is_on(tmp_path: Path) -> None:
    def line() -> doctor.Check:
        (check,) = [c for c in doctor.run_checks(doctor.Context()) if c.name == "Trade reading"]
        return check

    assert line().state == "off"
    service.enable_source(_file_source(_exports(tmp_path)), agreed=True)
    assert line().state == "ok"
    assert "webull (file)" in line().detail
    service.disable("webull")
    assert line().state == "warn"


def test_doctor_names_a_plan_source_whose_package_is_not_installed(tmp_path: Path) -> None:
    from questionme.brokers.settings import PlanSourceConfig

    service.enable_source(_file_source(_exports(tmp_path)), agreed=True)
    trade = service.load_trade_settings()
    missing = PlanSourceConfig(name="research", kind="zz-not-installed")
    service.save_trade_settings(trade.model_copy(update={"plans": [missing]}))
    (check,) = [c for c in doctor.run_checks(doctor.Context()) if c.name == "Trade reading"]
    assert check.state == "warn"
    assert "research (zz-not-installed) is not installed" in check.detail


# -- once it is on -----------------------------------------------------------------------


def test_sync_reads_new_files_once(tmp_path: Path) -> None:
    service.enable_source(_file_source(_exports(tmp_path)), agreed=True)
    (first,) = asyncio.run(service.sync())
    assert (first.added, first.files, first.error) == (3, 1, None)
    (second,) = asyncio.run(service.sync())
    assert (second.added, second.files) == (0, 0)  # unchanged files are not read again
    db = TradeStore.open().path
    assert db.parent == data_dir() / "trades"
    assert db.stat().st_mode & 0o777 == 0o600


def test_the_job_syncs_checks_and_sends_one_notification(tmp_path: Path) -> None:
    _enable_with_plans(tmp_path)
    with Store.open() as store:
        run = _run_job(store)
        assert run.status is JobRunStatus.DONE, run.summary
        assert "3 new fill(s)" in (run.summary or "")
        (delivery,) = store.deliveries.find()
        assert delivery.kind is DeliveryKind.NOTIFICATION
        assert delivery.review_ids
        # The check's reviews are not scheduled model reviews: they do not use the cap.
        reviews = [store.reviews.get(r) for r in delivery.review_ids]
        assert all(r is not None and r.requested_by.kind.value == "system" for r in reviews)


def test_the_job_without_plans_reads_trades_but_compares_nothing(tmp_path: Path) -> None:
    service.enable_source(_file_source(_exports(tmp_path)), agreed=True)
    with Store.open() as store:
        run = _run_job(store)
        assert run.status is JobRunStatus.SKIPPED
        assert "no plan source" in (run.summary or "")
    assert TradeStore.open().counts().fills == 3


def test_forget_deletes_what_was_read(tmp_path: Path) -> None:
    service.enable_source(_file_source(_exports(tmp_path)), agreed=True)
    asyncio.run(service.sync())
    assert service.forget("webull") == 3
    assert TradeStore.open().counts().fills == 0
    # The source is still on, so the next sync reads its files again (the CLI says so).
    (again,) = asyncio.run(service.sync())
    assert again.added == 3
    assert service.forget() == 3
    assert not TradeStore.open().path.exists()


def test_forget_refuses_a_name_that_could_leave_the_trades_folder() -> None:
    with pytest.raises(ValueError, match="not a source name"):
        service.forget("../..")


def test_settings_keep_the_trade_section(tmp_path: Path) -> None:
    service.enable_source(_file_source(_exports(tmp_path)), agreed=True)
    raw = load_settings().model_dump(mode="json")["trades"]
    assert raw["enabled"] is True
    assert raw["sources"][0]["name"] == "webull"
    assert raw["sources"][0]["consented_at"]


# -- the command -------------------------------------------------------------------------


def test_cli_enable_asks_first_and_no_leaves_it_off(tmp_path: Path) -> None:
    folder = _exports(tmp_path)
    result = runner.invoke(app, ["trades", "enable", "webull", "--path", str(folder)], input="n\n")
    assert result.exit_code == 1
    assert "Allow QuestionMe to read the broker exports at" in result.output
    assert "Nothing was read" in result.output
    assert service.load_trade_settings().enabled is False
    result = runner.invoke(app, ["trades", "enable", "webull", "--path", str(folder)], input="y\n")
    assert result.exit_code == 0, result.output
    assert service.load_trade_settings().enabled is True


def test_webull_sign_in_without_keys_names_a_command_that_exists() -> None:
    """Roadmap coverage audit, round 2: the message pointed at `questionme keys set`, which
    does not exist."""
    on = runner.invoke(app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--yes"])
    assert on.exit_code == 0, on.output
    result = runner.invoke(app, ["trades", "webull-signin", "wb"])
    assert result.exit_code == 2
    assert "questionme keys" not in result.output
    assert "`questionme trades enable wb --kind webull_mcp`" in result.output


def test_webull_sign_in_from_the_app_names_no_source() -> None:
    """The app's "Sign in to Webull" runs `trades webull-signin` with no name: the one
    Webull source is meant; with none or several, it says what to do."""
    none = runner.invoke(app, ["trades", "webull-signin"])
    assert none.exit_code == 2
    assert "Add a webull_mcp source first." in none.output
    on = runner.invoke(app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--yes"])
    assert on.exit_code == 0, on.output
    one = runner.invoke(app, ["trades", "webull-signin"])
    assert one.exit_code == 2  # no keys stored here: it got as far as source wb's keys
    assert "`questionme trades enable wb --kind webull_mcp`" in one.output
    two = runner.invoke(app, ["trades", "enable", "wb2", "--kind", "webull_mcp", "--yes"])
    assert two.exit_code == 0, two.output
    several = runner.invoke(app, ["trades", "webull-signin"])
    assert several.exit_code == 2
    assert "Name the Webull source to sign in for: wb, wb2." in several.output


def test_cli_refuses_to_read_while_off(tripwires: list[str]) -> None:
    for args in (
        ["sync"],
        ["list"],
        ["check"],
        ["import", str(FIXTURES / "webull_orders.csv"), "--source", "webull"],
    ):
        result = runner.invoke(app, ["trades", *args])
        assert result.exit_code == 2, (args, result.output)
        assert "off" in result.output
    assert tripwires == []


def test_cli_dry_run_reads_a_named_file_and_stores_nothing() -> None:
    result = runner.invoke(
        app, ["trades", "import", str(FIXTURES / "statement.ofx"), "--dry-run", "--show", "2"]
    )
    assert result.exit_code == 0, result.output
    assert "Format: ofx. 3 fill(s)" in result.output
    assert "nothing was stored" in result.output
    assert not trades_dir().exists()


def test_cli_end_to_end(tmp_path: Path) -> None:
    folder = _exports(tmp_path)
    assert (
        runner.invoke(app, ["trades", "enable", "webull", "--path", str(folder), "--yes"]).exit_code
        == 0
    )
    plans = runner.invoke(
        app, ["trades", "plans", "add", "myplans", "--path", str(FIXTURES / "plans.toml")]
    )
    assert plans.exit_code == 0, plans.output
    status = json.loads(runner.invoke(app, ["trades", "status", "--json"]).output)
    assert status["enabled"] is True
    assert [p["name"] for p in status["plans"]] == ["myplans"]
    checked = runner.invoke(app, ["trades", "check"])
    assert checked.exit_code == 0, checked.output
    assert "Checked 2 position(s) from 3 stored fill(s) against myplans" in checked.output
    assert "[high]" in checked.output
    listed = runner.invoke(app, ["trades", "list", "--days", "3650"])
    assert "3 fill(s)." in listed.output
    assert runner.invoke(app, ["trades", "disable"]).exit_code == 0
    assert runner.invoke(app, ["trades", "check"]).exit_code == 2
    forgot = runner.invoke(app, ["trades", "forget", "--yes"])
    assert "Deleted 3 stored fill(s)." in forgot.output


def test_cli_formats_lists_every_importer() -> None:
    result = runner.invoke(app, ["trades", "formats"])
    assert result.exit_code == 0
    for imp in importers.IMPORTERS:
        assert imp.name in result.output


def test_cli_mapping_template_and_plan_validation() -> None:
    assert "[columns]" in runner.invoke(app, ["trades", "mapping"]).output
    ok = runner.invoke(app, ["trades", "plans", "validate", str(FIXTURES / "plans.toml")])
    assert ok.exit_code == 0
    assert "2 plan(s), 1 signal(s), 1 note(s)." in ok.output


def test_cli_api_source_defaults_to_the_brokers_own_key_names() -> None:
    result = runner.invoke(app, ["trades", "enable", "alpaca", "--kind", "alpaca_api", "--yes"])
    assert result.exit_code == 0, result.output
    source = service.load_trade_settings().source("alpaca")
    assert source is not None
    assert (source.key_secret, source.secret_secret, source.paper) == (
        "APCA_API_KEY_ID",
        "APCA_API_SECRET_KEY",
        True,
    )
    assert "not set" in result.output  # it says how to add the key; it never invents one


def test_a_webull_401_says_what_it_most_likely_means() -> None:
    """The user's first Webull sign-in failed with Webull's bare "Invalid credentials"."""
    from questionme.brokers.adapters.webull_mcp import signin_failure_hint

    said = (
        "[FAIL] Authentication failed: HTTP Status: 401, Code: UNAUTHORIZED, Msg: Invalid "
        "credentials. Please verify your credentials and ensure you are connecting to the "
        "correct environment, RequestID: 5d9f9cb1"
    )
    hint = signin_failure_hint(said, name="webull", region="us") or ""
    assert "in its live environment" in hint
    assert "a paper trading key" in hint
    assert "`questionme trades enable webull --kind webull_mcp --paper`" in hint
    assert "not approved yet" in hint
    assert "This source's region: us." in hint
    assert "`questionme trades keys webull`" in hint
    assert "`questionme trades webull-signin webull` again" in hint
    paper = signin_failure_hint(said, name="webull", region="us", paper=True) or ""
    assert "in its test environment" in paper
    assert "a live key needs Paper off" in paper
    assert "--live`" in paper
    secret = signin_failure_hint("Header x-signature is invalid", name="wb", region="us") or ""
    assert "the app secret is wrong" in secret
    assert signin_failure_hint("something else", name="wb", region="us") is None


def test_a_failed_webull_sign_in_prints_the_hint(monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    class Auth:
        """Webull's program, answering 401 (it exits 0 after printing [FAIL])."""

        def __init__(self, argv: list[str], **kw: Any) -> None:
            assert kw["env"]["PYTHONUNBUFFERED"] == "1"
            self.stdout = iter(
                ["Waiting for approval\n", "[FAIL] Authentication failed: HTTP Status: 401\n"]
            )

        def wait(self) -> int:
            return 0

    monkeypatch.setenv("WEBULL_APP_KEY", "k" * 12)
    monkeypatch.setenv("WEBULL_APP_SECRET", "s" * 12)
    on = runner.invoke(app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--yes"])
    assert on.exit_code == 0, on.output
    real = subprocess.Popen

    def popen(argv: list[str], **kw: Any) -> Any:
        return Auth(argv, **kw) if argv[0] == "uvx" else real(argv, **kw)

    monkeypatch.setattr(subprocess, "Popen", popen)
    result = runner.invoke(app, ["trades", "webull-signin", "wb"])
    assert result.exit_code == 1
    assert "Waiting for approval" in result.output
    assert "Signed in" not in result.output
    assert "a paper trading key" in result.output


def test_keys_are_asked_again_in_a_terminal_only() -> None:
    on = runner.invoke(app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--yes"])
    assert on.exit_code == 0, on.output
    result = runner.invoke(app, ["trades", "keys", "wb"])  # not a terminal here
    assert result.exit_code == 2
    assert "Run it in a terminal" in result.output
    missing = runner.invoke(app, ["trades", "keys", "nope"])
    assert missing.exit_code == 2
    assert "nope is not a source with a key." in missing.output


def test_keys_replace_the_stored_ones(monkeypatch: pytest.MonkeyPatch) -> None:
    from questionme.brokers.service import load_trade_settings
    from questionme.interfaces.cli.commands import trades as trades_cmd

    stored: dict[str, str] = {}

    class Store:
        def set_raw(self, name: str, value: str) -> None:
            stored[name] = value

    monkeypatch.setattr("questionme.config.secrets.SecretStore", Store)
    monkeypatch.setattr("sys.stdin.isatty", lambda: True, raising=False)
    answers = iter(["NEWKEY123456", ""])
    monkeypatch.setattr(trades_cmd.typer, "prompt", lambda *a, **k: next(answers))
    monkeypatch.setattr(
        "questionme.brokers.service.default_secrets", lambda: lambda name: "old-" + name
    )
    on = runner.invoke(app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--yes"])
    assert on.exit_code == 0, on.output
    (cfg,) = load_trade_settings().sources
    trades_cmd._offer_secrets(cfg, interactive=True, replace=True)
    assert stored == {"WEBULL_APP_KEY": "NEWKEY123456"}  # the secret left empty: kept


def test_webull_paper_keys_are_read_in_webulls_test_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A paper trading key works only in Webull's test environment (uat), a live key only in
    prod; the server picks uat when it is not told, so it is always told."""
    import subprocess

    from questionme.brokers.adapters import build_adapter
    from questionme.brokers.adapters.webull_mcp import server_config, signin_command, token_dir

    folder = trades_dir()
    live = server_config(
        key_secret="WB_KEY", secret_secret="WB_SECRET", region="us", token_dir=folder
    )
    paper = server_config(
        key_secret="WB_KEY", secret_secret="WB_SECRET", region="us", token_dir=folder, paper=True
    )
    assert live.env["WEBULL_ENVIRONMENT"] == "prod"
    assert paper.env["WEBULL_ENVIRONMENT"] == "uat"
    # The read-only guards are the same in both.
    assert paper.allowed_tools == live.allowed_tools
    assert paper.env["WEBULL_MAX_ORDER_QUANTITY"] == "0"
    _, env = signin_command(key="k", secret="s", region="us", token_dir=folder, paper=True)
    assert env["WEBULL_ENVIRONMENT"] == "uat"
    # Each environment keeps its own token, so switching never hands Webull the other one.
    assert token_dir(folder, "wb", paper=True) == token_dir(folder, "wb") / "paper"

    monkeypatch.setenv("WEBULL_APP_KEY", "k" * 12)
    monkeypatch.setenv("WEBULL_APP_SECRET", "s" * 12)
    on = runner.invoke(app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--paper", "--yes"])
    assert on.exit_code == 0, on.output
    (cfg,) = service.load_trade_settings().sources
    assert cfg.webull_paper
    adapter = build_adapter(cfg, secrets=lambda n: "x", trades_folder=folder)
    server = adapter._connector.config  # type: ignore[attr-defined]
    assert server.env["WEBULL_ENVIRONMENT"] == "uat"
    assert server.cwd == token_dir(folder, "wb", paper=True)
    status = runner.invoke(app, ["trades", "status"])
    assert "wb (webull_mcp, paper): on" in status.output

    seen: dict[str, Any] = {}
    real = subprocess.Popen

    class Auth:
        def __init__(self, argv: list[str], **kw: Any) -> None:
            seen.update(kw["env"])
            self.stdout = iter(["ok\n"])

        def wait(self) -> int:
            return 0

    def popen(argv: list[str], **kw: Any) -> Any:
        return Auth(argv, **kw) if argv[0] == "uvx" else real(argv, **kw)

    monkeypatch.setattr(subprocess, "Popen", popen)
    signin = runner.invoke(app, ["trades", "webull-signin", "wb"])
    assert signin.exit_code == 0, signin.output
    assert "it needs no approval in the Webull app" in signin.output
    assert seen["WEBULL_ENVIRONMENT"] == "uat"
    assert seen["WEBULL_TOKEN_DIR"] == str(token_dir(folder, "wb", paper=True))

    # --live (or no flag) is a live key again.
    again = runner.invoke(
        app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--live", "--yes"]
    )
    assert again.exit_code == 0, again.output
    assert not service.load_trade_settings().sources[0].webull_paper


def test_webull_sources_saved_before_the_paper_option_stay_live() -> None:
    """Every source was saved with Alpaca's `paper: true`; that must not move a live
    Webull source to the test environment."""
    old = TradeSourceConfig.model_validate(
        {
            "name": "webull",
            "kind": "webull_mcp",
            "consented_at": utcnow().isoformat(),
            "key_secret": "WEBULL_APP_KEY",
            "secret_secret": "WEBULL_APP_SECRET",
            "paper": True,
        }
    )
    assert old.webull_paper is False
    default = runner.invoke(app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--yes"])
    assert default.exit_code == 0, default.output
    assert not service.load_trade_settings().sources[0].webull_paper
    alpaca = runner.invoke(app, ["trades", "enable", "al", "--kind", "alpaca_api", "--yes"])
    assert alpaca.exit_code == 0, alpaca.output
    al = next(s for s in service.load_trade_settings().sources if s.name == "al")
    assert al.paper  # Alpaca's default is still its paper account
    assert not al.webull_paper


def test_enabling_a_source_again_changes_only_what_is_passed() -> None:
    """The 401 explanation says to run `enable NAME --paper` (or `--live`): that must keep
    the source's region, accounts, key names and first read, and its kind when --kind is
    left out."""
    on = runner.invoke(
        app,
        [
            "trades",
            "enable",
            "wb",
            "--kind",
            "webull_mcp",
            "--region",
            "hk",
            "--account-id",
            "ACC1",
            "--key-secret",
            "MY_WEBULL_KEY",
            "--secret-secret",
            "MY_WEBULL_SECRET",
            "--yes",
        ],
    )
    assert on.exit_code == 0, on.output
    trade = service.load_trade_settings()
    first = trade.sources[0]
    saved = trade.model_copy(update={"sources": [first.model_copy(update={"first_sync_days": 90})]})
    service.save_trade_settings(saved)

    paper = runner.invoke(app, ["trades", "enable", "wb", "--paper", "--yes"])
    assert paper.exit_code == 0, paper.output
    assert "no approval in the Webull app" in paper.output
    wb = service.load_trade_settings().sources[0]
    assert wb.kind == "webull_mcp"
    assert wb.webull_paper
    assert (wb.region, wb.account_ids) == ("hk", ["ACC1"])
    assert (wb.key_secret, wb.secret_secret) == ("MY_WEBULL_KEY", "MY_WEBULL_SECRET")
    assert wb.first_sync_days == 90

    live = runner.invoke(app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--live", "--yes"])
    assert live.exit_code == 0, live.output
    wb = service.load_trade_settings().sources[0]
    assert not wb.webull_paper
    assert (wb.region, wb.account_ids, wb.first_sync_days) == ("hk", ["ACC1"], 90)

    again = runner.invoke(app, ["trades", "enable", "wb", "--yes"])
    assert again.exit_code == 0, again.output
    wb = service.load_trade_settings().sources[0]
    assert (wb.kind, wb.webull_paper, wb.region) == ("webull_mcp", False, "hk")


def test_a_source_of_another_kind_under_the_same_name_starts_fresh(tmp_path: Path) -> None:
    folder = tmp_path / "exports"
    folder.mkdir()
    on = runner.invoke(
        app, ["trades", "enable", "wb", "--kind", "webull_mcp", "--region", "hk", "--yes"]
    )
    assert on.exit_code == 0, on.output
    file = runner.invoke(
        app, ["trades", "enable", "wb", "--path", str(folder), "--kind", "file", "--yes"]
    )
    assert file.exit_code == 0, file.output
    wb = service.load_trade_settings().sources[0]
    assert (wb.kind, wb.region, wb.key_secret) == ("file", "us", None)
