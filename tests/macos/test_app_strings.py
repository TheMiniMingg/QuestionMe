"""The Mac app's words (macos/): every `tr("...")` has a Chinese entry, none is unused,
each entry keeps its `{placeholders}`, and the Chinese follows the house terms."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "macos"
SOURCES = ROOT / "Sources"
CATALOG = SOURCES / "QuestionMeCore" / "ZH.swift"

# A Swift string literal: "...", with \" and \\ escapes.
LITERAL = r'"((?:[^"\\\n]|\\.)*)"'
USED = re.compile(r"\btr\(\s*" + LITERAL)
ENTRY = re.compile(r"^\s*" + LITERAL + r"\s*:\s*" + LITERAL + r"\s*,?\s*$", re.MULTILINE)
PLACEHOLDER = re.compile(r"\{[a-z_]+\}")


def unescape(text: str) -> str:
    return text.replace('\\"', '"').replace("\\\\", "\\")


def used_keys() -> set[str]:
    keys: set[str] = set()
    for path in SOURCES.rglob("*.swift"):
        if path == CATALOG:
            continue
        code = "\n".join(
            line
            for line in path.read_text(encoding="utf-8").splitlines()
            if not line.lstrip().startswith("//")  # doc comments may quote tr("...")
        )
        keys.update(unescape(m.group(1)) for m in USED.finditer(code))
    return keys


def catalog() -> dict[str, str]:
    text = CATALOG.read_text(encoding="utf-8")
    entries = [(unescape(a), unescape(b)) for a, b in ENTRY.findall(text)]
    keys = [a for a, _ in entries]
    duplicates = {k for k in keys if keys.count(k) > 1}
    assert not duplicates, f"entries listed twice: {sorted(duplicates)}"
    return dict(entries)


def test_every_string_the_app_shows_has_a_chinese_entry() -> None:
    missing = sorted(used_keys() - set(catalog()))
    assert not missing, "add these to macos/Sources/QuestionMeCore/ZH.swift:\n" + "\n".join(missing)


def test_no_chinese_entry_is_unused() -> None:
    unused = sorted(set(catalog()) - used_keys())
    assert not unused, "remove these from ZH.swift (no tr() uses them):\n" + "\n".join(unused)


def test_entries_keep_their_placeholders() -> None:
    for english, chinese in catalog().items():
        assert sorted(PLACEHOLDER.findall(english)) == sorted(PLACEHOLDER.findall(chinese)), (
            english,
            chinese,
        )


def test_chinese_uses_the_house_terms() -> None:
    # docs/display-and-language.md: 晨报 not 摘要, 评审 not 审核; 问题 means a question only.
    for english, chinese in catalog().items():
        for banned in ("摘要", "审核"):
            assert banned not in chinese, (english, chinese)
        assert chinese.strip(), english
        if "exam" in english.lower():
            assert "能力测验" in chinese or "测验" in chinese, (english, chinese)
        if "spend limit" in english.lower():
            assert "花费上限" in chinese, (english, chinese)
        # The same words as the command line's own Chinese (src/questionme/i18n/zh_cn.py).
        assert "提供商" not in chinese, ("provider is 服务商", english, chinese)
        if "provider" in english.lower():
            assert "服务商" in chinese, (english, chinese)
        if "token" in english.lower() or "price" in english.lower():
            for odd in ("读入", "写出"):
                assert odd not in chinese, ("tokens are 输入 / 输出", english, chinese)
        if "review" in english.lower() and "preview" not in english.lower():
            assert "评审" in chinese, (english, chinese)


NAMES = re.compile(r"questionme [a-z-]+|QuestionMe|Claude Code|Anthropic|OpenAI")


def test_commands_and_names_stay_as_they_are() -> None:
    for english, chinese in catalog().items():
        for word in NAMES.findall(english):
            assert word in chinese, (word, english, chinese)
