"""The trade feature in Simplified Chinese: every kind of trade question reads in the
question language with each number still a calculation output, and the trade commands and
doctor line follow the display language."""

from __future__ import annotations

import asyncio
import logging
import re
import shutil
from datetime import date
from pathlib import Path

import pytest
from typer.testing import CliRunner

from broker_fakes import FIXTURES, Fills, call, et, put
from questionme.brokers import service
from questionme.brokers.check import find_issues, record
from questionme.brokers.importers import import_file
from questionme.brokers.plans import PlanBundle, Signal, plan_from_dict, read_plans_file
from questionme.brokers.schema import Fill, Side
from questionme.brokers.settings import CheckSettings, PlanSourceConfig, TradeSourceConfig
from questionme.brokers.store import TradeStore
from questionme.config.display import DisplaySettings, save_display
from questionme.config.settings import load_settings
from questionme.i18n import CJK, use_language
from questionme.interfaces.cli.app import build_app
from questionme.review.quality import specificity_problems
from questionme.schemas import Actor, Question, utcnow
from questionme.store import Store

NOW = et(4, 10, 0)
_CJK = re.compile(f"[{CJK}]")
#: English template words that would show an untranslated piece of a Chinese question.
_ENGLISH = re.compile(
    r"\b(you|the|plan|and|on|at|of|was|is|by|it|bought|sold|added|contracts?|shares?|"
    r"minutes?|hours?|days?|after|before|bet|signal|deadline|open|exit|ET)\b"
)


def _plan(**fields: object) -> dict[str, object]:
    return {
        "id": "p1",
        "symbol": "FAKE",
        "right": "put",
        "strike": 35,
        "expiry": "2027-01-15",
        "side": "buy",
        "created_at": "2026-12-01T09:00:00-05:00",
        "valid_until": "2026-12-01T16:00:00-05:00",
    } | fields


def _bundle(*plans: dict[str, object], **extra: object) -> PlanBundle:
    made = [plan_from_dict(p, source="myplans", tz=None, locator=None) for p in plans]
    return PlanBundle(plans=made, provides={"plans"}, **extra)  # type: ignore[arg-type]


def _scenarios() -> list[tuple[str, list[Fill], PlanBundle, object]]:
    """One scenario per kind of question (and each wording variant), on fake trades."""
    out: list[tuple[str, list[Fill], PlanBundle, object]] = [
        (
            "the fake export",
            import_file(FIXTURES / "webull_orders.csv").fills,
            read_plans_file(FIXTURES / "plans.toml", source="myplans"),
            NOW,
        )
    ]
    b = Fills()
    b.add(put(), Side.BUY, 1, 1.60, et(1, 9, 45))
    out.append(("over budget", b.fills, _bundle(_plan(quantity=1, max_cost=100)), NOW))
    out.append(
        (
            "early",
            b.fills,
            _bundle(_plan(valid_from="2026-12-01T10:30:00-05:00", valid_until=None)),
            NOW,
        )
    )
    out.append(
        (
            "blocked",
            b.fills,
            _bundle(_plan(status="blocked", blocked_by=["an Owner set this name to avoid"])),
            NOW,
        )
    )
    out.append(("cancelled", b.fills, _bundle(_plan(status="cancelled")), NOW))
    held = _plan(
        id="x",
        action="close",
        side="sell",
        created_at="2026-12-02T09:00:00-05:00",
        valid_until="2026-12-02T16:00:00-05:00",
    )
    out.append(("exit missed", b.fills, _bundle(held), NOW))
    near = put(20, expiry=date(2026, 12, 4))
    e = Fills()
    e.add(near, Side.BUY, 1, 0.80, et(1, 10, 0))
    to_expiry = _plan(
        id="x",
        action="close",
        side="sell",
        strike=20,
        expiry="2026-12-04",
        created_at="2026-12-02T09:00:00-05:00",
        valid_until="2026-12-03T16:00:00-05:00",
    )
    out.append(("held to expiry", e.fills, _bundle(to_expiry), et(7, 10, 0)))
    a = Fills()
    a.add(put(), Side.BUY, 1, 1.60, et(1, 10, 0))
    a.add(put(), Side.BUY, 1, 2.40, et(3, 14, 0))
    out.append(
        (
            "an addition",
            a.fills,
            _bundle(_plan(quantity=1, price_low=1.55, price_high=1.65)),
            NOW,
        )
    )
    s = Fills()
    s.add(call(40), Side.BUY, 1, 3.00, et(1, 10, 0))
    s.add(call(45), Side.SELL, 1, 1.20, et(1, 10, 0))
    spread_exit = {
        "id": "x1",
        "action": "close",
        "legs": [
            {
                "symbol": "FAKE",
                "right": "call",
                "strike": 40,
                "expiry": "2027-01-15",
                "side": "sell",
            },
            {
                "symbol": "FAKE",
                "right": "call",
                "strike": 45,
                "expiry": "2027-01-15",
                "side": "buy",
            },
        ],
        "created_at": "2026-12-02T09:00:00-05:00",
        "valid_until": "2026-12-03T16:00:00-05:00",
    }
    out.append(("a spread's exit", s.fills, _bundle(spread_exit), NOW))
    d = Fills()
    d.add(call(50), Side.BUY, 1, 2.00, et(2, 0, 0), time_known=False)
    bearish = [
        Signal(source="myplans", symbol="FAKE", direction="bearish", at=et(1, 15, 0)),
        Signal(source="myplans", symbol="FAKE", direction="bearish", at=et(2, 9, 0)),
    ]
    out.append(
        ("a date-only trade", d.fills, PlanBundle(signals=bearish, provides={"signals"}), NOW)
    )
    return out


