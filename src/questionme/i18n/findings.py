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

from questionme.i18n import ZH_CN, tidy_spacing, tr_in

_PLACEHOLDER = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
#: The note on a finding whose facts were computed ad hoc (by code the review wrote), as
#: :func:`questionme.review.adhoc.finding_note` writes it, and as reviews before it did.
_AD_HOC = re.compile(
    r"^(?P<body>.*) \((?:computed ad hoc|from a model-written calculation): (?P<names>[^()]*)\)$"
)
#: Values the English finding writes as words (``loader._fill``), in Chinese.
_WORDS = {"yes": "是", "no": "否", "not measured": "未测量"}
#: The fixed choices a check's ``str`` facts take (their ``context_needed`` descriptions
#: list them), in Chinese, by fact. A value not listed (a currency, a model name, an
#: unexpected word) is shown as the tools recorded it.
_BASIS = {"real": "实际", "nominal": "名义"}
_VALUES: dict[str, dict[str, str]] = {
    "strategy_return_basis": {"total": "总收益（含股息）", "price": "价格收益（不含股息）"},
    "benchmark_return_basis": {"total": "总收益（含股息）", "price": "价格收益（不含股息）"},
    "premium_side": {"long": "买方（多头权利金）", "short": "卖方（空头权利金）"},
    "position_direction": {"long": "多头", "short": "空头"},
    "fill_assumption": {
        "mid": "中间价",
        "last": "最新成交价",
        "model": "模型价格",
        "touch": "对手价（买价或卖价）",
        "real": "真实成交价",
    },
    "duration_measure": {"modified": "修正久期", "macaulay": "麦考利久期", "effective": "有效久期"},
    "rate_basis": _BASIS,
    "cash_flow_basis": _BASIS,
    "discount_rate_basis": _BASIS,
    "series_basis": _BASIS,
    "instrument_type": {
        "bond": "单只债券",
        "fund": "无到期日的债券基金",
        "target_maturity_fund": "目标期限基金",
    },
    "comparison_period": {"mom": "环比（按月）", "qoq": "环比（按季）", "yoy": "同比"},
    "exit_liquidity_assumption": {"normal": "正常情况", "stressed": "压力情况"},
    "flow_measure": {"premium": "权利金", "contracts": "合约数", "delta": "Delta"},
    "rule_stage": {
        "announced": "已宣布",
        "proposed": "提议中",
        "final": "已定稿",
        "effective": "已生效",
        "enjoined": "被法院叫停",
        "withdrawn": "已撤回",
    },
    "mapping_evidence": {"none": "无", "anecdote": "个例", "study": "研究", "market": "市场价格"},
    "headline_metric": {
        "accuracy": "准确率",
        "precision": "精确率",
        "recall": "召回率",
        "brier": "Brier 分数",
    },
}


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
    if m := _AD_HOC.match(summary):
        summary = m.group("body")
        names = "、".join(n.strip() for n in m.group("names").split(","))
        suffix = tr_in(ZH_CN, " (computed ad hoc: {names})", names=names)
    for regex, chinese in _compiled():
        found = regex.match(summary)
        if found is None:
            continue
        values = {
            k: _VALUES.get(k, {}).get(v) or _WORDS.get(v, v) for k, v in found.groupdict().items()
        }
        return tidy_spacing(chinese.format(**values)) + suffix
    return None


def shown_finding(summary: str) -> str:
    """``summary`` as the reader sees it: in Chinese when the display language is Chinese
    and it is a pack finding, otherwise as stored."""
    from questionme.i18n import ZH_CN, current

    if current() != ZH_CN:
        return summary
    return translated_finding(summary) or summary
