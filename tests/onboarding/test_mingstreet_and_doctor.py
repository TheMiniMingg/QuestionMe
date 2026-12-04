"""Connecting Mingstreet from setup, and the doctor's checks."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from pydantic import Field

from questionme.config.settings import ModelChoice, ProviderKind, Settings, check_no_secrets
from questionme.connectors import ConnectorSettings
from questionme.connectors.mingstreet import READ_TOOLS
from questionme.onboarding import doctor, mingstreet
from questionme.onboarding.claude import server_argv
from questionme.schedule.health import SCHEDULER_STATE
from questionme.schedule.jobs import state_set
from questionme.schemas import utcnow
from questionme.store import Store

LIST_OUTPUT = """Checking MCP server health...

claude.ai Gmail: https://gmail.mcp.claude.com/mcp - ✓ Connected
claude.ai Mingstreet: https://fake-mingstreet.example/mcp - ✓ Connected
questionme: /x/bin/questionme mcp - ✓ Connected
"""


class WithConnectors(Settings):
    """Settings as they are once connectors are kept in them (plain data, like main's)."""

    connectors: dict[str, Any] = Field(default_factory=dict)

    def connector_settings(self) -> ConnectorSettings:
        return ConnectorSettings.model_validate(self.connectors)


def lister(output: str, code: int = 0):
    def run(argv: Sequence[str]) -> subprocess.CompletedProcess[str]:
        assert list(argv)[1:] == ["mcp", "list"]
        return subprocess.CompletedProcess(argv, code, output, "")

    return run


def test_the_address_is_found_in_claude_code_not_asked_for() -> None:
    url = mingstreet.detect_url(claude="claude", run=lister(LIST_OUTPUT))
    assert url == "https://fake-mingstreet.example/mcp"
    assert mingstreet.detect_url(claude="claude", run=lister("no servers\n")) is None
    assert mingstreet.detect_url(claude="claude", run=lister(LIST_OUTPUT, code=1)) is None


def test_a_server_named_mingstreet_wins_over_one_that_only_mentions_it() -> None:
    listed = """Checking MCP server health...

mingstreet-dev: https://dev.fake-other.example/mcp - ✓ Connected
notes: https://fake-notes.example/mingstreet/mcp - ✓ Connected
claude.ai Mingstreet: https://fake-mingstreet.example/mcp - ✓ Connected
"""
    url = mingstreet.detect_url(claude="claude", run=lister(listed))
    assert url == "https://fake-mingstreet.example/mcp"


def test_setup_adds_mingstreet_with_oauth_and_the_read_preset() -> None:
    s = mingstreet.with_mingstreet(WithConnectors(), "https://fake-mingstreet.example/mcp")
    cfg = mingstreet.current(s)
    assert cfg is not None
    assert cfg.auth == "oauth"
    assert cfg.header_secrets == {}
    assert cfg.allowed_tools == list(READ_TOOLS)
    assert "get_trade_instructions" not in cfg.allowed_tools
    # The settings hold no secret, only the address and the allowlist.
    check_no_secrets(s)


def test_a_narrowed_allowlist_and_other_servers_are_kept() -> None:
    first = mingstreet.with_mingstreet(WithConnectors(), "https://fake-mingstreet.example/mcp")
    conn = first.connector_settings()
    cfg = mingstreet.current(first)
    assert cfg is not None
    narrowed = cfg.model_copy(update={"allowed_tools": ["get_data_health"]})
    other = cfg.model_copy(update={"name": "other", "url": "https://other.example/mcp"})
    conn = conn.model_copy(update={"mcp_servers": [narrowed, other]})
    s = first.model_copy(update={"connectors": conn.model_dump(mode="json")})
    again = mingstreet.with_mingstreet(s, "https://fake-mingstreet.example/v2/mcp")
    servers = {x.name: x for x in again.connector_settings().mcp_servers}
    assert servers["mingstreet"].allowed_tools == ["get_data_health"]
    assert servers["mingstreet"].url == "https://fake-mingstreet.example/v2/mcp"
    assert "other" in servers


def test_rerunning_setup_keeps_a_header_key_and_custom_fields() -> None:
    first = mingstreet.with_mingstreet(WithConnectors(), "https://fake-mingstreet.example/mcp")
    cfg = mingstreet.current(first)
    assert cfg is not None
    keyed = cfg.model_copy(
        update={
            "auth": "none",
            "header_secrets": {"Authorization": "MINGSTREET_MCP_AUTH"},
            "timeout_seconds": 120.0,
        }
    )
    conn = first.connector_settings().model_copy(update={"mcp_servers": [keyed]})
    s = first.model_copy(update={"connectors": conn.model_dump(mode="json")})
    again = mingstreet.current(mingstreet.with_mingstreet(s, keyed.url or ""))
    assert again is not None
    assert again.auth == "none"  # still uses the header key, no browser sign-in
    assert again.header_secrets == {"Authorization": "MINGSTREET_MCP_AUTH"}
    assert again.timeout_seconds == 120.0


def test_an_http_address_that_is_not_local_is_refused() -> None:
    import pytest

    with pytest.raises(ValueError, match="https"):
        mingstreet.with_mingstreet(WithConnectors(), "http://fake-mingstreet.example/mcp")


def _ctx(tmp: Path, settings: Any, **kw: Any) -> doctor.Context:
    return doctor.Context(
        settings=settings,
        home=tmp,
        platform="linux",
        claude_code=kw.pop("claude_code", lambda: (False, None)),
        # Claude Code is installed unless a test says otherwise.
        claude_cli=kw.pop("claude_cli", lambda: "/usr/local/bin/claude"),
        **kw,
    )


def _by_name(checks: list[doctor.Check]) -> dict[str, doctor.Check]:
    return {c.name: c for c in checks}


def test_doctor_names_one_fix_for_each_problem(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(mingstreet, "addon_installed", lambda: True)  # the private add-on
    settings = WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    checks = _by_name(doctor.run_checks(_ctx(tmp_path, settings)))
    assert checks["Model"].state == "warn"
    assert checks["Mingstreet"].state == "off"
    assert "sweeps" in checks["Mingstreet"].detail
    assert "Mingstreet" in (checks["Watching"].fix or "")
    assert checks["Claude"].state == "warn"
    assert checks["Claude"].fix == "questionme setup"
    assert checks["Scheduler"].state == "warn"
    for check in checks.values():
        if check.state in ("warn", "fail"):
            assert check.fix or check.name in ("Model key",), check


def test_doctor_shows_the_version_and_online_says_when_a_newer_release_is_out(
    tmp_path: Path,
) -> None:
    from questionme import __version__
    from questionme.onboarding.install import INSTALL_COMMAND, release_number

    settings = WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))

    def version(source: str | None, latest: str | None, *, online: bool) -> doctor.Check:
        checks = doctor.run_checks(
            _ctx(
                tmp_path,
                settings,
                online=online,
                installed_from=lambda: source,
                latest_release=lambda: latest,
            )
        )
        return _by_name(checks)["Version"]

    offline = version("v0.1.2", "v9.0.0", online=False)
    assert offline.state == "ok"
    assert offline.detail == f"{__version__} (installed from v0.1.2)"
    older = version("v0.1.2", "v0.2.0", online=True)
    assert older.state == "warn"
    assert "a newer release, v0.2.0, is out" in older.detail
    assert older.fix is not None
    assert INSTALL_COMMAND in older.fix
    # Up to date, from main or a folder, or GitHub could not be read: nothing to do.
    assert version("v0.2.0", "v0.2.0", online=True).state == "ok"
    assert version("main", "v0.2.0", online=True).state == "ok"
    assert version("a local folder", "v0.2.0", online=True).state == "ok"
    assert version("v0.1.2", None, online=True).state == "ok"
    assert version(None, "v0.2.0", online=True).detail == __version__

    assert release_number("v0.10.1") == (0, 10, 1)
    assert release_number("v0.10.1") > release_number("v0.9.9")  # type: ignore[operator]
    assert release_number("0.2.0") == (0, 2, 0)  # v0.2.0 was tagged without the v
    assert release_number("0.2.0") > release_number("v0.1.2")  # type: ignore[operator]
    assert release_number("main") is None
    assert release_number("3145326") is None  # a commit, even one of digits only


