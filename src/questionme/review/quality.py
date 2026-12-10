"""Quality gates on every candidate question (Roadmap v3, Core concepts).

A candidate is rejected or reworked when

* it does not ask about an unresolved hypothesis (**linkage**: settled things are findings);
* the understanding gate does not allow its kind (**understanding**);
* it is outside the target or a domain that is switched on (**relevance**);
* it touches one of the user's priorities but is rated below it (**priority**: raised, and
  the question records which priorities it touches);
* the answer would not change anything (**materiality**);
* it points at a group ("several models", "some trades") instead of naming its members, or
  does not say what the problem could cause (**specificity**: rewritten once to name them);
* it was already answered for this version, or is already open (**novelty**);
* its own tools could have answered it (**self-answerable**: back to investigation);
* its premise is unsupported (**grounding**: shown as a labelled hypothetical instead);
* it shows a number that no tested calculation produced (**numbers**); or
* it carries instruction-like or long copied text from fetched sources (**untrusted text**).

**Answerability** is handled by the asker: a hypothesis with no way to answer it is recorded
as an unknown on the hypothesis instead of being asked.
"""

from __future__ import annotations

import logging
import re
import unicodedata
from collections.abc import Callable, Iterable, Mapping, Sequence
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Protocol, runtime_checkable

from pydantic import Field

from questionme.config.priorities import Priority, raise_one_step, touched
from questionme.i18n import CJK, text_units, word_count
from questionme.review.adhoc import is_ad_hoc_figure
from questionme.review.base import ReviewContext
from questionme.review.budget import PLAIN_MODEL
from questionme.review.gate import GateAssessment
from questionme.review.untrusted import copied_span, looks_like_instructions
from questionme.schemas import (
    SEVERITY_RANK,
    CheckedItem,
    Domain,
    Hypothesis,
    HypothesisStatus,
    QMModel,
    Question,
    QuestionKind,
    QuestionStatus,
    Severity,
)
from questionme.store import Store

log = logging.getLogger(__name__)


class QualityGate(StrEnum):
    LINKAGE = "linkage"
    UNDERSTANDING = "understanding"
    RELEVANCE = "relevance"
    SPECIFICITY = "specificity"
    """Vague about what is involved or what it could cause; rewritten once to be specific."""
    PRIORITY = "priority"
    """Raised to the severity of a user priority it touches (never lowered, never dropped)."""
    MATERIALITY = "materiality"
    UNTRUSTED_TEXT = "untrusted_text"
    GROUNDING = "grounding"
    NUMBERS = "numbers"
    NOVELTY = "novelty"
    SELF_ANSWERABLE = "self_answerable"
    ANSWERABILITY = "answerability"
    PRESENTATION = "presentation"
    """The question's chart, table or other format (dropped alone; the question stays text)."""


class GateAction(StrEnum):
    DROPPED = "dropped"
    REWORKED = "reworked"
    """Kept after a fix (for example labelled as a hypothetical)."""
    REINVESTIGATE = "reinvestigate"
    """Sent back to investigation: the tools may be able to answer it."""
    RECORDED_UNKNOWN = "recorded_unknown"
    FLAGGED = "flagged"
    """Kept as written; the problem is noted in the log (for example no rewrite was possible)."""


class Screening(QMModel):
    """One gate decision, kept for the review's transparency log."""

    gate: QualityGate
    action: GateAction
    hypothesis_id: str | None = None
    question_text: str = Field(max_length=1000)
    reason: str = Field(max_length=2000)


class ScreenResult(QMModel):
    accepted: list[Question] = Field(default_factory=list)
    log: list[Screening] = Field(default_factory=list)
    reinvestigate: dict[str, str] = Field(default_factory=dict)
    """Hypothesis id -> how the tools might settle it."""


@runtime_checkable
class Sharpener(Protocol):
    """Rewrites a vague question so it names what is involved and what it could cause."""

    async def sharpen(
        self,
        ctx: ReviewContext,
        hypothesis: Hypothesis | None,
        question: Question,
        problems: Sequence[str],
    ) -> Question | None:
        """The rewritten question, or ``None`` to keep it as written."""
        ...


@runtime_checkable
class SelfAnswerCheck(Protocol):
    """Decides whether QuestionMe's own tools could answer a candidate question."""

    async def plan(
        self, ctx: ReviewContext, hypothesis: Hypothesis, question: Question
    ) -> str | None:
        """How the tools could settle it, or ``None`` if they cannot."""
        ...


# --------------------------------------------------------------------------------------
# Numbers
# --------------------------------------------------------------------------------------

