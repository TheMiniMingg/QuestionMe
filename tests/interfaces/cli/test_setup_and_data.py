"""``questionme setup``, ``export``, ``import``, ``backup``, ``bundle`` and ``costs``."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from questionme.config.secrets import SecretStore
from questionme.config.settings import ProviderKind, load_settings, settings_path
from questionme.interfaces.cli.app import build_app
from questionme.interfaces.cli.commands import data as data_cmd
from questionme.interfaces.cli.commands import setup as setup_cmd
from questionme.store import Store

from factories import target
from fakes import FAKE_ANTHROPIC_KEY, MemoryKeyring

runner = CliRunner()


@pytest.fixture
def keyring(monkeypatch: pytest.MonkeyPatch) -> MemoryKeyring:
    ring = MemoryKeyring()

    def store() -> SecretStore:
        return SecretStore(keyring_backend=ring, use_keyring=True)

    monkeypatch.setattr(setup_cmd, "_secret_store", store)
    monkeypatch.setattr(data_cmd, "_secret_store", store)
    monkeypatch.setattr(setup_cmd, "detect_local_servers", lambda timeout_s=0.4: [])
    monkeypatch.setattr(setup_cmd, "git_identity", lambda: ("Git Name", "git@example.com"))
    return ring


def invoke(*args: str, input: str | None = None):
    return runner.invoke(build_app(plugins=False), list(args), input=input)


def test_setup_with_the_mock_provider_runs_a_costed_test_call(
    keyring: MemoryKeyring, isolated_data_dir: Path
) -> None:
    result = invoke("setup", "--yes", "--provider", "mock", "--check")
    assert result.exit_code == 0, result.output
    assert "Test call worked: mock/mock-1.0.0 for setup:check" in result.output
    assert "$0.0000" in result.output
    s = load_settings()
    assert s.default_model is not None
    assert s.default_model.provider is ProviderKind.MOCK
    assert s.sec_edgar is not None
    assert s.sec_edgar.email == "git@example.com"
    with Store.open() as store:
        assert store.cost_records.count() == 1


def test_setup_check_says_when_the_server_answers_under_another_name(
    keyring: MemoryKeyring, isolated_data_dir: Path
) -> None:
    # The mock answers "router-auto" as "mock-router-auto", as OpenRouter or a local server
    # can. Exam passes would be stored for that name, so setup says how to make them match.
    result = invoke("setup", "--yes", "--provider", "mock", "--model", "router-auto", "--check")
    assert result.exit_code == 0, result.output
    assert "answered as 'mock-router-auto', not 'router-auto'" in result.output
    assert "--model mock-router-auto" in result.output


@pytest.mark.parametrize(
    ("url", "noted"),
    [
        ("http://localhost:11434/v1", True),
        ("http://127.0.0.1:11434/v1", True),
        ("http://localhost:1234/v1", False),  # LM Studio
        ("https://ollama.example.com:11434/v1", False),  # not this machine's Ollama
    ],
)
def test_setup_says_how_to_give_ollama_enough_context(
    keyring: MemoryKeyring, isolated_data_dir: Path, url: str, noted: bool
) -> None:
    # Ollama's default context is 4k tokens below 24 GiB of GPU memory, and the
    # OpenAI-compatible API cannot raise it, so setup says how.
    result = invoke(
        "setup", "--yes", "--provider", "openai_compatible", "--base-url", url,
        "--model", "llama3.3", "--price-in", "0", "--price-out", "0",
    )  # fmt: skip
    assert result.exit_code == 0, result.output
    assert ("OLLAMA_CONTEXT_LENGTH=64000" in result.output) is noted


def test_setup_stores_a_piped_key_in_the_keychain_never_in_settings(
    keyring: MemoryKeyring, isolated_data_dir: Path
) -> None:
    result = invoke(
        "setup",
        "--yes",
        "--provider",
        "anthropic",
        "--key-stdin",
        "--no-check",
        input=FAKE_ANTHROPIC_KEY + "\n",
    )
    assert result.exit_code == 0, result.output
    assert keyring.data[("questionme", "anthropic_api_key")] == FAKE_ANTHROPIC_KEY
    assert FAKE_ANTHROPIC_KEY not in settings_path().read_text()
    assert FAKE_ANTHROPIC_KEY not in result.output
    assert load_settings().default_model.model == "claude-opus-5-5"  # type: ignore[union-attr]


def test_setup_uses_a_key_already_in_the_environment(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_ANTHROPIC_KEY)
    result = invoke("setup", "--yes", "--no-check")
    assert result.exit_code == 0, result.output
    assert "using the one in your environment variable ANTHROPIC_API_KEY" in result.output
    assert load_settings().default_model.provider is ProviderKind.ANTHROPIC  # type: ignore[union-attr]
    assert keyring.data == {}


def test_setup_offers_to_copy_a_shell_only_key_to_the_keychain(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The scheduler and Claude's apps start without the shell's environment, so a key that
    is only there leaves every background review failing."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_ANTHROPIC_KEY)
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    answers = ["", "n"]  # copy to keychain: yes; exams: not now (Mingstreet is never asked)
    result = invoke(
        "setup", "--no-check", "--no-schedule", "--no-claude", input="\n".join(answers) + "\n"
    )
    assert result.exit_code == 0, result.output
    assert "Keep a copy in the system keychain?" in result.output
    assert "copied to the system keychain" in result.output
    assert keyring.data[("questionme", "anthropic_api_key")] == FAKE_ANTHROPIC_KEY
    assert FAKE_ANTHROPIC_KEY not in result.output
    assert "not taken yet" in result.output  # the "n" answered the exams question
    # Once it is in the keychain, it is not offered again.
    again = invoke("setup", "--no-check", "--no-schedule", "--no-claude", "--no-mingstreet",
                   "--no-exams", input="")  # fmt: skip
    assert "Keep a copy" not in again.output


def test_setup_without_a_terminal_says_how_to_copy_a_shell_only_key(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_ANTHROPIC_KEY)
    result = invoke("setup", "--yes", "--no-check")
    assert result.exit_code == 0, result.output
    assert 'echo "$ANTHROPIC_API_KEY" | questionme setup --key-stdin' in result.output
    assert keyring.data == {}


def test_setup_without_a_provider_or_key_explains_what_to_do(
    keyring: MemoryKeyring, isolated_data_dir: Path
) -> None:
    result = invoke("setup", "--yes", "--no-check")
    assert result.exit_code == 2
    assert "--provider" in result.output


def test_setup_refuses_a_backup_folder_inside_git(
    keyring: MemoryKeyring, isolated_data_dir: Path, tmp_path: Path
) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    result = invoke("setup", "--yes", "--provider", "mock", "--backup-dir", str(repo / "b"))
    assert result.exit_code == 2
    assert "Refused backup folder" in result.output
    assert not settings_path().exists()


def test_setup_refuses_a_data_folder_inside_git(
    keyring: MemoryKeyring, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    monkeypatch.setenv("QUESTIONME_DATA_DIR", str(repo / "data"))
    result = invoke("setup", "--yes", "--provider", "mock")
    assert result.exit_code == 2
    assert not (repo / "data").exists()


def test_interactive_setup_asks_only_what_it_cannot_find(
    keyring: MemoryKeyring, isolated_data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    # Nothing is detected, so it asks for the provider and the key, and nothing else: the
    # model has a default, the SEC contact comes from git, backups are a flag, and Mingstreet
    # is never brought up without its add-on.
    answers = [
        "anthropic",  # provider
        FAKE_ANTHROPIC_KEY,  # key
        "n",  # exams: not now
    ]
    result = invoke(
        "setup", "--no-check", "--backup-dir", str(tmp_path / "backups"),
        input="\n".join(answers) + "\n",
    )  # fmt: skip
    assert result.exit_code == 0, result.output
    s = load_settings()
    assert s.default_model is not None
    assert s.default_model.model == "claude-opus-5-5"
    assert s.sec_edgar is not None
    assert s.sec_edgar.name == "Git Name"
    assert s.backup.folder == (tmp_path / "backups").resolve()
    assert FAKE_ANTHROPIC_KEY not in result.output
    assert "Contact name" not in result.output
    assert "Mingstreet" not in result.output
    assert "not taken yet" in result.output
    assert "Health check" in result.output
    # Run again: everything is found, so nothing is asked at all.
    again = invoke("setup", "--no-check", "--no-mingstreet", "--no-exams", input="")
    assert again.exit_code == 0, again.output
    assert "Model provider: anthropic" in again.output
    assert "using the one in your system keychain" in again.output


def test_setup_check_failure_is_reported(keyring: MemoryKeyring, isolated_data_dir: Path) -> None:
    # A tiny per-review cap does not apply; a zero monthly cap refuses the test call.
    result = invoke("setup", "--yes", "--provider", "mock", "--monthly-cap", "0", "--check")
    assert result.exit_code == 1
    assert "Test call failed" in result.output
    assert "cap" in result.output


def test_setup_starts_no_exams_after_a_failed_test_call(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every exam call would fail the same way as the test call (a missing or wrong key),
    so setup used to start 435 doomed calls in the background and report them as running."""
    from questionme.onboarding import steps

    started: list[object] = []

    def start(*args: object) -> steps.StepResult:
        started.append(args)
        return steps.StepResult("Exams", True, "running in the background")

    monkeypatch.setattr(steps, "start_exams_in_background", start)
    # Anthropic with no key anywhere: the test call fails before any network call.
    result = invoke("setup", "--yes", "--provider", "anthropic", "--check", "--exams")
    assert result.exit_code == 1
    assert "Test call failed" in result.output
    assert started == []
    assert "not started, because the test call failed" in result.output
    assert "questionme exams run" in result.output

    # When the model works, the same step starts them.
    settings = load_settings()
    setup_cmd._background_steps(
        settings, isolated_data_dir, claude=False, schedule=False, exams=True, interactive=False
    )
    assert len(started) == 1


