"""The Simplified Chinese catalog: every string the code shows has a translation that keeps
its placeholders and Markdown, uses mainland (simplified) characters, and no translation is
left over from a string the code no longer has."""

from __future__ import annotations

import ast
import re
import string
from pathlib import Path

import pytest

from questionme.i18n import CJK, tr, tr_in, trc, use_language
from questionme.i18n.zh_cn import MESSAGES, TERMS
from questionme.schemas import (
    BUILTIN_FORMATS,
    Domain,
    JobRunStatus,
    ProposalKind,
    ProposalStatus,
    QuestionCategory,
    QuestionStatus,
    ResponseKind,
    ReviewDepth,
    ReviewStatus,
    Severity,
    StopReason,
)

SRC = Path(__file__).resolve().parents[2] / "src" / "questionme"
_CJK = re.compile(f"[{CJK}]")
#: Translations with no Chinese characters on purpose: names, and lines made of values.
NO_CJK = frozenset(
    {
        "BEA UserID",
        "Claude",
        "Claude Code",
        "Mingstreet",
        "QuestionMe: {name}",
        "{mark}: {parts}.",
        "{response} on {question}",
        " ({detail})",
        "{title} ({ref})",
        "{job}: {status}.",
        "{when} {zone}, {days}",
    }
)


CONTEXTS: set[str] = set()


def _strings() -> dict[str, str]:
    """Every literal passed to ``tr``, ``tr_in``, ``N_`` or ``trc`` -> where it is."""
    found: dict[str, str] = {}
    for path in sorted(SRC.rglob("*.py")):
        if path.parent.name == "i18n":
            continue  # the functions themselves
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            name = (
                fn.id
                if isinstance(fn, ast.Name)
                else fn.attr
                if isinstance(fn, ast.Attribute)
                else ""
            )
            index = {"tr": 0, "N_": 0, "tr_in": 1, "trc": 1}.get(name)
            if index is None or len(node.args) <= index:
                continue
            arg = node.args[index]
            where = f"{path.relative_to(SRC)}:{node.lineno}"
            if name == "trc":
                ctx = node.args[0]
                assert isinstance(ctx, ast.Constant), f"{where}: trc() context must be literal"
                CONTEXTS.add(str(ctx.value))
            if not (isinstance(arg, ast.Constant) and isinstance(arg.value, str)):
                # A variable holds a string marked with N_() where it is defined.
                literal_needed = f"{where}: {name}() needs a string literal for the catalog"
                assert name in ("tr", "trc"), literal_needed
                assert not isinstance(arg, ast.JoinedStr), literal_needed
                continue
            found.setdefault(arg.value, where)
    return found


STRINGS = _strings()


def _fields(text: str) -> list[str]:
    return sorted(f for _, f, _, _ in string.Formatter().parse(text) if f is not None)


def test_the_code_shows_translated_strings() -> None:
    assert len(STRINGS) > 300


def test_every_shown_string_has_a_translation() -> None:
    missing = {k: v for k, v in STRINGS.items() if k not in MESSAGES}
    assert not missing, f"no Chinese for: {missing}"


def _in_context(key: str) -> bool:
    """A ``"context|text"`` key whose context a ``trc`` call uses for a shown string."""
    context, _, text = key.partition("|")
    return context in CONTEXTS and text in STRINGS


def test_no_translation_is_left_over() -> None:
    stale = sorted(k for k in MESSAGES if k not in STRINGS and not _in_context(k))
    assert not stale, f"translations no string in the code uses: {stale}"


@pytest.mark.parametrize("key", sorted(MESSAGES))
def test_translation_keeps_placeholders_and_markdown(key: str) -> None:
    zh = MESSAGES[key]
    english = key.partition("|")[2] if _in_context(key) else key
    assert _fields(zh) == _fields(english), "placeholders differ"
    assert zh.count("`") == english.count("`"), "code spans differ"
    assert zh.count("**") == english.count("**"), "bold differs"
    assert zh.startswith("#") == english.startswith("#"), "heading differs"
    assert zh.startswith("- ") == english.startswith("- "), "list item differs"
    assert zh.endswith("\n") == english.endswith("\n"), "trailing newline differs"
    for code in re.findall(r"`([^`]+)`", english):
        assert f"`{code}`" in zh, f"command or name changed: {code}"
    if key not in NO_CJK:
        assert _CJK.search(zh), "no Chinese in the translation"