_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?Z?)?\b")
_TIME = re.compile(r"\b\d{1,2}:\d{2}(?:\s?[AaPp][Mm])?\b")
#: Dates and clock times written the Chinese way, which name a moment, not a quantity, just
#: as "September 5" or "9:30" do in English: "2026年12月4日", "9 月份", "11 月 5 日",
#: "下午 4 点", "9 点 30 分". "3 个月" (a duration) and "下跌 50 点" (index points) stay
#: numbers: a month needs no 个 and is not a tenor (3 月期), and a clock time needs a time of
#: day before it or minutes, 半 or 整 after it.
_ZH_DATE = re.compile(
    r"(?:\d{4}\s*年\s*)?(?<!\d)(?:1[0-2]|0?[1-9])\s*月(?!期)(?:\s*份)?"
    r"(?:\s*(?:3[01]|[12]\d|0?[1-9])\s*[日号])?"
)
_ZH_CLOCK = re.compile(
    r"(?:(?:上午|下午|早上|晚上|凌晨|中午|傍晚)\s*(?:[01]?\d|2[0-4])\s*[点时](?:\s*[0-5]?\d\s*分|半|整)?)"
    r"|(?:(?<!\d)(?:[01]?\d|2[0-4])\s*[点时]\s*(?:[0-5]?\d\s*分|半|整))"
)
#: A letter, digit or underscore that is not Chinese: a number glued to one is part of a
#: name ("v2", "x86"), while Chinese is written without spaces ("回撤为25%" shows 25).
_WORDCH = rf"[^\W{CJK}]"
#: A JSON key's number with no space after the colon (``"evUsd":-13``, as compact JSON and
#: every excerpt of structured data writes it). The colon would otherwise read as a clock
#: time's and hide the number, so nothing read from structured data could be quoted.
_JSON_VALUE = re.compile(r'":(?=[-+$]?\d)')
_NUMBER = re.compile(
    rf"(?<![^\W{CJK}]|[.:/])(?<!{_WORDCH}-)[-+]?\$?\d[\d,]*(?:\.\d+)?%?(?!{_WORDCH})"
)
# Chinese numerals with a unit that makes them a quantity ("百分之三十", "两倍", "五万美元").
_ZH_DIGITS = "零\u3007一二两三四五六七八九"  # \u3007 is the circle zero
_ZH_NUMERAL = rf"[{_ZH_DIGITS}十百千万亿]+(?:点[{_ZH_DIGITS}]+)?"
_ZH_NUMBER = re.compile(
    rf"百分之(?P<pct>{_ZH_NUMERAL})|(?P<num>{_ZH_NUMERAL})(?:个百分点|倍|美元|美金|元|块钱)"
)


def _norm_number(token: str) -> str | None:
    raw = token.replace("$", "").replace(",", "").replace("%", "").replace("+", "")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        return None
    return format(value.normalize(), "f")


#: Full-width digits and signs as ASCII (not the full-width comma, which separates numbers).
_FULL_WIDTH = str.maketrans(
    {0xFF10 + i: str(i) for i in range(10)}
    | {ord(f): a for f, a in zip("\uff05\uff04\uff0b\uff0d\uff0e\uff1a", "%$+-.:", strict=True)}
)


def _zh_value(numeral: str) -> Decimal | None:
    """A Chinese numeral as a number ("三十五" 35, "一万二千" 12000, "零点五" 0.5)."""
    whole, _, frac = numeral.partition("点")
    digits = {ch: i for i, ch in enumerate("零一二三四五六七八九")} | {"\u3007": 0, "两": 2}
    units = {"十": 10, "百": 100, "千": 1000}
    big = {"万": 10_000, "亿": 100_000_000}
    total, section, digit = 0, 0, None
    for ch in whole:
        if ch in digits:
            digit = digits[ch]
        elif ch in units:
            section += (1 if digit is None else digit) * units[ch]
            digit = None
        elif ch in big:
            total = (total + section + (digit or 0)) * big[ch]
            section, digit = 0, None
        else:
            return None
    value = Decimal(total + section + (digit or 0))
    if frac:
        if any(ch not in digits for ch in frac):
            return None
        value += Decimal("0." + "".join(str(digits[ch]) for ch in frac))
    return value


def numbers_in(text: str, *, years: bool = False) -> list[str]:
    """Numbers shown in ``text``, normalised, ignoring dates, clock times and (unless
    ``years``) years.

    Full-width digits count as digits, and Chinese numerals count when a unit makes them a
    quantity (a percentage, a multiple or an amount of money). A bare 1900 to 2099 reads as a
    year, so a question may name one freely; the numbers a source shows keep them
    (``years=True``), since there "paths":2000 is a count a question may quote as 2,000."""
    return [n for n, _ in numbers_with_units(text, years=years)]


