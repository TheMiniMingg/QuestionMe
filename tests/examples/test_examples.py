"""The example projects: fake data that is up to date, issues that are really planted (the
tested calculations find them and the pack checks trigger on what they find), and a review
that runs end to end over a copy through the files connector."""

from __future__ import annotations

import asyncio
import csv
import json
import runpy
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from questionme.calc import registry
from questionme.connectors.files import FilesConnector
from questionme.examples import ROOT, ExampleError, copy_example, get_example, list_examples
from questionme.models.mock import MockProvider
from questionme.packs.base import CheckOutcome
from questionme.packs.loader import load_packs
from questionme.review.engine import EngineConfig, build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.review.tools import ToolKind
from questionme.schemas import Actor, ReviewStatus
from questionme.store import Store

REPO = Path(__file__).resolve().parents[2]
GENERATOR = REPO / "scripts" / "generate_examples.py"
NAMES = ["backtest-repo", "thesis", "trade-journal"]


def calc(name: str, **inputs: Any) -> dict[str, Any]:
    fn = registry().get(name)
    return fn(fn.input_model.model_validate(inputs)).model_dump()


def check(check_id: str) -> Any:
    for pack in load_packs():
        for c in pack.checks():
            if c.id == check_id:
                return c
    raise AssertionError(f"no check {check_id}")


def triggered(check_id: str, **facts: object) -> bool:
    return check(check_id).evaluate(facts).outcome is CheckOutcome.TRIGGERED


def rows(name: str, rel: str) -> list[dict[str, str]]:
    with (ROOT / name / "project" / rel).open() as fh:
        return list(csv.DictReader(fh))


# --- the examples themselves ------------------------------------------------------------


def test_three_examples_with_answer_keys_outside_the_project() -> None:
    examples = list_examples()
    assert [e.name for e in examples] == NAMES
    for ex in examples:
        assert ex.planted, ex.name
        assert not (ex.project / "example.toml").exists()
        files = [p.name for p in ex.project.rglob("*") if p.is_file()]
        assert "README.md" in files or "thesis.md" in files
        for p in ex.planted:
            c = check(p.check)  # every planted issue names a real check...
            # ...that the example's tags select, so a review looks for it.
            assert set(c.target_tags) & set(ex.tags), (ex.name, p.check)


def test_generated_data_is_up_to_date() -> None:
    """``scripts/generate_examples.py`` rebuilds exactly the committed files."""
    gen = runpy.run_path(str(GENERATOR))
    for path, text in gen["generate"]().items():
        assert path.read_text() == text, f"{path} is stale: run scripts/generate_examples.py"
    dont_write = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        outputs = gen["backtest_outputs"](ROOT)
    finally:
        sys.dont_write_bytecode = dont_write
    for path, text in outputs.items():
        assert path.read_text() == text, f"{path} is stale: run scripts/generate_examples.py"


def test_only_fake_tickers() -> None:
    tickers = {r["ticker"] for r in rows("trade-journal", "journal.csv")}
    tickers |= {r["ticker"] for r in rows("backtest-repo", "data/prices.csv")}
    assert tickers
    assert all(t == "DEMO" or t.startswith("ZZ") for t in tickers), tickers


def test_copy_copies_the_project_only(tmp_path: Path) -> None:
    dest = copy_example("thesis", tmp_path / "t")
    assert (dest / "thesis.md").is_file()
    assert (dest / "market" / "daily_closes.csv").is_file()
    assert not (dest / "example.toml").exists()
    with pytest.raises(ExampleError, match="not an empty folder"):
        copy_example("thesis", dest)
    with pytest.raises(ExampleError, match="no example named"):
        copy_example("nope", tmp_path / "x")
    empty = tmp_path / "empty"
    empty.mkdir()
    assert copy_example("trade-journal", empty) == empty.resolve()


# --- planted issues are real -------------------------------------------------------------


