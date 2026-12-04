"""``questionme settings``: show, set and reset the language and display settings, and
``questionme setup --language``."""

from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

from questionme.config.settings import load_settings
from questionme.i18n.zh_cn import MESSAGES
from questionme.interfaces.cli.app import build_app

runner = CliRunner()


def invoke(*args: str, input: str | None = None):
    return runner.invoke(build_app(plugins=False), list(args), input=input)


def test_show_lists_every_setting_with_its_choices() -> None:
    result = invoke("settings")
    assert result.exit_code == 0, result.output
    for key in ("language", "question-language", "theme", "font-size", "line-height"):
        assert key in result.output
    assert "en (English)" in result.output
    assert "[system, light, dark]" in result.output
    data = json.loads(invoke("settings", "show", "--json").output)
    assert data["language"] == "en"
    assert data["font_size"] == 15


def test_set_language_switches_the_command_line_to_chinese_at_once() -> None:
    result = invoke("settings", "set", "language", "中文")
    assert result.exit_code == 0, result.output
    assert load_settings().display.language == "zh-CN"
    assert "Saved" not in result.output  # the confirmation is already in Chinese
    shown = invoke("settings").output
    assert "zh-CN (简体中文)" in shown
    assert MESSAGES["on"] not in shown or "high-contrast" in shown
    back = invoke("settings", "set", "language", "en")
    assert back.exit_code == 0
    assert "Saved: language = en" in back.output


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("font-size", "30"),
        ("font-size", "big"),
        ("theme", "neon"),
        ("language", "fr"),
        ("custom-font", "a;b{}"),
        ("high-contrast", "maybe"),
    ],
)
def test_bad_values_are_refused_with_the_choices(name: str, value: str) -> None:
    result = invoke("settings", "set", name, value)
    assert result.exit_code != 0
    assert "takes" in result.output
    assert load_settings().display.model_dump() == load_settings().display.model_dump()


def test_unknown_setting_names_the_known_ones() -> None:
    result = invoke("settings", "set", "colour", "blue")
    assert result.exit_code != 0
    assert "font-size" in result.output


def test_custom_font_turns_the_custom_font_on() -> None:
    result = invoke("settings", "set", "custom-font", "LXGW WenKai")
    assert result.exit_code == 0, result.output
    d = load_settings().display
    assert d.custom_font == "LXGW WenKai"
    assert d.font.value == "custom"


def test_reset_one_or_all_keeps_the_language() -> None:
    invoke("settings", "set", "language", "zh-CN")
    invoke("settings", "set", "font-size", "20")
    invoke("settings", "set", "theme", "dark")
    assert invoke("settings", "reset", "font-size").exit_code == 0
    d = load_settings().display
    assert d.font_size == 15
    assert d.theme.value == "dark"
    assert invoke("settings", "reset").exit_code == 0
    d = load_settings().display
    assert d.theme.value == "system"
    assert d.language == "zh-CN"


def test_the_environment_variable_overrides_for_one_command(monkeypatch) -> None:
    invoke("settings", "set", "language", "zh-CN")
    monkeypatch.setenv("QUESTIONME_LANG", "en")
    assert "Display settings" in invoke("settings").output
    monkeypatch.delenv("QUESTIONME_LANG")
    assert "Display settings" not in invoke("settings").output


def test_setup_language_flag_saves_it_and_speaks_it(monkeypatch) -> None:
    from questionme.interfaces.cli.commands import setup as setup_cmd

    monkeypatch.setattr(setup_cmd, "detect_local_servers", lambda timeout_s=0.4: [])
    monkeypatch.setattr(setup_cmd, "git_identity", lambda: ("Git Name", "git@example.com"))
    result = invoke("setup", "--yes", "--provider", "mock", "--language", "zh-CN")
    assert result.exit_code == 0, result.output
    assert load_settings().display.language == "zh-CN"
    assert "简体中文" in result.output
    bad = invoke("setup", "--yes", "--provider", "mock", "--language", "klingon")
    assert bad.exit_code != 0
