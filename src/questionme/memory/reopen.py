"""Reopen thresholds: when a question asked before is asked again, what happens to it.

A later review often lands on a concern an earlier review already asked about. The rules
(Roadmap v3, "Memory and change"):

* **Still open or deferred**: not asked again. The earlier question is carried, with its
  numbers refreshed from this review's calculations.
* **Resolved, same version** of the target: never asked again. A thumbs up, thumbs down or
  Dismiss answered it for this version.
* **Resolved, the target changed**: reopened only if the change is material:

  - a pack check's own reopen thresholds decide when both reviews established its facts
    (``Check.should_reopen(old_facts, new_facts)``), so an ordinary price move does not
    reopen every question about a position;
  - otherwise the change is material only if what the question rests on changed *and* the
    concern got worse in a way verified evidence shows: now backed by verified evidence
    where before it was not, or a higher severity that verified evidence backs (a model
    rating its own guess as more severe never reopens what the user resolved).

* **Dismissed** questions stay dismissed unless they are critical and evidence-backed: a
  Dismiss can improve wording or relevance but cannot silence a critical, evidence-backed
  question. Those reopen on a material change like any other.
* **Addressed, needs work** questions have a follow-up; while the follow-up is open the
  follow-up is carried instead.

One target can stand for many things over time (each new trade on a stock is reviewed on
that stock's target). A pack check's question from a review of **another instance** (a
new trade) is asked again only if the check's answer changed (the user's rule,
2026-12-05): a number its finding or question shows moved (:func:`changed_facts`), however
small next to the reopen threshold. The same answer is carried or dropped as above.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from questionme.schemas import (
    SEVERITY_RANK,
    Question,
    QuestionStatus,
    Severity,
)


class Action(StrEnum):
    ASK = "ask"
    """No earlier question matches: ask it."""
    CARRY = "carry"
    """An earlier question is still open (or deferred): show that one, do not ask again."""
    DROP_RESOLVED = "drop_resolved"
    """Answered for this version: never asked again."""
    DROP_NOT_MATERIAL = "drop_not_material"
    """The target changed, but not enough to reopen the earlier answer."""
    REOPEN = "reopen"
    """The target changed materially: the earlier question goes back to open."""


@dataclass(frozen=True)
class Decision:
    action: Action
    reason: str
    prior: Question | None = None


ReopenCheck = Callable[[Mapping[str, Any], Mapping[str, Any]], bool]
"""A pack check's ``should_reopen(old_facts, new_facts)``."""

OPEN_LIKE = frozenset({QuestionStatus.OPEN, QuestionStatus.DEFERRED})


def _worse(new: Severity, old: Severity) -> bool:
    return SEVERITY_RANK[new] < SEVERITY_RANK[old]


def decide(
    prior: Question,
    candidate: Question,
    *,
    same_version: bool,
    candidate_verified: bool,
    prior_verified: bool,
    deps_changed: bool,
    reopen_check: ReopenCheck | None = None,
    prior_facts: Mapping[str, Any] | None = None,
    candidate_facts: Mapping[str, Any] | None = None,
) -> Decision:
    """What to do with ``candidate`` given the matching earlier question ``prior``.

    ``candidate_verified``/``prior_verified``: the question cites evidence a tool verified
    (not only a hypothetical premise). ``deps_changed``: evidence or claims the earlier
    question rested on went stale since it was asked.
    """
    if prior.status in OPEN_LIKE:
        return Decision(Action.CARRY, f"already asked as {prior.id} ({prior.status})", prior)
    if same_version:
        return Decision(
            Action.DROP_RESOLVED,
            f"answered for this version as {prior.id} ({prior.status}); not asked again",
            prior,
        )

    material: bool
    why: str
    if reopen_check is not None and prior_facts and candidate_facts:
        try:
            material = bool(reopen_check(prior_facts, candidate_facts))
        except (TypeError, ValueError) as exc:  # facts no longer comparable: be conservative
            material, why = False, f"the check's reopen rule could not compare the facts: {exc}"
        else:
            why = (
                "the check's reopen threshold was crossed"
                if material
                else "the change stayed inside the check's reopen threshold"
            )
    else:
        escalated = _worse(candidate.severity, prior.severity)
        newly_backed = candidate_verified and not prior_verified
        material = deps_changed and (newly_backed or (escalated and candidate_verified))
        if material:
            why = (
                f"what it rests on changed and, backed by verified evidence, its severity "
                f"rose to {candidate.severity}"
                if escalated and candidate_verified
                else "what it rests on changed and it is now backed by verified evidence"
            )
        elif not deps_changed:
            why = "nothing it rests on changed"
        else:
            why = "what it rests on changed, but the concern did not get worse"

    if material and prior.status is QuestionStatus.DISMISSED:
        critical_backed = candidate.severity is Severity.CRITICAL and candidate_verified
        if not critical_backed:
            return Decision(
                Action.DROP_NOT_MATERIAL,
                f"you dismissed {prior.id}; only a critical, evidence-backed change reopens it",
                prior,
            )
    if material:
        return Decision(Action.REOPEN, why, prior)
    return Decision(Action.DROP_NOT_MATERIAL, f"{why} ({prior.id}, {prior.status})", prior)


#: Two numbers within this fraction of each other give the same answer: they read the
#: same to about three significant figures. Design choice: a new trade's position size of
#: 12.04% against 12.01% before is the same answer, 12.4% is not.
SAME_ANSWER_REL_TOL = 0.005


def _same_value(old: object, new: object) -> bool:
    if isinstance(old, bool) or isinstance(new, bool):
        return old == new
    if isinstance(old, int | float) and isinstance(new, int | float):
        return math.isclose(old, new, rel_tol=SAME_ANSWER_REL_TOL, abs_tol=1e-12)
    return old == new


def changed_facts(
    old: Mapping[str, Any], new: Mapping[str, Any], shown: Sequence[str] = ()
) -> list[str]:
    """The facts whose values differ between two answers of one pack check.

    ``shown``: the facts the check's finding and question show, which are its answer; when
    it shows none, every fact counts. Numbers within :data:`SAME_ANSWER_REL_TOL` of each
    other are the same."""
    names = list(dict.fromkeys(shown)) or sorted(set(old) | set(new))
    return [n for n in names if not _same_value(old.get(n), new.get(n))]