def test_trade_journal_planted_issues() -> None:
    journal = rows("trade-journal", "journal.csv")
    decisions, prev = [], None
    for r in journal:
        pnl, overridden = float(r["pnl_usd"]), r["followed_rule"] == "no"
        assert overridden == (r["rule_signal"] == "skip")
        decisions.append(
            {
                "pnl": pnl,
                "overridden": overridden,
                "rule_pnl": 0.0 if overridden else pnl,  # the rule said skip: no trade
                "after_loss": None if prev is None else prev < 0,
            }
        )
        prev = pnl
    ov = calc("process.override_analysis", decisions=decisions)
    assert triggered(
        "FIN-OP-001",
        overrides_total=ov["overrides_total"],
        override_rate_ratio=ov["override_rate_ratio"],
        overrides_only_after_losses=ov["overrides_only_after_losses"],
    )
    assert ov["value_added_upper"] < 0  # FIN-OP-003: overrides lose, interval and all

    stated = [float(r["stated_probability"]) for r in journal]
    won = [1 if float(r["pnl_usd"]) > 0 else 0 for r in journal]
    table = calc("stats.calibration_table", probabilities=stated, outcomes=won, bins=5)
    assert table["n"] == len(journal)
    hits = calc("stats.wilson_interval", successes=sum(won), trials=len(won))
    assert triggered(
        "FIN-OP-011",
        n=table["n"],
        mean_stated_probability=sum(stated) / len(stated),
        base_rate=sum(won) / len(won),
        upper=hits["upper"],
    )

    no_plan = sum(1 for r in journal if not r["exit_plan"].strip())
    assert no_plan == 6
    assert triggered(
        "FIN-OP-007", positions_checked=len(journal), positions_without_exit_condition=no_plan
    )

    ny = "-05:00"  # journal times are New York local; only their order matters here
    uses = [
        {
            "input": r["trade_id"],
            "decision_time": r["closed_at"] + ny,
            "available_at": r["edited_at"] + ny,
        }
        for r in journal
        if r["edited_at"]
    ]
    timing = calc("backtest.availability_timing_test", uses=uses)
    assert timing["total_violations"] == 3  # edited after the outcome was known
    assert triggered(
        "FIN-OP-006",
        entries_checked=len(journal),
        entries_edited_after_outcome=timing["total_violations"],
    )


