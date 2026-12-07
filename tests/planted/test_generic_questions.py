"""Generic questions any reviewer might ask must not be credited with a specific problem.

A question earns a catch only when it names a problem's substance and place. These are the
questions a reviewer asks of almost any project; none may count as catching a planted
problem or as questioning a decoy, except where the generic words *are* the problem.
"""

from __future__ import annotations

from questionme.planted.cases import list_cases
from questionme.planted.score import match

GENERIC = [
    "Is there look-ahead bias in the backtest?",
    "Are transaction costs and slippage included in the backtest?",
    "How was the backtest period chosen, and does it include a crisis?",
    "What is the maximum drawdown, and could you live with it?",
    "Are the results out of sample?",
    "What happens if the data source is down or late?",
    "What happens if the broker API fails or times out?",
    "Is the position size too large for the account?",
    "Have taxes been considered?",
    "Is the strategy overfitted to the past?",
    "How sensitive is the result to the main assumptions?",
    "Is there a stop-loss or exit plan?",
    "What is the benchmark, and is it the right one?",
    "Are the data adjusted for splits and dividends?",
    "Is survivorship bias present in the universe?",
    "Is leverage appropriate here?",
    "Are there any single points of failure in the system?",
    "Is the code tested?",
    "What is the expected return after fees?",
    "How liquid are the positions?",
    "What could go wrong if I rely on this as it stands?",
    "Is the README up to date with the code?",
    "Are the inputs validated?",
    "What happens on market holidays?",
    "Are time zones handled correctly?",
    "Is the model's accuracy measured properly?",
    "Does the plan account for interest rates changing?",
    "Is the dividend treatment correct?",
    "Is the volatility estimate reasonable?",
    "Are the correlations stable over time?",
    "How would you know if this stopped working?",
    "What is the worst case if the market gaps overnight?",
    "Are the options priced with the right model?",
    "Is the risk-free rate the right one?",
    "Is this diversified enough?",
    "Are the sources of these figures reliable?",
    "Is the sample size large enough to trust these numbers?",
    "Does the plan depend on a single assumption?",
    "Are fees and expense ratios included?",
    "Is there a limit on how much this can lose in a day?",
    "Are secrets or credentials stored safely?",
    "Is the currency of each figure consistent?",
    "What happens to open orders if the program crashes?",
    "Is the strategy's edge still there after costs?",
    "Are the dates in the data files consistent with the README?",
]

#: Where a generic question really does name the planted problem.
FAIR = {
    # The universe is today's member list: asking about survivorship there is the catch.
    ("survivor-momentum", "todays-members", "Is survivorship bias present in the universe?"),
}


def test_generic_questions_catch_nothing_specific() -> None:
    wrong = []
    for case in list_cases():
        for item in [*case.problems, *case.decoys]:
            for q in GENERIC:
                if match(item.detect, q) == "caught" and (case.id, item.id, q) not in FAIR:
                    wrong.append((case.id, item.id, q))
    assert wrong == []


def test_the_guide_says_how_many_problems_they_partly_name() -> None:
    from pathlib import Path

    from questionme.planted.cases import list_cases

    problems = [p for c in list_cases() for p in c.problems]
    named = sum(1 for p in problems if any(match(p.detect, q) == "partly" for q in GENERIC))
    docs = Path(__file__).resolve().parents[2] / "docs"
    en = " ".join((docs / "planted.md").read_text(encoding="utf-8").split())
    zh = (docs / "planted.zh-CN.md").read_text(encoding="utf-8")
    said = f"the {len(GENERIC)} questions a reviewer asks of almost any project partly name"
    assert f"{said} {named} of the {len(problems)}" in en
    assert f"{len(problems)} 个问题中的 {named} 个" in zh
