"""A QuestionMe page with sample questions, for the pictures in the README.

    uv run python macos/scripts/sample_page.py <en|zh-CN> <folder> <page.json>

Copies the three bundled example projects into <folder>, stores finished reviews of them
with questions the README shows (their wording, in English or Chinese): the source check's
question about a read that failed (asked first, with no model), the backtest's look-ahead,
the journal's overrides, the thesis's margin claim with its chart, and the thesis's
position with a chart computed ad hoc. It starts the page on this computer and writes its
login link, the ids of the questions to open (`question`: the position's, `source`: the
source check's) and how many it lists (`open`) into <page.json>. It then serves until
stopped. CI runs it for `QuestionMe --readme-pictures` (docs/mac-app.md, "Building it
yourself"); the data folder is a new temporary one, never yours.

The numbers in the questions are the README's, which tests/examples checks against the
example files; the ones shown as figures and in the charts are computed here, from the
files themselves: by QuestionMe's tested calculations, or, for the position's chart, by
code of the kind a review writes when no tested calculation fits, run by the same
executor and labelled "computed ad hoc" as a review labels it.
"""

from __future__ import annotations

import csv
import json
import os
import shutil
import sys
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

LANG, FOLDER, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
os.environ["QUESTIONME_DATA_DIR"] = tempfile.mkdtemp(prefix="qm-sample-page-")
os.environ["QUESTIONME_NO_KEYRING"] = "1"

from questionme.calc import registry  # noqa: E402
from questionme.config.display import load_display, save_display  # noqa: E402
from questionme.connectors.base import FetchedItem  # noqa: E402
from questionme.i18n import N_  # noqa: E402
from questionme.interfaces.web import make_server  # noqa: E402
from questionme.present import PresentationOut, build_presentation  # noqa: E402
from questionme.present.data import DataSources  # noqa: E402
from questionme.review import sources as source_check  # noqa: E402
from questionme.review.adhoc import EVIDENCE_PREFIXES, figure_suffix  # noqa: E402
from questionme.sandbox import model_code  # noqa: E402
from questionme.sandbox.base import CalcResult, CodeOrigin  # noqa: E402
from questionme.schemas import (  # noqa: E402
    Actor,
    ActorKind,
    Domain,
    Evidence,
    EvidenceStatus,
    Finding,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    Question,
    QuestionStatus,
    Review,
    ReviewStatus,
    Severity,
    SourceIssue,
    SourceKind,
    SourceRef,
    StopReason,
    Target,
    TargetKind,
    Verification,
    VerificationMethod,
)
from questionme.schemas.question import (  # noqa: E402
    CheckedItem,
    Figure,
    QuestionCategory,
    QuestionPoint,
    QuestionProvenance,
)
from questionme.store import Store  # noqa: E402

ZH = LANG == "zh-CN"
EXAMPLES = Path(__file__).resolve().parents[2] / "src" / "questionme" / "examples"
NOW = datetime.now(UTC)


def words(en: str, zh: str) -> str:
    return zh if ZH else en


def copy_example(name: str) -> Path:
    to = FOLDER / name
    shutil.rmtree(to, ignore_errors=True)
    shutil.copytree(EXAMPLES / name / "project", to)
    return to


def tested(name: str, **inputs: Any) -> CalcResult:
    fn = registry().get(name)
    out = fn(fn.input_model.model_validate(inputs)).model_dump()
    return CalcResult(
        function=name,
        function_version="0.1.0",
        origin=CodeOrigin.TESTED,
        inputs=inputs,
        outputs=out,
        ok=True,
        sandboxed=True,
    )


def read(path: Path, data: Any = None) -> FetchedItem:
    return FetchedItem(
        source=SourceRef(kind=SourceKind.FILE, locator=f"file:{path}", as_of=NOW),
        data=data,
        text=path.read_text(),
    )


def line_of(path: Path, needle: str) -> int:
    for i, line in enumerate(path.read_text().splitlines(), start=1):
        if needle in line:
            return i
    raise SystemExit(f"{needle!r} is not in {path}")


