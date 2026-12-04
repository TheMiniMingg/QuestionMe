"""Display settings: language, theme, font, text size, line spacing, density, width and the
editor that "where to look" links open.

They live in ``settings.json`` under ``display`` and are set from the web page's Settings
(with a live preview), its one-click switches (language, light or dark, text size), the
``questionme settings`` command, or ``questionme setup --language``.

Fonts are the ones already on the computer: the page loads nothing from the network. Every
font choice ends in Chinese fonts (PingFang SC on a Mac, Microsoft YaHei on Windows, Noto
Sans CJK SC on Linux), so Chinese text always has a font made for it.
"""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Any

from pydantic import Field, field_validator

from questionme.i18n import LANGUAGES, normalize
from questionme.schemas import QMModel


class Theme(StrEnum):
    SYSTEM = "system"
    """Follow the computer's light or dark appearance."""
    LIGHT = "light"
    DARK = "dark"


class FontChoice(StrEnum):
    SYSTEM = "system"
    """The computer's own interface font (San Francisco and PingFang SC on a Mac)."""
    SERIF = "serif"
    ROUNDED = "rounded"
    LEGIBLE = "legible"
    """Wide, open letters that are easy to tell apart (Verdana and similar)."""
    MONO = "mono"
    CUSTOM = "custom"
    """Any font installed on the computer, by name (``custom_font``)."""


class Density(StrEnum):
    COMFORTABLE = "comfortable"
    COMPACT = "compact"


class PageWidth(StrEnum):
    NARROW = "narrow"
    NORMAL = "normal"
    WIDE = "wide"
    FULL = "full"


class Editor(StrEnum):
    """Where a question's "where to look" links open a local file, at its line."""

    VSCODE = "vscode"
    CURSOR = "cursor"
    NONE = "none"
    """No editor link: the path (``/abs/file.py:12``) and a ``file://`` link only."""


#: Question language ``auto``: the same as the interface language.
AUTO = "auto"

FONT_SIZES = (13, 14, 15, 16, 17, 18, 20, 22)
LINE_HEIGHTS = (1.3, 1.5, 1.7, 1.9, 2.1)
MIN_FONT_SIZE, MAX_FONT_SIZE = 12, 24
MIN_LINE_HEIGHT, MAX_LINE_HEIGHT = 1.2, 2.4

# A font name: letters (any script), digits, spaces and a few marks. No quotes, semicolons,
# braces, slashes or angle brackets, so it can never end the CSS it is written into.
_FONT_NAME = re.compile(r"^[\w][\w .\-+&']{0,79}$")


class DisplaySettings(QMModel):
    language: str = "en"
    """Interface language: ``en`` or ``zh-CN`` (web page, digest, notifications, command
    line and setup)."""
    question_language: str = AUTO
    """Language the model writes new questions in: ``auto`` (the interface language), ``en``
    or ``zh-CN``. Ids, pack checks, tickers and quoted names stay as they are."""
    theme: Theme = Theme.SYSTEM
    font: FontChoice = FontChoice.SYSTEM
    custom_font: str | None = Field(default=None, max_length=80)
    """The font's name as the computer knows it, such as ``Avenir Next`` or ``LXGW WenKai``
    (used when ``font`` is ``custom``)."""
    font_size: int = Field(default=15, ge=MIN_FONT_SIZE, le=MAX_FONT_SIZE)
    """Base text size in pixels; headings and labels scale with it."""
    line_height: float = Field(default=1.5, ge=MIN_LINE_HEIGHT, le=MAX_LINE_HEIGHT)
    density: Density = Density.COMFORTABLE
    width: PageWidth = PageWidth.NORMAL
    high_contrast: bool = False
    """Darker secondary text and stronger borders."""
    expand_details: bool = False
    """Open "Already checked" and "Text version" sections by default."""
    editor: Editor = Editor.VSCODE
    """The editor that "where to look" links open a local file in, at the line."""

    @field_validator("language")
    @classmethod
    def _language(cls, value: str) -> str:
        lang = normalize(value)
        if lang is None:
            raise ValueError(f"unknown language {value!r}; choose one of {', '.join(LANGUAGES)}")
        return lang

    @field_validator("question_language")
    @classmethod
    def _question_language(cls, value: str) -> str:
        if value.strip().lower() in (AUTO, "same", "ui"):
            return AUTO
        lang = normalize(value)
        if lang is None:
            choices = ", ".join([AUTO, *LANGUAGES])
            raise ValueError(f"unknown question language {value!r}; choose one of {choices}")
        return lang

    @field_validator("custom_font")
    @classmethod
    def _font_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = " ".join(value.split())
        if not value:
            return None
        if not _FONT_NAME.match(value):
            raise ValueError(
                "a font name may use letters, digits, spaces and . - + & ' only "
                "(no quotes, semicolons or brackets)"
            )
        return value

    @field_validator("line_height")
    @classmethod
    def _one_decimal(cls, value: float) -> float:
        return round(value, 2)

    def questions_in(self) -> str:
        """The language new questions are written in."""
        return self.language if self.question_language == AUTO else self.question_language


#: ``questionme settings`` keys: name -> (field, how to read a typed value).
SETTING_KEYS: dict[str, str] = {
    "language": "language",
    "question-language": "question_language",
    "theme": "theme",
    "font": "font",
    "custom-font": "custom_font",
    "font-size": "font_size",
    "line-height": "line_height",
    "density": "density",
    "width": "width",
    "high-contrast": "high_contrast",
    "expand-details": "expand_details",
    "editor": "editor",
}

_TRUE = {"1", "true", "yes", "on", "y", "是", "开", "开启"}
_FALSE = {"0", "false", "no", "off", "n", "否", "关", "关闭"}


def parse_value(field: str, raw: str) -> Any:
    """A typed value for ``field`` from text (``questionme settings set`` and the page)."""
    raw = raw.strip()
    if field in ("high_contrast", "expand_details"):
        low = raw.lower()
        if low in _TRUE:
            return True
        if low in _FALSE:
            return False
        raise ValueError(f"{raw!r} is not on or off")
    if field == "font_size":
        try:
            return int(raw.removesuffix("px"))
        except ValueError:
            raise ValueError(f"{raw!r} is not a whole number of pixels") from None
    if field == "line_height":
        try:
            return float(raw)
        except ValueError:
            raise ValueError(f"{raw!r} is not a number such as 1.6") from None
    if field == "custom_font":
        return raw or None
    return raw


def with_changes(display: DisplaySettings, changes: dict[str, Any]) -> DisplaySettings:
    """A validated copy with ``changes`` applied (raises ``ValueError`` on a bad value)."""
    return DisplaySettings.model_validate({**display.model_dump(mode="json"), **changes})


def load_display(base: Any = None) -> DisplaySettings:
    """The saved display settings, or the defaults when there are none or the settings file
    cannot be read (the command that loads settings reports that; a page still shows)."""
    from questionme.config.settings import SettingsError, load_settings

    try:
        return load_settings(base).display
    except (SettingsError, OSError, ValueError):
        return DisplaySettings()


def save_display(display: DisplaySettings, base: Any = None) -> None:
    """Save ``display`` into ``settings.json``, keeping every other setting as it is.

    Raises :class:`questionme.config.settings.SettingsError` when the settings file cannot
    be read: it is never overwritten with defaults.
    """
    from questionme.config.settings import load_settings, save_settings

    settings = load_settings(base)
    if settings.display == display:
        return
    save_settings(settings.model_copy(update={"display": display}), base)
