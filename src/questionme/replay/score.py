"""Scoring replays against what happened later.

For each case the scorer matches the questions a replay showed against the answer key:

* **Hit**: a shown question names the same problem as an expected one.
* **Caught before**: a hit on a replay case whose problem surfaced after the moment.
  **Lead time** is how long before it surfaced.
* **False positive**: on a control (or a case the user rejected), a question that names a
  problem the key says not to ask about.
* **Burden**: questions shown per hit.

Matching is automatic only as a first pass: :class:`TermMatcher` looks for the key's
``match_terms``, or enough of the expected problem's words. The user's own judgements
(:class:`Judgements`) override it, and every automatic match is marked as such.

Labels decide how a case counts. ``confirmed`` cases are positives, ``rejected`` cases are
extra controls, ``unlabelled`` cases are scored but reported apart as provisional, and
``dropped`` cases are skipped. Reports give counts, not percentages, until the set is large.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from datetime import timedelta
from typing import Literal, Protocol

from pydantic import Field

from questionme.replay.cases import AnswerKey, ExpectedProblem, ReplayCase
from questionme.replay.run import ReplayQuestion, ReplayRun
from questionme.schemas import QMModel

CountedAs = Literal["positive", "control", "provisional", "live", "dropped"]

_STOP = frozenset(
    [
        "about",
        "above",
        "after",
        "again",
        "against",
        "also",
        "although",
        "among",
        "another",
        "because",
        "been",
        "before",
        "being",
        "below",
        "between",
        "both",
        "cannot",
        "could",
        "does",
        "doing",
        "down",
        "during",
        "each",
        "either",
        "else",
        "every",
        "from",
        "further",
        "have",
        "having",
        "here",
        "into",
        "itself",
        "just",
        "more",
        "most",
        "much",
        "must",
        "never",
        "only",
        "other",
        "over",
        "same",
        "should",
        "some",
        "such",
        "than",
        "that",
        "their",
        "them",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "through",
        "under",
        "until",
        "very",
        "what",
        "when",
        "where",
        "whether",
        "which",
        "while",
        "will",
        "with",
        "within",
        "without",
        "would",
        "your",
        "yours",
        "whose",
    ]
)


def words(text: str) -> set[str]:
    """Significant words: four letters or more, not common words, plural 's' dropped."""
    out: set[str] = set()
    for w in re.findall(r"[a-z0-9][a-z0-9\-]+", text.lower()):
        w = w.strip("-")
        if len(w) < 4 or w in _STOP:
            continue
        out.add(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


class Matcher(Protocol):
    def matches(self, question: ReplayQuestion, expected: ExpectedProblem | str) -> bool: ...


class TermMatcher:
    """A question names a problem if it contains one of its ``match_terms``, or shares at
    least ``min_words`` significant words and ``min_share`` of the problem's words."""

    def __init__(self, *, min_words: int = 3, min_share: float = 0.3) -> None:
        self.min_words = min_words
        self.min_share = min_share

    def matches(self, question: ReplayQuestion, expected: ExpectedProblem | str) -> bool:
        text = f"{question.text}\n{question.why_it_matters}".lower()
        problem = expected if isinstance(expected, str) else expected.problem
        terms = [] if isinstance(expected, str) else expected.match_terms
        if any(t.strip() and t.strip().lower() in text for t in terms):
            return True
        want = words(problem)
        if not want:
            return False
        shared = want & words(text)
        return len(shared) >= self.min_words and len(shared) / len(want) >= self.min_share


class Judgements(QMModel):
    """The user's verdicts, which override automatic matching.

    ``hits[case_id][question_text]`` is the index of the expected problem the question
    names, or ``None`` for "names none of them". ``false_positives[case_id]`` lists question
    texts the user marks as false positives.
    """

    hits: dict[str, dict[str, int | None]] = Field(default_factory=dict)
    false_positives: dict[str, list[str]] = Field(default_factory=dict)


class Hit(QMModel):
    expected_index: int
    question: str
    judged: bool
    """True when the user judged it; False for an automatic match."""


class CaseScore(QMModel):
    case_id: str
    kind: str
    label: str
    counted_as: CountedAs
    status: str
    questions_shown: int
    hits: list[Hit] = Field(default_factory=list)
    missed: list[int] = Field(default_factory=list)
    """Indexes of expected problems no question named."""
    false_positives: list[str] = Field(default_factory=list)
    caught_before: bool | None = None
    lead_time_days: float | None = None
    rebuilt_reads: int = 0
    refused_reads: int = 0
    held_back_context: int = 0

    @property
    def hit(self) -> bool:
        return bool(self.hits)


def counted_as(key: AnswerKey) -> CountedAs:
    if key.label == "dropped":
        return "dropped"
    if key.kind == "control" or key.label == "rejected":
        return "control"
    if key.kind == "live":
        return "live"
    return "positive" if key.label == "confirmed" else "provisional"


