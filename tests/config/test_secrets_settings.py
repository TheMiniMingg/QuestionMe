from __future__ import annotations

import json
import stat
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from questionme.config.paths import UnsafeLocationError
from questionme.config.secrets import (
    KeychainUnavailableError,
    MissingSecretError,
    SecretError,
    SecretName,
    SecretSource,
    SecretStore,
    looks_like_secret,
)
from questionme.config.settings import (
    BackupSettings,
    ModelChoice,
    ProviderConfig,
    ProviderKind,
    SecEdgarContact,
    Settings,
    SettingsError,
    SourcePolicy,
    load_settings,
    save_settings,
    settings_path,
)

from fakes import FAKE_ANTHROPIC_KEY, BrokenKeyring, MemoryKeyring

# -- secrets ------------------------------------------------------------------------------


def test_env_wins_over_keychain_and_questionme_var_wins_over_provider_var() -> None:
    ring = MemoryKeyring()
    ring.set_password("questionme", "anthropic_api_key", "from-keychain-123")
    store = SecretStore(
        environ={"ANTHROPIC_API_KEY": "from-provider-var", "QUESTIONME_ANTHROPIC_API_KEY": "ours"},
        keyring_backend=ring,
    )
    found = store.get(SecretName.ANTHROPIC_API_KEY)
    assert found is not None
    assert found.value.get_secret_value() == "ours"
    assert found.source is SecretSource.ENV
    assert "QUESTIONME_ANTHROPIC_API_KEY" in found.where

    store = SecretStore(environ={}, keyring_backend=ring)
    found = store.get(SecretName.ANTHROPIC_API_KEY)
    assert found is not None
    assert found.source is SecretSource.KEYCHAIN


def test_values_never_print() -> None:
    store = SecretStore(environ={"ANTHROPIC_API_KEY": FAKE_ANTHROPIC_KEY}, use_keyring=False)
    found = store.get(SecretName.ANTHROPIC_API_KEY)
    assert FAKE_ANTHROPIC_KEY not in repr(found)
    assert FAKE_ANTHROPIC_KEY not in str(store.status())


def test_set_and_delete_through_the_keychain() -> None:
    ring = MemoryKeyring()
    store = SecretStore(environ={}, keyring_backend=ring)
    store.set(SecretName.FRED_API_KEY, "  abcdef123456  ")
    assert ring.data[("questionme", "fred_api_key")] == "abcdef123456"
    assert store.require(SecretName.FRED_API_KEY).get_secret_value() == "abcdef123456"
    assert store.delete(SecretName.FRED_API_KEY)
    with pytest.raises(MissingSecretError, match="FRED_API_KEY"):
        store.require(SecretName.FRED_API_KEY)


@pytest.mark.parametrize("bad", ["", "   ", "two\nlines", "x" * 5000])
def test_bad_values_are_refused(bad: str) -> None:
    store = SecretStore(environ={}, keyring_backend=MemoryKeyring())
    with pytest.raises(SecretError):
        store.set(SecretName.FRED_API_KEY, bad)


def test_no_keychain_means_env_only() -> None:
    store = SecretStore(environ={"QUESTIONME_NO_KEYRING": "1"}, keyring_backend=MemoryKeyring())
    assert not store.keychain_available()
    with pytest.raises(KeychainUnavailableError, match="QUESTIONME_FRED_API_KEY"):
        store.set(SecretName.FRED_API_KEY, "abcdef123456")


def test_a_broken_keychain_reads_as_missing_and_refuses_writes() -> None:
    store = SecretStore(environ={}, keyring_backend=BrokenKeyring())
    assert store.get(SecretName.ANTHROPIC_API_KEY) is None
    with pytest.raises(KeychainUnavailableError):
        store.set(SecretName.ANTHROPIC_API_KEY, FAKE_ANTHROPIC_KEY)


def test_looks_like_secret() -> None:
    assert looks_like_secret(f"key = {FAKE_ANTHROPIC_KEY}")
    assert looks_like_secret("ghp_" + "a" * 36)
    assert not looks_like_secret("claude-opus-5-5 http://localhost:11434/v1 50.00")


# -- settings -----------------------------------------------------------------------------


def test_defaults_when_nothing_is_saved(isolated_data_dir: Path) -> None:
    s = load_settings()
    assert s.default_model is None
    assert s.spend.per_review_usd == Decimal("2.00")
    with pytest.raises(SettingsError, match="questionme setup"):
        s.model_for("map")


def test_save_and_load_round_trip_with_owner_only_permissions(isolated_data_dir: Path) -> None:
    s = Settings(
        default_model=ModelChoice(provider=ProviderKind.ANTHROPIC, model="claude-opus-5-5"),
        sec_edgar=SecEdgarContact(name="Test User", email="test@example.com"),
        source_policies={"mcp:mingstreet": SourcePolicy.LOCAL_ONLY},
    )
    path = save_settings(s)
    assert path == settings_path()
    assert load_settings() == s
    if sys.platform != "win32":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert json.loads(path.read_text())["default_model"]["model"] == "claude-opus-5-5"