#: What a number is written in, from the word or sign after it: "5%", "5 percent",
#: "5 pct", "5 percentage points" and "5个百分点" are percent; "50 bp", "50 bps" and
#: "50 basis points" are basis points.
_UNIT_AFTER = re.compile(
    r"\s*(?:(?P<pct>%|percent(?:age points?)?\b|per cent\b|pct\b|个百分点|百分点)"
    r"|(?P<bp>bps?\b|basis points?\b|个基点|基点))",
    re.IGNORECASE,
)


def numbers_with_units(text: str, *, years: bool = False) -> list[tuple[str, str | None]]:
    """The numbers :func:`numbers_in` finds, each with the unit it is shown in: "percent"
    (5%, 5 percent, 百分之五), "bp" (50 bp) or None for a plain number."""
    text = _JSON_VALUE.sub('": ', text.translate(_FULL_WIDTH))
    stripped = _TIME.sub(" ", _DATE.sub(" ", text))
    stripped = _ZH_CLOCK.sub(" ", _ZH_DATE.sub(" ", stripped))
    found: list[tuple[str, str | None]] = []
    for match in _NUMBER.finditer(stripped):
        token = match.group(0)
        # "In 2026, the..." ends its token with the sentence's comma: still a year.
        bare = token.lstrip("+-$").rstrip(",")
        if not years and re.fullmatch(r"(19|20)\d\d", bare):  # a year
            continue
        norm = _norm_number(token)
        if norm is None:
            continue
        unit: str | None = None
        if token.endswith("%"):
            unit = "percent"
        elif after := _UNIT_AFTER.match(stripped, match.end()):
            unit = "percent" if after.group("pct") else "bp"
        found.append((norm, unit))
    for match in _ZH_NUMBER.finditer(stripped):
        value = _zh_value(match.group("pct") or match.group("num"))
        if value is not None:
            pct = match.group("pct") is not None or match.group(0).endswith("个百分点")
            found.append((format(value.normalize(), "f"), "percent" if pct else None))
    return found


def _allowed_numbers(texts: Iterable[str]) -> set[str]:
    """The numbers ``texts`` show, years included, signed and unsigned."""
    allowed: set[str] = set()
    for text in texts:
        for n in numbers_in(text, years=True):
            allowed.add(n)
            allowed.add(n.lstrip("-"))
    return allowed


def output_numbers(outputs: Mapping[str, object]) -> set[str]:
    """The numbers a calculation's outputs show, in the forms a question may write them."""
    forms: list[str] = []
    for value in outputs.values():
        if isinstance(value, bool) or not isinstance(value, int | float):
            continue
        if isinstance(value, float) and value != value:  # NaN
            continue
        forms.append(str(value))
        if isinstance(value, float):
            forms.append(f"{value:.4g}")
        else:
            forms.append(f"{value:,}")
    return _allowed_numbers(forms)


#: The question fields a person reads as its wording.
_WORDING = ("text", "why_it_matters", "what_would_resolve", "hypothetical_premise")
_FENCE = re.compile(r"`{3,}")


def stray_numbers(texts: Iterable[str], allowed: set[str]) -> list[str]:
    """Numbers ``texts`` show that ``allowed`` does not, signed or unsigned.

    A percentage may write an allowed fraction (a calculation's 0.0912 as "9.12%", or
    rounded to "9.1%"): prompts ask for numbers as the tools give them, but a model often
    converts, and dropping the whole question for it loses the concern."""
    stray: list[str] = []
    for text in texts:
        for n, unit in numbers_with_units(text):
            if n in allowed or n.lstrip("-") in allowed:
                continue
            if unit == "percent" and _percent_of_allowed(n, allowed):
                continue
            stray.append(n)
    return stray


def _percent_of_allowed(shown: str, allowed: set[str]) -> bool:
    """Whether the percentage ``shown`` is an allowed fraction times 100, exactly or rounded
    to the places ``shown`` gives. Rounding counts only with two significant digits or more,
    so a bare "5%" is not matched by whichever fraction rounds to it."""
    try:
        p = abs(Decimal(shown))
    except InvalidOperation:
        return False
    exact = format((p / 100).normalize(), "f")
    if exact in allowed or f"-{exact}" in allowed:
        return True
    if p.is_zero() or len(p.normalize().as_tuple().digits) < 2:
        return False
    places = Decimal(1).scaleb(min(0, p.as_tuple().exponent))  # type: ignore[arg-type]
    for a in allowed:
        try:
            value = abs(Decimal(a)) * 100
            # An allowed number can be infinite (a ratio over zero) or too long to round:
            # neither is any shown percentage, and neither may stop the review.
            if value.is_finite() and value.quantize(places) == p:
                return True
        except InvalidOperation:
            continue
    return False