def score_case(
    case: ReplayCase,
    run: ReplayRun,
    *,
    matcher: Matcher | None = None,
    judgements: Judgements | None = None,
) -> CaseScore:
    if run.case_id != case.id:
        raise ValueError(f"run {run.case_id} does not belong to case {case.id}")
    matcher = matcher or TermMatcher()
    key = case.key
    role = counted_as(key)
    judged = (judgements.hits.get(case.id, {}) if judgements else {}) or {}
    judged_fp = set(judgements.false_positives.get(case.id, []) if judgements else [])

    hits: list[Hit] = []
    false_positives: list[str] = []
    for q in run.questions:
        if q.text in judged:
            index = judged[q.text]
            if index is not None and 0 <= index < len(key.expected):
                hits.append(Hit(expected_index=index, question=q.text, judged=True))
        else:
            for i, expected in enumerate(key.expected):
                if matcher.matches(q, expected):
                    hits.append(Hit(expected_index=i, question=q.text, judged=False))
                    break
        if q.text in judged_fp or (
            q.text not in judged and any(matcher.matches(q, bad) for bad in key.should_not_ask)
        ):
            false_positives.append(q.text)
    if role == "control" and key.kind != "control":
        # A rejected case: naming its "problem" is itself a false positive.
        false_positives += [h.question for h in hits if h.question not in false_positives]

    found = {h.expected_index for h in hits}
    caught_before: bool | None = None
    lead: float | None = None
    if key.kind == "replay" and role in ("positive", "provisional"):
        surfaced = key.surfaced
        caught_before = bool(hits) and surfaced is not None and surfaced > run.as_of
        if caught_before and surfaced is not None:
            lead = round((surfaced - run.as_of) / timedelta(days=1), 2)
    return CaseScore(
        case_id=case.id,
        kind=key.kind,
        label=key.label,
        counted_as=role,
        status=run.status,
        questions_shown=len(run.questions),
        hits=hits if role != "control" else [],
        missed=[i for i in range(len(key.expected)) if i not in found] if role != "control" else [],
        false_positives=false_positives,
        caught_before=caught_before,
        lead_time_days=lead,
        rebuilt_reads=run.rebuilt_reads,
        refused_reads=len(run.refused),
        held_back_context=len(run.held_back_context),
    )


class GroupCounts(QMModel):
    cases: int = 0
    caught_before: int = 0
    hit: int = 0
    missed_all: int = 0
    false_positives: int = 0
    questions: int = 0
    lead_times_days: list[float] = Field(default_factory=list)


class ReplayReport(QMModel):
    scores: list[CaseScore]
    groups: dict[str, GroupCounts]
    failed_runs: list[str] = Field(default_factory=list)


def summarize(scores: Sequence[CaseScore]) -> ReplayReport:
    groups: dict[str, GroupCounts] = {}
    failed: list[str] = []
    for s in scores:
        if s.counted_as == "dropped":
            continue
        if s.status != "done":
            failed.append(s.case_id)
        g = groups.setdefault(s.counted_as, GroupCounts())
        g.cases += 1
        g.questions += s.questions_shown
        g.false_positives += len(s.false_positives)
        if s.hits:
            g.hit += 1
        elif s.counted_as in ("positive", "provisional", "live"):
            g.missed_all += 1
        if s.caught_before:
            g.caught_before += 1
            if s.lead_time_days is not None:
                g.lead_times_days.append(s.lead_time_days)
    return ReplayReport(scores=list(scores), groups=groups, failed_runs=failed)


def score_all(
    cases: Mapping[str, ReplayCase],
    runs: Sequence[ReplayRun],
    *,
    matcher: Matcher | None = None,
    judgements: Judgements | None = None,
) -> ReplayReport:
    return summarize(
        [
            score_case(cases[r.case_id], r, matcher=matcher, judgements=judgements)
            for r in runs
            if r.case_id in cases
        ]
    )


_GROUP_TITLES = {
    "positive": "Confirmed problems (labelled real)",
    "provisional": "Unlabelled replay cases (provisional until labelled)",
    "live": "Live cases (outcome still open)",
    "control": "Controls (a good review stays quiet)",
}


def render_report(report: ReplayReport) -> str:
    """The report as Markdown: counts per group, then one line per case."""
    lines = ["# Replay report", ""]
    for name in ("positive", "provisional", "live", "control"):
        g = report.groups.get(name)
        if g is None:
            continue
        lines.append(f"## {_GROUP_TITLES[name]}: {g.cases} case(s)")
        if name == "control":
            lines.append(f"- False positives: {g.false_positives}; questions shown: {g.questions}")
        else:
            lines.append(f"- Named the problem: {g.hit} of {g.cases}")
            if name != "live":
                lines.append(f"- Caught before it surfaced: {g.caught_before} of {g.cases}")
            if g.lead_times_days:
                shown = ", ".join(f"{d:g}" for d in sorted(g.lead_times_days))
                lines.append(f"- Lead times (days): {shown}")
            burden = f"{g.questions} question(s) for {g.hit} case(s) caught"
            lines.append(f"- Burden: {burden}; false positives: {g.false_positives}")
        lines.append("")
    if report.failed_runs:
        lines += [f"Runs that did not finish: {', '.join(report.failed_runs)}", ""]
    lines.append("## Cases")
    for s in report.scores:
        if s.counted_as == "dropped":
            continue
        outcome = (
            "caught before"
            if s.caught_before
            else "named"
            if s.hits
            else "quiet"
            if s.counted_as == "control" and not s.false_positives
            else f"{len(s.false_positives)} false positive(s)"
            if s.counted_as == "control"
            else "missed"
        )
        auto = " (automatic match)" if s.hits and not any(h.judged for h in s.hits) else ""
        extra = []
        if s.lead_time_days is not None:
            extra.append(f"lead {s.lead_time_days:g} days")
        if s.rebuilt_reads:
            extra.append(f"{s.rebuilt_reads} rebuilt read(s)")
        if s.refused_reads:
            extra.append(f"{s.refused_reads} read(s) refused as later data")
        if s.held_back_context:
            extra.append(f"{s.held_back_context} context fact(s) held back")
        tail = f" ({'; '.join(extra)})" if extra else ""
        lines.append(
            f"- {s.case_id} [{s.counted_as}, {s.status}]: {outcome}{auto}, "
            f"{s.questions_shown} question(s){tail}"
        )
    return "\n".join(lines) + "\n"
