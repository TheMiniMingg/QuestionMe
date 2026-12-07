"""The planted-problems suite: small projects with known problems hidden in them, reviewed
blind, to measure what QuestionMe notices without being told.

Each case is a folder in ``cases/``: ``case.toml`` is the answer key (what is planted, where,
why it matters, what a miss could mean live, the outside references behind it, and how a
question that names it is recognised) and ``project/`` is all a review ever reads. A run
copies ``project/`` to a neutral folder, reviews it in a fresh, empty store with only that
folder readable, and scores the questions shown against the answer key. Nothing in the
project, its file names or what the review is told hints at what is planted; tests check
that (``tests/planted``).

* :mod:`questionme.planted.cases`: the cases, the reference library and the sample.
* :mod:`questionme.planted.score`: recognising a question that names a planted problem.
* :mod:`questionme.planted.run`: running cases blind and keeping a record of the run.
* :mod:`questionme.planted.estimate`: what a run will cost, said before it starts.
* :mod:`questionme.planted.publish`: signed run files shipped with QuestionMe, and the
  scorecard built from them.

The suite measures; it never gates anything. See ``docs/planted.md``.
"""

from __future__ import annotations

from questionme.planted.cases import (
    GROUPS,
    RARITIES,
    Case,
    Decoy,
    Problem,
    Source,
    list_cases,
    load_sources,
    review_fingerprints,
    sample_cases,
    suite_fingerprint,
)

__all__ = [
    "GROUPS",
    "RARITIES",
    "Case",
    "Decoy",
    "Problem",
    "Source",
    "list_cases",
    "load_sources",
    "review_fingerprints",
    "sample_cases",
    "suite_fingerprint",
]