def test_backtest_repo_planted_issues(tmp_path: Path) -> None:
    fundamentals = rows("backtest-repo", "data/fundamentals.csv")
    months = sorted({r["month_end"] for r in rows("backtest-repo", "data/prices.csv")})
    # backtest.py uses a quarter's figures from the first month-end on or after period_end.
    uses = []
    for r in fundamentals:
        decision = next((m for m in months if m >= r["period_end"]), None)
        if decision is not None:
            uses.append(
                {
                    "input": f"{r['ticker']} eps {r['period_end']}",
                    "decision_time": f"{decision}T21:00:00+00:00",
                    "available_at": f"{r['filed_at']}T21:00:00+00:00",
                }
            )
    timing = calc("backtest.availability_timing_test", uses=uses)
    assert timing["total_violations"] == len(uses)  # every quarter is used before filing
    assert triggered(
        "FIN-BT-001",
        inputs_checked=1,
        inputs_without_availability_time=0,
        inputs_available_after_decision=1,
    )

    missing = sum(1 for r in fundamentals if not r["eps_growth_yoy"])
    assert missing == 3
    assert triggered(
        "FIN-DI-002", missing_becomes_zero=True, missing_rate=missing / len(fundamentals)
    )
    assert triggered("FIN-BT-005", costs_modelled=False, cost_model_checked_against_fills=False)

    # The look-ahead is what makes the results look good: join on filing date instead and
    # the Sharpe ratio falls. Run the example's own code, in a copy.
    dest = copy_example("backtest-repo", tmp_path / "bt")
    script = (
        "import json, sys, csv\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from pathlib import Path\n"
        "import backtest\n"
        "root = Path(sys.argv[1]); params = backtest.load_params(root)\n"
        "buggy = backtest.run(root, params)['sharpe']\n"
        "filed = {}\n"
        "for r in csv.DictReader(open(root / 'data' / 'fundamentals.csv')):\n"
        "    filed.setdefault(r['ticker'], []).append(\n"
        "        (r['filed_at'], float(r['eps_growth_yoy'] or 0)))\n"
        "backtest.load_fundamentals = lambda _: {t: sorted(v) for t, v in filed.items()}\n"
        "print(json.dumps([buggy, backtest.run(root, params)['sharpe']]))\n"
    )
    out = subprocess.run(
        [sys.executable, "-B", "-c", script, str(dest)],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    buggy, honest = (float(x) for x in out.stdout.strip().strip("[]").split(","))
    assert f"| Sharpe ratio | {buggy:.2f} |" in (dest / "results.md").read_text()
    assert buggy - honest > 0.5


def test_backtest_script_runs_as_documented(tmp_path: Path) -> None:
    dest = copy_example("backtest-repo", tmp_path / "bt")
    out = subprocess.run(
        [sys.executable, "-B", "backtest.py"],
        cwd=dest,
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    assert "sharpe:" in out.stdout


def test_thesis_planted_issues() -> None:
    fin = rows("thesis", "financials.csv")
    margins = [float(r["gross_margin"]) for r in fin]
    falls = [fin[i]["quarter"] for i in range(1, len(fin)) if margins[i] < margins[i - 1]]
    assert falls == ["2025Q2"]  # "expanded every quarter" is contradicted by its own data
    assert "expanded every quarter" in (ROOT / "thesis" / "project" / "thesis.md").read_text()
    assert triggered("FIN-CR-003", claims_checked=1, claims_contradicted=len(falls))

    closes = rows("thesis", "market/daily_closes.csv")
    sector = [float(r["zz_sector_index"]) for r in closes]
    rets = [sector[i] / sector[i - 1] - 1 for i in range(1, len(sector))]
    decay = calc(
        "portfolio.leveraged_etf_decay",
        underlying_returns=rets[:126],
        leverage=-3,
        expense_ratio_annual=0.0095,
    )
    assert triggered(
        "FIN-PR-003",
        leveraged_etf_positions=1,
        longest_holding_days=252,
        decay_vs_target=decay["decay_vs_target"],
    )
    # The fund in the data really is a daily-reset -3x of the sector.
    fund = [float(r["ZZQS"]) for r in closes]
    assert fund[1] / fund[0] - 1 == pytest.approx(-3 * rets[0], abs=2e-4)
    assert triggered("FIN-PR-004", positions_checked=1, positions_without_max_loss=1)
    assert triggered("FIN-CR-006", has_invalidation_condition=False, has_time_frame=False)


# --- a review over a copy, end to end ----------------------------------------------------


@pytest.mark.parametrize("name", NAMES)
def test_review_runs_over_a_copy(name: str, tmp_path: Path) -> None:
    """The plumbing a user's first review goes through: the copied folder is read through
    the files connector, with every real pack and calculation installed. The mock model
    asks nothing; a real model runs on the user's machine."""
    ex = get_example(name)
    dest = copy_example(name, tmp_path / name)
    files = FilesConnector([str(dest)])
    with Store.open() as store:
        target = resolve_target(
            store, str(dest), kind=ex.kind, declared_intent=ex.intent, tags=list(ex.tags)
        )
        review = create_review(store, target, requested_by=Actor.user(), angle=ex.angle)
        engine = build_engine(
            store,
            review,
            EngineConfig(
                provider=MockProvider(),
                model="mock",
                connectors=[files],
                packs=load_packs(),
                calc=registry(),
                require_exams=False,
            ),
        )
        done = asyncio.run(ReviewLoop(store, engine).run(review.id))
        assert done.status is ReviewStatus.DONE, done.error
        snapshot = store.snapshots.require(done.snapshot_id or "")
        assert snapshot.items  # the copy was read
        assert engine.toolbox is not None
        reads = [c for c in engine.toolbox.calls if c.kind is ToolKind.FETCH]
        assert all(c.ok for c in reads), [c.error for c in reads]
    # Reading never changed the copy.
    for path in ex.project.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            assert (dest / path.relative_to(ex.project)).read_bytes() == path.read_bytes()


# --- the README's example questions -------------------------------------------------------


def _readme_section(heading: str) -> str:
    """One ``## `` section of the README, as one line of text without quote marks."""
    text = (REPO / "README.md").read_text(encoding="utf-8")
    start = text.index(heading)
    end = text.find("\n## ", start + 1)
    return " ".join(text[start : end if end != -1 else None].replace(">", " ").split())


def _readme_examples() -> str:
    return _readme_section("## Example questions")


def test_readme_example_questions_match_the_examples(tmp_path: Path) -> None:
    """Every number the README's example questions show is what the examples really give."""
    shown = _readme_examples()
    expected: list[str] = []

    # 1 and 2: look-ahead and missing values in the backtest.
    fundamentals = rows("backtest-repo", "data/fundamentals.csv")
    lags = [
        (date.fromisoformat(r["filed_at"]) - date.fromisoformat(r["period_end"])).days
        for r in fundamentals
    ]
    n = len(fundamentals)
    missing = sum(1 for r in fundamentals if not r["eps_growth_yoy"])
    dest = copy_example("backtest-repo", tmp_path / "bt")
    script = (
        "import json, sys, csv\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from pathlib import Path\n"
        "import backtest\n"
        "root = Path(sys.argv[1]); params = backtest.load_params(root)\n"
        "a = backtest.run(root, params)\n"
        "filed = {}\n"
        "for r in csv.DictReader(open(root / 'data' / 'fundamentals.csv')):\n"
        "    filed.setdefault(r['ticker'], []).append(\n"
        "        (r['filed_at'], float(r['eps_growth_yoy'] or 0)))\n"
        "backtest.load_fundamentals = lambda _: {t: sorted(v) for t, v in filed.items()}\n"
        "b = backtest.run(root, params)\n"
        "print(json.dumps([a['sharpe'], b['sharpe'], a['annual_return'], b['annual_return']]))\n"
    )
    out = subprocess.run(
        [sys.executable, "-B", "-c", script, str(dest)],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    sharpe, sharpe_filed, ret, ret_filed = json.loads(out.stdout)
    expected += [
        f"filed {min(lags)} to {max(lags)} days later",
        f"falls from {sharpe:.2f} to {sharpe_filed:.2f}",
        f"from {ret:.1%} to {ret_filed:.1%}",
        f"filed = {n} of {n}",
        f"Sharpe as written = {sharpe:.2f}; Sharpe on filing dates = {sharpe_filed:.2f}",
        f"blank EPS growth values = {missing} of {n} quarters",
    ]

    # 3: the margin claim against the thesis's own financials.
    fin = rows("thesis", "financials.csv")
    m = [float(r["gross_margin"]) for r in fin]
    falls = [i for i in range(1, len(m)) if m[i] < m[i - 1]]
    assert len(falls) == 1
    i = falls[0]
    expected += [
        f"fell from {m[i - 1]:.1%} to {m[i]:.1%} in {fin[i]['quarter']}",
        f"gross margin fell = {len(falls)} of {len(m) - 1}",
    ]

    # 4: the daily-reset inverse fund over the first half of the data.
    closes = rows("thesis", "market/daily_closes.csv")
    sector = [float(r["zz_sector_index"]) for r in closes]
    rets = [sector[k] / sector[k - 1] - 1 for k in range(1, len(sector))]
    d = calc(
        "portfolio.leveraged_etf_decay",
        underlying_returns=rets[:126],
        leverage=-3,
        expense_ratio_annual=0.0095,
    )
    expected += [
        f"sector fell {-d['underlying_return']:.1%}",
        f"would have gained {d['target_return']:.1%}",
        f"ZZQS gained {d['fund_return']:.1%}",
        f"sector return = {d['underlying_return']:.1%}",
        f"3x target = +{d['target_return']:.1%}",
        f"ZZQS = +{d['fund_return']:.1%}",
        f"shortfall against target = {d['decay_vs_target'] * 100:.1f} points",
        f"= {d['realised_vol_annualised']:.1%} a year",
    ]

    # 5: the position with no stop: its worst fall (tested) and what it and the hedge would
    # have done to the account, held from the first close (the README shows these as
    # computed ad hoc, the way the sample page for its pictures computes them).
    zzqm = [float(r["ZZQM"]) for r in closes]
    zzqs = [float(r["ZZQS"]) for r in closes]
    dd = calc("risk.drawdown", values=zzqm, kind="equity")
    trough = dd["trough_index"]
    position = 12 * (zzqm[trough] / zzqm[0] - 1)
    hedge = 4 * (zzqs[trough] / zzqs[0] - 1)
    assert dd["peak_index"] == 0  # the first close is the 2025 high
    assert trough == min(range(len(zzqm)), key=lambda k: zzqm[k])
    position_text = [
        f"ZZQM fell {dd['max_drawdown']:.1%} from its 2025 high",
        f"ZZQM's worst fall from a peak = -{dd['max_drawdown']:.1%}",
        f"12% position, as a share of the account = {position:+.1f}%",
        f"4% ZZQS hedge = {hedge:+.1f}%",
        f"share of the loss the hedge covered = {-hedge / position:.0%}",
    ]
    position_zh = [
        f"ZZQM 从 2025 年的高点跌了 {dd['max_drawdown']:.1%}",
        f"ZZQM 从高点的最大跌幅 = -{dd['max_drawdown']:.1%}",
        f"12% 仓位，占账户 = {position:+.1f}%",
        f"4% 的 ZZQS 对冲 = {hedge:+.1f}%",
        f"对冲抵消的亏损比例 = {-hedge / position:.0%}",
    ]
    expected += position_text

    # 6: overrides in the journal.
    journal = rows("trade-journal", "journal.csv")
    decisions: list[dict[str, Any]] = []
    prev: float | None = None
    for r in journal:
        pnl, overridden = float(r["pnl_usd"]), r["followed_rule"] == "no"
        decisions.append(
            {
                "pnl": pnl,
                "overridden": overridden,
                "rule_pnl": 0.0 if overridden else pnl,
                "after_loss": None if prev is None else prev < 0,
            }
        )
        prev = pnl
    ov = calc("process.override_analysis", decisions=decisions)
    lost = sum(1 for x in decisions if x["overridden"] and x["pnl"] < 0)
    assert all(r["rule_signal"] == "skip" for r in journal if r["followed_rule"] == "no")
    expected += [
        f"{lost} of the {ov['overrides_total']} overrides lost money",
        f"saved ${-ov['override_value_added']:,.2f}",
        f"override rate after losses = {ov['override_rate_after_losses']:.1%}",
        f"after wins = {ov['override_rate_after_wins']:.1%}",
        f"overrides that lost = {lost} of {ov['overrides_total']}",
        f"value added by overrides = -${-ov['override_value_added']:,.2f}",
        f"(only {ov['overrides_total']} overrides",
    ]

    missing_text = [e for e in expected if e not in shown]
    assert not missing_text, missing_text

    # The Simplified Chinese section repeats questions 1, 6 and 5 with the same numbers.
    zh = _readme_section("## 简体中文")
    expected_zh = [
        f"晚了 {min(lags)} 到 {max(lags)} 天才发布",
        f"夏普比率从 {sharpe:.2f} 降到 {sharpe_filed:.2f}",
        f"年化收益从 {ret:.1%} 降到 {ret_filed:.1%}",
        f"被使用的季度 = {n} / {n}",
        f"原始夏普比率 = {sharpe:.2f}；按发布日计算的夏普比率 = {sharpe_filed:.2f}",
        f"这 {ov['overrides_total']} 次推翻里有 {lost} 次亏了钱",
        f"能省下 ${-ov['override_value_added']:,.2f}",
        f"亏损后推翻比例 = {ov['override_rate_after_losses']:.1%}",
        f"盈利后 = {ov['override_rate_after_wins']:.1%}",
        f"亏钱的推翻 = {lost} / {ov['overrides_total']}",
        f"推翻规则带来的盈亏 = -${-ov['override_value_added']:,.2f}",
        f"只有 {ov['overrides_total']} 次推翻",
    ]
    expected_zh += position_zh
    missing_zh = [e for e in expected_zh if e not in zh]
    assert not missing_zh, missing_zh


def test_readme_source_check_sample_is_what_the_source_check_writes() -> None:
    """The README's sample of the source check's question (a FRED read that timed out, in
    English and Chinese) is word for word what the source check writes for that problem,
    as macos/scripts/sample_page.py records it for the README's pictures."""
    from questionme.i18n import EN, N_, ZH_CN, use_language
    from questionme.review import sources
    from questionme.schemas import SourceIssue, Target, TargetKind

    found = sources._Found(
        issue=SourceIssue.UNREADABLE, source="fred", reason=N_("it did not answer in time")
    )
    found.add("fred:DTB3", "timed out after 30 s", "tool:0193b7d4")
    target = Target.create(TargetKind.REPO, "/tmp/backtest-repo", "backtest-repo")
    for language, section in ((EN, _readme_examples()), (ZH_CN, _readme_section("## 简体中文"))):
        with use_language(language):
            _, _, fix, text, why = sources._texts(found, target)
        flat = [" ".join(t.split()) for t in (text, why, fix)]
        missing = [t for t in flat if t not in section]
        assert not missing, (language, missing)
    script = (REPO / "macos" / "scripts" / "sample_page.py").read_text(encoding="utf-8")
    assert 'SOURCE_LOCATOR = "fred:DTB3"' in script
    assert 'reason=N_("it did not answer in time")' in script


def test_every_example_reads_in_chinese() -> None:
    """`questionme examples` and `examples answers` showed English to a Chinese reader. Each
    example and each planted issue has Chinese, in the catalog's house style: full-width
    punctuation between Chinese, a space between Chinese and Latin letters or digits, and
    the same file and column names as the English."""
    import re

    from typer.testing import CliRunner

    from questionme.config.display import DisplaySettings, save_display
    from questionme.i18n import CJK, use_language
    from questionme.interfaces.cli.app import build_app

    cjk = re.compile(f"[{CJK}]")
    half_width = re.compile(f"[{CJK}][,;?!:][{CJK}]")
    glued = re.compile(f"[{CJK}][A-Za-z0-9]|[A-Za-z0-9][{CJK}]")
    names = re.compile(r"[\w./-]+\.(?:py|md|csv|json)|\b[a-z]+_[a-z_]+\b")
    with use_language("zh-CN"):
        for ex in list_examples():
            texts = [ex.shown("title"), ex.shown("summary")]
            for p in ex.planted:
                texts += [p.shown("what"), p.shown("where")]
                for english, chinese in ((p.what, p.shown("what")), (p.where, p.shown("where"))):
                    assert set(names.findall(english)) <= set(names.findall(chinese)), chinese
            for text in texts:
                assert cjk.search(text) or "." in text, (ex.name, text)  # or a bare file name
                assert not half_width.search(text), text
                assert not glued.search(text), text
    save_display(DisplaySettings(language="zh-CN"))
    listing = CliRunner().invoke(build_app(plugins=False), ["examples"]).output
    answers = CliRunner().invoke(build_app(plugins=False), ["examples", "answers", "thesis"])
    assert "回测代码仓库：" in listing
    assert "Backtest repository" not in listing
    assert "FIN-CR-003：论点说毛利率" in answers.output
    assert "位置：thesis.md 的 Why 1 部分" in answers.output
    # English stays English.
    save_display(DisplaySettings(language="en"))
    listing = CliRunner().invoke(build_app(plugins=False), ["examples"]).output
    assert "backtest-repo   Backtest repository: A small" in listing