def evidence(store: Store, target: Target, found: list[tuple[str, VerificationMethod, str]]):
    return [
        store.evidence.add(
            Evidence(
                id=Evidence.make_id(),
                target_id=target.id,
                summary=summary,
                status=EvidenceStatus.SUPPORTED,
                verification=Verification(method=method, check_ref=ref, scope=target.name),
            )
        )
        for summary, method, ref in found
    ]


def finish(
    store: Store,
    target: Target,
    ago: timedelta,
    question: dict[str, Any],
    *,
    statement: str,
    stake: str,
    kind: HypothesisKind,
    evidence_ids: list[str],
    summary: str,
) -> Question:
    """A finished review of ``target`` that asked ``question``."""
    started = NOW - ago
    review = store.reviews.add(
        Review(
            id=Review.make_id(),
            target_id=target.id,
            requested_by=Actor(kind=ActorKind.USER, name="you"),
            created_at=started,
        )
    )
    hypothesis = store.hypotheses.add(
        Hypothesis(
            id=Hypothesis.make_id(),
            target_id=target.id,
            kind=kind,
            statement=statement,
            stake=stake,
            stake_severity=question["severity"],
            status=HypothesisStatus.UNRESOLVED,
            evidence_ids=evidence_ids,
            resolution_note="Only the user can settle it",
        )
    )
    asked = store.questions.add(
        Question(
            id=Question.make_id(),
            target_id=target.id,
            review_id=review.id,
            hypothesis_id=hypothesis.id,
            evidence_ids=evidence_ids,
            created_at=started + timedelta(minutes=6),
            updated_at=started + timedelta(minutes=6),
            **question,
        )
    )
    finding = store.findings.add(
        Finding(
            id=Finding.make_id(),
            target_id=target.id,
            hypothesis_id=hypothesis.id,
            review_id=review.id,
            outcome=HypothesisStatus.SUPPORTED,
            severity=question["severity"],
            summary=summary,
            evidence_ids=evidence_ids[:1],
        )
    )
    store.reviews.update(
        review.model_copy(
            update={
                "question_ids": [asked.id],
                "finding_ids": [finding.id],
                "status": ReviewStatus.DONE,
                "started_at": started,
                "finished_at": started + timedelta(minutes=7),
                "stop_reason": StopReason.NO_MATERIAL_CHANGE,
            }
        )
    )
    return asked


def provenance(pack: str, check: str) -> QuestionProvenance:
    return QuestionProvenance(
        provider="anthropic", model="claude-opus-5-5", pack_refs=[pack], check_id=check
    )


