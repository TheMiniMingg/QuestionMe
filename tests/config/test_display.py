"""Display settings: language, theme, font, size and spacing, saved in settings.json."""

from __future__ import annotations

import json

import pytest

from questionme.config.display import (
    AUTO,
    DisplaySettings,
    FontChoice,
    Theme,
    load_display,
    parse_value,
    save_display,
    with_changes,
)
from questionme.config.paths import data_dir
from questionme.config.settings import SettingsError, load_settings
from questionme.present.theme import page_css, preview_css, root_attrs


def test_defaults_are_english_system_theme_and_auto_question_language() -> None:
    d = DisplaySettings()
    assert d.language == "en"
    assert d.question_language == AUTO
    assert d.questions_in() == "en"
    assert with_changes(d, {"language": "zh-CN"}).questions_in() == "zh-CN"
    assert with_changes(d, {"language": "zh-CN", "question_language": "en"}).questions_in() == "en"


@pytest.mark.parametrize("typed", ["zh", "zh-cn", "zh_CN.UTF-8", "zh-Hans", "中文", "简体中文"])
def test_language_accepts_the_ways_people_write_it(typed: str) -> None:
    assert DisplaySettings(language=typed).language == "zh-CN"


@pytest.mark.parametrize("typed", ["fr", "zh-TW", "zh-Hant", ""])
def test_unsupported_languages_are_refused(typed: str) -> None:
    with pytest.raises(ValueError, match="language"):
        DisplaySettings(language=typed)


@pytest.mark.parametrize(
    "name",
    [
        'Evil"; } body { display:none',
        "x</style><script>alert(1)</script>",
        "a;b",
        "{font}",
        "back\\slash",
        "url(x)",
    ],
)
def test_a_custom_font_name_can_never_end_the_css(name: str) -> None:
    with pytest.raises(ValueError, match="font name"):
        DisplaySettings(font=FontChoice.CUSTOM, custom_font=name)


@pytest.mark.parametrize("name", ["Avenir Next", "LXGW WenKai", "霞鹜文楷", "Source Han Sans SC"])
def test_real_font_names_are_kept(name: str) -> None:
    d = DisplaySettings(font=FontChoice.CUSTOM, custom_font=name)
    assert f'"{name}"' in page_css(d)


def test_sizes_are_bounded() -> None:
    for bad in ({"font_size": 11}, {"font_size": 25}, {"line_height": 1.0}, {"line_height": 3}):
        with pytest.raises(ValueError, match=r"greater than|less than"):
            DisplaySettings.model_validate(bad)


def test_parse_value_reads_typed_text() -> None:
    assert parse_value("font_size", "17px") == 17
    assert parse_value("line_height", "1.7") == 1.7
    assert parse_value("high_contrast", "开") is True
    assert parse_value("high_contrast", "off") is False
    with pytest.raises(ValueError, match="not on or off"):
        parse_value("high_contrast", "maybe")
    with pytest.raises(ValueError, match="whole number"):
        parse_value("font_size", "big")


def test_save_keeps_every_other_setting_and_loads_back() -> None:
    before = load_settings()
    save_display(with_changes(DisplaySettings(), {"language": "zh-CN", "font_size": 18}))
    after = load_settings()
    assert after.display.language == "zh-CN"
    assert after.display.font_size == 18
    assert after.model_dump(exclude={"display"}) == before.model_dump(exclude={"display"})
    assert load_display().font_size == 18


def test_a_broken_settings_file_is_never_overwritten() -> None:
    path = data_dir() / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(SettingsError):
        save_display(DisplaySettings(language="zh-CN"))
    assert path.read_text(encoding="utf-8") == "{not json"
    assert load_display() == DisplaySettings()  # a page still shows, in the defaults


def test_page_css_carries_the_choices_and_chinese_fonts() -> None:
    d = with_changes(
        DisplaySettings(),
        {"font_size": 18, "line_height": 1.9, "width": "wide", "density": "compact"},
    )
    css = page_css(d)
    assert "--fs:18px" in css
    assert "--lh:1.9" in css
    assert "--maxw:1200px" in css
    assert "PingFang SC" in css
    assert "Microsoft YaHei" in css
    assert "Noto Sans CJK SC" in css
    assert "prefers-color-scheme: dark" in css


def test_root_attrs_fix_the_theme_and_contrast_only_when_chosen() -> None:
    assert root_attrs(DisplaySettings(), "en") == 'lang="en"'
    attrs = root_attrs(DisplaySettings(theme=Theme.DARK, high_contrast=True), "zh-CN")
    assert attrs == 'lang="zh-CN" data-theme="dark" data-contrast="high"'


def test_preview_rules_cover_every_choice_on_the_form() -> None:
    css = preview_css()
    for ident in ("#th-dark", "#ff-serif", "#fs-20", "#lh-17", "#dn-compact", "#pw-full", "#hc"):
        assert f":has({ident}" in css


def test_settings_json_holds_plain_values() -> None:
    save_display(DisplaySettings(language="zh", theme=Theme.DARK))
    raw = json.loads((data_dir() / "settings.json").read_text(encoding="utf-8"))
    assert raw["display"]["language"] == "zh-CN"
    assert raw["display"]["theme"] == "dark"
