"""What a Chinese reader sees on a question card: no English written by an English-only step,
no stray spaces between Chinese words, no question lost to a Chinese date, and every label of
a picture or table in Chinese (UI audit, round 1)."""

from __future__ import annotations

from datetime import date, datetime

import pytest

from present_fakes import requests, sources
from questionme.i18n import tidy_spacing, tr_in, use_language
from questionme.present import PresentationOut, build_presentation, render
from questionme.review.quality import numbers_in
from questionme.review.steps import checked_items, checked_line, readable_in
from questionme.schemas import (
    Evidence,
    EvidenceStatus,
    SourceKind,
    SourceRef,
    Verification,
    VerificationMethod,
)

from factories import hypothesis, review, target


def test_no_space_is_left_between_two_chinese_words() -> None:
    assert tidy_spacing("FAKE $35.00 看跌期权 成本为 $160") == "FAKE $35.00 看跌期权成本为 $160"
    assert tidy_spacing("09:30（美东时间） 晚 15 分钟") == "09:30（美东时间）晚 15 分钟"
    assert tidy_spacing("回测 与 实盘 的对比") == "回测与实盘的对比"
    assert tidy_spacing("名称  状态") == "名称  状态"  # columns lined up with two spaces
    assert tidy_spacing("AAPL 的回撤 is high") == "AAPL 的回撤 is high"


def test_trade_times_read_naturally_in_chinese() -> None:
    from questionme.brokers.check import _when
    from questionme.schedule.calendar import MARKET_TZ

    with use_language("zh-CN"):
        assert _when(datetime(2026, 12, 1, 9, 45, tzinfo=MARKET_TZ)) == "美东时间 2026-12-01 09:45"
    with use_language("en"):
        assert _when(datetime(2026, 12, 1, 9, 45, tzinfo=MARKET_TZ)) == "2026-12-01 09:45 ET"


@pytest.mark.parametrize(
    "text",
    ["9 月份的回撤区间", "11 月 5 日的成交", "2026年12月4日", "下午 4 点收盘", "9 点 30 分开盘"],
)
def test_a_chinese_date_or_clock_time_is_not_a_number_to_check(text: str) -> None:
    # "September" or "9:30" in English are not checked either; a Chinese question that
    # names a month was dropped for "numbers no calculation produced".
    assert numbers_in(text) == []


@pytest.mark.parametrize(
    ("text", "numbers"),
    [("过去 3 个月", ["3"]), ("3 月期国债", ["3"]), ("标普下跌 50 点", ["50"]), ("第 4 行", ["4"])],
)
def test_durations_points_and_lines_are_still_numbers(text: str, numbers: list[str]) -> None:
    assert numbers_in(text) == numbers


def test_the_evaluators_note_joins_its_halves_in_the_question_language() -> None:
    from questionme.models.mock import MockProvider
    from questionme.review.engine import EngineConfig, build_engine
    from questionme.store import Store

    with Store.open() as store:
        t = store.targets.add(target())
        rv = store.reviews.add(review(t))
        engine = build_engine(
            store,
            rv,
            EngineConfig(provider=MockProvider(), model="mock-1.0.0", question_language="zh-CN"),
        )
        assert engine.evaluator.fallback.language == "zh-CN"  # type: ignore[attr-defined]
    joined = tr_in(
        "zh-CN",
        "{note} Only the user can answer because: {reason}",
        note="成交记录只有模型收盘价。",
        reason="只有你知道实际成交价。",
    )
    assert joined == "成交记录只有模型收盘价。只有你能回答：只有你知道实际成交价。"


def test_english_model_text_is_never_shown_in_a_chinese_card() -> None:
    assert readable_in("如果属实，回测会高估收益", "zh-CN")
    assert not readable_in("The backtest assumes fills at the close", "zh-CN")
    assert readable_in("The backtest assumes fills at the close", "en")
    h = hypothesis(target()).model_copy(
        update={"evidence_ids": [], "resolution_note": "No tool applies to this."}
    )
    (item,) = checked_items(h, [], None, language="zh-CN")
    assert item.what == "尝试过用自己的工具核查，但没有找到办法。"
    (english,) = checked_items(h, [], None)
    assert english.what == "Looked for a way to check it with its tools: No tool applies to this."