def backtest(store: Store) -> Question:
    root = copy_example("backtest-repo")
    code = root / "backtest.py"
    target = store.targets.add(
        Target.create(
            TargetKind.REPO,
            str(root),
            "backtest-repo",
            declared_intent=words(
                "A monthly EPS-growth momentum backtest I want to trade.",
                "一个按月调仓的 EPS 增长动量回测，我打算拿它实盘交易。",
            ),
        )
    )
    ref = "tool:0193b7d0"
    found = evidence(
        store,
        target,
        [
            (
                words(
                    "Read backtest.py and data/fundamentals.csv",
                    "读取了 backtest.py 和 data/fundamentals.csv",
                ),
                VerificationMethod.TOOL,
                ref,
            )
        ],
    )
    line = line_of(code, "if period_end <= month_end")
    return finish(
        store,
        target,
        timedelta(hours=3),
        {
            "text": words(
                "backtest.py scores each stock on a quarter's EPS growth from the day the "
                "quarter ends, but every one of those quarters was filed 26 to 48 days later. "
                "Did you mean to trade on results you could not have seen yet, and if not, "
                "should the backtest wait for the filing date before this goes live?",
                "backtest.py 从每个季度结束当天起，就用该季度的 EPS 增长给股票打分，但这些季度的"
                "财报全都晚了 26 到 48 天才发布。你是有意用当时还看不到的业绩来交易吗？如果不是，"
                "上线之前回测是否应该等到财报发布日再使用这些数据？",
            ),
            "why_it_matters": words(
                "The look-ahead is a large part of the edge. Joined on the filing date, the "
                "Sharpe ratio falls from 2.10 to 1.38 and the annual return from 43.0% to "
                "24.4%. The lower numbers are what could really have been traded.",
                "回测的优势有很大一部分来自这种前视偏差。按财报发布日对齐后，夏普比率从 2.10 降到 "
                "1.38，年化收益从 43.0% 降到 24.4%。较低的这组数字，才是当时真正能交易出来的结果。",
            ),
            "what_would_resolve": words(
                "Join fundamentals on filed_at, rerun, and decide whether the strategy still "
                "clears your bar.",
                "按 filed_at 对齐基本面数据，重新运行回测，再判断策略是否仍然达到你的标准。",
            ),
            "categories": [QuestionCategory.LOGIC_FLAW, QuestionCategory.TIMING],
            "domains": [Domain.QUANT_BACKTESTING],
            "severity": Severity.CRITICAL,
            "checked": [
                CheckedItem(
                    what=words(
                        "Compared each quarter's end with its filing date",
                        "逐个季度对比了季度结束日和财报发布日",
                    ),
                    ref=ref,
                )
            ],
            "why_tools_cannot_answer": words(
                "Only you know whether trading on the quarter's end was meant.",
                "只有你知道按季度结束日交易是不是有意为之。",
            ),
            "provenance": provenance("quant_backtesting@0.1.0", "FIN-BT-001"),
            "points": [QuestionPoint(locator=f"file:{code}", lines=(line, line), ref=ref)],
        },
        statement="Each quarter's results were known on the day the quarter ended",
        stake="The backtest's returns would be overstated",
        kind=HypothesisKind.HIDDEN_ASSUMPTION,
        evidence_ids=[e.id for e in found],
        summary="Every quarter is used before it was filed.",
    )


