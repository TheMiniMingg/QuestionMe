"""The user's priorities: what matters most to them, and how that sets severity.

Different users care about different things. For a trading system's owner, anything that
touches its data, its engines' trade decisions or its budget matters more; for someone
else those may be routine. A priority names what matters in plain words and how to spot it
(domains, question categories, keywords), and how far it may raise a question touching it.

Priorities are used in two ways:

* **The model is told them** when it proposes hypotheses and writes questions, so it knows
  what the user cares about (it rates severity on the merits; code applies the raise).
* **Code raises by one step.** A concern that touches a priority is raised one severity
  step (low to medium, medium to high), never past the priority's ``min_severity`` and
  never to critical, which always shows past the attention limit (the user's rule,
  2026-12-05: "Raise by one step only"; keywords alone had pushed 17 of 29 eval questions
  to high). The question records which priorities it touches, so it can say why its
  severity is what it is. A priority never lowers a severity, and never raises an ``info``
  question (one whose answer would change nothing).

Priorities live in ``settings.json`` (``priorities``), next to everything else the user
configured, and like every setting they are never written inside a git working tree.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from functools import cached_property

from pydantic import Field, field_validator, model_validator

from questionme.schemas import (
    SEVERITY_RANK,
    Domain,
    QMModel,
    QuestionCategory,
    Severity,
)

#: The most priorities one settings file may hold; more would dilute every prompt.
MAX_PRIORITIES = 30


class Priority(QMModel):
    """One thing that matters most to the user, and how to recognise it."""

    name: str = Field(min_length=1, max_length=80)
    """Short, shown with each question it touches (for example ``Data``)."""
    about: str = Field(default="", max_length=500)
    """Plain words for the model: what this covers and why it matters to the user."""
    domains: list[Domain] = Field(default_factory=list)
    categories: list[QuestionCategory] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list, max_length=40)
    """Words or phrases matched as whole words, ignoring case, plurals included (``trade``
    also finds "trades"; ``take-profit``)."""
    min_severity: Severity = Severity.HIGH
    """How far a question touching this priority may be raised: one step, up to this
    severity (and never past high)."""

    @field_validator("keywords")
    @classmethod
    def _clean_keywords(cls, values: list[str]) -> list[str]:
        out: list[str] = []
        for v in values:
            word = " ".join(v.split())
            if not 2 <= len(word) <= 60:
                raise ValueError(f"keyword {v!r} must be 2 to 60 characters")
            if word.lower() not in (w.lower() for w in out):
                out.append(word)
        return out

    @model_validator(mode="after")
    def _recognisable(self) -> Priority:
        if not (self.domains or self.categories or self.keywords):
            raise ValueError(
                f"priority {self.name!r} needs at least one of domains, categories or keywords"
            )
        if self.min_severity is Severity.INFO:
            raise ValueError(f"priority {self.name!r}: min_severity info would change nothing")
        return self

    @cached_property
    def _pattern(self) -> re.Pattern[str] | None:
        if not self.keywords:
            return None
        alternatives = "|".join(
            r"\s+".join(re.escape(part) for part in k.split())
            for k in sorted(self.keywords, key=len, reverse=True)
        )
        # A plain plural matches too: ``trade`` finds "trades".
        return re.compile(rf"(?<![\w-])(?:{alternatives})(?:e?s)?(?![\w-])", re.IGNORECASE)

    def touched_by(
        self,
        *,
        domains: Iterable[Domain] = (),
        categories: Iterable[QuestionCategory] = (),
        texts: Iterable[str] = (),
    ) -> bool:
        if any(d in self.domains for d in domains):
            return True
        if any(c in self.categories for c in categories):
            return True
        pattern = self._pattern
        return pattern is not None and any(pattern.search(t) for t in texts if t)


def validate_priorities(values: Sequence[Priority]) -> list[Priority]:
    """Refuse more than :data:`MAX_PRIORITIES` and repeated names (names are shown to the user)."""
    if len(values) > MAX_PRIORITIES:
        raise ValueError(f"at most {MAX_PRIORITIES} priorities")
    seen: set[str] = set()
    for p in values:
        key = p.name.strip().lower()
        if key in seen:
            raise ValueError(f"priority {p.name!r} is listed twice")
        seen.add(key)
    return list(values)


def touched(
    priorities: Sequence[Priority],
    *,
    domains: Iterable[Domain] = (),
    categories: Iterable[QuestionCategory] = (),
    texts: Iterable[str] = (),
) -> list[Priority]:
    """The priorities something touches, in the user's order."""
    ds, cs, ts = list(domains), list(categories), list(texts)
    return [p for p in priorities if p.touched_by(domains=ds, categories=cs, texts=ts)]


#: The highest severity a priority can raise a question to: a critical question always
#: shows past the attention limit, so only the review's own judgement makes one.
HIGHEST_RAISE = Severity.HIGH


def raise_one_step(severity: Severity, hits: Sequence[Priority]) -> Severity:
    """``severity`` raised one step toward the highest ``min_severity`` among ``hits``,
    never past :data:`HIGHEST_RAISE` (never lowered; ``info`` stays ``info``: a priority
    does not make an immaterial answer matter)."""
    if severity is Severity.INFO or not hits:
        return severity
    best = min((SEVERITY_RANK[p.min_severity] for p in hits), default=SEVERITY_RANK[severity])
    ceiling = max(best, SEVERITY_RANK[HIGHEST_RAISE])
    rank = SEVERITY_RANK[severity]
    if rank <= ceiling:
        return severity
    by_rank = {r: s for s, r in SEVERITY_RANK.items()}
    return by_rank[rank - 1]


floor = raise_one_step
"""The older name (it set a minimum before 2026-12-05), kept for add-ons that import it."""


def prompt_block(priorities: Sequence[Priority]) -> str:
    """The user's priorities as prompt text ("" when there are none). The user wrote them."""
    if not priorities:
        return ""
    lines = [
        "The user's priorities (what matters most to them). Rate severity on the merits; "
        "QuestionMe raises something that touches one by a step itself, up to the severity "
        "shown. Say in why_it_matters what it would do to it:"
    ]
    for p in priorities:
        spotted = [
            *(d.value for d in p.domains),
            *(c.value for c in p.categories),
            *(repr(k) for k in p.keywords),
        ]
        top = max(p.min_severity, HIGHEST_RAISE, key=lambda s: SEVERITY_RANK[s])
        line = f"- {p.name} (up to {top.value})"
        if p.about:
            line += f": {' '.join(p.about.split())}"
        line += f" [recognised by: {', '.join(spotted[:12])}]"
        lines.append(line)
    return "\n".join(lines)
