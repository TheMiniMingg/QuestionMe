"""Numbers computed ad hoc: what a review's own code worked out, when no tested calculation
fits, and the label those numbers carry wherever they are shown.

A review may write a short calculation of its own (the ``code`` tool, roadmap step 6). It
runs only in the OS-isolated sandbox (:mod:`questionme.sandbox.model_code`), and its results
are stored with ``origin=model_written``. Its numbers are untested, so every place that
shows one says "computed ad hoc": a figure's label, a chart's or table's sources and
caption, a finding that rests on one, the "Already checked" line and the run log.

Tested calculations stay first. When a plan writes code and a tested calculation whose
name matches what the code computes was not shown to the model with its inputs,
:func:`matching_tested_calcs` finds it and the investigator plans once more with it in view
(:class:`~questionme.review.steps.ToolInvestigator`).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable

from questionme.i18n import EN, tr_in
from questionme.schemas import Evidence, VerificationMethod

#: Where an evidence summary of ad hoc code begins (older reviews: the second one).
EVIDENCE_PREFIXES = ("Computed ad hoc:", "Model-written calculation")
#: The suffix a sandbox source title of ad hoc code carries (older reviews: the second one).
SOURCE_SUFFIXES = (" (computed ad hoc)", " (model-written)")


def figure_suffix(language: str = EN) -> str:
    """What a figure's label ends with when its value was computed ad hoc."""
    return tr_in(language, " (computed ad hoc)")


def finding_note(names: Iterable[str], language: str = EN) -> str:
    """What a finding that rests on ad hoc code ends with: the calculations it used."""
    return tr_in(language, " (computed ad hoc: {names})", names=", ".join(sorted(set(names))))


#: What a figure's label ends with when its value was computed ad hoc: in English, in
#: Chinese, and as reviews before the "computed ad hoc" label wrote it.
FIGURE_SUFFIXES = (
    " (computed ad hoc)",
    "\N{FULLWIDTH LEFT PARENTHESIS}临时计算\N{FULLWIDTH RIGHT PARENTHESIS}",
    " (model-written calculation)",
    "\N{FULLWIDTH LEFT PARENTHESIS}模型编写的计算\N{FULLWIDTH RIGHT PARENTHESIS}",
)


def is_ad_hoc_figure(label: str) -> bool:
    """Whether a figure with this label shows a number computed ad hoc."""
    return label.endswith(FIGURE_SUFFIXES)


def without_figure_suffix(label: str) -> str:
    """A figure's label without its "computed ad hoc" ending."""
    for suffix in FIGURE_SUFFIXES:
        if label.endswith(suffix):
            return label.removesuffix(suffix)
    return label


def is_ad_hoc(ev: Evidence) -> bool:
    """Whether ``ev`` records a calculation the review's own code made (not a tested one)."""
    v = ev.verification
    if v is None or v.method is not VerificationMethod.SANDBOX:
        return bool(ev.summary.startswith(EVIDENCE_PREFIXES))
    return any(s.untrusted for s in ev.sources) or ev.summary.startswith(EVIDENCE_PREFIXES)


def source_name(title: str | None) -> str:
    """A sandbox source's calculation name, without the ad hoc mark."""
    name = title or ""
    for suffix in SOURCE_SUFFIXES:
        name = name.removesuffix(suffix)
    return name


# -- tested first -----------------------------------------------------------------------

#: Calculations offered in place of one code call, at most.
MAX_OFFERED = 3

_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_TOKEN = re.compile(r"[a-z][a-z0-9]+")
#: Joining words in calculation names (``time_to_expiry``): never needed for a match.
_JOINING = frozenset({"to", "by", "of", "vs", "and", "the", "in", "on", "with", "per", "for"})
#: Name words so common in code that a name made only of them says nothing about what the
#: code computes (``stats.t_test``, ``data.table_recompute``).
_GENERIC = frozenset(
    {
        "analysis",
        "availability",
        "baseline",
        "bounds",
        "breakdown",
        "cash",
        "check",
        "comparison",
        "cost",
        "data",
        "distribution",
        "durations",
        "error",
        "exposure",
        "fit",
        "flow",
        "gap",
        "grid",
        "history",
        "impact",
        "interval",
        "model",
        "moments",
        "need",
        "outcome",
        "price",
        "projection",
        "quality",
        "range",
        "rate",
        "ratio",
        "record",
        "recompute",
        "rerun",
        "result",
        "return",
        "rule",
        "run",
        "sample",
        "scan",
        "scenario",
        "schedule",
        "sensitivity",
        "signal",
        "size",
        "solve",
        "source",
        "split",
        "stat",
        "statistic",
        "step",
        "structure",
        "summary",
        "table",
        "test",
        "time",
        "value",
        "version",
    }
)


def _stem(word: str) -> str:
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def words_of(text: str) -> set[str]:
    """The words of a plan's reason and code: identifiers split at ``_`` and capitals."""
    spaced = _CAMEL.sub(" ", text).replace("_", " ").lower()
    return {_stem(w) for w in _TOKEN.findall(spaced)}


def _name_words(name: str) -> set[str]:
    short = name.rpartition(".")[2]
    return {_stem(p) for p in short.split("_") if len(p) >= 2 and p not in _JOINING}


def matching_tested_calcs(
    names: Iterable[str], words: set[str], exclude: Collection[str] = ()
) -> list[str]:
    """Tested calculations whose name says what code with these ``words`` computes.

    A name matches when every word of it is there (``options.black_scholes`` for code that
    prices with Black-Scholes, ``risk.drawdown`` for a drawdown), at least one of them is
    specific, and a one-word name is a long word (``drawdown``, ``correlation``), so a
    variable called ``strike`` or ``rate`` matches nothing. Longer names come first."""
    found: list[tuple[int, str]] = []
    for name in names:
        if name in exclude:
            continue
        need = _name_words(name)
        if not need or not need <= words or not need - _GENERIC:
            continue
        if len(need) == 1 and len(next(iter(need))) < 6:
            continue
        found.append((len(need), name))
    found.sort(key=lambda pair: (-pair[0], pair[1]))
    return [name for _, name in found[:MAX_OFFERED]]


__all__ = [
    "EVIDENCE_PREFIXES",
    "FIGURE_SUFFIXES",
    "MAX_OFFERED",
    "SOURCE_SUFFIXES",
    "figure_suffix",
    "finding_note",
    "is_ad_hoc",
    "is_ad_hoc_figure",
    "matching_tested_calcs",
    "source_name",
    "without_figure_suffix",
    "words_of",
]