def test_translations_use_simplified_characters() -> None:
    """Every Chinese character is in GB 2312, the mainland simplified set, so no
    traditional form (們, 這, 設, 資...) slips in."""
    bad: dict[str, list[str]] = {}
    for text in [*MESSAGES.values(), *TERMS.values()]:
        for ch in _CJK.findall(text):
            try:
                ch.encode("gb2312")
            except UnicodeEncodeError:
                bad.setdefault(text, []).append(ch)
    assert not bad, f"characters outside simplified Chinese: {bad}"


def test_translations_do_not_mix_half_width_punctuation_into_chinese() -> None:
    """A comma, colon, semicolon or question mark between two Chinese characters is the
    full-width one (，：；？) in mainland writing."""
    mixed = re.compile(f"[{CJK}][,;?!][{CJK}]")
    bad = [t for t in MESSAGES.values() if mixed.search(t)]
    assert not bad, bad


def test_spacing_between_chinese_and_latin_or_digits() -> None:
    """House style: a space between Chinese and Latin letters, digits or code spans.
    Placeholders may hold Chinese (a severity, a status), so they are not checked."""
    glued = re.compile(f"[{CJK}][A-Za-z0-9`]|[A-Za-z0-9`][{CJK}]")
    bad = [t for t in MESSAGES.values() if glued.search(t)]
    assert not bad, bad


@pytest.mark.parametrize(
    "enum",
    [
        Severity,
        QuestionCategory,
        QuestionStatus,
        ResponseKind,
        ReviewStatus,
        ReviewDepth,
        StopReason,
        Domain,
        JobRunStatus,
        ProposalStatus,
        ProposalKind,
    ],
)
def test_every_shown_stored_value_reads_in_chinese(enum: type) -> None:
    missing = [m.value for m in enum if m.value not in TERMS]  # type: ignore[attr-defined]
    assert not missing


def test_every_question_format_reads_in_chinese() -> None:
    assert not [f for f in BUILTIN_FORMATS if f not in TERMS]


def test_terms_are_unique_within_a_group() -> None:
    """Two severities, statuses or domains must not read the same."""
    for enum in (
        Severity,
        QuestionStatus,
        ReviewStatus,
        Domain,
        QuestionCategory,
        JobRunStatus,
        ProposalStatus,
        ProposalKind,
    ):
        shown = [TERMS[m.value] for m in enum]
        assert len(shown) == len(set(shown)), enum


def test_house_terms_are_used_consistently() -> None:
    """The same English word reads the same everywhere (see the catalog's house style)."""
    rules = {
        r"\bdigests?\b": "晨报",
        r"\bfindings?\b": "结论",
        r"\bscheduler\b": "调度程序",
        r"\bkeychain\b": "钥匙串",
        r"\bspend caps?\b": "花费上限",
    }
    bad = []
    for key, zh in MESSAGES.items():
        for word, term in rules.items():
            if re.search(word, key, re.IGNORECASE) and term not in zh:
                bad.append((key, zh, term))
    assert not bad, bad
    banned = {"摘要": "digest is 晨报", "审核": "review is 评审", "審": "traditional"}
    for zh in MESSAGES.values():
        for word, why in banned.items():
            assert word not in zh, f"{zh!r}: {why}"


def test_tr_falls_back_to_english_and_fills_values() -> None:
    with use_language("zh-CN"):
        assert tr("No such string anywhere {n}", n=3) == "No such string anywhere 3"
        assert tr("Settings") != "Settings"
    assert tr("Settings") == "Settings"
    assert tr_in("zh-CN", "Settings") == MESSAGES["Settings"]


def test_trc_prefers_the_context_translation() -> None:
    with use_language("zh-CN"):
        assert trc("doctor", "Reviews") == MESSAGES["doctor|Reviews"]
        assert trc("nowhere", "Reviews") == MESSAGES["Reviews"]
    assert trc("doctor", "Reviews") == "Reviews"
