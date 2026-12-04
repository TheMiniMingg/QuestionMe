"""Costs and toggles audit, round 3: settings.json switches.

* A ``source_policies`` key that names no source (a typo, or an MCP server that is not set
  up) keeps nothing from the model; ``questionme doctor`` now names it.
* The two programs whose logs land in files (the scheduler tick and Claude's MCP server)
  redact keys and tokens from every log line, as docs/privacy.md says.
* ``questionme caps`` no longer shows "$0.00 spent" when less than a cent was spent.

All values are made up; no real keys.
"""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any

import pytest
from typer.testing import CliRunner

from questionme.config.settings import (
    ModelChoice,
    ProviderKind,
    Settings,
    SourcePolicy,
    save_settings,
)
from questionme.interfaces.cli.app import build_app
from questionme.privacy import uninstall_log_redaction
from questionme.store import Store

import factories

runner = CliRunner()
MOCK = ModelChoice(provider=ProviderKind.MOCK, model="mock-1")
#: Shaped like an Anthropic key so the pattern rules catch it; not a real key.
FAKE_KEY = "sk-" + "ant-" + "api03-" + "Ab3dEf6hIj9kLm2nOp5qRs8tUv1wXy4z" * 2
MINGSTREET = {
    "mcp_servers": [{"name": "mingstreet", "transport": "http", "url": "https://example.test/mcp"}]
}


def cli(*args: str):
    return runner.invoke(build_app(plugins=False), list(args))


# --------------------------------------------------------------------------------------
# Source policies
# --------------------------------------------------------------------------------------


def _policies(keys: list[str]) -> Settings:
    return Settings(
        default_model=MOCK,
        connectors=MINGSTREET,
        source_policies=dict.fromkeys(keys, SourcePolicy.LOCAL_ONLY),
    )


def test_policy_keys_that_name_a_source_pass() -> None:
    good = [
        "mcp",
        "mcp:mingstreet",
        "mcp:mingstreet/get_journal",
        "mingstreet",
        "file",
        "file:/home/someone/private",
        "github:owner/repo",
        "git:/srv/repo",
        "https://example.test/notes",
        "fred",
        "alfred:GDP",
        "edgar",
    ]
    assert _policies(good).unmatched_source_policies() == []


def test_policy_keys_that_name_nothing_are_named() -> None:
    bad = ["mcp:mingstret", "mcp:other/get_x", "mcp-mingstreet", "fredd", "files:/x"]
    assert sorted(_policies(bad).unmatched_source_policies()) == sorted(bad)


def test_doctor_warns_about_a_policy_that_protects_nothing() -> None:
    from questionme.onboarding.doctor import Context, _source_policies

    assert _source_policies(Context(settings=Settings(default_model=MOCK))) is None
    ok = _source_policies(Context(settings=_policies(["mcp:mingstreet"])))
    assert ok is not None
    assert ok.state == "ok"
    assert "mcp:mingstreet local_only" in ok.detail
    bad = _source_policies(Context(settings=_policies(["mcp:mingstreet", "mcp:mingstret"])))
    assert bad is not None
    assert bad.state == "warn"
    assert "mcp:mingstret" in bad.detail
    assert "mcp:mingstreet," not in bad.detail
    assert bad.fix is not None


def test_the_doctor_command_lists_the_check(monkeypatch) -> None:
    save_settings(_policies(["mcp:mingstret"]))
    out = cli("doctor", "--json")
    assert "Source policies" in out.output
    assert "mcp:mingstret" in out.output


# --------------------------------------------------------------------------------------
# Log redaction in the programs that log to files
# --------------------------------------------------------------------------------------


@pytest.fixture
def lines() -> Any:
    captured: list[str] = []

    class Keep(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            captured.append(record.getMessage())

    handler = Keep()
    root = logging.getLogger()
    root.addHandler(handler)
    try:
        yield captured
    finally:
        root.removeHandler(handler)
        uninstall_log_redaction()


def test_the_scheduler_tick_redacts_its_log(monkeypatch, lines: list[str]) -> None:
    from questionme.schedule import __main__ as entry
    from questionme.schedule import runner

    class Report:
        def summary(self) -> str:
            return "nothing due"

    def fake_tick(store: Store) -> Report:
        logging.getLogger("httpx").warning(
            "HTTP Request: GET https://example.test/?key=%s", FAKE_KEY
        )
        return Report()

    monkeypatch.setattr(runner, "tick", fake_tick)
    assert entry.main(["tick"]) == 0
    assert lines
    assert all(FAKE_KEY not in line for line in lines)


def test_the_mcp_server_redacts_its_log(monkeypatch, lines: list[str]) -> None:
    from questionme.interfaces import mcp_server

    class Server:
        def run(self, transport: str) -> None:
            logging.getLogger("questionme.mcp").warning("token %s", FAKE_KEY)

    monkeypatch.setattr(mcp_server, "create_server", lambda: Server())
    try:
        mcp_server.main()
    finally:
        from questionme.i18n import set_language

        set_language(None)
    assert lines
    assert all(FAKE_KEY not in line for line in lines)


# --------------------------------------------------------------------------------------
# Spend shown by `questionme caps`
# --------------------------------------------------------------------------------------


def test_caps_shows_spend_under_a_cent() -> None:
    save_settings(Settings(default_model=MOCK))
    with Store.open() as store:
        record = factories.cost_record()
        store.cost_records.add(record.model_copy(update={"cost_usd": Decimal("0.0042")}))
    out = cli("caps")
    assert out.exit_code == 0, out.output
    assert "$0.0042 spent so far" in out.output