def journal(store: Store) -> Question:
    root = copy_example("trade-journal")
    path = root / "journal.csv"
    rows = list(csv.DictReader(path.open()))
    decisions, previous = [], None
    for row in rows:
        pnl, overridden = float(row["pnl_usd"]), row["followed_rule"] == "no"
        decisions.append(
            {
                "pnl": pnl,
                "overridden": overridden,
                "rule_pnl": 0.0 if overridden else pnl,
                "after_loss": None if previous is None else previous < 0,
            }
        )
        previous = pnl
    calc = tested("process.override_analysis", decisions=decisions)
    out = calc.outputs or {}
    lost = sum(1 for d in decisions if d["overridden"] and d["pnl"] < 0)
    total, value = out["overrides_total"], out["override_value_added"]
    target = store.targets.add(
        Target.create(
            TargetKind.DOCUMENT,
            str(path),
            "trade-journal",
            declared_intent=words(
                "My 2025 swing-trading journal; I want to know whether my process is sound "
                "before I size up.",
                "我 2025 年的波段交易日志；加大仓位之前，我想知道自己的流程是否靠得住。",
            ),
        )
    )
    found = evidence(
        store,
        target,
        [
            (
                words(
                    "Ran the override analysis on every trade in journal.csv",
                    "对 journal.csv 中的每笔交易做了推翻规则分析",
                ),
                VerificationMethod.SANDBOX,
                calc.ref,
            ),
        ],
    )
    return finish(
        store,
        target,
        timedelta(days=1, hours=2),
        {
            "text": words(
                "You overrode your entry rule on about half of the trades after a loss but on "
                f"one in twenty after a win, and {lost} of the {total} overrides lost money. "
                "Were those overrides based on new information about the trade, or on the "
                "last result, and should an override after a loss need a written reason or a "
                "waiting period?",
                "亏损之后，你在大约一半的交易上推翻了自己的入场规则，盈利之后只有二十分之一；"
                f"这 {total} 次推翻里有 {lost} 次亏了钱。这些推翻是基于这笔交易的新信息，还是基于"
                "上一笔的结果？亏损后推翻规则，是否应该先写明理由，或者先等一段时间？",
            ),
            "why_it_matters": words(
                "The rule said skip on every one of those trades, so following it would have "
                f"saved ${-value:,.2f}. Sizing up now would scale that cost as well.",
                f"这些交易按规则本该全部跳过，照规则执行能省下 ${-value:,.2f}。现在加大仓位，"
                "这个代价也会跟着放大。",
            ),
            "what_would_resolve": words(
                "A written reason for each override and a cooling-off rule after losses, then "
                "the override rate re-measured on new trades.",
                "每次推翻规则都写下理由，亏损后设一个冷静期，然后在新的交易上重新统计推翻比例。",
            ),
            "categories": [QuestionCategory.PROCESS, QuestionCategory.LOGIC_FLAW],
            "domains": [Domain.OWN_PROCESS],
            "severity": Severity.HIGH,
            "figures": [
                Figure(
                    label=words("override rate after losses", "亏损后推翻比例"),
                    value=f"{out['override_rate_after_losses']:.1%}",
                    calc_ref=calc.ref,
                ),
                Figure(
                    label=words("after wins", "盈利后"),
                    value=f"{out['override_rate_after_wins']:.1%}",
                    calc_ref=calc.ref,
                ),
                Figure(
                    label=words("overrides that lost", "亏钱的推翻"),
                    value=f"{lost} / {total}" if ZH else f"{lost} of {total}",
                    calc_ref=calc.ref,
                ),
                Figure(
                    label=words("value added by overrides", "推翻规则带来的盈亏"),
                    value=f"-${-value:,.2f}",
                    calc_ref=calc.ref,
                ),
            ],
            "checked": [
                CheckedItem(
                    what=words(
                        "Ran the override analysis on every trade in journal.csv",
                        "对 journal.csv 中的每笔交易做了推翻规则分析",
                    ),
                    ref=calc.ref,
                )
            ],
            "why_tools_cannot_answer": words(
                "Only you know why you overrode the rule on those trades.",
                "只有你知道那些交易为什么推翻了规则。",
            ),
            "provenance": provenance("own_process@0.1.0", "FIN-OP-001"),
        },
        statement="Overrides are based on new information about the trade",
        stake="Sizing up would scale a costly habit",
        kind=HypothesisKind.HIDDEN_ASSUMPTION,
        evidence_ids=[e.id for e in found],
        summary="Overrides cluster after losses and lose to the rule.",
    )