def test_doctor_does_not_send_you_round_to_setup_without_a_claude_app(tmp_path: Path) -> None:
    """With neither Claude Code nor the desktop app installed, setup has nothing to add
    QuestionMe to, so "run setup" would only go round: say how to use it without Claude."""
    settings = WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    checks = _by_name(doctor.run_checks(_ctx(tmp_path, settings, claude_cli=lambda: None)))
    claude = checks["Claude"]
    assert claude.state == "off"
    assert "questionme open" in claude.detail
    assert claude.fix is not None
    assert "install Claude Code or the Claude desktop app" in claude.fix

    # The desktop app alone counts as installed: setup can add QuestionMe to it.
    from questionme.onboarding.claude import desktop_config_path

    desktop_config_path(tmp_path, "linux").parent.mkdir(parents=True)
    with_app = _by_name(doctor.run_checks(_ctx(tmp_path, settings, claude_cli=lambda: None)))
    assert with_app["Claude"].state == "warn"
    assert with_app["Claude"].fix == "questionme setup"


def test_doctor_sees_claude_the_scheduler_and_a_stale_registration(tmp_path: Path) -> None:
    from questionme.onboarding.claude import desktop_config_path
    from questionme.schedule import install as inst

    settings = WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    for name, text in inst.systemd_units().items():
        (inst.systemd_dir(tmp_path)).mkdir(parents=True, exist_ok=True)
        (inst.systemd_dir(tmp_path) / name).write_text(text)
    with Store.open() as store:
        state_set(store, SCHEDULER_STATE, "last_tick", utcnow().isoformat())
    ok = _by_name(
        doctor.run_checks(_ctx(tmp_path, settings, claude_code=lambda: (True, server_argv())))
    )
    assert ok["Claude"].state == "ok"
    assert ok["Scheduler"].state == "ok"

    stale = _by_name(
        doctor.run_checks(
            _ctx(tmp_path, settings, claude_code=lambda: (True, ["/old/bin/questionme", "mcp"]))
        )
    )
    assert stale["Claude"].state == "warn"
    assert "different QuestionMe install" in stale["Claude"].detail

    with Store.open() as store:
        state_set(store, SCHEDULER_STATE, "last_tick", (utcnow() - timedelta(hours=3)).isoformat())
    late = _by_name(doctor.run_checks(_ctx(tmp_path, settings)))
    assert late["Scheduler"].state == "warn"
    assert "3 h ago" in late["Scheduler"].detail

    desktop = desktop_config_path(tmp_path, "linux")
    desktop.parent.mkdir(parents=True)
    desktop.write_text(json.dumps({"mcpServers": {"questionme": {"command": "/old/q"}}}))
    stale_desktop = _by_name(doctor.run_checks(_ctx(tmp_path, settings)))
    assert stale_desktop["Claude"].state == "warn"


