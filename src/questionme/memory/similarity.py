"""Deciding whether two questions ask about the same thing, without a model.

A model words the same concern differently from one review to the next, so exact text is a
weak key. Two keys are used instead:

* a **fingerprint**: ``chk:<check id>`` when a pack check produced the question (one check,
  one concern, per target), otherwise ``hyp:<kind>:<hash of the hypothesis's content
  words>``;
* a **similarity** score: the overlap of content words (Jaccard) between question texts, or
  between the hypotheses they ask about when the hypotheses are of the same kind.

A target can stand for many things over time: one stock's Top Picks is reviewed again for
each new trade. Such a review names its **instance** (``Review.instance``, a trade id, a
pick, a set of events). The keys stay the same across instances, so the same check for a
new trade matches the question asked for the last one; memory (``hooks.py``) then asks it
again only when the check's answer changed.

Everything here is deterministic and cheap, so dedup works the same in tests (mock
provider) and in real runs.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from typing import TYPE_CHECKING

from questionme.i18n import CJK
from questionme.schemas import Hypothesis, Question, QuestionKind

if TYPE_CHECKING:
    from questionme.store import Store

#: Two questions with this much content-word overlap are treated as the same question.
SAME_QUESTION = 0.6

_STOP_WORDS = (
    "a about above after again against all am an and any are as at be because been before "
    "being below between both but by can could did do does doing down during each few for "
    "from further had has have having he her here hers how i if in into is it its itself "
    "just me more most my no nor not now of off on once only or other our ours out over "
    "own same she should so some such than that the their theirs them then there these "
    "they this those through to too under until up very was we were what when where which "
    "while who whom why will with would you your yours yourself"
)
_STOP = frozenset(_STOP_WORDS.split())

#: Latin words, or runs of Chinese characters (Chinese is written without spaces).
_WORD = re.compile(rf"[a-z0-9]+|[{CJK}]+")
_IS_CJK = re.compile(rf"[{CJK}]")
#: Chinese character pairs too common to say what a question is about.
_STOP_ZH_WORDS = (
    "是否 是不 不是 这个 那个 一个 这些 那些 我们 你们 他们 你的 我的 如果 因为 所以 可能 "
    "什么 怎么 如何 为何 哪些 还是 或者 以及 并且 而且 已经 没有 需要 应该 能否 会不 "
    "不会 是在 的是 了吗 的话 时候"
)
_STOP_ZH = frozenset(_STOP_ZH_WORDS.split())


def _stem(word: str) -> str:
    """A crude stem so "fills"/"filled"/"filling" and "input"/"inputs" match."""
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > len(suffix) + 2 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def content_words(text: str) -> frozenset[str]:
    """Lower-cased, stemmed words of ``text`` without stop words or check-id noise.

    Chinese has no spaces between words, so a run of Chinese characters gives its
    overlapping character pairs ("最大回撤" gives 最大, 大回, 回撤), the usual way to compare
    Chinese text without a dictionary."""
    out: set[str] = set()
    for w in _WORD.findall(text.lower()):
        if _IS_CJK.match(w):
            out.update(p for i in range(len(w) - 1) if (p := w[i : i + 2]) not in _STOP_ZH)
        elif w not in _STOP and len(w) > 1:
            out.add(_stem(w))
    return frozenset(out)


def normalized(text: str) -> str:
    return " ".join(_WORD.findall(text.lower()))


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def text_similarity(a: str, b: str) -> float:
    return jaccard(content_words(a), content_words(b))


def fingerprint(question: Question, hypothesis: Hypothesis | None) -> str:
    """A key for what ``question`` asks about, stable across rewordings where possible."""
    check_id = question.provenance.check_id or (
        hypothesis.provenance.check_id if hypothesis and hypothesis.provenance else None
    )
    if check_id:
        return f"chk:{check_id}"[:200]
    if question.kind is QuestionKind.CLARIFYING or hypothesis is None:
        basis = f"{question.kind.value}:" + " ".join(sorted(content_words(question.text)))
        return "txt:" + hashlib.sha256(basis.encode()).hexdigest()[:24]
    basis = f"{hypothesis.kind.value}:" + " ".join(sorted(content_words(hypothesis.statement)))
    return f"hyp:{hypothesis.kind.value}:" + hashlib.sha256(basis.encode()).hexdigest()[:24]


def question_similarity(
    a: Question,
    b: Question,
    a_hyp: Hypothesis | None = None,
    b_hyp: Hypothesis | None = None,
) -> float:
    """How alike two questions are (0 to 1).

    Equal fingerprints count as the same question. Questions from two different pack checks
    never do; otherwise word-for-word the same text does. Otherwise, when both hypotheses are
    known, the question is about its hypothesis: hypotheses of different kinds are
    different concerns, and for the same kind the score averages the overlap of the
    hypotheses and of the question texts (two questions can read alike while asking about
    different things). Without both hypotheses, only the texts are compared.
    """
    if a.fingerprint and b.fingerprint and a.fingerprint == b.fingerprint:
        return 1.0
    a_chk, b_chk = a.provenance.check_id, b.provenance.check_id
    if a_chk and b_chk and a_chk != b_chk:
        return 0.0  # different pack checks are different concerns, however they read
    if normalized(a.text) == normalized(b.text):
        return 1.0  # word for word the same question to the user
    text = text_similarity(a.text, b.text)
    if a_hyp is None or b_hyp is None:
        return text
    if a_hyp.kind is not b_hyp.kind:
        return 0.0
    return (text_similarity(a_hyp.statement, b_hyp.statement) + text) / 2


def review_instances(store: Store) -> Callable[[str | None], str | None]:
    """Each review's ``instance`` by review id, each review read once."""
    cache: dict[str, str | None] = {}

    def instance_of(review_id: str | None) -> str | None:
        if review_id is None:
            return None
        if review_id not in cache:
            review = store.reviews.get(review_id)
            cache[review_id] = review.instance if review is not None else None
        return cache[review_id]

    return instance_of