def thesis(store: Store) -> tuple[Question, Target]:
    root = copy_example("thesis")
    numbers, text = root / "financials.csv", root / "thesis.md"
    rows = list(csv.DictReader(numbers.open()))
    margins = [float(r["gross_margin"]) for r in rows]
    falls = [i for i in range(1, len(margins)) if margins[i] < margins[i - 1]]
    if len(falls) != 1:
        raise SystemExit("the thesis example changed: update this sample")
    fell = falls[0]
    quarter = rows[fell]["quarter"]
    series = [
        {"quarter": r["quarter"], "gross_margin_pct": round(float(r["gross_margin"]) * 100, 1)}
        for r in rows
    ]
    target = store.targets.add(
        Target.create(
            TargetKind.TRADE_IDEA,
            str(text),
            "thesis",
            declared_intent=words(
                "A long position in ZZQM sized at 12% of the account, hedged with a 3x "
                "inverse sector fund.",
                "做多 ZZQM，仓位占账户 12%，用 3 倍反向行业基金对冲。",
            ),
        )
    )
    numbers_ref, text_ref = "tool:0193c4e7", "tool:0193c4e2"
    found = evidence(
        store,
        target,
        [
            (
                words(
                    "Read financials.csv, the evidence the thesis cites",
                    "读取了论点引用的证据 financials.csv",
                ),
                VerificationMethod.TOOL,
                numbers_ref,
            ),
            (words("Read thesis.md", "读取了 thesis.md"), VerificationMethod.TOOL, text_ref),
        ],
    )
    data = DataSources(
        calcs={},
        fetched={numbers_ref: read(numbers, data={"rows": series}), text_ref: read(text)},
        evidence=found,
    )
    chart = build_presentation(
        PresentationOut(
            format="chart",
            title=words(
                "Gross margin by quarter (financials.csv)", "各季度毛利率（financials.csv）"
            ),
            request={
                "chart": "line",
                "x_label": words("Quarter", "季度"),
                "y_label": words("Gross margin (%)", "毛利率（%）"),
                "series": [
                    {
                        "name": words("Gross margin", "毛利率"),
                        "ref": numbers_ref,
                        "y": "data.rows[*].gross_margin_pct",
                        "x": "data.rows[*].quarter",
                    }
                ],
                "marks": [
                    {
                        "kind": "point",
                        "label": words("margin fell this quarter", "这个季度毛利率下滑"),
                        "x": quarter,
                    }
                ],
            },
        ),
        data,
    )
    if chart is None:
        raise SystemExit("the chart could not be drawn")
    line = line_of(text, "Margins keep expanding")
    before, after = margins[fell - 1], margins[fell]
    asked = finish(
        store,
        target,
        timedelta(minutes=40),
        {
            "text": words(
                "The thesis says gross margin expanded every quarter for two years, but its "
                f"own financials.csv shows it fell from {before:.1%} to {after:.1%} in "
                f"{quarter}. Is the position being sized on the claim as written, and does "
                '"pricing power is real" still hold if margins can drop like that in one '
                "quarter?",
                "这份论点说毛利率连续两年每个季度都在扩张，但它自己引用的 financials.csv 显示，"
                f"{quarter} 的毛利率从 {before:.1%} 降到了 {after:.1%}。仓位是按论点里的这句话"
                "定的吗？如果毛利率一个季度就能这样下滑，“定价权是真实的”还站得住吗？",
            ),
            "why_it_matters": words(
                "The valuation case (earnings double by 2027, so 30x is cheap) rests on "
                "margins that keep expanding. If they can fall, the stock is expensive on the "
                "thesis's own terms.",
                "估值逻辑（2027 年盈利翻倍，所以 30 倍市盈率算便宜）建立在毛利率持续扩张之上。"
                "如果毛利率会下滑，按论点自己的标准，这只股票就是贵的。",
            ),
            "what_would_resolve": words(
                "Correct the claim to match the data, and rerun the earnings case with margins "
                "that can fall as well as rise.",
                "把这句话改成和数据一致，再用可升可降的毛利率重新测算盈利。",
            ),
            "categories": [QuestionCategory.LOGIC_FLAW, QuestionCategory.ASSUMPTION],
            "domains": [Domain.CORE_REASONING, Domain.FUNDAMENTALS_ACCOUNTING],
            "severity": Severity.HIGH,
            "checked": [
                CheckedItem(
                    what=words(
                        "Read the margins in financials.csv, the evidence the thesis cites",
                        "读取了论点引用的证据 financials.csv 中的毛利率",
                    ),
                    ref=numbers_ref,
                )
            ],
            "why_tools_cannot_answer": words(
                "Only you know whether the position was sized on the claim as written.",
                "只有你知道仓位是不是按论点原话定的。",
            ),
            "provenance": provenance("core_reasoning@0.1.0", "FIN-CR-003"),
            "presentation": chart,
            "points": [QuestionPoint(locator=f"file:{text}", lines=(line, line), ref=text_ref)],
        },
        statement="Gross margin expanded every quarter for two years",
        stake="The valuation case rests on expanding margins",
        kind=HypothesisKind.CONTRADICTION,
        evidence_ids=[e.id for e in found],
        summary="The margin claim is contradicted by the thesis's own financials.csv.",
    )
    return asked, target