def _text_problem(q: Question, untrusted: Sequence[str], allowed: set[str]) -> str | None:
    """Why the untrusted-text or numbers gate would drop ``q``'s wording, if it would."""
    fields = [q.text, q.why_it_matters, q.what_would_resolve, q.hypothetical_premise or ""]
    joined = "\n".join(fields)
    found = looks_like_instructions(joined) or copied_span(joined, untrusted)
    if found:
        return f"instruction-like or copied fetched text: {found!r}"
    stray = stray_numbers(fields, allowed)
    if stray:
        return f"numbers no tested calculation or cited source produced: {stray[:5]}"
    return None


def _figure_numbers(question: Question) -> set[str]:
    """The values of ``question``'s figures, which its text may name. A figure computed ad
    hoc (by code the review wrote) is left out: its number is shown only in the figure,
    where its label says so, never unlabelled in the text."""
    allowed: set[str] = set()
    for fig in question.figures:
        if is_ad_hoc_figure(fig.label):
            continue
        allowed |= _allowed_numbers([fig.value])
    return allowed


# --------------------------------------------------------------------------------------
# Gates
# --------------------------------------------------------------------------------------


def normalize_text(text: str) -> str:
    """``text`` for comparing two questions: letters and digits of any script, lower case,
    punctuation and spacing dropped (spaces around Chinese characters too)."""
    text = re.sub(r"[\W_]+", " ", unicodedata.normalize("NFKC", text).lower())
    return " ".join(text_units(text))


# --------------------------------------------------------------------------------------
# Specificity
# --------------------------------------------------------------------------------------

#: How many questions one review may send back for a rewrite (each is one model call).
MAX_SHARPEN = 6
#: Fewer words than this in ``why_it_matters`` cannot say what the problem would cause.
MIN_EFFECT_WORDS = 8

_COUNT_WORDS = (
    "two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|a dozen|dozens of|hundreds of"
)
_VAGUE_GROUP = re.compile(
    r"\b(?P<lead>some|several|various|multiple|certain|a few|a number of|numerous|many"
    rf"|at least (?:\d+|{_COUNT_WORDS}|a few|some)|(?:\d+|{_COUNT_WORDS}) different)"
    r"\s+(?:of\s+(?:the|its|their|these|those)\s+)?(?:[a-z][\w-]*\s+)?(?P<noun>[a-z][\w-]*s)\b",
    re.IGNORECASE,
)
#: Plural words that follow "several" without naming a group of things the user has.
_NOT_A_GROUP = frozenset({"times", "ways", "reasons", "questions", "things", "aspects"})


# The same in Chinese: "多个模型", "一些交易", "至少四个引擎", "若干规则".
_ZH_COUNT = r"(?:\d+|[一二两三四五六七八九十]+)"
_ZH_MEASURE = "个只笔条项家种类款组位支"
_VAGUE_GROUP_ZH = re.compile(
    r"(?P<lead>一些|某些|若干|许多|众多|不少|各种|各类|好几|"
    rf"[多几数][{_ZH_MEASURE}]|至少\s*{_ZH_COUNT}\s*[{_ZH_MEASURE}])"
    r"(?:的)?\s*(?P<noun>[\u4e00-\u9fff]{1,2})"
)
#: What follows "一些" or "多个" without naming a group of things the user has.
_NOT_A_GROUP_ZH = (
    "方面",
    "原因",
    "问题",
    "方式",
    "方法",
    "事情",
    "因素",
    "情况",
    "时候",
    "地方",
    "角度",
    "可能",
    "程度",
    "时间",
    "次",
)


def vague_groups(text: str) -> list[str]:
    """Phrases that point at a group without naming its members ("at least four models",
    "多个模型")."""
    out: list[str] = []
    for m in _VAGUE_GROUP.finditer(text):
        if m.group("noun").lower() in _NOT_A_GROUP:
            continue
        out.append(" ".join(m.group(0).split()))
    for m in _VAGUE_GROUP_ZH.finditer(text):
        if m.group("noun").startswith(_NOT_A_GROUP_ZH):
            continue
        out.append("".join(m.group(0).split()))
    return out


def _vagueness(q: Question) -> int:
    """How many specificity problems a question has (a rewrite must lower it)."""
    groups = vague_groups(q.text) + vague_groups(q.why_it_matters)
    return len(groups) + (word_count(q.why_it_matters) < MIN_EFFECT_WORDS)


