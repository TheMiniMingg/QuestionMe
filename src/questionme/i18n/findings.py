"""Pack findings in Chinese.

A topic pack's check states what its tools established with an English pattern
(``[finding] pattern`` in the check's TOML), filled with the facts the tools measured. The
stored finding keeps that English text (it is what the review and the model read). To show
it in a Chinese question, the English sentence is matched back to its pattern, which gives
the measured values, and the Chinese pattern from :mod:`questionme.i18n.zh_cn_findings` is
filled with the same values. Numbers are never rewritten, only the words around them.

The Chinese patterns are keyed by the English pattern, like the interface catalog: when a
pack's English wording changes, its translation is missing until it is written again
(``tests/i18n/test_findings.py`` fails on a missing, unused or mismatched one).
"""

from __future__ import annotations

import re
from functools import cache

_PLACEHOLDER = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
_MODEL_WRITTEN = re.compile(
    r"^(?P<body>.*) \(from a model-written calculation: (?P<names>[^()]*)\)$"
)
#: Values the English finding writes as words (``loader._fill``), in Chinese.
_WORDS = {"yes": "是", "no": "否", "not measured": "未测量"}


@cache
def _compiled() -> list[tuple[re.Pattern[str], str]]:
    from questionme.i18n.zh_cn_findings import FINDINGS

    out: list[tuple[re.Pattern[str], str]] = []
    # Longer patterns first, so a pattern that is a prefix of another never wins.
    for english in sorted(FINDINGS, key=len, reverse=True):
        regex, seen, pos = "", set[str](), 0
        for m in _PLACEHOLDER.finditer(english):
            regex += re.escape(english[pos : m.start()])
            name = m.group(1)
            regex += f"(?P={name})" if name in seen else f"(?P<{name}>.+?)"
            seen.add(name)
            pos = m.end()
        regex += re.escape(english[pos:])
        out.append((re.compile(f"^{regex}$", re.DOTALL), FINDINGS[english]))
    return out


def translated_finding(summary: str) -> str | None:
    """``summary`` (a pack check's English finding) in Chinese, or ``None`` when it is not
    a pack finding with a Chinese pattern."""
    suffix = ""
    if m := _MODEL_WRITTEN.match(summary):
        summary = m.group("body")
        names = "、".join(n.strip() for n in m.group("names").split(","))
        suffix = f"（来自模型编写的计算：{names}）"
    for regex, chinese in _compiled():
        found = regex.match(summary)
        if found is None:
            continue
        values = {k: _WORDS.get(v, v) for k, v in found.groupdict().items()}
        return chinese.format(**values) + suffix
    return None
