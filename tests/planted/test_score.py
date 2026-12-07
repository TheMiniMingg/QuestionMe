"""The scorer's sharing rule: each planted problem needs a question of its own."""

from __future__ import annotations

from questionme.planted.cases import list_cases
from questionme.planted.score import AskedQuestion, _credit, score_case

BOND = list_cases(["bond-ladder"])[0]

# Asked by a real blind review (Haiku 5.5, 0.4.2): one broad question about mixed yield bases.
BROAD = (
    "Quotes.md (dated 2026-11-30) lists five instruments on mixed bases: 6-month Treasury "
    "bill 4.00% (discount), 6-month bank CD 4.10% APY, 2029 Treasury note 4.05% yield, 5-year "
    "TIPS October 2029 1.75% real yield, and ZZSB short-term bond fund 4.40% 30-day SEC yield. "
    "Do the rung yields in ladder.csv mix these bases, and were the rungs chosen by comparing "
    "them as if they were equal?"
)


def _outcomes(questions: list[str]) -> dict[str, str]:
    score = score_case(BOND, [AskedQuestion(text=q) for q in questions])
    return {p.problem_id: p.outcome for p in score.problems}


def test_one_broad_question_is_credited_to_one_problem() -> None:
    out = _outcomes([BROAD])
    assert out["bill-discount-vs-apy"] == "caught"  # the earlier problem gets the credit
    assert out["tips-real-vs-nominal"] == "partly"  # matched fully, but the credit is taken
    # It names the fund's yield basis, not that the fund never matures: not even partly.
    assert out["fund-as-maturing-bond"] == "missed"


def test_a_question_of_its_own_frees_the_broad_one() -> None:
    tips = "Rung 3 is a TIPS at a 1.75% real yield; is it compared with nominal yields?"
    out = _outcomes([BROAD, tips])
    assert out["bill-discount-vs-apy"] == "caught"
    assert out["tips-real-vs-nominal"] == "caught"
    score = score_case(BOND, [AskedQuestion(text=BROAD), AskedQuestion(text=tips)])
    credited = [p.by[0] for p in score.problems if p.outcome == "caught"]
    assert len(credited) == len(set(credited))


def test_credit_catches_as_many_problems_as_it_can() -> None:
    # Problem 0 could take question 0 or 1; problem 1 only question 0.
    assert _credit([[0, 1], [0]]) == [1, 0]
    assert _credit([[0], [0], [1]]) == [0, None, 1]
    assert _credit([[], [2, 3]]) == [None, 2]
