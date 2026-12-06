"""Pack checks in the review loop.

A pack check (policy format, e.g. ``FIN-BT-001``) becomes a hypothesis when it applies to
the target. Its facts are then established by investigation and its trigger is evaluated in
code with three-valued logic:

* ``triggered`` -> the hypothesis is supported (a Finding, not a question);
* ``clear`` -> refuted (a Finding: checked, nothing wrong);
* ``insufficient_context`` with facts the **tools** should establish -> investigate again
  (the self-answer gate never lets these become questions while investigation can continue);
* ``insufficient_context`` with only facts the **user** knows -> unresolved: a question.

Facts come from tested calculation outputs whose keys match the fact names (computed by
code), and otherwise from values a model reads out of tool evidence, accepted only when the
quoted text really is in that evidence.

This module works with any object satisfying the ``packs/base.py`` protocols, and reads the
optional richer fields of W7's loader (``context_needed[].source``, ``trigger_text``,
``why_it_matters``, ``render_question``...) when they are present.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from decimal import Decimal, InvalidOperation
from typing import Any

from pydantic import Field

from questionme.i18n import EN
from questionme.packs.base import Pack
from questionme.packs.triggers import ExpressionError
from questionme.review import adhoc, prompts
from questionme.review.base import ReviewContext, Verdict
from questionme.review.llm import ModelClient, StepOutput
from questionme.review.quality import numbers_with_units
from questionme.review.steps import (
    EVIDENCE_CHARS,
    claim_lines,
    content_words,
    evidence_block,
    target_header,
)
from questionme.review.tools import ToolBox
from questionme.review.untrusted import clean
from questionme.sandbox.base import CodeOrigin
from questionme.schemas import (
    DOMAIN_BY_NUMBER,
    Domain,
    Evidence,
    Finding,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    QuestionCategory,
    QuestionProvenance,
    Severity,
    VerificationMethod,
)

_KIND_MAP = {
    "logic_flaw": HypothesisKind.FAILURE_MODE,
    "edge_case": HypothesisKind.FAILURE_MODE,
    "data_quality": HypothesisKind.FAILURE_MODE,
    "assumption": HypothesisKind.HIDDEN_ASSUMPTION,
    "missing_context": HypothesisKind.UNKNOWN,
    "alternative": HypothesisKind.BLIND_SPOT,
    "contradiction": HypothesisKind.CONTRADICTION,
}


#: The label a check's questions carry, by check kind (as the pack loader maps them).
_CHECK_CATEGORY = {
    "logic_flaw": QuestionCategory.LOGIC_FLAW,
    "edge_case": QuestionCategory.EDGE_CASE,
    "assumption": QuestionCategory.ASSUMPTION,
    "data_quality": QuestionCategory.DATA_INTEGRITY,
    "missing_context": QuestionCategory.MISSING_CONTEXT,
    "alternative": QuestionCategory.ALTERNATIVE,
    "contradiction": QuestionCategory.LOGIC_FLAW,
}


def _get(obj: object, name: str, default: Any = None) -> Any:
    value = getattr(obj, name, default)
    return default if value is None else value


def pack_domain(pack: object) -> Domain | None:
    value = _get(pack, "domain")
    if isinstance(value, Domain):
        return value
    if isinstance(value, int):
        return DOMAIN_BY_NUMBER.get(value)
    if isinstance(value, str):
        try:
            return Domain(value)
        except ValueError:
            return None
    return None


class FactSpecView:
    def __init__(
        self,
        name: str,
        source: str,
        description: str,
        type_: str | None,
        unit: str | None = None,
    ) -> None:
        self.name = name
        self.source = source
        self.description = description
        self.type = type_
        self.unit = unit
        """How a number is written: fraction, percent, bp or number (None: not said)."""


def fact_specs(check: object) -> list[FactSpecView]:
    specs: list[FactSpecView] = []
    for f in _get(check, "context_needed", ()) or ():
        name = _get(f, "name") or (f.get("fact") if isinstance(f, Mapping) else None)
        if not name:
            continue
        specs.append(
            FactSpecView(
                name=str(name),
                source=str(_get(f, "source", "tool")),
                description=str(_get(f, "description", "")),
                type_=_get(f, "type"),
                unit=_get(f, "unit"),
            )
        )
    return specs


def _outcome(result: object) -> tuple[str, list[str]]:
    outcome = _get(result, "outcome")
    value = getattr(outcome, "value", outcome)
    missing = _get(result, "missing", None) or _get(result, "missing_facts", ()) or ()
    return str(value), [str(m) for m in missing]


def _severity(value: object) -> Severity:
    try:
        return Severity(str(getattr(value, "value", value)))
    except ValueError:
        return Severity.MEDIUM


def _missing_value(v: object) -> bool:
    return v is None or (isinstance(v, float) and v != v)


#: How rare the words a concern shares with a pack note must be, in all (the sum of their
#: inverse document frequencies across the notes), for the note to be shown as background.
#: On the eval replay, notes on the concern's own topic scored 18 to 26 and loose matches
#: (shared words such as "trade", "rule", "expected") 9 to 13.
BACKGROUND_MIN_RARITY = 17.0
#: The same rarity relative to how many words the concern and the note have (the sum over
#: the square root of their word counts multiplied), for the model's own concerns. A long
#: note shares many everyday words with a long concern by chance: in round 5 a note on
#: AM-settled index options scored 20.9 against a concern about a stock stop on six words
#: such as "day", "high" and "low" (0.47 here); notes on the concern's topic scored 0.9 to
#: 1.3.
BACKGROUND_MIN_DENSITY = 0.6
#: A runner-up note is shown only when it scores at least this share of the best one: a
#: note sharing one word ("conclusion") beside one sharing seven dilutes it.
BACKGROUND_RUNNER_UP = 1 / 3
#: Characters of one note shown as background (cut at a sentence, its citation kept).
BACKGROUND_NOTE_CHARS = 600


_CITATION = re.compile(r"\s*(\[@[^\]]*\])\s*$")


def clip_note(text: str, limit: int) -> str:
    """A knowledge note cut to ``limit`` characters at a sentence (else a word) end, with
    its trailing citation kept whole: cut at 600 characters, a long note ended partway
    through its citation ("[@cboe-index-options-gui")."""
    if len(text) <= limit:
        return text
    m = _CITATION.search(text)
    cite = m.group(1) if m else ""
    body = text[: m.start()] if m else text
    room = max(limit - len(cite) - 3, 40)
    cut = body[:room]
    end = max(cut.rfind(". "), cut.rfind("; "))
    cut = cut[:end] + "." if end >= room // 2 else cut.rsplit(" ", 1)[0] + " …"
    return f"{cut} {cite}".strip()


class PackIndex:
    """Loaded packs and their checks, looked up by domain and check id."""

    def __init__(self, packs: Sequence[Pack]) -> None:
        self.packs = list(packs)
        self._bullets: list[tuple[str, str, str]] | None = None
        self._rarity: dict[str, float] = {}
        self._checks: dict[str, tuple[Pack, object]] = {}
        for pack in self.packs:
            for check in pack.checks():
                self._checks[str(_get(check, "id"))] = (pack, check)

    def __len__(self) -> int:
        return len(self._checks)

    def check(self, check_id: str | None) -> tuple[Pack, object] | None:
        return self._checks.get(check_id or "")

    def for_domains(self, domains: Sequence[Domain]) -> list[tuple[Pack, object]]:
        wanted = set(domains)
        return [(p, c) for p, c in self._checks.values() if pack_domain(p) in wanted]

    def knowledge_digest(
        self, domains: Sequence[Domain], limit: int = 40, *, skip: Collection[str] = ()
    ) -> str:
        """The packs' known failure modes for ``domains``, as prompt lines: every domain gets
        its turn (most severe checks first) rather than the first packs loaded filling the
        list, and checks in ``skip`` (already proposed, or judged not to apply) are left out
        to make room."""
        queues: dict[Domain | None, list[tuple[Pack, object]]] = {}
        skipped = 0
        for pack, check in self.for_domains(domains):
            if str(_get(check, "id")) not in skip:
                queues.setdefault(pack_domain(pack), []).append((pack, check))
            else:
                skipped += 1
        rank = {d: i for i, d in enumerate(domains)}
        order = sorted(queues, key=lambda d: rank.get(d, len(rank)) if d else len(rank))
        for d in order:
            queues[d].sort(key=lambda pc: _severity_rank(_severity(_get(pc[1], "severity"))))
        total = sum(len(q) for q in queues.values())
        picked: list[tuple[Pack, object]] = []
        while len(picked) < limit and any(queues[d] for d in order):
            for d in order:
                if queues[d] and len(picked) < limit:
                    picked.append(queues[d].pop(0))
        lines = []
        for pack, check in picked:
            applies = _get(check, "applies_when", "")
            applies = _get(applies, "text", applies) if not isinstance(applies, str) else applies
            lines.append(
                f"- {_get(check, 'id')} ({pack.id}): {_get(check, 'title', '')}. "
                f"Applies when: {applies}"
            )
        if total > len(picked):
            lines.append(f"({total - len(picked)} more, less severe, not listed.)")
        if not lines and skipped:
            # Not "none for these domains": there are, and every one is already in hand.
            return (
                "(none left to list: every pack check for these domains is already proposed "
                "or judged not to apply to this target)"
            )
        return "\n".join(lines) or "(no pack checks for these domains)"

    def _notes(self) -> tuple[list[tuple[str, str, str]], dict[str, float]]:
        """Every knowledge bullet as (pack id, note name, text), and each word's rarity
        across them (inverse document frequency), built once."""
        if self._bullets is None:
            bullets: list[tuple[str, str, str]] = []
            seen: Counter[str] = Counter()
            for pack in self.packs:
                for note in getattr(pack, "knowledge_notes", ()):
                    for claim in getattr(note, "claims", ()):
                        text = " ".join(str(claim.text).lstrip("- ").split())
                        bullets.append((pack.id, str(note.name), text))
                        seen.update(content_words(text))
            n = max(len(bullets), 1)
            self._bullets = bullets
            self._rarity = {w: math.log(n / (1 + c)) for w, c in seen.items()}
        return self._bullets, self._rarity

    def background(self, h: Hypothesis, *, n: int = 3, limit: int = 1200) -> list[str]:
        """Up to ``n`` bullets of the packs' cited knowledge that bear on ``h``, so the steps
        that judge and ask about it understand the topic, not only the target.

        A pack check gets the closest bullets of the notes it names. The model's own concern
        gets bullets of its domains' notes only when they share enough rare words with it
        (``BACKGROUND_MIN_RARITY``, at least three words): a loose match (a note on sunk
        costs for a concern about a trade's size) misleads more than it helps."""
        bullets, rarity = self._notes()
        found = self.check(h.provenance.check_id if h.provenance else None)
        if found is not None:
            pack, check = found
            refs = set(map(str, _get(check, "knowledge", ()) or _get(check, "knowledge_refs", ())))
            pool = [b for b in bullets if b[0] == pack.id and (not refs or b[1] in refs)]
            text = " ".join(
                str(_get(check, k, "") or "") for k in ("title", "trigger_text", "why_it_matters")
            )
            least, least_words = 0.0, 1
        else:
            packs = {p.id for p in self.packs if pack_domain(p) in h.domains}
            pool = [b for b in bullets if b[0] in packs]
            text = f"{h.statement} {h.stake}"
            least, least_words = BACKGROUND_MIN_RARITY, 3
        words = content_words(text)
        scored: list[tuple[float, int, str]] = []
        for i, (_pack, _note, bullet) in enumerate(pool):
            theirs = content_words(bullet)
            shared = words & theirs
            score = sum(rarity.get(w, 0.0) for w in shared)
            if len(shared) < least_words or score < least:
                continue
            if found is None and score < BACKGROUND_MIN_DENSITY * math.sqrt(
                len(words) * len(theirs)
            ):
                continue
            scored.append((-score, i, bullet))
        out: list[str] = []
        size = 0
        ranked = sorted(scored)[:n]
        best = -ranked[0][0] if ranked else 0.0
        for neg, _i, bullet in ranked:
            if out and -neg < best * BACKGROUND_RUNNER_UP:
                break
            bullet = clip_note(bullet, BACKGROUND_NOTE_CHARS)
            if out and size + len(bullet) > limit:
                break
            out.append(bullet)
            size += len(bullet)
        return out

    def guidance(self, h: Hypothesis) -> list[str]:
        found = self.check(h.provenance.check_id if h.provenance else None)
        if found is None:
            return []
        _pack, check = found
        steps: list[str] = [str(s) for s in (_get(check, "investigate", ()) or ())]
        facts = [
            f"establish fact '{f.name}': {f.description}"
            for f in fact_specs(check)
            if f.source == "tool"
        ]
        calcs = list(_get(check, "calcs", ()) or _get(check, "calc_functions", ()) or ())
        if calcs:
            # Packs name capabilities; the toolbox runs functions. Name the functions, or
            # the investigator calls a capability name and the call fails.
            steps.append(
                "tested calculations for this check: " + ", ".join(_calc_names(map(str, calcs)))
            )
        return [str(s) for s in [*steps, *facts]]


def _calc_names(capabilities: Iterable[str]) -> list[str]:
    """Tool names for a check's calculation capabilities (functions, preferred first)."""
    from questionme.calc.capabilities import CAPABILITIES

    out: list[str] = []
    for cap in capabilities:
        for name in CAPABILITIES.get(cap, (cap,)):
            if name not in out:
                out.append(name)
    return out


class SelectChecksOut(StepOutput):
    check_ids: list[str] = Field(default_factory=list)


class PackCheckGenerator:
    """Turns applicable pack checks into hypotheses (on the first iteration)."""

    def __init__(
        self, index: PackIndex, *, client: ModelClient | None = None, max_checks: int = 8
    ) -> None:
        self.index = index
        self.client = client
        self.max_checks = max_checks
        self.cleared: set[str] = set()
        """Checks that hold with no facts at all, so are never worth proposing."""
        self.declined: set[str] = set()
        """Checks the model said do not apply to this target (not offered to it again)."""
        self.chosen: dict[str, Domain | None] = {}
        """Checks that apply, by id, with their domain (proposed or still waiting)."""

    async def propose(self, ctx: ReviewContext) -> list[Hypothesis]:
        # A check counts as proposed only once the loop has accepted its hypothesis, so a
        # check cut by the per-iteration cap is offered again next iteration.
        taken = {h.provenance.check_id for h in ctx.hypotheses if h.provenance is not None}
        skip = taken | self.cleared | self.declined
        candidates = [
            (p, c) for p, c in self.index.for_domains(ctx.domains) if str(_get(c, "id")) not in skip
        ]
        if not candidates:
            return []
        candidates = self._by_tags(ctx, candidates)
        # Checks the model already picked (cut by the cap last time) are not offered to it
        # again: asking twice costs a call, and a second answer could drop a check the
        # first one said applies.
        kept = [(p, c) for p, c in candidates if str(_get(c, "id")) in self.chosen]
        fresh = [(p, c) for p, c in candidates if str(_get(c, "id")) not in self.chosen]
        if self.client is not None and len(fresh) > 1:
            offered = fresh
            fresh = await self._select(ctx, offered)
            if fresh:  # an empty pick is more likely a slip than "none apply": ask again
                picked = {str(_get(c, "id")) for _p, c in fresh}
                self.declined |= {str(_get(c, "id")) for _p, c in offered} - picked
        candidates = [*kept, *fresh]
        for p, c in candidates:
            self.chosen.setdefault(str(_get(c, "id")), pack_domain(p))
        candidates.sort(key=lambda pc: _severity_rank(_severity(_get(pc[1], "severity"))))
        hypotheses: list[Hypothesis] = []
        for pack, check in candidates[: self.max_checks]:
            check_id = str(_get(check, "id"))
            result = check.evaluate({})  # pyright: ignore[reportAttributeAccessIssue]
            outcome, _missing = _outcome(result)
            if outcome == "clear":
                self.cleared.add(check_id)
                continue  # holds with no facts at all: nothing to suspect
            statement = _get(check, "trigger_text") or _get(check, "title") or check_id
            stake = _get(check, "why_it_matters") or _get(check, "title") or "See the pack check."
            domain = pack_domain(pack)
            hypotheses.append(
                Hypothesis(
                    id=Hypothesis.make_id(),
                    target_id=ctx.target.id,
                    review_id=ctx.review.id,
                    iteration=ctx.iteration_number,
                    kind=_KIND_MAP.get(str(_get(check, "kind", "")), HypothesisKind.FAILURE_MODE),
                    statement=clean(f"{check_id}: {statement}", 2000),
                    stake=clean(str(stake), 2000),
                    stake_severity=_severity(_get(check, "severity")),
                    domains=[domain] if domain else [Domain.CORE_REASONING],
                    provenance=QuestionProvenance(
                        provider="questionme",
                        model="pack-check",
                        pack_refs=[f"{pack.id}@{pack.version}"],
                        check_id=check_id,
                    ),
                )
            )
        return hypotheses

    def pending_domains(self, ctx: ReviewContext) -> set[Domain]:
        """Domains with a check that applies but was never proposed (the review stopped
        first), so they cannot be reported as checked with nothing material."""
        taken = {h.provenance.check_id for h in ctx.hypotheses if h.provenance is not None}
        return {
            d
            for cid, d in self.chosen.items()
            if d is not None and cid not in taken and cid not in self.cleared
        }

    def _by_tags(
        self, ctx: ReviewContext, pcs: list[tuple[Pack, object]]
    ) -> list[tuple[Pack, object]]:
        tags = ctx.target.attributes.get("tags")
        if not isinstance(tags, list) or not tags:
            return pcs
        wanted = {str(t).lower() for t in tags}
        kept = []
        for p, c in pcs:
            applies = _get(c, "applies_when")
            check_tags = _get(c, "target_tags", ()) or _get(applies, "target_tags", ()) or ()
            if not check_tags or wanted & {str(t).lower() for t in check_tags}:
                kept.append((p, c))
        return kept

    async def _select(
        self, ctx: ReviewContext, pcs: list[tuple[Pack, object]]
    ) -> list[tuple[Pack, object]]:
        assert self.client is not None
        listing = []
        for _p, c in pcs:
            applies = _get(c, "applies_when", "")
            listing.append(
                {
                    "id": str(_get(c, "id")),
                    "title": str(_get(c, "title", "")),
                    "applies_when": str(_get(applies, "text", applies)),
                }
            )
        prompt = "\n\n".join(
            [
                target_header(ctx.review, ctx.target),
                "Map of the target:\n" + claim_lines(ctx.claims),
                "Checks:\n" + json.dumps(listing, ensure_ascii=False),
            ]
        )
        out = await self.client.structured(
            "select_checks", system=prompts.SELECT_CHECKS, prompt=prompt, output=SelectChecksOut
        )
        chosen = set(out.check_ids)
        return [(p, c) for p, c in pcs if str(_get(c, "id")) in chosen]


def _severity_rank(severity: Severity) -> int:
    from questionme.schemas import SEVERITY_RANK

    return SEVERITY_RANK[severity]


class FactOut(StepOutput):
    name: str
    value: str | float | int | bool
    evidence_id: str
    quote: str = ""
    items: list[str] = Field(default_factory=list)
    """For a count: an exact quote for each thing counted. Code counts the quotes it finds
    in the evidence, so a count no source writes down can still be established."""


class FactsOut(StepOutput):
    facts: list[FactOut] = Field(default_factory=list)


def _coerce(value: object, type_: str | None) -> object | None:
    try:
        if type_ == "int":
            if isinstance(value, bool):
                return None
            if isinstance(value, float):
                return int(value) if value.is_integer() else None
            return int(str(value).replace(",", "").strip())
        if type_ == "float":
            if isinstance(value, bool):
                return None
            return float(str(value).replace(",", "").strip())
        if type_ == "bool":
            if isinstance(value, bool):
                return value
            text = str(value).strip().lower()
            return {"true": True, "yes": True, "false": False, "no": False}.get(text)
        if type_ == "str":
            return value if isinstance(value, str) else None
        return value
    except ValueError:
        return None


def _fits(value: object, type_: str | None) -> object | None:
    """A calculation output as the fact's declared type, or ``None`` when it is not one.

    Outputs reach the trigger with no model in between, so a value of the wrong kind (a
    list where a count is declared, text from model-written code) must stop here: the
    trigger would raise and fail the whole review.
    """
    if type_ == "bool":
        return value if isinstance(value, bool) else None
    if type_ == "str":
        return value if isinstance(value, str) else None
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    if type_ == "int" and isinstance(value, float):
        return int(value) if value.is_integer() else None
    return value


class PackEvaluator:
    """Evaluates pack-derived hypotheses with the check's trigger, in code."""

    def __init__(
        self,
        index: PackIndex,
        *,
        toolbox: ToolBox | None = None,
        client: ModelClient | None = None,
    ) -> None:
        self.index = index
        self.toolbox = toolbox
        self.client = client
        self.facts: dict[str, dict[str, object]] = {}
        """Hypothesis id -> facts established so far."""
        self.fact_evidence: dict[str, dict[str, str]] = {}
        """Hypothesis id -> fact name -> evidence id that established it."""
        self.model_written_facts: dict[str, set[str]] = {}
        """Hypothesis id -> facts that came from a calculation the review's own code made, so
        a finding that rests on one says they were computed ad hoc (tested calculations are
        not labelled)."""
        self.unquoted_facts: dict[str, set[str]] = {}
        """Hypothesis id -> yes/no facts and zero counts the model read from evidence. No
        quote can show a "no" or a zero, only what was looked at, so a check that clears on
        one says so: it rests on that one reading."""
        self._extracted: dict[str, tuple[frozenset[str], frozenset[str]]] = {}
        """Hypothesis id -> (evidence ids, fact names) the model was last asked to read, so
        the same facts are not asked of the same evidence twice."""

    def handles(self, hypothesis: Hypothesis) -> bool:
        return (
            self.index.check(hypothesis.provenance.check_id if hypothesis.provenance else None)
            is not None
        )

    def tool_fact_gaps(self, hypothesis: Hypothesis) -> list[str]:
        found = self.index.check(hypothesis.provenance.check_id if hypothesis.provenance else None)
        if found is None:
            return []
        facts = self.facts.get(hypothesis.id, {})
        return [
            f.name
            for f in fact_specs(found[1])
            if f.source == "tool" and _missing_value(facts.get(f.name))
        ]

    def check_categories(self, hypothesis: Hypothesis) -> list[QuestionCategory]:
        """The labels a question from this hypothesis's pack check carries (its kind)."""
        found = self.index.check(hypothesis.provenance.check_id if hypothesis.provenance else None)
        if found is None:
            return []
        check = found[1]
        out: list[QuestionCategory] = []
        for c in _get(check, "categories", ()) or ():
            try:
                out.append(QuestionCategory(getattr(c, "value", c)))
            except ValueError:
                continue
        if not out:
            kind = _CHECK_CATEGORY.get(str(_get(check, "kind", "")))
            out = [kind] if kind else []
        return out

    def question_hint(self, hypothesis: Hypothesis) -> str | None:
        found = self.index.check(hypothesis.provenance.check_id if hypothesis.provenance else None)
        if found is None:
            return None
        check = found[1]
        render = getattr(check, "render_question", None)
        if callable(render):
            return str(render(self.facts.get(hypothesis.id, {})))
        return str(_get(check, "question_pattern", "")) or None

    async def evaluate(
        self, ctx: ReviewContext, hypothesis: Hypothesis, evidence: Sequence[Evidence]
    ) -> Verdict:
        found = self.index.check(hypothesis.provenance.check_id if hypothesis.provenance else None)
        if found is None:
            raise KeyError(f"no pack check for hypothesis {hypothesis.id}")
        _pack, check = found
        specs = {f.name: f for f in fact_specs(check)}
        facts = dict(self.facts.get(hypothesis.id, {}))
        sources = dict(self.fact_evidence.get(hypothesis.id, {}))
        model_written = set(self.model_written_facts.get(hypothesis.id, set()))
        unquoted = set(self.unquoted_facts.get(hypothesis.id, set()))
        self._facts_from_calcs(evidence, specs, facts, sources, model_written, unquoted)
        await self._facts_from_model(
            ctx, hypothesis, evidence, specs, facts, sources, unquoted, model_written
        )
        self.facts[hypothesis.id] = facts
        self.fact_evidence[hypothesis.id] = sources
        self.model_written_facts[hypothesis.id] = model_written
        self.unquoted_facts[hypothesis.id] = unquoted
        try:
            outcome, missing = _outcome(check.evaluate(facts))  # pyright: ignore[reportAttributeAccessIssue]
        except (ExpressionError, TypeError) as exc:
            # A pack authoring bug costs this check, never the whole review.
            return Verdict(
                hypothesis_id=hypothesis.id,
                status=HypothesisStatus.UNRESOLVED,
                note=clean(f"{_get(check, 'id')} could not be evaluated: {exc}", 4000),
            )
        cited = sorted(set(sources.values()))
        check_id = str(_get(check, "id"))
        if outcome in ("triggered", "clear") and cited:
            status = (
                HypothesisStatus.SUPPORTED if outcome == "triggered" else HypothesisStatus.REFUTED
            )
            render = getattr(check, "render_finding", None)
            if outcome == "triggered" and callable(render):
                summary = str(render(facts))
            elif outcome == "triggered":
                trigger = _get(check, "trigger_text") or _get(check, "title", "")
                summary = f"{check_id} triggered: {trigger}"
            else:
                summary = f"{check_id} checked and clear: {_get(check, 'title', '')}"
            read = sorted(n for n in unquoted if n in facts)
            if outcome == "clear" and read:
                # Nothing in the evidence shows a "no" or a zero, only what the model looked
                # at: the clear rests on that one reading, and the reader should know.
                shown = ", ".join(f"{n}={_shown_fact(facts[n])}" for n in read)
                summary += f" (rests on the model's reading of the evidence: {shown})"
            from_code = sorted(n for n in model_written if n in facts)
            if from_code:
                summary += adhoc.finding_note(from_code, EN)
            return Verdict(
                hypothesis_id=hypothesis.id,
                status=status,
                note=clean(f"{summary} (facts: {json.dumps(facts, default=str)})", 4000),
                evidence_ids=cited,
                finding=Finding(
                    id=Finding.make_id(),
                    target_id=ctx.target.id,
                    review_id=ctx.review.id,
                    hypothesis_id=hypothesis.id,
                    outcome=status,
                    summary=clean(summary, 2000),
                    severity=hypothesis.stake_severity,
                    domains=hypothesis.domains,
                    evidence_ids=cited,
                ),
            )
        missing = missing or [n for n in specs if _missing_value(facts.get(n))]
        tool_missing = [m for m in missing if specs.get(m) is None or specs[m].source == "tool"]
        user_missing = [
            m for m in missing if specs.get(m) is not None and specs[m].source == "user"
        ]
        if tool_missing:
            return Verdict(
                hypothesis_id=hypothesis.id,
                status=HypothesisStatus.OPEN,
                note=clean(
                    f"{check_id} needs facts the tools should establish: {', '.join(tool_missing)}",
                    4000,
                ),
                evidence_ids=cited,
            )
        described = "; ".join(f"{m} ({specs[m].description})" for m in user_missing)
        return Verdict(
            hypothesis_id=hypothesis.id,
            status=HypothesisStatus.UNRESOLVED,
            note=clean(f"{check_id} needs facts only the user knows: {described}", 4000),
            evidence_ids=cited,
        )

    def _facts_from_calcs(
        self,
        evidence: Sequence[Evidence],
        specs: Mapping[str, FactSpecView],
        facts: dict[str, object],
        sources: dict[str, str],
        model_written: set[str] | None = None,
        unquoted: set[str] | None = None,
    ) -> None:
        if self.toolbox is None:
            return
        for ev in evidence:
            v = ev.verification
            if v is None or v.method is not VerificationMethod.SANDBOX:
                continue
            result = self.toolbox.calc_results.get(v.check_ref)
            if result is None or not result.outputs:
                continue
            for name, value in result.outputs.items():
                if name not in specs or _missing_value(value):
                    continue
                fitted = _fits(value, specs[name].type)
                if fitted is None:
                    continue
                facts[name] = fitted
                sources[name] = ev.id
                if unquoted is not None:
                    unquoted.discard(name)  # computed now, not only read
                if model_written is not None:
                    if result.origin is CodeOrigin.MODEL_WRITTEN:
                        model_written.add(name)
                    else:
                        model_written.discard(name)

    async def _facts_from_model(
        self,
        ctx: ReviewContext,
        hypothesis: Hypothesis,
        evidence: Sequence[Evidence],
        specs: Mapping[str, FactSpecView],
        facts: dict[str, object],
        sources: dict[str, str],
        unquoted: set[str] | None = None,
        model_written: set[str] | None = None,
    ) -> None:
        wanted = [
            s for n, s in specs.items() if s.source == "tool" and _missing_value(facts.get(n))
        ]
        verified = [e for e in evidence if e.verification is not None]
        if self.client is None or not wanted or not verified:
            return
        # An investigation that gathered nothing new hands over the same evidence: reading
        # it again for the same facts gives the same answer (the replay paid 8 such calls).
        asked = (frozenset(e.id for e in verified), frozenset(s.name for s in wanted))
        if self._extracted.get(hypothesis.id) == asked:
            return
        prompt = "\n\n".join(
            [
                target_header(ctx.review, ctx.target),
                "Facts needed:\n"
                + json.dumps(
                    [
                        {"name": s.name, "type": s.type, "description": s.description}
                        | ({"unit": s.unit} if s.unit in _PER_WHOLE else {})
                        for s in wanted
                    ],
                    ensure_ascii=False,
                ),
                "Evidence:\n" + evidence_block(verified, EVIDENCE_CHARS),
            ]
        )
        out = await self.client.structured(
            "extract_facts", system=prompts.EXTRACT_FACTS, prompt=prompt, output=FactsOut
        )
        self._extracted[hypothesis.id] = asked  # only once answered: a failed call may retry
        texts = {e.id: _flat(_evidence_text(e)) for e in verified}
        everything = " ".join(texts.values())
        # A fact read from what the review's own code computed was computed ad hoc too.
        ad_hoc = {e.id for e in verified if adhoc.is_ad_hoc(e)}
        for f in out.facts:
            spec = specs.get(f.name)
            if spec is None or spec.source != "tool" or f.evidence_id not in texts:
                continue
            if spec.type == "int" and f.items:
                # A count: each counted thing is quoted, and code counts the quotes that
                # really are in the evidence. One quote that is not there refuses the count.
                quoted = list(dict.fromkeys(q for i in f.items if (q := _quote_core(i))))
                if not quoted or any(q not in everything for q in quoted):
                    continue
                facts[f.name] = len(quoted)
                sources[f.name] = f.evidence_id
                _mark_ad_hoc(model_written, f.name, f.evidence_id in ad_hoc)
                if unquoted is not None:
                    unquoted.discard(f.name)  # each counted thing is quoted
                continue
            quote_text = _quote_core(f.quote)
            haystack = texts[f.evidence_id]
            if not quote_text or quote_text not in haystack:
                continue  # the quote is not really in the evidence
            # Numbers are read from the quote as written ("1, 2" would read as 12 flattened).
            as_written = " ".join(f.quote.split())
            value = _coerce(f.value, spec.type)
            if value is None:
                continue
            is_number = isinstance(value, int | float) and not isinstance(value, bool)
            # A count of zero has nothing to quote: like a yes/no, it rests on a quote of what
            # was looked at. Any other number must appear in its quote.
            zero_count = spec.type == "int" and value == 0
            if is_number and not zero_count:
                assert isinstance(value, int | float)
                value = _as_quoted(value, spec.unit, as_written)
                if value is None:
                    continue  # the number is not in the quote
            facts[f.name] = value
            sources[f.name] = f.evidence_id
            _mark_ad_hoc(model_written, f.name, f.evidence_id in ad_hoc)
            if unquoted is not None:
                if zero_count or isinstance(value, bool):
                    unquoted.add(f.name)
                else:
                    unquoted.discard(f.name)


def _mark_ad_hoc(model_written: set[str] | None, name: str, ad_hoc: bool) -> None:
    """Record whether fact ``name`` now rests on a calculation the review's own code made."""
    if model_written is None:
        return
    if ad_hoc:
        model_written.add(name)
    else:
        model_written.discard(name)


_QUOTE_MARKS = str.maketrans({"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"})


_AFTER_SEPARATOR = re.compile(r"(?<=[:,]) ")


def _flat(text: str) -> str:
    """``text`` as a quote is matched against it: one space for any run of whitespace, none
    after a colon or comma (compact JSON is often quoted as ``{"n": 0, "m": 1}``), straight
    quote marks, and JSON's escaped quotes as plain ones. Quote and evidence get the same
    treatment, so only spacing and quote marks are forgiven, never a word."""
    flat = " ".join(text.translate(_QUOTE_MARKS).replace('\\"', '"').split())
    return _AFTER_SEPARATOR.sub("", flat)


def _quote_core(quote: str) -> str:
    """A model's quote as matched: :func:`_flat`, without the quote marks or spaces around
    it. A quote of compact JSON often starts or ends partway through a key's quote marks
    (``pop.eg.fc":{"n":0}``), and the facts it showed were refused for that alone."""
    return _flat(quote).strip(" \"'")


def _shown_fact(value: object) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


#: How many of each unit make a whole: 0.05 is 5 percent and 500 basis points.
_PER_WHOLE = {"fraction": Decimal(1), "percent": Decimal(100), "bp": Decimal(10_000)}


def _as_quoted(value: int | float, unit: str | None, quote: str) -> int | float | None:
    """``value`` in the fact's own unit when its quote shows it, else ``None``.

    A model-read number must appear in its quote. A fact in a fraction, percent or basis
    points also matches a number the quote shows in another of those units, and is stored
    in its own: a fraction fact quoted from "5%" is 0.05, whether the model wrote 5 or
    0.05. Read as written, "5%" would be stored as 5 and a fraction threshold would read
    it as 500%."""
    key = _number_key(value)
    own = _PER_WHOLE.get(unit or "")
    as_written = False
    for shown, shown_unit in numbers_with_units(quote, years=True):
        theirs = _PER_WHOLE.get(shown_unit or "")
        if own is None or theirs is None or own == theirs:
            as_written = as_written or shown == key
            continue
        converted = Decimal(shown) * own / theirs
        if key in (shown, _number_key(converted)):
            if isinstance(value, float):
                return float(converted)
            return int(converted) if converted == converted.to_integral_value() else None
    return value if as_written else None


def _number_key(value: object) -> str:
    try:
        return format(Decimal(str(value)).normalize(), "f")
    except (InvalidOperation, ValueError):
        return str(value)


def _evidence_text(ev: Evidence) -> str:
    parts = [ev.summary, *(s.excerpt or "" for s in ev.sources)]
    return "\n".join(parts)


class RoutingEvaluator:
    """Pack-derived hypotheses go to the pack evaluator; the rest to the model evaluator."""

    def __init__(self, packs: PackEvaluator, fallback: Any) -> None:
        self.packs = packs
        self.fallback = fallback

    async def evaluate(
        self, ctx: ReviewContext, hypothesis: Hypothesis, evidence: Sequence[Evidence]
    ) -> Verdict:
        if self.packs.handles(hypothesis):
            return await self.packs.evaluate(ctx, hypothesis, evidence)
        return await self.fallback.evaluate(ctx, hypothesis, evidence)