def test_doctor_flags_a_key_only_the_shell_can_see(tmp_path: Path) -> None:
    from questionme.config.secrets import SecretStore

    settings = WithConnectors(
        default_model=ModelChoice(provider=ProviderKind.OPENAI, model="fake-model")
    )
    secrets = SecretStore(environ={"OPENAI_API_KEY": "fake-not-a-real-key"}, use_keyring=False)
    checks = _by_name(doctor.run_checks(_ctx(tmp_path, settings, secrets=secrets)))
    key = checks["Model key"]
    assert key.state == "warn"
    assert "environment" in key.detail
    assert key.fix is not None
    assert "--key-stdin" in key.fix
    assert "fake-not-a-real-key" not in key.detail + key.fix


def test_doctor_reports_mingstreet_sign_in_state(tmp_path: Path, monkeypatch) -> None:
    settings = mingstreet.with_mingstreet(
        WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")),
        "https://fake-mingstreet.example/mcp",
    )
    monkeypatch.setattr(mingstreet, "signed_in", lambda cfg: False)
    out = _by_name(doctor.run_checks(_ctx(tmp_path, settings)))
    assert out["Mingstreet"].state == "fail"
    assert out["Mingstreet"].fix == "questionme setup"
    monkeypatch.setattr(mingstreet, "signed_in", lambda cfg: True)
    out = _by_name(doctor.run_checks(_ctx(tmp_path, settings)))
    assert out["Mingstreet"].state == "ok"


def test_doctor_names_a_scheduler_installed_long_ago_that_never_ran(tmp_path: Path) -> None:
    import os

    from questionme.schedule import install as inst

    settings = WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    inst.systemd_dir(tmp_path).mkdir(parents=True, exist_ok=True)
    for name, text in inst.systemd_units().items():
        (inst.systemd_dir(tmp_path) / name).write_text(text)
    fresh = _by_name(doctor.run_checks(_ctx(tmp_path, settings)))
    assert "has not run yet" in fresh["Scheduler"].detail
    timer = inst.systemd_dir(tmp_path) / f"{inst.UNIT}.timer"
    old = (utcnow() - timedelta(hours=2)).timestamp()
    os.utime(timer, (old, old))
    stale = _by_name(doctor.run_checks(_ctx(tmp_path, settings)))
    assert stale["Scheduler"].state == "warn"
    assert "never run" in stale["Scheduler"].detail
    assert stale["Scheduler"].fix == "questionme schedule install"


