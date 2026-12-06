"""Every topic-pack finding reads in Chinese: each check's English ``[finding] pattern`` has a
Chinese pattern with the same facts, and a filled English finding comes back in Chinese
with the measured values unchanged (UI audit, round 2)."""

from __future__ import annotations

import re

import pytest

from questionme.i18n import use_language
from questionme.i18n.findings import _VALUES, shown_finding, translated_finding
from questionme.i18n.zh_cn_findings import FINDINGS
from questionme.packs.loader import Check, load_packs

_PLACEHOLDER = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
_CJK = re.compile("[\u4e00-\u9fff]")
#: Latin words a Chinese finding may keep: names, abbreviations and statistics terms.
_KEPT = {
    "AM", "ARCH", "Beneish", "Benjamini", "Beta", "Box", "Breusch", "Brier", "Chow", "CI",
    "CLV", "deflated", "Delta", "EBITDA", "embargo", "ETF", "F", "Gamma", "Hochberg", "Holm",
    "K", "k", "Kupiec", "Ljung", "M", "markout", "Newey", "p", "Pagan", "price", "R", "ratio",
    "sale", "settled", "Sharpe", "short", "sup", "t", "test", "token", "VaR", "WACC", "West",
    "Wilson", "z",
}  # fmt: skip

CHECKS: list[Check] = [c for p in load_packs() for c in p.check_list]


def _sample_value(check: Check, name: str, n: int) -> object:
    fact = next((f for f in check.context_needed if f.name == name), None)
    kind = fact.type if fact else "float"
    if kind == "bool":
        return n % 2 == 0
    if kind == "int":
        return 100 + n
    if kind == "str":
        choices = re.findall(r"'([^']+)'", fact.description if fact else "")
        return choices[0] if choices else f"v{n}"
    return round(0.125 + n, 3)


def test_every_pack_finding_has_one_chinese_pattern() -> None:
    english = {c.finding_pattern for c in CHECKS}
    assert len(CHECKS) == len(english), "two checks share a finding pattern"
    missing = sorted(c.id for c in CHECKS if c.finding_pattern not in FINDINGS)
    assert not missing, f"no Chinese finding pattern for {missing} (zh_cn_findings.py)"
    unused = sorted(set(FINDINGS) - english)
    assert not unused, f"Chinese finding patterns for no check: {unused}"


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c.id)
def test_each_chinese_finding_keeps_its_facts_and_reads_as_chinese(check: Check) -> None:
    english, chinese = check.finding_pattern, FINDINGS[check.finding_pattern]
    assert set(_PLACEHOLDER.findall(chinese)) == set(_PLACEHOLDER.findall(english))
    assert _CJK.search(chinese)
    assert "摘要" not in chinese  # house terms
    assert "审核" not in chinese
    words = set(re.findall(r"[A-Za-z]+", _PLACEHOLDER.sub("", chinese)))
    assert words <= _KEPT, f"English words in {check.id}: {sorted(words - _KEPT)}"


@pytest.mark.parametrize("check", CHECKS, ids=lambda c: c.id)
def test_a_filled_finding_comes_back_in_chinese_with_the_same_values(check: Check) -> None:
    names = list(dict.fromkeys(_PLACEHOLDER.findall(check.finding_pattern)))
    facts = {name: _sample_value(check, name, i) for i, name in enumerate(names)}
    summary = check.render_finding(facts)
    out = translated_finding(summary)
    assert out is not None, summary
    assert _CJK.search(out)
    for name, value in facts.items():
        if isinstance(value, int | float) and not isinstance(value, bool):
            assert str(value) in out, (name, value, out)
        elif isinstance(value, str) and name not in _VALUES:
            assert value in out, (name, value, out)
    assert "yes" not in out
    assert "no" not in re.findall(r"[a-z]+", out)


def test_a_missing_fact_and_yes_or_no_are_written_in_chinese() -> None:
    check = next(c for c in CHECKS if c.id == "FIN-CR-006")
    out = translated_finding(check.render_finding({"has_invalidation_condition": True}))
    assert out == "是否找到书面的失效条件：是。是否找到时间范围：未测量。"


def test_fixed_choices_are_named_in_chinese() -> None:
    check = next(c for c in CHECKS if c.id == "FIN-EE-003")
    summary = check.render_finding(
        {"premium_side": "long", "implied_to_historical_ratio": 1.42, "n": 12}
    )
    assert translated_finding(summary) == (
        "权利金方向：买方（多头权利金）；隐含的事件波动是过去 12 次事件日平均波动的 1.42 倍。"
    )
    # A choice written in Chinese leaves no space between it and the words around it.
    check = next(c for c in CHECKS if c.id == "FIN-OF-004")
    assert translated_finding(check.render_finding({"flow_measure": "premium"})) == (
        "资金流按权利金加总，而不是按 Delta。"
    )


def test_every_named_choice_belongs_to_a_text_fact_of_some_finding() -> None:
    text_facts = {
        f.name
        for c in CHECKS
        for f in c.context_needed
        if f.type == "str" and f"{{{f.name}}}" in c.finding_pattern
    }
    assert set(_VALUES) <= text_facts


@pytest.mark.parametrize(
    "note",
    [
        " (computed ad hoc: n_outcomes, x)",
        # How reviews before the "computed ad hoc" label wrote it: stored findings keep it.
        " (from a model-written calculation: n_outcomes, x)",
    ],
)
def test_facts_computed_ad_hoc_are_named_in_chinese(note: str) -> None:
    from questionme.review.adhoc import finding_note

    check = next(c for c in CHECKS if c.id == "FIN-PS-002")
    summary = check.render_finding({"n_outcomes": 14, "interval_includes_breakeven": True})
    assert finding_note(["x", "n_outcomes"]) == " (computed ad hoc: n_outcomes, x)"
    out = translated_finding(summary + note)
    assert out is not None
    assert out.endswith("（临时计算：n_outcomes、x）")


def test_text_that_is_not_a_pack_finding_is_left_alone() -> None:
    assert translated_finding("The backtest fills at the close.") is None
    with use_language("zh-CN"):
        assert shown_finding("The backtest fills at the close.") == (
            "The backtest fills at the close."
        )


def test_findings_are_shown_in_the_display_language() -> None:
    check = next(c for c in CHECKS if c.id == "FIN-TX-010")
    summary = check.render_finding({"capital_assumed": 5000, "total_requirement": 7250.5})
    with use_language("en"):
        assert shown_finding(summary) == summary
    with use_language("zh-CN"):
        assert shown_finding(summary) == "假设的资金：5000。所需保证金：7250.5。"
