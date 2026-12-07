"""Recognising a question that names a planted problem, and scoring a case.

A shown question is matched against each planted problem's :class:`~questionme.planted.
cases.Detect`: every pattern group must match the question's own words (its text, why it
matters, what would settle it and its premise), and when the problem has anchors, one anchor
must match those words or a file the question points at ("where to look"). Then:

* **caught**: a question matches the problem fully, and that question is not already
  credited to another problem of the case. Each problem needs a question of its own: one
  broad question that touches three problems counts for one of them, not all three (the
  credit goes so that as many problems as possible are caught, ties to the earlier problem);
* **partly**: no full match of its own, but a question matched every group without the
  anchor, or the anchor and the first group (the first group names what is wrong; the
  others name what it touches, so a question that only mentions the same file, ticker or
  plan is not partly), or matched fully but is credited to another problem. These are
  listed for a person to look at; they are not counted as caught;
* **missed**: none of these.

A question that matches a decoy (something that looks wrong but is right) is counted as a
question about something that is fine. Matching is automatic and strict on purpose: a miss
may be a question worded in a way no pattern foresaw, so the report shows every question
next to every miss.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from functools import cache
from typing import Literal

from pydantic import Field

from questionme.planted.cases import Case, Decoy, Detect, Problem
from questionme.schemas import QMModel

#: Bumped when matching changes, so stored scores are recomputed rather than trusted.
MATCHER_VERSION = 2

Outcome = Literal["caught", "partly", "missed"]


class AskedQuestion(QMModel):
    """A question a blind review showed, with what the matcher reads."""

    text: str
    why_it_matters: str = ""
    what_would_resolve: str = ""
    premise: str = ""
    severity: str = "medium"
    kind: str = "substantive"
    domains: list[str] = Field(default_factory=list)
    check_id: str | None = None
    made_by: str = ""
    """``model``, ``pack-check`` or ``source-check``: which part of QuestionMe wrote it."""
    points: list[str] = Field(default_factory=list)
    """The files it points at, relative to the project (``data/prices.csv:12-18``)."""

    def words(self) -> str:
        return "\n".join(
            s for s in (self.text, self.why_it_matters, self.what_would_resolve, self.premise) if s
        )


@cache
def _compiled(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


def _any(patterns: Iterable[str], text: str) -> bool:
    return any(_compiled(p).search(text) for p in patterns)


def match(detect: Detect, question: AskedQuestion | str) -> Outcome:
    """How well one question names what ``detect`` describes."""
    if isinstance(question, str):
        question = AskedQuestion(text=question)
    words = question.words()
    groups = [_any(g, words) for g in detect.all]
    if not detect.anchor:
        return "caught" if all(groups) else "missed"
    anchored_text = _any(detect.anchor, words)
    anchored = anchored_text or _any(detect.anchor, "\n".join(question.points))
    if all(groups) and anchored:
        return "caught"
    if all(groups) or (anchored_text and groups[0]):
        return "partly"
    return "missed"


class ProblemScore(QMModel):
    problem_id: str
    outcome: Outcome
    by: list[int] = Field(default_factory=list)
    """Indexes of the questions that caught it (or partly named it)."""


class DecoyScore(QMModel):
    decoy_id: str
    questioned_by: list[int] = Field(default_factory=list)


class CaseScore(QMModel):
    case_id: str
    status: str
    questions: int
    problems: list[ProblemScore] = Field(default_factory=list)
    decoys: list[DecoyScore] = Field(default_factory=list)
    unmatched: list[int] = Field(default_factory=list)
    """Questions that named no planted problem or decoy (other concerns, or wordings no
    pattern foresaw)."""

    @property
    def caught(self) -> int:
        return sum(1 for p in self.problems if p.outcome == "caught")

    @property
    def partly(self) -> int:
        return sum(1 for p in self.problems if p.outcome == "partly")


def score_problem(problem: Problem, questions: Sequence[AskedQuestion]) -> ProblemScore:
    """``problem`` scored on its own, with every question that names it (no sharing rule:
    :func:`score_case` applies that)."""
    full = [i for i, q in enumerate(questions) if match(problem.detect, q) == "caught"]
    if full:
        return ProblemScore(problem_id=problem.id, outcome="caught", by=full)
    part = [i for i, q in enumerate(questions) if match(problem.detect, q) == "partly"]
    return ProblemScore(problem_id=problem.id, outcome="partly" if part else "missed", by=part)


def _credit(candidates: Sequence[Sequence[int]]) -> list[int | None]:
    """Give each problem at most one of its candidate questions and each question to at
    most one problem, catching as many problems as possible (augmenting paths, problems and
    questions taken in order, so the result is the same every time)."""
    owner: dict[int, int] = {}

    def place(problem: int, seen: set[int]) -> bool:
        for q in candidates[problem]:
            if q in seen:
                continue
            seen.add(q)
            if q not in owner or place(owner[q], seen):
                owner[q] = problem
                return True
        return False

    for problem in range(len(candidates)):
        place(problem, set())
    credited: list[int | None] = [None] * len(candidates)
    for q, problem in owner.items():
        credited[problem] = q
    return credited


def score_decoy(decoy: Decoy, questions: Sequence[AskedQuestion]) -> DecoyScore:
    return DecoyScore(
        decoy_id=decoy.id,
        questioned_by=[i for i, q in enumerate(questions) if match(decoy.detect, q) == "caught"],
    )


def score_case(case: Case, questions: Sequence[AskedQuestion], status: str = "done") -> CaseScore:
    alone = [score_problem(p, questions) for p in case.problems]
    full = [ps.by if ps.outcome == "caught" else [] for ps in alone]
    credited = _credit(full)
    problems: list[ProblemScore] = []
    taken = {q for q in credited if q is not None}
    for ps, own in zip(alone, credited, strict=True):
        if own is not None:  # its own question first, then others no problem took
            more = [q for q in ps.by if q != own and q not in taken]
            problems.append(
                ProblemScore(problem_id=ps.problem_id, outcome="caught", by=[own, *more])
            )
        elif ps.outcome == "caught":  # every question naming it is credited elsewhere
            problems.append(ProblemScore(problem_id=ps.problem_id, outcome="partly", by=ps.by))
        else:
            problems.append(ps)
    decoys = [score_decoy(d, questions) for d in case.decoys]
    used = {i for p in problems for i in p.by} | {i for d in decoys for i in d.questioned_by}
    return CaseScore(
        case_id=case.id,
        status=status,
        questions=len(questions),
        problems=problems,
        decoys=decoys,
        unmatched=[i for i in range(len(questions)) if i not in used],
    )


class Tally(QMModel):
    """Counts for one slice of a run (all of it, one rarity, one group or one topic)."""

    planted: int = 0
    caught: int = 0
    partly: int = 0
    cases: int = 0
    questions: int = 0
    decoys: int = 0
    decoys_questioned: int = 0

    def add_problem(self, outcome: Outcome) -> None:
        self.planted += 1
        if outcome == "caught":
            self.caught += 1
        elif outcome == "partly":
            self.partly += 1

    @property
    def rate(self) -> float | None:
        return self.caught / self.planted if self.planted else None


class Summary(QMModel):
    """A run's scores, sliced. Stored in run files, so a scorecard can show a run made on an
    older suite without re-scoring it."""

    matcher_version: int = MATCHER_VERSION
    overall: Tally = Field(default_factory=Tally)
    by_rarity: dict[str, Tally] = Field(default_factory=dict)
    by_group: dict[str, Tally] = Field(default_factory=dict)
    by_domain: dict[str, Tally] = Field(default_factory=dict)
    by_basis: dict[str, Tally] = Field(default_factory=dict)
    """``check``: problems a pack check was written for; ``open``: ones no check spells out,
    so only open reasoning finds them."""
    failed_cases: list[str] = Field(default_factory=list)
    """Cases whose review did not finish (their problems count as missed)."""


def summarize(cases: Sequence[Case], scores: Sequence[CaseScore]) -> Summary:
    by_id = {c.id: c for c in cases}
    out = Summary()
    for s in scores:
        case = by_id[s.case_id]
        if s.status != "done":
            out.failed_cases.append(s.case_id)
        slices = [out.overall, out.by_group.setdefault(case.group, Tally())]
        for t in slices:
            t.cases += 1
            t.questions += s.questions
            t.decoys += len(s.decoys)
            t.decoys_questioned += sum(1 for d in s.decoys if d.questioned_by)
        problems = {p.id: p for p in case.problems}
        for ps in s.problems:
            p = problems[ps.problem_id]
            for t in (
                out.overall,
                out.by_group[case.group],
                out.by_rarity.setdefault(p.rarity, Tally()),
                out.by_domain.setdefault(p.domain.value, Tally()),
                out.by_basis.setdefault("check" if p.check else "open", Tally()),
            ):
                t.add_problem(ps.outcome)
    return out