def specificity_problems(q: Question) -> list[str]:
    """What keeps a question from being specific; empty when it is."""
    problems: list[str] = []
    groups = vague_groups(q.text) + vague_groups(q.why_it_matters)
    if groups:
        listed = ", ".join(repr(g) for g in dict.fromkeys(groups))
        problems.append(f"names a group instead of its members: {listed}")
    if word_count(q.why_it_matters) < MIN_EFFECT_WORDS:
        problems.append("does not say what the problem could cause, or to what")
    return problems


class QualityGates:
    """Screens candidate questions. One instance per review run."""

    def __init__(
        self,
        *,
        store: Store | None = None,
        self_answer: SelfAnswerCheck | None = None,
        tool_fact_gaps: Callable[[Hypothesis], list[str]] | None = None,
        untrusted_texts: Callable[[], Sequence[str]] | None = None,
        calc_refs: Callable[[], set[str]] | None = None,
        may_reinvestigate: Callable[[str], bool] | None = None,
        reinvestigated: Callable[[str], bool] | None = None,
        priorities: Sequence[Priority] = (),
        sharpener: Sharpener | None = None,
        may_sharpen: Callable[[], bool] | None = None,
        calc_numbers: Callable[[Sequence[str]], set[str]] | None = None,
        tools_tried_out: Callable[[str], bool] | None = None,
    ) -> None:
        self.store = store
        # Refs a question's evidence cites -> the numbers they show: a tested calculation's
        # outputs, or the whole of a read (not only the excerpt kept of it).
        self._calc_numbers = calc_numbers or (lambda _refs: set())
        self.priorities = list(priorities)
        self.sharpener = sharpener
        self._may_sharpen = may_sharpen or (lambda: True)
        self._sharpened = 0
        self.self_answer = self_answer
        self.tool_fact_gaps = tool_fact_gaps
        self._untrusted = untrusted_texts or (lambda: ())
        self._calc_refs = calc_refs or set
        self._may_reinvestigate = may_reinvestigate or (lambda _hid: False)
        # Whether a hypothesis was already sent back once (if not, the budget stopped it).
        self._reinvestigated = reinvestigated or (lambda _hid: True)
        # Whether a hypothesis's last investigation gathered nothing new (its tools tried).
        self._tools_tried_out = tools_tried_out or (lambda _hid: False)

    async def screen(
        self, ctx: ReviewContext, gate: GateAssessment, candidates: Sequence[Question]
    ) -> ScreenResult:
        result = ScreenResult()
        unresolved = {h.id: h for h in ctx.askable_hypotheses()}
        # Triggered pack checks: their tools settled the problem (a finding); the question is
        # the judgement the check leaves for the user, which no tool can answer.
        judgement = {h.id for h in ctx.triggered_checks()}
        evidence_ids = {e.id for e in ctx.evidence}
        verified_ids = {e.id for e in ctx.evidence if e.verification is not None}
        calc_refs = self._calc_refs()
        untrusted = list(self._untrusted())
        for ev in ctx.evidence:
            untrusted.extend(s.excerpt for s in ev.sources if s.untrusted and s.excerpt)
        allowed_domains = set(ctx.domains)
        context_numbers = _allowed_numbers(
            t
            for t in (
                ctx.target.name,
                ctx.target.locator,
                ctx.target.declared_intent or "",
                ctx.review.angle or "",
            )
        )
        seen_texts: set[str] = set()

        def log(gate_: QualityGate, action: GateAction, q: Question, reason: str) -> None:
            result.log.append(
                Screening(
                    gate=gate_,
                    action=action,
                    hypothesis_id=q.hypothesis_id,
                    question_text=q.text[:1000],
                    reason=reason[:2000],
                )
            )

        for q in candidates:
            # linkage ------------------------------------------------------------------
            hyp = unresolved.get(q.hypothesis_id or "")
            if q.kind is not QuestionKind.CLARIFYING and hyp is None:
                log(
                    QualityGate.LINKAGE,
                    GateAction.DROPPED,
                    q,
                    "does not ask about an unresolved hypothesis or a triggered pack check",
                )
                continue
            # understanding ------------------------------------------------------------
            if not gate.allows(q.kind):
                log(
                    QualityGate.UNDERSTANDING,
                    GateAction.DROPPED,
                    q,
                    f"understanding gate is {gate.state}; only context questions allowed",
                )
                continue
            # relevance ----------------------------------------------------------------
            if q.target_id != ctx.target.id:
                log(QualityGate.RELEVANCE, GateAction.DROPPED, q, "about a different target")
                continue
            if q.domains and q.kind is not QuestionKind.CLARIFYING:
                kept: list[Domain] = [d for d in q.domains if d in allowed_domains]
                if not kept:
                    log(
                        QualityGate.RELEVANCE,
                        GateAction.DROPPED,
                        q,
                        "its domains are not switched on for this model (exam not passed)",
                    )
                    continue
                if kept != q.domains:
                    q = q.model_copy(update={"domains": kept})
            # priority (the user's own weights; before materiality, which reads severity) --
            # One step from the severity it came in with, however often it is screened, and
            # none when its hypothesis already took the step (its severity starts there).
            base = q.severity
            spent = hyp is not None and bool(
                touched(self.priorities, domains=hyp.domains, texts=[hyp.statement, hyp.stake])
            )
            if self.priorities:
                q = self._apply_priorities(q, log, base, spent)
            # materiality --------------------------------------------------------------
            if q.severity is Severity.INFO or (
                hyp is not None and hyp.stake_severity is Severity.INFO
            ):
                log(
                    QualityGate.MATERIALITY,
                    GateAction.DROPPED,
                    q,
                    "informational only; the answer would not change anything",
                )
                continue
            # specificity (before grounding, so a rewrite passes every later gate) ----------
            if q.kind is not QuestionKind.CLARIFYING:

                def text_problem(cand: Question, hyp: Hypothesis | None = hyp) -> str | None:
                    allowed = context_numbers | self._numbers_for(cand, hyp, ctx)
                    return _text_problem(cand, untrusted, allowed)

                sharpened = await self._sharpen(ctx, hyp, q, log, text_problem)
                if sharpened is not q and self.priorities:
                    # It may name one now.
                    sharpened = self._apply_priorities(sharpened, log, base, spent)
                q = sharpened
            # grounding (before the text checks, so they also screen the premise it adds) -
            if q.kind is not QuestionKind.CLARIFYING:
                cited = [e for e in q.evidence_ids if e in evidence_ids]
                figures = [f for f in q.figures if f.calc_ref in calc_refs]
                update: dict[str, object] = {}
                if cited != q.evidence_ids:
                    update["evidence_ids"] = cited
                if figures != q.figures:
                    update["figures"] = figures
                    log(
                        QualityGate.GROUNDING,
                        GateAction.REWORKED,
                        q,
                        "removed figures that no calculation in this review produced",
                    )
                verified = [e for e in cited if e in verified_ids]
                # A pack check whose tool facts are still missing never established its
                # trigger, whatever else was read: its question rests on an unverified premise.
                gaps = self.tool_fact_gaps(hyp) if hyp and self.tool_fact_gaps else []
                if (not verified or gaps) and not q.hypothetical_premise:
                    premise = f"If this holds: {hyp.statement}" if hyp else "Hypothetical"
                    update["hypothetical_premise"] = premise[:2000]
                    log(
                        QualityGate.GROUNDING,
                        GateAction.REWORKED,
                        q,
                        "premise not verified by a tool; shown as a labelled hypothetical",
                    )
                if update:
                    q = Question.model_validate({**q.model_dump(), **update})
            # untrusted text -----------------------------------------------------------
            if any("```" in (getattr(q, f) or "") for f in _WORDING):
                # A code fence has no place in a question (code goes in its code-excerpt
                # format) and can hide a block of fetched text: it becomes inline code, and
                # the question is kept rather than dropped for it.
                q = q.model_copy(
                    update={f: _FENCE.sub("`", getattr(q, f)) for f in _WORDING if getattr(q, f)}
                )
                log(QualityGate.UNTRUSTED_TEXT, GateAction.REWORKED, q, "code fence made inline")
            fields = [q.text, q.why_it_matters, q.what_would_resolve, q.hypothetical_premise or ""]
            joined = "\n".join(fields)
            phrase = looks_like_instructions(joined)
            copied = copied_span(joined, untrusted)
            if phrase or copied:
                log(
                    QualityGate.UNTRUSTED_TEXT,
                    GateAction.DROPPED,
                    q,
                    f"carries instruction-like or copied fetched text: {(phrase or copied)!r}",
                )
                continue
            # numbers ------------------------------------------------------------------
            allowed = context_numbers | self._numbers_for(q, hyp, ctx)
            stray = stray_numbers(fields, allowed)
            if stray:
                log(
                    QualityGate.NUMBERS,
                    GateAction.DROPPED,
                    q,
                    f"shows numbers no tested calculation or cited source produced: {stray[:5]}",
                )
                continue
            # presentation (a bad picture is dropped; the question stays, as text) --------
            if q.presentation is not None:
                why_not = self._presentation_problem(q, ctx, allowed, untrusted)
                if why_not:
                    q = q.model_copy(update={"presentation": None})
                    log(QualityGate.PRESENTATION, GateAction.REWORKED, q, why_not)
            # novelty ------------------------------------------------------------------
            key = normalize_text(q.text)
            if key in seen_texts:
                log(QualityGate.NOVELTY, GateAction.DROPPED, q, "duplicate within this review")
                continue
            earlier = self._earlier_same(ctx, q, key)
            if earlier is not None:
                log(
                    QualityGate.NOVELTY,
                    GateAction.DROPPED,
                    q,
                    f"already asked as {earlier.id} ({earlier.status})",
                )
                continue
            # self-answerable ----------------------------------------------------------
            if hyp is not None and hyp.id not in judgement:
                plan = await self._self_answer_plan(ctx, hyp, q)
                if plan:
                    if self._may_reinvestigate(hyp.id):
                        result.reinvestigate[hyp.id] = plan
                        log(QualityGate.SELF_ANSWERABLE, GateAction.REINVESTIGATE, q, plan)
                        continue
                    if self._reinvestigated(hyp.id):
                        what = f"Tried after a self-answer check: {plan}"
                        why = "investigated again already; kept with what was tried listed"
                    else:
                        # Never claim a look that did not happen (the budget ran out first).
                        what = f"Not tried, the review's budget was spent first: {plan}"
                        why = "budget spent before its tools could try; kept, marked not tried"
                    q = q.model_copy(
                        update={"checked": [*q.checked, CheckedItem(what=what[:1000])]}
                    )
                    log(QualityGate.SELF_ANSWERABLE, GateAction.REWORKED, q, why)
            seen_texts.add(key)
            result.accepted.append(q)
        return result

    def _numbers_for(self, q: Question, hyp: Hypothesis | None, ctx: ReviewContext) -> set[str]:
        """Numbers ``q`` may show besides the target's own: its figures, a pack check's
        thresholds, the sources it cites (their excerpts and the whole of what was read), and
        the outputs of the tested calculations it cites (code computed those, so a count such
        as "47 trades" may be named in the text)."""
        allowed = _figure_numbers(q)
        if hyp is not None and hyp.provenance is not None and hyp.provenance.check_id:
            # A pack check's statement is its trigger text (reviewed pack content), and
            # the grounding gate puts it in the premise: its thresholds are not made up.
            allowed |= _allowed_numbers([hyp.statement])
        refs: list[str] = []
        for ev in ctx.evidence:
            if ev.id in q.evidence_ids:
                allowed |= _allowed_numbers(s.excerpt or "" for s in ev.sources)
                if ev.verification is not None:
                    refs.append(ev.verification.check_ref)
        if refs:
            allowed |= self._calc_numbers(refs)
        return allowed

    async def _sharpen(
        self,
        ctx: ReviewContext,
        hyp: Hypothesis | None,
        q: Question,
        note: Callable[[QualityGate, GateAction, Question, str], None],
        text_problem: Callable[[Question], str | None] | None = None,
    ) -> Question:
        problems = specificity_problems(q)
        if not problems:
            return q
        why = "; ".join(problems)
        if (
            self.sharpener is None
            or self._sharpened >= MAX_SHARPEN
            or not self._may_sharpen()
            or q.provenance.model == PLAIN_MODEL  # it says no model wrote it
        ):
            note(QualityGate.SPECIFICITY, GateAction.FLAGGED, q, f"kept as written: {why}")
            return q
        self._sharpened += 1
        try:
            better = await self.sharpener.sharpen(ctx, hyp, q, problems)
        except Exception as exc:  # a failed model call (or a spent budget) keeps the original
            log.warning("rewriting a question for %s failed: %s", q.hypothesis_id, exc)
            better = None
        if better is None or _vagueness(better) >= _vagueness(q):
            note(QualityGate.SPECIFICITY, GateAction.FLAGGED, q, f"no better wording: {why}")
            return q
        # A rewrite must never cost the question: one that a later gate would drop (a number
        # no calculation produced, copied fetched text) is refused and the original kept.
        problem = text_problem(better) if text_problem else None
        if problem and not (text_problem and text_problem(q)):
            note(
                QualityGate.SPECIFICITY,
                GateAction.FLAGGED,
                q,
                f"rewrite refused ({problem}); kept as written: {why}",
            )
            return q
        note(QualityGate.SPECIFICITY, GateAction.REWORKED, better, f"rewritten: {why}")
        return better

    def _apply_priorities(
        self,
        q: Question,
        log: Callable[[QualityGate, GateAction, Question, str], None],
        base: Severity,
        spent: bool = False,
    ) -> Question:
        """Name the priorities ``q`` touches and raise it one step from ``base`` (the user's
        rule: one step only), unless ``spent``: its hypothesis was raised already."""
        hits = touched(
            self.priorities,
            domains=q.domains,
            categories=q.categories,
            texts=[q.text, q.why_it_matters, q.hypothetical_premise or ""],
        )
        if not hits:
            return q
        # A rewrite is screened again: keep what the first look found too.
        names = list(dict.fromkeys([*q.priorities, *(p.name for p in hits)]))
        raised = base if spent else raise_one_step(base, hits)
        update: dict[str, object] = {"priorities": names}
        if SEVERITY_RANK[raised] < SEVERITY_RANK[q.severity]:
            update["severity"] = raised
            q = q.model_copy(update=update)
            log(
                QualityGate.PRIORITY,
                GateAction.REWORKED,
                q,
                f"raised to {raised.value}: touches your priorities {', '.join(names)}",
            )
            return q
        return q.model_copy(update=update)

    @staticmethod
    def _presentation_problem(
        q: Question, ctx: ReviewContext, allowed: set[str], untrusted: Sequence[str]
    ) -> str | None:
        """Why the question's presentation must go, or ``None`` if it may stay.

        Labels the model wrote get the question's own text checks. The data it shows was
        looked up by code, but fetched text can still carry injected instructions, so every
        string in it is checked for instruction-like phrasing before it reaches anyone.
        """
        from questionme.present.build import data_text, model_texts, spec_strings

        p = q.presentation
        assert p is not None
        labels = model_texts(p)
        for text in labels:
            phrase = looks_like_instructions(text)
            copied = copied_span(text, untrusted)
            if phrase or copied:
                found = phrase or copied
                return f"presentation label carries instruction-like or copied text: {found!r}"
        for text in spec_strings(p):
            phrase = looks_like_instructions(text)
            if phrase:
                return f"presentation data carries instruction-like text: {phrase!r}"
        shown_ok = set(allowed) | _allowed_numbers([data_text(p)])
        for ev in ctx.evidence:
            if ev.id in p.evidence_ids:
                shown_ok |= _allowed_numbers(s.excerpt or "" for s in ev.sources)
        stray = stray_numbers(labels, shown_ok)
        if stray:
            return f"presentation labels show numbers its data does not: {stray[:5]}"
        return None

    def _earlier_same(self, ctx: ReviewContext, q: Question, key: str) -> Question | None:
        if self.store is None:
            return None
        from questionme.memory.similarity import review_instances

        instance = ctx.review.instance
        instance_of = review_instances(self.store)
        for old in self.store.questions.find(target_id=ctx.target.id):
            if old.review_id == ctx.review.id:
                continue
            if normalize_text(old.text) != key:
                continue
            if (
                instance is not None
                and q.provenance.check_id
                and instance_of(old.review_id) != instance
            ):
                # A pack check's words for another trade: memory asks it again if the
                # check's answer changed, which the words alone may not show.
                continue
            if old.status is QuestionStatus.OPEN:
                return old
            same_version = (
                old.snapshot_id is not None
                and ctx.snapshot is not None
                and (
                    old.snapshot_id == ctx.snapshot.id or self._same_snapshot(old.snapshot_id, ctx)
                )
            )
            if same_version:
                return old
        return None

    def _same_snapshot(self, snapshot_id: str, ctx: ReviewContext) -> bool:
        if self.store is None or ctx.snapshot is None:
            return False
        old = self.store.snapshots.get(snapshot_id)
        return old is not None and not ctx.snapshot.changed_since(old) and bool(old.items)

    async def _self_answer_plan(
        self, ctx: ReviewContext, hyp: Hypothesis, q: Question
    ) -> str | None:
        if self.tool_fact_gaps is not None and not self._tools_tried_out(hyp.id):
            # A pack check's missing tool facts send its question back, unless investigating
            # it just gathered nothing new: the replay sent six such questions back, paid
            # twelve calls and a second ask, and their tools found nothing more. The model
            # check below still looks for an answer in what was read.
            gaps = self.tool_fact_gaps(hyp)
            if gaps:
                return "establish with tools: " + ", ".join(gaps)
        if self.self_answer is not None and hyp.status is HypothesisStatus.UNRESOLVED:
            try:
                return await self.self_answer.plan(ctx, hyp, q)
            except Exception as exc:  # a failed model call (or a spent budget) is no plan
                log.warning("self-answer check for %s failed: %s", hyp.id, exc)
        return None