def test_settings_refuse_anything_that_looks_like_a_key(isolated_data_dir: Path) -> None:
    s = Settings(default_model=ModelChoice(provider=ProviderKind.MOCK, model=FAKE_ANTHROPIC_KEY))
    with pytest.raises(SettingsError, match="keychain"):
        save_settings(s)
    assert not settings_path().exists()

    s = Settings(sec_edgar=SecEdgarContact(name="ok-name-12345678", email="a@b.co"))
    with pytest.raises(SettingsError):
        save_settings(s, known_secrets=["ok-name-12345678"])


def test_base_url_may_not_carry_credentials() -> None:
    with pytest.raises(ValidationError):
        ProviderConfig(base_url="https://user:pass@example.com/v1")
    with pytest.raises(ValidationError):
        ProviderConfig(base_url="https://example.com/v1?api_key=abc")
    assert (
        ProviderConfig(base_url="http://localhost:11434/v1/").base_url
        == "http://localhost:11434/v1"
    )


def test_compatible_provider_requires_a_base_url() -> None:
    with pytest.raises(ValidationError):
        Settings(default_model=ModelChoice(provider=ProviderKind.OPENAI_COMPATIBLE, model="llama"))


def test_backup_folder_inside_git_is_refused(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    with pytest.raises((UnsafeLocationError, ValidationError)):
        BackupSettings(folder=repo / "backups")


def test_settings_folder_inside_git_is_refused(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    with pytest.raises(UnsafeLocationError):
        save_settings(Settings(), repo / "data")


def test_source_policy_prefix_matching() -> None:
    s = Settings(
        source_policies={
            "mcp:mingstreet": SourcePolicy.LOCAL_ONLY,
            "mcp:mingstreet/get_journal": SourcePolicy.NEVER,
        }
    )
    assert s.source_policy("mcp:mingstreet/get_stock") is SourcePolicy.LOCAL_ONLY
    assert s.source_policy("mcp:mingstreet/get_journal") is SourcePolicy.NEVER
    assert s.source_policy("mcp:mingstreetx") is SourcePolicy.ANY_MODEL


def test_corrupt_settings_file_is_a_clear_error(isolated_data_dir: Path) -> None:
    isolated_data_dir.mkdir(parents=True)
    settings_path().write_text("{not json")
    with pytest.raises(SettingsError, match="not valid") as caught:
        load_settings()
    # `questionme setup` reads the same file, so the error says how to get out of it.
    assert "move it aside" in str(caught.value)


@pytest.mark.parametrize("kind", ["not_utf8", "a_folder"])
def test_unreadable_settings_file_is_a_clear_error(isolated_data_dir: Path, kind: str) -> None:
    isolated_data_dir.mkdir(parents=True)
    if kind == "not_utf8":
        settings_path().write_bytes(b'{"format_version": 1, "x": "\xff"}')
    else:
        settings_path().mkdir()
    with pytest.raises(SettingsError, match="could not be read") as caught:
        load_settings()
    assert "questionme setup" in str(caught.value)


def test_setup_with_a_broken_settings_file_says_how_to_recover(isolated_data_dir: Path) -> None:
    from typer.testing import CliRunner

    from questionme.interfaces.cli.app import build_app

    isolated_data_dir.mkdir(parents=True)
    settings_path().write_bytes(b"\xff\xfe")
    result = CliRunner().invoke(
        build_app(plugins=False), ["setup", "--yes", "--provider", "mock", "--no-schedule"]
    )
    assert result.exit_code == 2, result.output
    assert "move it aside" in result.output


# Fake values, built at runtime so no key-shaped literal sits in the repo.
GH_VALUE = "env-" + "gh"
MINE_VALUE = "env-" + "mine"


def test_lookup_by_the_name_a_setting_gives() -> None:
    ring = MemoryKeyring()
    ring.set_password("questionme", "mingstreet_readonly", "kc-" + "value")
    store = SecretStore(
        environ={"GITHUB_TOKEN": GH_VALUE, "MY_TOKEN": MINE_VALUE},
        keyring_backend=ring,
    )
    assert store.lookup("GITHUB_TOKEN") == GH_VALUE
    assert store.lookup("github_token") == GH_VALUE
    assert store.lookup("MY_TOKEN") == MINE_VALUE
    assert store.lookup("mingstreet_readonly") == "kc-" + "value"
    assert store.lookup("missing") is None
    assert store.lookup("two words") is None


def test_connector_settings_are_validated_and_kept_plain(isolated_data_dir: Path) -> None:
    s = Settings(connectors={"github_repos": ["owner/repo"], "web_domains": ["example.com"]})
    save_settings(s)
    loaded = load_settings()
    assert loaded.connector_settings().github_repos == ["owner/repo"]
    with pytest.raises(ValidationError):
        Settings(connectors={"no_such_field": 1})


def test_a_setting_from_a_newer_version_is_named_with_what_to_do(isolated_data_dir: Path) -> None:
    """The guides follow main; an older install meeting a newer setting (say `priorities`)
    used to show only pydantic's "Extra inputs are not permitted"."""
    isolated_data_dir.mkdir(parents=True)
    settings_path().write_text(json.dumps({"format_version": 1, "shiny_new_setting": []}))
    with pytest.raises(SettingsError) as err:
        load_settings()
    text = str(err.value)
    assert "does not know 'shiny_new_setting'" in text
    assert "newer version" in text
    assert "docs/install.md" in text
    assert "move it aside" in text