def _evidence(summary: str, method: VerificationMethod, source: SourceRef) -> Evidence:
    return Evidence(
        id=Evidence.make_id(),
        target_id="tgt_" + "ab" * 16,
        summary=summary,
        status=EvidenceStatus.UNCHECKED,
        sources=[source],
        verification=Verification(method=method, check_ref="calc:" + "c" * 32, scope="x"),
    )


def test_what_was_checked_is_a_short_line_in_either_language() -> None:
    calc = _evidence(
        'Calculation risk.drawdown (in-process tested function) for: depth of losses. Inputs {"a":'
        ' 1}; outputs {"max_drawdown": -0.2}.',
        VerificationMethod.SANDBOX,
        SourceRef(
            kind=SourceKind.SANDBOX,
            locator="calc:" + "c" * 32,
            title="risk.drawdown",
            untrusted=False,
        ),
    )
    assert checked_line(calc) == (
        "Calculation risk.drawdown (in-process tested function) for: depth of losses."
    )
    assert checked_line(calc, "zh-CN") == "运行了经过测试的计算 risk.drawdown。"
    read = _evidence(
        "Read mcp:x/fills.json with mcp:x for: fills. 309 characters.",
        VerificationMethod.TOOL,
        SourceRef(kind=SourceKind.MCP_TOOL, locator="mcp:x/fills.json"),
    )
    assert checked_line(read, "zh-CN") == "读取了 mcp:x/fills.json。"
    assert checked_line(read) == "Read mcp:x/fills.json with mcp:x for: fills. 309 characters."


def _chinese_comparison(refs: dict[str, str]) -> dict[str, object]:
    request = requests(refs)["comparison"]
    return request | {
        "left": request["left"] | {"label": "回测"},
        "right": request["right"] | {"label": "实盘"},
    }


def test_chinese_comparisons_have_no_english_words() -> None:
    data, refs = sources()
    with use_language("zh-CN"):
        cmp = build_presentation(
            PresentationOut(
                format="comparison", title="回测与实盘", request=_chinese_comparison(refs)
            ),
            data,
        )
        assert "回测与实盘的对比" in cmp.description  # no spaces between the Chinese words
        delta = cmp.model_copy(
            update={"spec": cmp.spec | {"rows": [r | {"delta": None} for r in cmp.spec["rows"]]}}
        )
        html = render.native_html(delta) or ""
    assert "不同" in html
    assert "differs" not in html


def test_comparison_rows_can_be_named_for_readers() -> None:
    data, refs = sources()
    request = _chinese_comparison(refs) | {"labels": {"win_rate": "胜率", "avg_return": "平均收益"}}
    with use_language("zh-CN"):
        p = build_presentation(
            PresentationOut(format="comparison", title="回测与实盘", request=request), data
        )
        html = render.native_html(p) or ""
    assert "胜率" in html
    assert "win_rate" not in html
    assert "标记：胜率：" in p.description
    assert p.spec["rows"][0]["key"] == "win_rate"  # the data is unchanged


def test_chinese_date_ticks_have_no_leading_zeros_and_name_the_year() -> None:
    from matplotlib.figure import Figure

    from questionme.present.formats.chart import _date_axis

    days = [date(2026, 6, 1), date(2026, 9, 28)]
    with use_language("zh-CN"):
        fig = Figure()
        ax = fig.add_subplot(111)
        ax.plot(days, [1, 2])  # pyright: ignore[reportArgumentType]
        formatter = _date_axis(ax, days)
        ax.xaxis.set_major_formatter(formatter)
        labels = formatter.format_ticks(ax.xaxis.get_majorticklocs())
        assert any(lb.endswith("月") for lb in labels)
        assert not any(lb.startswith("0") for lb in labels)
        assert formatter.get_offset() == "2026年"  # not the last tick's month