def test_doctor_says_when_launchd_or_systemd_has_not_loaded_the_scheduler(tmp_path: Path) -> None:
    """Right after setup, a failed load used to read "has not run yet (it runs every 5
    minutes)", which is never true for an agent that is not loaded."""
    from questionme.schedule import install as inst

    settings = WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    inst.systemd_dir(tmp_path).mkdir(parents=True, exist_ok=True)
    for name, text in inst.systemd_units().items():
        (inst.systemd_dir(tmp_path) / name).write_text(text)
    out = _by_name(doctor.run_checks(_ctx(tmp_path, settings, scheduler_loaded=lambda: False)))
    assert out["Scheduler"].state == "warn"
    assert "systemd has not loaded it" in out["Scheduler"].detail
    assert out["Scheduler"].fix is not None
    assert "questionme schedule install" in out["Scheduler"].fix
    fresh = _by_name(doctor.run_checks(_ctx(tmp_path, settings, scheduler_loaded=lambda: True)))
    assert "has not run yet" in fresh["Scheduler"].detail
    unknown = _by_name(doctor.run_checks(_ctx(tmp_path, settings, scheduler_loaded=lambda: None)))
    assert "has not run yet" in unknown["Scheduler"].detail
    # A tick a minute ago settles it, whatever the question says.
    with Store.open() as store:
        state_set(store, SCHEDULER_STATE, "last_tick", utcnow().isoformat())
    ran = _by_name(doctor.run_checks(_ctx(tmp_path, settings, scheduler_loaded=lambda: False)))
    assert ran["Scheduler"].state == "ok"


def test_doctor_is_content_with_a_key_in_the_keychain_and_the_shell(tmp_path: Path) -> None:
    from questionme.config.secrets import SecretStore

    from fakes import MemoryKeyring

    ring = MemoryKeyring()
    ring.set_password("questionme", "openai_api_key", "fake-keychain-key")
    settings = WithConnectors(
        default_model=ModelChoice(provider=ProviderKind.OPENAI, model="fake-model")
    )
    secrets = SecretStore(
        environ={"OPENAI_API_KEY": "fake-shell-key"}, keyring_backend=ring, use_keyring=True
    )
    key = _by_name(doctor.run_checks(_ctx(tmp_path, settings, secrets=secrets)))["Model key"]
    assert key.state == "ok"
    assert "keychain" in key.detail
    assert "fake-" not in key.detail


def test_doctor_expects_a_key_for_a_hosted_compatible_api_only(tmp_path: Path) -> None:
    from questionme.config.secrets import SecretStore
    from questionme.config.settings import ProviderConfig

    def key_for(url: str) -> doctor.Check:
        settings = WithConnectors(
            default_model=ModelChoice(provider=ProviderKind.OPENAI_COMPATIBLE, model="m"),
            providers={ProviderKind.OPENAI_COMPATIBLE: ProviderConfig(base_url=url)},
        )
        secrets = SecretStore(environ={}, use_keyring=False)
        return _by_name(doctor.run_checks(_ctx(tmp_path, settings, secrets=secrets)))["Model key"]

    hosted = key_for("https://api.fake-llm.example/v1")
    assert hosted.state == "fail"
    assert "api.fake-llm.example" in hosted.detail
    assert hosted.fix == "questionme setup --replace-key"
    for local in (
        "http://localhost:11434/v1",
        "http://127.0.0.1:1234/v1",
        "http://192.168.1.20:8000/v1",
        "http://gpu-box.local:8000/v1",
    ):
        assert key_for(local).state == "ok", local


def test_doctor_says_what_it_reviews_without_being_asked(tmp_path: Path) -> None:
    """MiniMe asked what happens when QuestionMe is pointed at nothing: nothing is reviewed
    on its own, and doctor now says so, with how to point it at something."""
    from questionme.schedule.watch import WatchSettings, watch
    from questionme.schemas import Target, TargetKind

    plain = WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    nothing = _by_name(doctor.run_checks(_ctx(tmp_path, plain)))["Watching"]
    assert nothing.state == "off"
    assert "only what you ask" in nothing.detail
    assert nothing.fix is not None
    assert "questionme watch" in nothing.fix

    with Store.open() as store:
        for name in ("backtest-repo", "thesis", "trade-journal", "notes", "engine"):
            t = store.targets.add(Target.create(TargetKind.REPO, f"file:/fake/{name}"))
            watch(store, t, WatchSettings())
    connected = mingstreet.with_mingstreet(plain, "https://fake-mingstreet.example/mcp")
    some = _by_name(doctor.run_checks(_ctx(tmp_path, connected)))["Watching"]
    assert some.state == "ok"
    assert some.detail.startswith("Mingstreet (sweeps and Top Picks follow-ups); 5 watched: ")
    assert some.detail.endswith("and 2 more")
    assert "file:" not in some.detail