#: Code of the kind a review writes when no tested calculation fits (here: what the plan's
#: two positions, held from the first close, would have done to the account). It runs in
#: the same executor as a review's own code, and its numbers are labelled "computed ad hoc".
POSITION_CODE = """
def compute(inputs):
    \"\"\"The plan's 12% ZZQM and 4% ZZQS, held from the first close: what each would have
    done to the account, in percent of it, week by week.\"\"\"
    dates, zzqm, zzqs = inputs["dates"], inputs["zzqm"], inputs["zzqs"]
    w_long, w_hedge = inputs["long_weight"], inputs["hedge_weight"]
    days = []
    for d, m, s in zip(dates, zzqm, zzqs):
        position = w_long * (m / zzqm[0] - 1) * 100
        hedge = w_hedge * (s / zzqs[0] - 1) * 100
        days.append({"date": d, "position": position, "hedge": hedge, "net": position + hedge})
    worst = min(range(len(days)), key=lambda i: days[i]["position"])
    weekly = [days[i] for i in range(0, len(days), 5)]
    if weekly[-1]["date"] != days[-1]["date"]:
        weekly.append(days[-1])
    w = days[worst]
    return {
        "weeks": [{k: (v if k == "date" else round(v, 2)) for k, v in r.items()} for r in weekly],
        "worst_date": w["date"],
        "position_pct_of_account": round(w["position"], 2),
        "hedge_pct_of_account": round(w["hedge"], 2),
        "net_pct_of_account": round(w["net"], 2),
        "share_of_loss_hedged": round(-w["hedge"] / w["position"], 3),
    }
"""


def ad_hoc(code: str, inputs: dict[str, Any]) -> CalcResult:
    check = model_code.check_code(code)
    if not check.ok:
        raise SystemExit(f"the sample's code is refused: {check.error}")
    return CalcResult(
        function=model_code.function_name(code),
        origin=CodeOrigin.MODEL_WRITTEN,
        inputs=inputs,
        outputs=model_code.execute(code, inputs),
        ok=True,
        sandboxed=True,
    )