def _asked_in_chinese(caplog: pytest.LogCaptureFixture) -> list[tuple[str, Question]]:
    caplog.set_level(logging.WARNING, logger="questionme.brokers.check")
    asked: list[tuple[str, Question]] = []
    with use_language("zh-CN"), Store.open() as store:
        for name, fills, bundle, now in _scenarios():
            issues, calcs, _ = find_issues(fills, bundle, CheckSettings(), now=now)  # type: ignore[arg-type]
            report = record(
                store,
                issues,
                calcs,
                requested_by=Actor.user("t"),
                max_questions=20,
                now=now,  # type: ignore[arg-type]
            )
            asked += [(name, q) for q in report.asked]
    return asked


def test_every_kind_of_trade_question_reads_in_chinese(caplog: pytest.LogCaptureFixture) -> None:
    asked = _asked_in_chinese(caplog)
    kinds = {q.fingerprint.split(":")[1] for _, q in asked if q.fingerprint}
    assert kinds == {
        f"trades.{c}"
        for c in (
            "against_signal",
            "contract_differs",
            "entered_early",
            "entered_late",
            "exit_not_done",
            "exit_price_off",
            "no_journal_note",
            "no_plan",
            "off_size",
            "over_budget",
            "plan_blocked",
            "price_outside",
        )
    }
    for name, q in asked:
        for text in (q.text, q.why_it_matters, q.what_would_resolve, q.why_tools_cannot_answer):
            assert text, name
            assert _CJK.search(text), (name, text)
            assert not _ENGLISH.search(text), (name, text)
        assert not specificity_problems(q), (name, q.text)
        assert all(_CJK.search(f.label) for f in q.figures), (name, q.figures)
        assert all(_CJK.search(c.what) for c in q.checked), (name, q.checked)
    # record() logs any question with a number no calculation produced.
    assert not [r for r in caplog.records if "trade question" in r.getMessage()]


def test_chinese_questions_keep_the_numbers_and_contract(caplog: pytest.LogCaptureFixture) -> None:
    by_check = {
        q.fingerprint: q.text for name, q in _asked_in_chinese(caplog) if name == "the fake export"
    }
    contract = by_check["chk:trades.contract_differs"]
    assert "美东时间 2026-12-01 09:45，你买入" in contract
    assert "FAKE 2027-01-15 $35.00 看跌期权" in contract
    assert "行权价 $40.00" in contract
    assert "比 myplans 计划价格区间的上限 $1.55 高" in by_check["chk:trades.price_outside"]


