"""Interface language: English (the default) and Simplified Chinese.

Strings are written in English in the code and wrapped in :func:`tr`; the English text is the
key. A catalog (``zh_cn.py``) maps it to its translation, and a string with no translation
shows in English. Placeholders use ``str.format`` names (``{count}``), and a translation keeps
the same names: ``tests/i18n`` checks every wrapped string has a translation with the same
placeholders.

Which language is used, first match wins:

1. a language set for this request or block with :func:`use_language` (the web page sets
   the saved language for each request, so a tap on its switch applies at once);
2. the ``QUESTIONME_LANG`` environment variable (for one command:
   ``QUESTIONME_LANG=en questionme questions``);
3. ``display.language`` in ``settings.json`` (``questionme settings set language zh-CN``,
   the web page's switch, or the choice in ``questionme setup``);
4. English.

Only what people read is translated. Stored values (statuses, severities, domain and pack
ids, check ids, JSON keys, command names and flags) never change with the language, so a
saved question means the same in both and scripts keep working.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date, datetime
from enum import Enum
from functools import cache
from pathlib import Path

EN = "en"
ZH_CN = "zh-CN"
DEFAULT = EN
ENV_VAR = "QUESTIONME_LANG"

#: Supported languages: code -> name in that language (shown on the switch).
LANGUAGES: dict[str, str] = {EN: "English", ZH_CN: "简体中文"}
#: Short labels for the one-click switch on the web page.
SHORT_NAMES: dict[str, str] = {EN: "EN", ZH_CN: "简体中文"}
#: The ``lang`` attribute of pages (``zh-CN`` makes browsers pick Simplified glyphs).
HTML_LANG: dict[str, str] = {EN: "en", ZH_CN: "zh-CN"}
#: How a model is told to write in each language.
MODEL_LANGUAGE_NAMES: dict[str, str] = {
    EN: "English",
    ZH_CN: "Simplified Chinese (简体中文, as written in mainland China)",
}
#: Extra writing rules for a model writing in each language (terms and punctuation).
MODEL_STYLE: dict[str, str] = {
    ZH_CN: (
        "Use the standard mainland finance terms, for example 期权, 看涨期权, 看跌期权, 行权价, "
        "到期日, 隐含波动率, 已实现波动率, 最大回撤, 夏普比率, 索提诺比率, 回测, 前视偏差, "
        "幸存者偏差, 过拟合, 滑点, 流动性, 仓位, 敞口, 对冲, 保证金, 杠杆, 盈亏, 财报; the "
        "Greeks stay in Latin letters (Delta, Gamma, Theta, Vega). Put a space between Chinese "
        "and Latin letters or digits, and use full-width punctuation (，。：；？) in Chinese "
        "sentences."
    ),
}

_ALIASES = {
    "en": EN,
    "english": EN,
    "zh": ZH_CN,
    "zh-cn": ZH_CN,
    "zh-hans": ZH_CN,
    "zh-hans-cn": ZH_CN,
    "zh-sg": ZH_CN,
    "cn": ZH_CN,
    "chinese": ZH_CN,
    "中文": ZH_CN,
    "简体中文": ZH_CN,
    "简体": ZH_CN,
}

_override: ContextVar[str | None] = ContextVar("questionme_language", default=None)
_file_cache: dict[Path, tuple[int, str | None]] = {}


def normalize(code: object) -> str | None:
    """A supported language code from what someone typed or a locale (``zh_CN.UTF-8``,
    ``zh-Hans``, ``en_US``, ``chinese``...), or ``None`` when it is none of them."""
    if not isinstance(code, str):
        return None
    raw = code.strip().split(".")[0].split("@")[0].replace("_", "-").lower()
    if not raw:
        return None
    if raw in _ALIASES:
        return _ALIASES[raw]
    if raw.startswith(("zh-hant", "zh-tw", "zh-hk", "zh-mo")):
        return None  # Traditional Chinese is not offered; it falls back to English
    if raw.startswith("zh-"):
        return ZH_CN
    if raw.startswith("en-"):
        return EN
    return None


def _settings_file(base: Path | None) -> Path | None:
    """Where ``settings.json`` would be. Only the language is read from it, so the data
    folder is not checked or created here (that asks git, which is too slow to do for every
    string); commands that use the data folder check it themselves."""
    if base is not None:
        return base / "settings.json"
    try:
        from questionme.config.paths import DATA_DIR_ENV, default_data_dir

        configured = os.environ.get(DATA_DIR_ENV)
        folder = Path(configured).expanduser() if configured else default_data_dir()
        return folder / "settings.json"
    except Exception:  # an unusable data folder is reported by the command itself
        return None


def saved_language(base: Path | None = None) -> str | None:
    """``display.language`` from ``settings.json``, read leniently (a broken file is
    reported by the command that loads settings, not here), or ``None``."""
    path = _settings_file(base)
    if path is None:
        return None
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        return None
    cached = _file_cache.get(path)
    if cached is not None and cached[0] == stamp:
        return cached[1]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        value = normalize((data.get("display") or {}).get("language"))
    except (OSError, ValueError, AttributeError):
        value = None
    _file_cache[path] = (stamp, value)
    return value


def configured_language(base: Path | None = None) -> str:
    """The language from the environment or settings, ignoring :func:`use_language`."""
    env = normalize(os.environ.get(ENV_VAR))
    if env is not None:
        return env
    return saved_language(base) or DEFAULT


def current() -> str:
    """The language strings are shown in right now."""
    return _override.get() or configured_language()


def shows_pack_text() -> bool:
    """Whether pack text written in English (a check's title) is shown now: only in English.
    In another language a line shows the check id alone rather than half in English (check
    finding L5); the question itself is in the reader's language."""
    return current() == DEFAULT


def set_language(language: str | None) -> str:
    """Use ``language`` for the rest of this command (``None``: the configured one).

    For a command that chooses the language part way through, such as ``questionme setup``.
    """
    lang = normalize(language) or configured_language()
    _override.set(lang)
    return lang


@contextmanager
def use_language(language: str | None) -> Iterator[str]:
    """Show strings in ``language`` inside the block (``None``: the configured one)."""
    lang = normalize(language) or configured_language()
    token = _override.set(lang)
    try:
        yield lang
    finally:
        _override.reset(token)


@cache
def catalog(language: str) -> Mapping[str, str]:
    """English text -> translation for ``language`` (empty for English)."""
    if language == ZH_CN:
        from questionme.i18n.zh_cn import MESSAGES

        return MESSAGES
    return {}


def tr(text: str, /, **values: object) -> str:
    """``text`` in the current language, with ``values`` filled in (``str.format`` names)."""
    lang = current()
    out = catalog(lang).get(text, text) if lang != EN else text
    if not values:
        return out
    out = out.format(**values)
    return tidy_spacing(out) if lang == ZH_CN else out


#: A single space with Chinese (or full-width punctuation) on both sides. Chinese puts a
#: space between Chinese and Latin letters or digits, never between two Chinese characters.
_CJK_GAP = re.compile("(?<=[　-〿＀-￯㐀-䶿一-鿿豈-﫿]) (?=[　-〿＀-￯㐀-䶿一-鿿豈-﫿])")


def tidy_spacing(text: str) -> str:
    """``text`` without the single spaces a template left between two Chinese characters.

    A template such as ``"{when} 开仓的 {contract} 成本为"`` spaces its placeholders for the
    usual value (a date or a ticker), so a value that begins or ends in Chinese ("…美东时间",
    "…看跌期权") would show ``期权 成本``. Wider gaps (two spaces, used to line up columns)
    are kept."""
    return _CJK_GAP.sub("", text)


def trc(context: str, text: str, /, **values: object) -> str:
    """:func:`tr` for a word whose translation depends on where it is shown: the catalog key
    is ``"context|text"`` (``trc("doctor", "Reviews")`` is 评审, not the page's 评审记录).
    English shows ``text``."""
    lang = current()
    out = text
    if lang != EN:
        table = catalog(lang)
        out = table.get(f"{context}|{text}", table.get(text, text))
    return out.format(**values) if values else out


def labelled(name: str, detail: str) -> str:
    """``name: detail`` with the colon the current language uses."""
    return f"{name}：{detail}" if current() == ZH_CN else f"{name}: {detail}"


#: Chinese characters (CJK unified ideographs and their extensions), for a regex class.
CJK = "\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002ebef"
_UNITS = re.compile(rf"[{CJK}]|[^\s{CJK}]+")


def text_units(text: str) -> list[str]:
    """``text`` split into words, with each Chinese character its own unit (Chinese is
    written without spaces), so text in either language can be compared piece by piece."""
    return _UNITS.findall(text)


def join_units(units: list[str]) -> str:
    """Units from :func:`text_units` back as text: no space between Chinese characters or
    next to Chinese punctuation, one space between anything else."""
    out = ""
    for unit in units:
        if out and not (
            (is_cjk(unit) and is_cjk(out[-1]))
            or _CJK_PUNCT.match(unit)
            or _CJK_PUNCT.match(out[-1])
        ):
            out += " "
        out += unit
    return out


def is_cjk(text: str) -> bool:
    """Whether ``text`` starts with a Chinese character."""
    return bool(_IS_CJK.match(text))


def word_count(text: str) -> int:
    """About how many words ``text`` holds: Latin words, plus one for every two Chinese
    characters (the average length of a Chinese word)."""
    units = text_units(text)
    cjk = sum(1 for u in units if len(u) == 1 and is_cjk(u))
    return len(units) - cjk + (cjk + 1) // 2


_IS_CJK = re.compile(rf"[{CJK}]")
_CJK_PUNCT = re.compile("[\u3000-\u303f\uff00-\uffef]")


def lead(label: str) -> str:
    """A translated label that ends in a colon, ready for the text after it: a space after
    an English colon, none after a Chinese one (the full-width colon has its own room)."""
    return label if label.endswith("\uff1a") else label + " "


def width(text: str) -> int:
    """Columns ``text`` takes in a terminal (Chinese characters take two)."""
    import unicodedata

    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def pad(text: str, columns: int) -> str:
    """``text`` padded with spaces to ``columns`` terminal columns."""
    return text + " " * max(0, columns - width(text))


def N_(text: str, /) -> str:
    """Mark ``text`` for translation without translating it yet (for constants that are
    passed to :func:`tr` later). The catalog test finds these too."""
    return text


def tr_in(language: str, text: str, /, **values: object) -> str:
    """:func:`tr` in a given language, whatever the current one is."""
    with use_language(language):
        return tr(text, **values)


def term(value: object) -> str:
    """A stored value (a severity, status, category, domain...) as words to read.

    The value itself never changes; only how it is shown does. Unknown values show as they
    are stored, with underscores as spaces.
    """
    raw = value.value if isinstance(value, Enum) else str(value)
    if current() == ZH_CN:
        from questionme.i18n.zh_cn import TERMS

        if raw in TERMS:
            return TERMS[raw]
    return raw.replace("_", " ")


def list_sep() -> str:
    """How items in a list are joined (``", "``; Chinese uses the enumeration comma)."""
    return "、" if current() == ZH_CN else ", "


def item_sep() -> str:
    """Separator between items that may hold commas themselves (an English semicolon)."""
    return "；" if current() == ZH_CN else "; "


def join_sentences(items: Iterable[str]) -> str:
    """Sentences joined into one line with :func:`item_sep`, each without its own full stop
    (no "。；" or ".; " between them)."""
    return item_sep().join(i.removesuffix("。").removesuffix(".") for i in items)


def system_language() -> str | None:
    """The computer's language, if it is a supported one (a default for setup to offer)."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        value = os.environ.get(var)
        if value:
            lang = normalize(value.split(":")[0])
            if lang is not None:
                return lang
            if value not in ("C", "POSIX", "C.UTF-8"):
                break
    import sys

    if sys.platform == "darwin":
        import subprocess

        try:
            out = subprocess.run(
                ["/usr/bin/defaults", "read", "-g", "AppleLanguages"],
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
            ).stdout
        except (OSError, subprocess.SubprocessError):
            return None
        for token in out.replace("(", " ").replace(")", " ").replace(",", " ").split():
            lang = normalize(token.strip().strip('"'))
            if lang is not None:
                return lang
    return None


_WEEKDAYS_ZH = "一二三四五六日"


def fmt_day(day: date) -> str:
    """A day to read: ``Fri 04 Dec 2026``, or ``2026年12月4日周五``."""
    if current() == ZH_CN:
        return f"{day.year}年{day.month}月{day.day}日周{_WEEKDAYS_ZH[day.weekday()]}"
    return day.strftime("%a %d %b %Y")


def fmt_market_time(moment: datetime) -> str:
    """A time in US market hours (New York): ``Fri 04 Dec 09:30 ET``, or
    ``美东时间 12月4日周五 09:30`` (the zone named first, so it reads right inside
    brackets)."""
    from zoneinfo import ZoneInfo

    local = moment.astimezone(ZoneInfo("America/New_York"))
    if current() == ZH_CN:
        weekday = _WEEKDAYS_ZH[local.weekday()]
        return f"美东时间 {local.month}月{local.day}日周{weekday} {local:%H:%M}"
    return local.strftime("%a %d %b %H:%M ET")