def position(store: Store, target: Target) -> Question:
    """The plan's position with no stop: its worst fall (tested) and what it and the hedge
    would have done to the account (computed ad hoc), with a chart of the second."""
    rows = list(csv.DictReader((FOLDER / "thesis" / "market" / "daily_closes.csv").open()))
    zzqm = [float(r["ZZQM"]) for r in rows]
    drawdown = tested("risk.drawdown", values=zzqm, kind="equity")
    fell = abs(float((drawdown.outputs or {})["max_drawdown"]))
    code = ad_hoc(
        POSITION_CODE,
        {
            "dates": [r["date"] for r in rows],
            "zzqm": zzqm,
            "zzqs": [float(r["ZZQS"]) for r in rows],
            "long_weight": 0.12,
            "hedge_weight": 0.04,
        },
    )
    out = code.outputs or {}
    plan = FOLDER / "thesis" / "thesis.md"
    plan_ref = "tool:0193c4e9"
    read = evidence(
        store,
        target,
        [
            (
                words(
                    "Read thesis.md and market/daily_closes.csv",
                    "读取了 thesis.md 和 market/daily_closes.csv",
                ),
                VerificationMethod.TOOL,
                plan_ref,
            )
        ],
    )
    found = [
        *read,
        store.evidence.add(
            Evidence(
                id=Evidence.make_id(),
                target_id=target.id,
                summary=words(
                    "Calculation risk.drawdown (sandboxed) for: ZZQM's worst fall from a peak "
                    "in market/daily_closes.csv.",
                    "运行了经过测试的计算 risk.drawdown：market/daily_closes.csv 中 ZZQM "
                    "从高点的最大跌幅。",
                ),
                status=EvidenceStatus.SUPPORTED,
                verification=Verification(
                    method=VerificationMethod.SANDBOX,
                    check_ref=drawdown.ref,
                    scope="risk.drawdown on the inputs listed in this evidence",
                ),
                sources=[
                    SourceRef(kind=SourceKind.SANDBOX, locator=drawdown.ref, title="risk.drawdown")
                ],
            )
        ),
        store.evidence.add(
            Evidence(
                id=Evidence.make_id(),
                target_id=target.id,
                summary=words(
                    f"{EVIDENCE_PREFIXES[0]} code this review wrote, {code.function} (sandboxed, "
                    "not a tested function) for: what the 12% ZZQM position and the 4% ZZQS "
                    "hedge would have done to the account in 2025.",
                    f"临时计算：运行了本次评审自己编写的代码 {code.function}"
                    "（不是经过测试的函数）。",
                ),
                status=EvidenceStatus.SUPPORTED,
                verification=Verification(
                    method=VerificationMethod.SANDBOX,
                    check_ref=code.ref,
                    scope=f"code this review wrote, {code.function}, computed ad hoc (untested) "
                    "on the inputs listed",
                ),
                sources=[
                    SourceRef(
                        kind=SourceKind.SANDBOX,
                        locator=code.ref,
                        title=f"{code.function} (computed ad hoc)",
                        untrusted=True,
                    )
                ],
            )
        ),
    ]
    data = DataSources(calcs={drawdown.ref: drawdown, code.ref: code}, fetched={}, evidence=found)
    weeks = "outputs.weeks[*]"
    chart = build_presentation(
        PresentationOut(
            format="chart",
            title=words(
                "What 2025 would have done to the account (% of it)",
                "2025 年这两笔仓位对账户的影响（占账户的 %）",
            ),
            request={
                "chart": "line",
                "x_label": words("Date (weekly)", "日期（每周）"),
                "y_label": words("% of the account", "占账户的 %"),
                "series": [
                    {
                        "name": words("ZZQM at 12%", "ZZQM（12%）"),
                        "ref": code.ref,
                        "y": f"{weeks}.position",
                        "x": f"{weeks}.date",
                    },
                    {
                        "name": words("ZZQS hedge at 4%", "ZZQS 对冲（4%）"),
                        "ref": code.ref,
                        "y": f"{weeks}.hedge",
                        "x": f"{weeks}.date",
                    },
                    {
                        "name": words("Both together", "两者合计"),
                        "ref": code.ref,
                        "y": f"{weeks}.net",
                        "x": f"{weeks}.date",
                    },
                ],
                "marks": [
                    {
                        "kind": "point",
                        "label": words("lowest point, before any add", "最低点，还没有加仓"),
                        "x": out["worst_date"],
                    }
                ],
            },
        ),
        data,
    )
    if chart is None:
        raise SystemExit("the position's chart could not be drawn")
    suffix = figure_suffix(LANG)
    percent = "{:+.1f}%"
    return finish(
        store,
        target,
        timedelta(minutes=40),
        {
            "text": words(
                "The plan builds ZZQM to 12% of the account with no stop, and adds if it "
                f"falls. In the thesis's own price data ZZQM fell {fell:.1%} from its 2025 "
                "high. What is the most this one position may lose as a share of the "
                "account, and at what price does adding stop?",
                "计划把 ZZQM 建到账户的 12%，不设止损，跌了还要加仓。按论点自己的价格数据，"
                f"ZZQM 从 2025 年的高点跌了 {fell:.1%}。这一笔仓位最多允许亏掉账户的多少？"
                "跌到什么价格就不再加仓？",
            ),
            "why_it_matters": words(
                "With no loss limit, every add raises the stake exactly when the thesis may be "
                "breaking, and the hedge covers only part of the fall: the chart shows what "
                "2025 would have done to the account before a single add.",
                "没有亏损上限，每次加仓都恰好发生在论点可能正在失效的时候，而对冲只能抵消一部分"
                "跌幅：图中是还没有任何加仓时，2025 年会对账户造成的影响。",
            ),
            "what_would_resolve": words(
                "A maximum loss for the position, enforced before each add.",
                "给这笔仓位定一个最大亏损，每次加仓前先对照检查。",
            ),
            "categories": [QuestionCategory.RISK, QuestionCategory.EDGE_CASE],
            "domains": [Domain.PORTFOLIO_RISK],
            "severity": Severity.HIGH,
            "figures": [
                Figure(
                    label=words("ZZQM's worst fall from a peak", "ZZQM 从高点的最大跌幅"),
                    value=f"{-fell:.1%}",
                    calc_ref=drawdown.ref,
                ),
                Figure(
                    label=words("12% position, as a share of the account", "12% 仓位，占账户")
                    + suffix,
                    value=percent.format(out["position_pct_of_account"]),
                    calc_ref=code.ref,
                ),
                Figure(
                    label=words("4% ZZQS hedge", "4% 的 ZZQS 对冲") + suffix,
                    value=percent.format(out["hedge_pct_of_account"]),
                    calc_ref=code.ref,
                ),
                Figure(
                    label=words("share of the loss the hedge covered", "对冲抵消的亏损比例")
                    + suffix,
                    value=f"{out['share_of_loss_hedged']:.0%}",
                    calc_ref=code.ref,
                ),
            ],
            "checked": [
                CheckedItem(
                    what=words(
                        "Ran the tested calculation risk.drawdown on ZZQM's daily closes",
                        "对 ZZQM 的每日收盘价运行了经过测试的计算 risk.drawdown",
                    ),
                    ref=drawdown.ref,
                ),
                CheckedItem(
                    what=words(
                        "Computed ad hoc: ran code this review wrote, "
                        f"{code.function} (not a tested function).",
                        f"临时计算：运行了本次评审自己编写的代码 {code.function}"
                        "（不是经过测试的函数）。",
                    ),
                    ref=code.ref,
                ),
            ],
            "why_tools_cannot_answer": words(
                "Only you can set how much of the account this one idea may lose.",
                "只有你能决定这一个想法最多可以亏掉账户的多少。",
            ),
            "provenance": provenance("portfolio_risk@0.2.0", "FIN-PR-004"),
            "presentation": chart,
            "points": [
                QuestionPoint(
                    locator=f"file:{plan}",
                    lines=(line_of(plan, "No stop"), line_of(plan, "No stop")),
                    ref=plan_ref,
                )
            ],
        },
        statement="The position has a loss limit",
        stake="One company's bad year could take a large part of the account",
        kind=HypothesisKind.HIDDEN_ASSUMPTION,
        evidence_ids=[e.id for e in found],
        summary="The position has no stop and adds on the way down.",
    )