def test_setup_offers_exams_with_their_cost_and_no_by_default(
    isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exams are a one-time cost that most people never pay: setup says what they cost before
    asking, and pressing Enter does not start them."""
    from questionme.config.settings import ModelChoice, ProviderKind, Settings
    from questionme.onboarding import steps

    started: list[object] = []
    asked: list[tuple[str, bool]] = []

    def start(*args: object) -> steps.StepResult:
        started.append(args)
        return steps.StepResult("Exams", True, "running in the background")

    def confirm(text: str, default: bool = False, **_: object) -> bool:
        asked.append((text, default))
        return default

    monkeypatch.setattr(steps, "start_exams_in_background", start)
    monkeypatch.setattr(steps, "brew_can_install_notifier", lambda: False)
    monkeypatch.setattr(setup_cmd.typer, "confirm", confirm)
    monkeypatch.setattr(
        steps, "shipped_models", lambda settings: [("anthropic", "claude-haiku-5-5")]
    )
    settings = Settings(
        default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-opus-5-5")
    )
    setup_cmd._background_steps(
        settings, isolated_data_dir, claude=False, schedule=False, exams=None, interactive=True
    )
    out = capsys.readouterr().out
    ((question, default),) = asked
    assert default is False
    assert started == []
    # 435 questions at Opus 5.5 prices ($4 / $20), about 2,700 tokens written each.
    assert "about $25 at your model's prices" in question
    assert "QuestionMe ships exam results for anthropic claude-haiku-5-5" in out
    # It says why they are worth taking before it asks.
    assert steps.exams_why() in out
    assert out.index(steps.exams_why()) < out.index("QuestionMe ships exam results")
    assert "not taken yet: `questionme exams run`" in out


# -- data commands ------------------------------------------------------------------------


def test_export_import_backup_bundle_and_costs(
    keyring: MemoryKeyring, isolated_data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert invoke("setup", "--yes", "--provider", "mock", "--check").exit_code == 0
    with Store.open() as store:
        store.targets.add(target())

    out = tmp_path / "exports" / "e.zip"
    result = invoke("export", str(out))
    assert result.exit_code == 0, result.output
    assert "Exported 2 records" in result.output

    result = invoke("costs")
    assert result.exit_code == 0, result.output
    assert "mock/mock-1.0.0: 1 calls" in result.output
    assert "setup:check" in result.output

    result = invoke("backup", "run", "--to", str(tmp_path / "backups"))
    assert result.exit_code == 0, result.output
    assert "Backed up 2 records" in result.output
    blocker = tmp_path / "not-a-folder"
    blocker.write_text("x")
    result = invoke("backup", "run", "--to", str(blocker))  # was a FileExistsError traceback
    assert result.exit_code == 1, result.output
    assert "Backup failed: cannot write to" in result.output

    result = invoke("bundle", "--out", str(tmp_path / "bundle.zip"))
    assert result.exit_code == 0, result.output

    other = tmp_path / "other-data"
    monkeypatch.setenv("QUESTIONME_DATA_DIR", str(other))
    result = invoke("import", str(out), "--dry-run")
    assert result.exit_code == 0, result.output
    assert "Would add 2 records" in result.output
    result = invoke("import", str(out))
    assert result.exit_code == 0, result.output
    assert "settings: imported" in result.output
    with Store.open(other) as store:
        assert store.targets.count() == 1
        assert store.cost_records.count() == 1


def test_backup_status_and_schedule_need_a_folder(
    keyring: MemoryKeyring, isolated_data_dir: Path
) -> None:
    result = invoke("backup", "status")
    assert result.exit_code == 0, result.output
    assert "No backup folder" in result.output
    result = invoke("backup", "schedule", "--dry-run")
    assert result.exit_code == 2


def test_import_of_a_non_archive_fails_cleanly(isolated_data_dir: Path, tmp_path: Path) -> None:
    bogus = tmp_path / "bogus.zip"
    bogus.write_text("not a zip")
    result = invoke("import", str(bogus))
    assert result.exit_code == 1
    assert "not a QuestionMe archive" in result.output


def test_costs_for_a_past_month(isolated_data_dir: Path) -> None:
    result = invoke("costs", "--month", "2026-01")
    assert result.exit_code == 0, result.output
    assert "2026-01: $0.0000" in result.output
    assert invoke("costs", "--month", "January").exit_code != 0


def test_setup_refuses_a_bad_base_url_and_keeps_other_provider_settings(
    keyring: MemoryKeyring, isolated_data_dir: Path
) -> None:
    from questionme.config.settings import ProviderConfig, save_settings

    s = load_settings().model_copy(
        update={"providers": {ProviderKind.ANTHROPIC: ProviderConfig(timeout_s=1800)}}
    )
    save_settings(s)
    keyring.set_password("questionme", "anthropic_api_key", FAKE_ANTHROPIC_KEY)
    result = invoke(
        "setup", "--yes", "--provider", "anthropic", "--base-url", "ftp://proxy", "--no-check"
    )
    assert result.exit_code == 2
    assert "Invalid --base-url" in result.output

    result = invoke(
        "setup",
        "--yes",
        "--provider",
        "anthropic",
        "--base-url",
        "https://gw.example",
        "--no-check",
    )
    assert result.exit_code == 0, result.output
    cfg = load_settings().provider_config(ProviderKind.ANTHROPIC)
    assert cfg.base_url == "https://gw.example"
    assert cfg.timeout_s == 1800


def test_a_piped_key_replaces_the_stored_one(
    keyring: MemoryKeyring, isolated_data_dir: Path
) -> None:
    keyring.set_password("questionme", "anthropic_api_key", "sk-ant-old-" + "a" * 40)
    result = invoke(
        "setup",
        "--yes",
        "--provider",
        "anthropic",
        "--key-stdin",
        "--no-check",
        input=FAKE_ANTHROPIC_KEY + "\n",
    )
    assert result.exit_code == 0, result.output
    assert keyring.data[("questionme", "anthropic_api_key")] == FAKE_ANTHROPIC_KEY


def test_setup_connects_mingstreet_and_signs_in_once(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from questionme.connectors import oauth
    from questionme.onboarding import mingstreet as ms

    url = "https://fake-mingstreet.example/mcp"
    monkeypatch.setattr(ms, "detect_url", lambda **kw: url)  # as Claude Code lists it
    monkeypatch.setattr(ms, "addon_installed", lambda: True)  # the private add-on is installed
    # Without a terminal there is no browser sign-in: it is added and says what is left.
    out = invoke("setup", "--yes", "--provider", "mock", "--no-check")
    assert out.exit_code == 0, out.output
    assert "found its address in Claude Code" in out.output
    assert "needs one browser sign-in" in out.output
    cfg = ms.current(load_settings())
    assert cfg is not None
    assert cfg.url == url
    assert cfg.auth == "oauth"

    # In a terminal, setup signs in once, then checks one read.
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    signed: list[str] = []
    state = {"in": False}

    async def fake_sign_in(config, *, open_browser, **kw):
        signed.append(config.url)
        state["in"] = True
        return ["mcp:mingstreet/get_data_health"]

    async def fake_check(config):
        return "data as of 2026-12-03 16:10 UTC"

    monkeypatch.setattr(oauth, "sign_in", fake_sign_in)
    monkeypatch.setattr(ms, "signed_in", lambda config: state["in"])
    monkeypatch.setattr(ms, "check", fake_check)
    out = invoke("setup", "--no-check", "--no-exams", input="")
    assert out.exit_code == 0, out.output
    assert signed == [url]
    assert "Mingstreet: connected (data as of 2026-12-03 16:10 UTC)" in out.output
    # Run again: already signed in, so no browser.
    out = invoke("setup", "--no-check", "--no-exams", input="")
    assert signed == [url]
    assert "Mingstreet: connected" in out.output
    assert "Mingstreet: Mingstreet" not in out.output


def test_setup_can_skip_mingstreet(keyring: MemoryKeyring, isolated_data_dir: Path) -> None:
    out = invoke("setup", "--yes", "--provider", "mock", "--no-mingstreet")
    assert out.exit_code == 0, out.output
    from questionme.onboarding import mingstreet as ms

    assert ms.current(load_settings()) is None


def test_setup_never_brings_mingstreet_up_without_its_add_on(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Mingstreet is one person's site. Everyone else installs the public package alone and
    must never be asked for its address, signed in to it or told it is off: not even when
    their Claude Code happens to list a server of that name."""
    from questionme.onboarding import mingstreet as ms

    assert not ms.addon_installed()  # this checkout has no add-on
    asked: list[str] = []
    monkeypatch.setattr(
        ms, "detect_url", lambda **kw: asked.append("detect") or "https://x.example"
    )
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    out = invoke("setup", "--provider", "mock", "--no-check", input="n\n")  # exams: not now
    assert out.exit_code == 0, out.output
    assert "Mingstreet" not in out.output
    assert asked == []
    assert ms.current(load_settings()) is None


def test_setup_connects_mingstreet_when_asked_even_without_the_add_on(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from questionme.onboarding import mingstreet as ms

    url = "https://fake-mingstreet.example/mcp"
    monkeypatch.setattr(ms, "detect_url", lambda **kw: url)
    out = invoke("setup", "--yes", "--provider", "mock", "--no-check", "--mingstreet")
    assert out.exit_code == 0, out.output
    assert "found its address in Claude Code" in out.output
    cfg = ms.current(load_settings())
    assert cfg is not None
    assert cfg.url == url
    # Once connected, running setup again keeps it, with no flag and no add-on.
    monkeypatch.setattr(ms, "signed_in", lambda config: True)

    async def fake_check(config):
        return "data as of 2026-12-03 16:10 UTC"

    monkeypatch.setattr(ms, "check", fake_check)
    again = invoke("setup", "--yes", "--no-check")
    assert again.exit_code == 0, again.output
    assert "Mingstreet: connected (data as of 2026-12-03 16:10 UTC)" in again.output
    assert ms.current(load_settings()) is not None


# -- a refused key (HTTP 401) -------------------------------------------------------------

BAD_KEY = "sk-ant-" + "wrong-" + "b" * 40


class _KeyCheckingClient:
    """Answers the test call only with ``good``; any other key gets Anthropic's 401."""

    def __init__(self, secrets: SecretStore, good: str, calls: list[str]) -> None:
        self._secrets, self._good, self._calls = secrets, good, calls

    async def ask(self, purpose: str, prompt: str, **kw):
        from types import SimpleNamespace

        from questionme.config.secrets import SecretName
        from questionme.models.base import ModelError

        found = self._secrets.get(SecretName.ANTHROPIC_API_KEY)
        key = found.value.get_secret_value() if found else ""
        self._calls.append("good" if key == self._good else "bad")
        if key != self._good:
            raise ModelError(
                "anthropic returned HTTP 401 for model 'claude-opus-5-5': authentication_error",
                status_code=401,
            )
        return SimpleNamespace(
            cost_line="$0.0001", response=SimpleNamespace(model="claude-opus-5-5")
        )


@pytest.fixture
def key_checking_client(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    from questionme.models import registry

    calls: list[str] = []
    monkeypatch.setattr(
        registry,
        "build_client",
        lambda store, settings, secrets: _KeyCheckingClient(secrets, FAKE_ANTHROPIC_KEY, calls),
    )
    return calls


def test_a_refused_key_is_replaced_on_the_spot(
    keyring: MemoryKeyring,
    isolated_data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    key_checking_client: list[str],
) -> None:
    """The stored key was mistyped. Setup used to keep using it and say "run setup again",
    which used it again; now it asks for the right key, stores it and tests again."""
    keyring.set_password("questionme", "anthropic_api_key", BAD_KEY)
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    answers = [FAKE_ANTHROPIC_KEY, "n"]  # the right key; exams: not now
    out = invoke(
        "setup", "--provider", "anthropic", "--check", "--no-schedule", "--no-claude",
        input="\n".join(answers) + "\n",
    )  # fmt: skip
    assert out.exit_code == 0, out.output
    assert key_checking_client == ["bad", "good"]
    assert "HTTP 401" in out.output
    assert "anthropic did not accept the key. Paste the right anthropic API key" in out.output
    assert "Test call worked" in out.output
    assert keyring.data[("questionme", "anthropic_api_key")] == FAKE_ANTHROPIC_KEY
    assert FAKE_ANTHROPIC_KEY not in out.output
    assert BAD_KEY not in out.output
    # The exams are offered now that the model answers (declined here).
    assert "not taken yet" in out.output


def test_a_refused_key_can_be_left_for_later(
    keyring: MemoryKeyring,
    isolated_data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    key_checking_client: list[str],
) -> None:
    keyring.set_password("questionme", "anthropic_api_key", BAD_KEY)
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    out = invoke(
        "setup", "--provider", "anthropic", "--check", "--no-schedule", "--no-claude", input="\n"
    )
    assert out.exit_code == 1
    assert key_checking_client == ["bad"]
    assert "Replace it later with `questionme setup --replace-key`." in out.output
    assert "questionme setup --replace-key`, then `questionme exams run`" in out.output
    assert keyring.data[("questionme", "anthropic_api_key")] == BAD_KEY


def test_a_wrong_key_typed_again_is_asked_for_again(
    keyring: MemoryKeyring,
    isolated_data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    key_checking_client: list[str],
) -> None:
    keyring.set_password("questionme", "anthropic_api_key", BAD_KEY)
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    answers = [BAD_KEY + "c", FAKE_ANTHROPIC_KEY, "n"]
    out = invoke(
        "setup", "--provider", "anthropic", "--check", "--no-schedule", "--no-claude",
        input="\n".join(answers) + "\n",
    )  # fmt: skip
    assert out.exit_code == 0, out.output
    assert key_checking_client == ["bad", "bad", "good"]
    assert keyring.data[("questionme", "anthropic_api_key")] == FAKE_ANTHROPIC_KEY


def test_a_refused_key_without_a_terminal_names_the_command(
    keyring: MemoryKeyring, isolated_data_dir: Path, key_checking_client: list[str]
) -> None:
    keyring.set_password("questionme", "anthropic_api_key", BAD_KEY)
    out = invoke("setup", "--yes", "--provider", "anthropic", "--check")
    assert out.exit_code == 1
    assert key_checking_client == ["bad"]
    assert "Replace it with `questionme setup --replace-key`." in out.output
    assert keyring.data[("questionme", "anthropic_api_key")] == BAD_KEY


def test_a_refused_key_from_the_shell_is_not_replaced_in_the_keychain(
    keyring: MemoryKeyring,
    isolated_data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    key_checking_client: list[str],
) -> None:
    """The variable is read before the keychain, so a new key there would change nothing."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", BAD_KEY)
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    answers = ["n", "n"]  # copy the shell's key to the keychain: no; exams: not now
    out = invoke(
        "setup", "--provider", "anthropic", "--check", "--no-schedule", "--no-claude",
        input="\n".join(answers) + "\n",
    )  # fmt: skip
    assert out.exit_code == 1
    assert key_checking_client == ["bad"]
    assert "the key in your environment variable ANTHROPIC_API_KEY" in out.output
    assert "Paste the right" not in out.output
    assert keyring.data == {}


def test_replace_key_asks_for_a_new_key_up_front(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The command the user is given after a 401."""
    keyring.set_password("questionme", "anthropic_api_key", BAD_KEY)
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    out = invoke(
        "setup", "--replace-key", "--no-check", "--no-schedule", "--no-claude",
        input=FAKE_ANTHROPIC_KEY + "\nn\n",
    )  # fmt: skip
    assert out.exit_code == 0, out.output
    assert "anthropic API key" in out.output
    assert keyring.data[("questionme", "anthropic_api_key")] == FAKE_ANTHROPIC_KEY


def test_setup_for_a_hosted_compatible_api_warns_without_a_price_and_saves_one(
    keyring: MemoryKeyring, isolated_data_dir: Path
) -> None:
    from questionme.models.client import price_table_from

    common = (
        "setup",
        "--yes",
        "--provider",
        "openai_compatible",
        "--base-url",
        "https://api.deepseek.com",
        "--model",
        "deepseek-v4-pro",
        "--no-check",
        "--no-mingstreet",
        "--no-claude",
        "--no-schedule",
        "--no-exams",
    )
    out = invoke(*common)
    assert out.exit_code == 0, out.output
    assert "no price for openai_compatible / deepseek-v4-pro" in out.output
    assert "price: unknown" in out.output

    out = invoke(*common, "--price-in", "0.5", "--price-out", "2")
    assert out.exit_code == 0, out.output
    assert "price: unknown" not in out.output
    s = load_settings()
    entry = price_table_from(s).lookup(
        "openai_compatible", "deepseek-v4-pro", base_url="https://api.deepseek.com"
    )
    assert entry is not None
    assert (entry.base.input_per_mtok, entry.base.output_per_mtok) == (0.5, 2)

    # Setting it again replaces the price rather than adding a second one.
    out = invoke(*common, "--price-in", "0.6", "--price-out", "2.4")
    assert out.exit_code == 0, out.output
    assert len(load_settings().prices) == 1

    out = invoke(*common, "--price-in", "0.6")
    assert out.exit_code == 2
    assert "Give both --price-in and --price-out." in out.output


def test_interactive_setup_asks_for_a_missing_price(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(setup_cmd, "_stdin_is_tty", lambda: True)
    out = invoke(
        "setup",
        "--provider",
        "openai_compatible",
        "--base-url",
        "https://openrouter.ai/api/v1",
        "--model",
        "some/new-model",
        "--no-check",
        "--no-mingstreet",
        "--no-claude",
        "--no-schedule",
        "--no-exams",
        # server URL, key (skip), input price, output price, then defaults for the rest
        input="\n\n1.25\n10\n" + "\n" * 10,
    )
    assert out.exit_code == 0, out.output
    (price,) = load_settings().prices
    assert (price.model, price.input_per_mtok, price.output_per_mtok) == (
        "some/new-model",
        1.25,
        10,
    )


def test_setup_says_where_the_sec_contact_came_from(
    keyring: MemoryKeyring, isolated_data_dir: Path
) -> None:
    out = invoke("setup", "--yes", "--provider", "mock", "--no-check", "--no-mingstreet")
    assert out.exit_code == 0, out.output
    assert "SEC contact: Git Name <git@example.com>, from your git settings" in out.output
    # Once saved it is the user's own setting, not git's: no notice on the next run.
    out = invoke("setup", "--yes", "--no-check", "--no-mingstreet")
    assert "from your git settings" not in out.output


def test_a_new_mingstreet_address_drops_the_old_sign_in(
    keyring: MemoryKeyring, isolated_data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The old server's token must never be sent to a new address (focused audit)."""
    from questionme.onboarding import mingstreet as ms

    old, new = "https://fake-mingstreet.example/mcp", "https://other-mingstreet.example/mcp"
    forgotten: list[str | None] = []
    monkeypatch.setattr(ms, "forget_sign_in", lambda cfg: forgotten.append(cfg.url))
    out = invoke("setup", "--yes", "--provider", "mock", "--no-check", "--mingstreet-url", old)
    assert out.exit_code == 0, out.output
    assert forgotten == []
    out = invoke("setup", "--yes", "--no-check", "--mingstreet-url", old + "/")
    assert forgotten == []  # the same address
    out = invoke("setup", "--yes", "--no-check", "--mingstreet-url", new)
    assert out.exit_code == 0, out.output
    assert forgotten == [new]
    assert "needs one browser sign-in" in out.output