def test_trade_questions_name_their_comparison_rows_in_chinese() -> None:
    from broker_fakes import Fills, et, put
    from questionme.brokers.check import find_issues, record
    from questionme.brokers.plans import PlanBundle, plan_from_dict
    from questionme.brokers.schema import Side
    from questionme.brokers.settings import CheckSettings
    from questionme.schemas import Actor
    from questionme.store import Store

    fills = Fills()
    fills.add(put(), Side.BUY, 2, 1.60, et(1, 9, 45))
    plan = plan_from_dict(
        {
            "id": "p1",
            "symbol": "FAKE",
            "right": "put",
            "strike": 35,
            "expiry": "2027-01-15",
            "side": "buy",
            "quantity": 1,
            "created_at": "2026-12-01T09:00:00-05:00",
            "valid_until": "2026-12-01T16:00:00-05:00",
        },
        source="myplans",
        tz=None,
        locator=None,
    )
    bundle = PlanBundle(plans=[plan], provides={"plans"})
    with use_language("zh-CN"), Store.open() as store:
        issues, calcs, _ = find_issues(fills.fills, bundle, CheckSettings(), now=et(4, 10))
        report = record(store, issues, calcs, requested_by=Actor.user("t"), now=et(4, 10))
    shown = [q for q in report.asked if q.presentation is not None]
    assert shown
    for q in shown:
        html = render.native_html(q.presentation) or ""  # type: ignore[arg-type]
        assert "数量" in html
        assert "quantity" not in html
        assert "看跌" in html
        assert ">put<" not in html


def test_table_columns_can_be_named_for_readers() -> None:
    data, refs = sources()
    request = requests(refs)["table"] | {
        "labels": {"fill_price": "成交价", "model_price": "模型价", "nope": "无此列"}
    }
    with use_language("zh-CN"):
        p = build_presentation(
            PresentationOut(format="table", title="成交记录", request=request), data
        )
        html = render.native_html(p) or ""
    assert "<th>成交价</th>" in html
    assert "fill_price" not in html
    assert "成交价 = " in p.description
    assert "无此列" not in p.spec["labels"].values()  # only columns the table shows
    assert p.spec["columns"][-1] != "成交价"  # the data keeps its own names


def test_worked_example_keys_can_be_named_for_readers() -> None:
    data, refs = sources()
    request = requests(refs)["worked_example"] | {"labels": {"delta": "Delta 值", "price": "价格"}}
    with use_language("zh-CN"):
        p = build_presentation(
            PresentationOut(format="worked_example", title="定价", request=request), data
        )
        html = render.native_html(p) or ""
    assert "价格" in html
    assert ">delta<" not in html
    assert ">> Delta 值 = " in p.description
    assert [o["key"] for o in p.spec["outputs"]] == ["price", "delta"]


def test_short_table_cells_stay_on_one_line_and_long_ones_wrap() -> None:
    from questionme.present.formats.base import wrap
    from questionme.present.html import STYLE

    data, refs = sources()
    request = requests(refs)["table"] | {"labels": {"fill_price": "成交价"}}
    with use_language("zh-CN"):
        p = build_presentation(
            PresentationOut(format="table", title="成交记录", request=request), data
        )
        html = render.native_html(p) or ""
    assert "<th>成交价</th>" in html  # not broken into 成交 / 价 on a phone
    assert wrap("2026-11-05") == ""
    assert wrap("2026-11-05", "mark") == ' class="mark"'
    assert wrap("a sentence long enough to need more than one line") == ' class="w"'
    assert ".qm-table th, .qm-table td { white-space: nowrap; }" in STYLE


def test_where_to_look_roles_take_the_languages_brackets() -> None:
    """The page's "where to look" list read "fakestreet: engine() (评审对象)": half-width
    brackets around Chinese. The terminal already used full-width ones."""
    from questionme.present.html import where_fragment
    from questionme.present.where import WHY_TARGET, place_for

    place = place_for("fred:DGS10", why=WHY_TARGET)
    assert place is not None
    with use_language("zh-CN"):
        assert "（评审对象）</span>" in where_fragment([place])
    assert "(what was reviewed)</span>" in where_fragment([place])


def test_the_monthly_report_names_eastern_time_before_the_time() -> None:
    from datetime import time
    from zoneinfo import ZoneInfo

    from questionme.schedule.cadence import Monthly

    monthly = Monthly(day=1, at=time(18, 0), tz=ZoneInfo("America/New_York"))
    with use_language("zh-CN"):
        assert monthly.describe() == "每月 1 日美东时间 18:00"
        # Another zone keeps the space Chinese puts before Latin letters.
        london = Monthly(day=1, at=time(18, 0), tz=ZoneInfo("Europe/London"))
        assert london.describe() == "每月 1 日 Europe/London 18:00"