#: The source check's sample: a read of FRED that timed out in the backtest's review.
SOURCE_LOCATOR = "fred:DTB3"


def source_found() -> Any:
    """What the source check found in the backtest's review, as it records it."""
    found = source_check._Found(
        issue=SourceIssue.UNREADABLE,
        source="fred",
        reason=N_("it did not answer in time"),
    )
    found.add(SOURCE_LOCATOR, "timed out after 30 s", "tool:0193b7d4")
    return found


def source_problem(store: Store, backtest_question: Question) -> Question:
    """The source check's question about a read that failed, recorded as a review records
    it (no model): it sorts first wherever questions are listed."""
    review_id, target_id = backtest_question.review_id, backtest_question.target_id
    review = store.reviews.get(review_id) if review_id else None
    target = store.targets.get(target_id) if target_id else None
    if review is None or target is None:
        raise SystemExit("the backtest's review is missing")
    recorded = source_check.record(
        store, review, target, [source_found()], language=LANG, now=NOW - timedelta(hours=3)
    )
    if not recorded.asked:
        raise SystemExit("the source check asked nothing")
    asked = store.questions.get(recorded.asked[0])
    if asked is None:
        raise SystemExit("the source check's question is missing")
    print(f"source check ({LANG}): {asked.text}", flush=True)
    return asked


def main() -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    save_display(load_display().model_copy(update={"language": LANG}))
    with Store.open() as store:
        lookahead = backtest(store)
        journal(store)
        _, thesis_target = thesis(store)
        shown = position(store, thesis_target)
        source = source_problem(store, lookahead)
        listed = store.questions.count(status=QuestionStatus.OPEN)
    server, _, url = make_server("127.0.0.1", 0)
    OUT.write_text(
        json.dumps({"url": url, "question": shown.id, "source": source.id, "open": listed})
    )
    print(f"sample page ({LANG}): {url.split('/login')[0]}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