def test_the_check_writes_questions_in_the_question_language(tmp_path: Path) -> None:
    folder = tmp_path / "exports"
    folder.mkdir()
    service.enable_source(
        TradeSourceConfig(name="wb", kind="file", path=folder, consented_at=utcnow()), agreed=True
    )
    trade = service.load_trade_settings()
    service.save_trade_settings(
        trade.model_copy(
            update={
                "plans": [
                    PlanSourceConfig(name="myplans", kind="file", path=FIXTURES / "plans.toml")
                ]
            }
        )
    )
    TradeStore.open().add("wb", import_file(FIXTURES / "webull_orders.csv").fills, importer="x")
    save_display(DisplaySettings(language="en", question_language="zh-CN"))
    with Store.open() as store:
        run = asyncio.run(service.check(store, settings=load_settings(), now=NOW))
    assert run.report.asked
    assert all(_CJK.search(q.text) for q in run.report.asked)


def test_trade_commands_and_doctor_follow_the_display_language(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from questionme.onboarding import doctor

    monkeypatch.setenv("QUESTIONME_LANG", "zh-CN")
    runner, app = CliRunner(), build_app()
    folder = tmp_path / "exports"
    folder.mkdir()
    shutil.copy(FIXTURES / "webull_orders.csv", folder / "webull_orders.csv")
    formats = runner.invoke(app, ["trades", "formats"])
    assert "Webull 订单历史（CSV）" in formats.output
    assert "获取方式：" in formats.output
    dry = runner.invoke(
        app, ["trades", "import", str(FIXTURES / "webull_orders.csv"), "--dry-run", "--show", "3"]
    )
    assert "以 $1.62 买入 2 张 FAKE 2027-01-15 $35.00 看跌期权" in dry.output
    assert "以 $11.98 买入 30 ZZTP 股票" in dry.output
    assert "试运行：没有保存任何内容。" in dry.output
    off = runner.invoke(app, ["trades", "check"])
    assert off.exit_code == 2
    assert "读取交易已关闭" in off.output
    on = runner.invoke(app, ["trades", "enable", "webull", "--path", str(folder), "--yes"])
    assert on.exit_code == 0, on.output
    assert "允许 QuestionMe 读取" in on.output
    assert "已为 webull（file）开启读取交易。" in on.output
    status = runner.invoke(app, ["trades", "status"])
    assert "读取交易：开" in status.output
    assert '"enabled": true' in runner.invoke(app, ["trades", "status", "--json"]).output
    with use_language("zh-CN"):
        shown = doctor._trades(doctor.Context()).line()
    assert "读取交易：已为 webull (file) 开启" in shown


def test_a_signals_own_words_follow_a_chinese_colon() -> None:
    """The evidence behind a trade against a signal reads "...看跌信号：Trend turned down",
    not a half-width colon between Chinese and the signal's own words."""
    d = Fills()
    d.add(call(50), Side.BUY, 1, 2.00, et(2, 10, 0))
    signal = Signal(
        source="myplans",
        symbol="FAKE",
        direction="bearish",
        at=et(1, 15, 30),
        title="Trend turned down",
    )
    bundle = PlanBundle(signals=[signal], provides={"signals"})
    with use_language("zh-CN"), Store.open() as store:
        issues, calcs, _ = find_issues(d.fills, bundle, CheckSettings(), now=NOW)  # type: ignore[arg-type]
        record(store, issues, calcs, requested_by=Actor.user("t"), now=NOW)  # type: ignore[arg-type]
        said = [e.summary for e in store.evidence.find() if "Trend turned down" in e.summary]
    assert said
    assert all("信号：Trend turned down" in s and ": " not in s for s in said), said