def test_doctor_tells_exams_not_taken_failed_and_partly_passed_apart(tmp_path: Path) -> None:
    from questionme.exams.framework import PackExam
    from questionme.exams.standing import exam_version
    from questionme.packs.loader import load_packs
    from questionme.schemas.review import ExamResult

    exams = [e for e in (p.exam() for p in load_packs()) if isinstance(e, PackExam)]
    settings = WithConnectors(
        default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock-1.0.0")
    )

    def exams_line() -> doctor.Check:
        return _by_name(doctor.run_checks(_ctx(tmp_path, settings)))["Exams"]

    assert "passed no domain's exam yet" in exams_line().detail

    def add(exam: PackExam, passed: bool) -> None:
        with Store.open() as store:
            store.exam_results.add(
                ExamResult(
                    id=ExamResult.make_id(),
                    domain=exam.domain,
                    pack_ref=exam.pack_ref,
                    provider="mock",
                    model="mock-1.0.0",
                    seed=1,
                    items_total=5,
                    items_correct=5 if passed else 0,
                    pass_threshold=0.8,
                    passed=passed,
                    exam_version=exam_version(exam),
                )
            )

    add(exams[0], passed=False)
    add(exams[1], passed=False)
    failed = exams_line()
    assert failed.state == "warn"
    assert "took 2 exam(s) so far and passed none" in failed.detail
    assert failed.fix is not None
    assert "stronger model" in failed.fix

    # A third exam: exams[0]'s failed run would pool with a pass there (5 of 10, still off).
    add(exams[2], passed=True)
    partly = exams_line()
    assert partly.state == "ok"
    assert f"1 of {len(exams)} domains switched on" in partly.detail


def test_doctor_never_mentions_mingstreet_to_anyone_else(tmp_path: Path) -> None:
    """Mingstreet is one person's site: without its add-on, and not connected, doctor (and so
    the end of setup) says nothing about it."""
    assert not mingstreet.addon_installed()  # this checkout has no add-on
    settings = WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock"))
    checks = doctor.run_checks(_ctx(tmp_path, settings))
    shown = " ".join(f"{c.name} {c.detail} {c.fix or ''}" for c in checks)
    assert "Mingstreet" not in shown
    assert _by_name(checks)["Watching"].fix == "questionme watch <folder, repo or URL>"


def test_doctor_still_shows_mingstreet_once_it_is_connected(tmp_path: Path, monkeypatch) -> None:
    settings = mingstreet.with_mingstreet(
        WithConnectors(default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock")),
        "https://fake-mingstreet.example/mcp",
    )
    monkeypatch.setattr(mingstreet, "signed_in", lambda cfg: True)
    assert mingstreet.offered(settings)  # connected, so no add-on is needed
    checks = _by_name(doctor.run_checks(_ctx(tmp_path, settings)))
    assert checks["Mingstreet"].state == "ok"
    assert "Mingstreet" in checks["Watching"].detail


def _entry_point(name: str, group: str, dist_name: str) -> Any:
    """What ``importlib.metadata.entry_points()`` yields, as far as the check reads it."""
    from types import SimpleNamespace

    dist = SimpleNamespace(metadata={"Name": dist_name})
    return SimpleNamespace(name=name, group=group, dist=dist)


@pytest.mark.parametrize(
    ("eps", "expected"),
    [
        ([], False),
        # The private add-on's plan source.
        ([("mingstreet", "questionme.plan_sources", "questionme-mingstreet")], True),
        # Any other add-on that brings Mingstreet, through any QuestionMe group.
        ([("mingstreet", "questionme.jobs", "someone-else")], True),
        # Not an add-on for Mingstreet.
        ([("other", "questionme.plan_sources", "questionme-other")], False),
        ([("mingstreet", "console_scripts", "unrelated")], False),
        # QuestionMe itself never counts, so a public install never offers it.
        ([("mingstreet", "questionme.jobs", "QuestionMe")], False),
    ],
)
def test_the_mingstreet_add_on_is_found_by_its_entry_point(
    monkeypatch, eps: list[tuple[str, str, str]], expected: bool
) -> None:
    from importlib import metadata

    found = [_entry_point(*e) for e in eps]
    monkeypatch.setattr(metadata, "entry_points", lambda: found)
    assert mingstreet.addon_installed() is expected
