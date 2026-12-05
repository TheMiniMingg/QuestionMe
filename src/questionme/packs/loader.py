"""Load and validate packs from disk.

A pack is a folder:

    <pack_id>/
      pack.toml          manifest: id, name, semver version, domain, wave
      sources.toml       every public source the pack cites
      knowledge/*.md     paraphrased notes; every bullet cites [@source-key]
      checks/*.toml      one check per file, in the roadmap policy format
      exam/spec.toml     exam item families (generators in questionme.exams, graded by code)

The format is documented in docs/packs.md. This module uses only the
standard library so packs can be validated before the rest of the package
exists. Loaded objects satisfy the Pack and Check protocols in packs/base.py.
"""

from __future__ import annotations

import functools
import math
import re
import tomllib
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING, Any

from questionme.packs.base import CheckResult, pack_ref
from questionme.packs.base import KnowledgeDoc as KnowledgeRecord
from questionme.packs.triggers import (
    Expression,
    ExpressionError,
    Outcome,
    TriggerResult,
    evaluate_trigger,
    parse,
)
from questionme.schemas import DOMAIN_BY_NUMBER, Domain
from questionme.schemas.hypothesis import HypothesisKind
from questionme.schemas.question import QuestionCategory

if TYPE_CHECKING:  # pragma: no cover
    from questionme.exams.framework import PackExam

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
PACK_ID = re.compile(r"^[a-z][a-z0-9_]*$")
SOURCE_KEY = re.compile(r"^[a-z0-9][a-z0-9-]*$")
BULLET = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
#: ``[@key]``, or ``[@key, locator]`` to point at a chapter, section, table or page.
CITATION = re.compile(r"\[@([a-z0-9][a-z0-9-]*)(?:,[^\]\n]+)?\]")
#: How a trigger's ``basis`` marks a threshold that no source gives (a judgement call).
DESIGN_CHOICE = "Design choice:"
PLACEHOLDER = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")

SEVERITIES = ("critical", "high", "medium", "low")
KINDS = (
    "logic_flaw",
    "edge_case",
    "assumption",
    "data_quality",
    "missing_context",
    "alternative",
)
# Each check kind maps to the question category it is labelled with, and to the
# kind of hypothesis a triggered check feeds into the review loop. A check may
# override the hypothesis kind (for example a "contradiction").
KIND_CATEGORY: dict[str, QuestionCategory] = {
    "logic_flaw": QuestionCategory.LOGIC_FLAW,
    "edge_case": QuestionCategory.EDGE_CASE,
    "assumption": QuestionCategory.ASSUMPTION,
    "data_quality": QuestionCategory.DATA_INTEGRITY,
    "missing_context": QuestionCategory.MISSING_CONTEXT,
    "alternative": QuestionCategory.ALTERNATIVE,
}
KIND_HYPOTHESIS: dict[str, HypothesisKind] = {
    "logic_flaw": HypothesisKind.FAILURE_MODE,
    "edge_case": HypothesisKind.FAILURE_MODE,
    "assumption": HypothesisKind.HIDDEN_ASSUMPTION,
    "data_quality": HypothesisKind.FAILURE_MODE,
    "missing_context": HypothesisKind.UNKNOWN,
    "alternative": HypothesisKind.BLIND_SPOT,
}
FACT_TYPES: dict[str, tuple[type, ...]] = {
    "bool": (bool,),
    "int": (int,),
    "float": (int, float),
    "str": (str,),
}
SOURCE_KINDS = ("paper", "book", "regulator", "exchange", "docs", "guide")
# Who can establish a fact. QuestionMe never asks the user anything its own
# tools can answer: a missing "tool" fact sends the review back to
# investigation; only a missing "user" fact may become a context question.
FACT_SOURCES = ("tool", "user")
# How a number fact is written. A "fraction" fact holds 0.05 for 5%: read from evidence
# that shows "5%" or "500 bp", it is stored as 0.05. "percent" holds 5 for 5% (or 5
# percentage points), "bp" holds basis points, and "number" anything else (a ratio, a
# count of days, money). Every float fact in a built-in pack says which.
FACT_UNITS = ("fraction", "percent", "bp", "number")
REOPEN_CHANGES = ("relative", "absolute", "any")


class PackError(ValueError):
    """A pack failed validation. ``problems`` lists every issue found."""

    def __init__(self, pack: str, problems: list[str]) -> None:
        self.pack = pack
        self.problems = problems
        joined = "\n  - ".join(problems)
        super().__init__(f"pack {pack!r} is invalid:\n  - {joined}")


class FactTypeError(TypeError):
    """A fact arrived with a type its check did not declare (a tool bug)."""


def _is_number(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


@dataclass(frozen=True)
class Source:
    key: str
    title: str
    year: int
    kind: str
    authors: tuple[str, ...] = ()
    venue: str = ""
    url: str = ""


@dataclass(frozen=True)
class Fact:
    name: str
    type: str
    description: str
    source: str = "tool"
    unit: str | None = None
    """For a number: how it is written (``FACT_UNITS``). None when the pack does not say."""


@dataclass(frozen=True)
class ReopenRule:
    fact: str
    change: str
    threshold: float = 0.0

    def fires(self, old: Mapping[str, object], new: Mapping[str, object]) -> bool:
        before, after = old.get(self.fact), new.get(self.fact)
        if _missing(after):
            return False  # cannot tell yet; the evidence goes stale instead
        if _missing(before):
            return True  # a fact we lacked is now known
        if self.change == "any":
            return before != after
        if not (_is_number(before) and _is_number(after)):
            raise FactTypeError(
                f"reopen rule on {self.fact!r} needs numbers, got {before!r} and {after!r}"
            )
        assert isinstance(before, (int, float))
        assert isinstance(after, (int, float))
        delta = abs(float(after) - float(before))
        if self.change == "absolute":
            return delta >= self.threshold
        if before == 0:
            return delta > 0
        return delta / abs(float(before)) >= self.threshold


@dataclass(frozen=True)
class Fixture:
    name: str
    expect: Outcome
    facts: Mapping[str, object]


@dataclass(frozen=True)
class Check:
    """One check in the roadmap policy format."""

    id: str
    title: str
    version: str
    severity: str
    kind: str
    hypothesis_kind: HypothesisKind
    pack_id: str
    applies_when: str
    target_tags: tuple[str, ...]
    context_needed: tuple[Fact, ...]
    investigate: tuple[str, ...]
    calcs: tuple[str, ...]
    trigger: Expression
    trigger_text: str
    finding_pattern: str
    question_pattern: str
    why_it_matters: str
    resolving_evidence: str
    reopen: tuple[ReopenRule, ...]
    knowledge: tuple[str, ...]
    sources: tuple[str, ...]
    fixtures: tuple[Fixture, ...]
    trigger_basis: str = ""
    """Where the trigger's thresholds come from: cites [@key] sources, or starts with
    "Design choice:" and gives the reasoning. Empty when the check does not say yet."""

    @property
    def basis_citations(self) -> frozenset[str]:
        """Source keys the trigger's basis cites."""
        return frozenset(CITATION.findall(self.trigger_basis))

    @property
    def categories(self) -> list[QuestionCategory]:
        """Labels a question from this check carries."""
        return [KIND_CATEGORY[self.kind]]

    def evaluate(self, facts: Mapping[str, object]) -> CheckResult:
        """Evaluate the trigger (packs/base.py ``Check`` protocol)."""
        r = self.evaluate_trigger(facts)
        return CheckResult(
            check_id=self.id,
            check_version=self.version,
            outcome=r.outcome,
            missing_facts=list(r.missing),
        )

    def evaluate_trigger(self, facts: Mapping[str, object]) -> TriggerResult:
        return evaluate_trigger(self.trigger, facts)

    def should_reopen(self, old: Mapping[str, object], new: Mapping[str, object]) -> bool:
        """True when a reopen rule says the change is material, or the outcome flipped.

        The outcome test catches moves smaller than a rule's threshold that still
        cross the trigger boundary (triggered to clear or back).
        """
        if any(rule.fires(old, new) for rule in self.reopen):
            return True
        before = self.evaluate_trigger(old).outcome
        after = self.evaluate_trigger(new).outcome
        unknown = Outcome.INSUFFICIENT_CONTEXT
        return before is not unknown and after is not unknown and before is not after

    def missing_facts(self, facts: Mapping[str, object], source: str) -> tuple[str, ...]:
        """Declared facts from ``source`` ("tool" or "user") not yet known."""
        return tuple(
            f.name
            for f in self.context_needed
            if f.source == source and _missing(facts.get(f.name))
        )

    def render_finding(self, facts: Mapping[str, object]) -> str:
        """What the tools established, stated as a finding (not a question)."""
        return _fill(self.finding_pattern, facts)

    def render_question(self, facts: Mapping[str, object]) -> str:
        """The judgement left for the user."""
        return _fill(self.question_pattern, facts)


#: Shown for a placeholder whose fact is missing, for example when a check
#: fired on one side of an ``or`` and the other side's fact was never measured.
NOT_MEASURED = "not measured"


def _fill(pattern: str, facts: Mapping[str, object]) -> str:
    def sub(m: re.Match[str]) -> str:
        v = facts.get(m.group(1))
        if _missing(v):
            return NOT_MEASURED
        if isinstance(v, bool):
            return "yes" if v else "no"
        return str(v)

    return PLACEHOLDER.sub(sub, pattern)


@dataclass(frozen=True)
class ExamFamily:
    id: str
    judgement: str
    setup: str
    randomized: tuple[str, ...]
    correct_answer: str
    answer_check: str
    planted_flaw: bool = False


@dataclass(frozen=True)
class ExamSpec:
    pass_threshold: float
    items_per_run: int
    families: tuple[ExamFamily, ...]


@dataclass(frozen=True)
class Claim:
    """One knowledge bullet (with its wrapped lines) and the source keys it cites."""

    text: str
    keys: tuple[str, ...]


@dataclass(frozen=True)
class KnowledgeNote:
    """One knowledge file: ``knowledge/<name>.md``."""

    name: str
    title: str
    text: str
    citations: frozenset[str]
    claims: tuple[Claim, ...] = ()

    def record(self) -> KnowledgeRecord:
        return KnowledgeRecord(
            path=f"knowledge/{self.name}.md",
            text=self.text,
            citation_keys=sorted(self.citations),
        )


@dataclass(frozen=True)
class Pack:
    id: str
    name: str
    version: str
    domain_number: int
    wave: int
    summary: str
    check_prefix: str
    depends_on: tuple[str, ...]
    path: Path
    sources: Mapping[str, Source]
    knowledge_notes: tuple[KnowledgeNote, ...]
    check_list: tuple[Check, ...]
    exam_spec: ExamSpec
    _by_id: dict[str, Check] = field(default_factory=dict, repr=False)

    @property
    def ref(self) -> str:
        """The provenance reference used on questions: ``pack_id@version``."""
        return pack_ref(self.id, self.version)

    @property
    def domain(self) -> Domain:
        return DOMAIN_BY_NUMBER[self.domain_number]

    def checks(self) -> tuple[Check, ...]:
        return self.check_list

    def knowledge(self) -> list[KnowledgeRecord]:
        return [n.record() for n in self.knowledge_notes]

    def exam(self) -> PackExam | None:
        """The pack's exam, or ``None`` while a family in ``exam_spec`` has no generator.

        Answer keys run through the in-process runner; use
        :func:`questionme.exams.build_exam` to pass a different one.
        """
        from questionme.exams.framework import build_exam

        return build_exam(self)

    def check(self, check_id: str) -> Check:
        if not self._by_id:
            self._by_id.update({c.id: c for c in self.check_list})
        return self._by_id[check_id]


def _missing(v: object) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def _str(d: Mapping[str, Any], key: str, where: str, problems: list[str]) -> str:
    v = d.get(key)
    if not isinstance(v, str) or not v.strip():
        problems.append(f"{where}: '{key}' must be a non-empty string")
        return ""
    return v.strip()


def _strs(d: Mapping[str, Any], key: str, where: str, problems: list[str]) -> tuple[str, ...]:
    v = d.get(key, [])
    if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
        problems.append(f"{where}: '{key}' must be a list of non-empty strings")
        return ()
    return tuple(x.strip() for x in v)


def _read_toml(path: Path, problems: list[str]) -> dict[str, Any]:
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except FileNotFoundError:
        problems.append(f"{path.name}: missing")
    except tomllib.TOMLDecodeError as exc:
        problems.append(f"{path.name}: {exc}")
    return {}


def _load_sources(path: Path, problems: list[str]) -> dict[str, Source]:
    data = _read_toml(path, problems)
    out: dict[str, Source] = {}
    for i, raw in enumerate(data.get("source", [])):
        where = f"sources.toml source[{i}]"
        key = _str(raw, "key", where, problems)
        if key and not SOURCE_KEY.match(key):
            problems.append(f"{where}: key {key!r} must be lowercase-kebab")
        if key in out:
            problems.append(f"{where}: duplicate key {key!r}")
        title = _str(raw, "title", where, problems)
        kind = _str(raw, "kind", where, problems)
        if kind and kind not in SOURCE_KINDS:
            problems.append(f"{where}: kind {kind!r} not in {SOURCE_KINDS}")
        year = raw.get("year")
        if not isinstance(year, int) or not 1700 <= year <= 2100:
            problems.append(f"{where}: 'year' must be a 4-digit int")
            year = 0
        url = raw.get("url", "")
        if url and not str(url).startswith("https://"):
            problems.append(f"{where}: url must be https")
        venue = raw.get("venue", "")
        if not url and not venue:
            problems.append(f"{where}: give a url or a venue so the source can be found")
        authors = _strs(raw, "authors", where, problems) if "authors" in raw else ()
        if kind in ("paper", "book") and not authors:
            problems.append(f"{where}: papers and books need authors")
        out[key] = Source(key, title, year, kind, authors, str(venue), str(url))
    if not out:
        problems.append("sources.toml: no sources")
    return out


def _load_knowledge(folder: Path, problems: list[str]) -> list[KnowledgeNote]:
    docs: list[KnowledgeNote] = []
    files = sorted(folder.glob("*.md")) if folder.is_dir() else []
    if not files:
        problems.append("knowledge/: no markdown files")
    for f in files:
        text = f.read_text(encoding="utf-8")
        lines = text.splitlines()
        title = lines[0].lstrip("# ").strip() if lines and lines[0].startswith("# ") else ""
        if not title:
            problems.append(f"knowledge/{f.name}: first line must be '# Title'")
        cites: set[str] = set()
        claims: list[Claim] = []
        # Every bullet is a claim and must carry its own citation, possibly
        # on a wrapped continuation line. Prose outside bullets may cite too.
        for bullet in _bullets(lines[1:]):
            found = CITATION.findall(bullet)
            if not found:
                problems.append(f"knowledge/{f.name}: uncited claim: {bullet[:80]!r}")
            cites.update(found)
            claims.append(Claim(bullet, tuple(dict.fromkeys(found))))
        for line in lines[1:]:
            if not BULLET.match(line.strip()) and not line.startswith("  "):
                cites.update(CITATION.findall(line))
        docs.append(KnowledgeNote(f.stem, title, text, frozenset(cites), tuple(claims)))
    return docs


def _bullets(lines: list[str]) -> list[str]:
    """Join each '- ' bullet with its indented continuation lines."""
    out: list[str] = []
    current: list[str] | None = None
    for line in lines:
        stripped = line.strip()
        if BULLET.match(stripped):
            if current:
                out.append(" ".join(current))
            current = [stripped]
        elif current is not None and stripped and line.startswith("  "):
            current.append(stripped)
        else:
            if current:
                out.append(" ".join(current))
            current = None
    if current:
        out.append(" ".join(current))
    return out


def _load_check(
    path: Path, pack_id: str, prefix: str, knowledge: set[str], problems: list[str]
) -> Check | None:
    before = len(problems)
    raw = _read_toml(path, problems)
    where = f"checks/{path.name}"
    if not raw:
        if len(problems) == before:
            problems.append(f"{where}: empty check file")
        return None
    cid = _str(raw, "id", where, problems)
    if cid and path.stem != cid:
        problems.append(f"{where}: file name must equal id {cid!r}")
    if cid and not cid.startswith(prefix + "-"):
        problems.append(f"{where}: id must start with {prefix}-")
    version = _str(raw, "version", where, problems)
    if version and not SEMVER.match(version):
        problems.append(f"{where}: version must be semver")
    severity = _str(raw, "severity", where, problems)
    if severity and severity not in SEVERITIES:
        problems.append(f"{where}: severity must be one of {SEVERITIES}")
    kind = _str(raw, "kind", where, problems)
    if kind and kind not in KINDS:
        problems.append(f"{where}: kind must be one of {KINDS}")
    hyp_raw = raw.get("hypothesis_kind", KIND_HYPOTHESIS.get(kind, HypothesisKind.UNKNOWN))
    try:
        hyp_kind = HypothesisKind(hyp_raw)
    except ValueError:
        problems.append(
            f"{where}: hypothesis_kind must be one of {[k.value for k in HypothesisKind]}"
        )
        hyp_kind = HypothesisKind.UNKNOWN

    aw = raw.get("applies_when", {})
    applies = _str(aw, "text", f"{where} applies_when", problems)
    tags = _strs(aw, "target_tags", f"{where} applies_when", problems)
    if not tags:
        problems.append(f"{where}: applies_when.target_tags must not be empty")

    facts: list[Fact] = []
    for i, fr in enumerate(raw.get("context_needed", [])):
        fw = f"{where} context_needed[{i}]"
        name = _str(fr, "fact", fw, problems)
        ftype = _str(fr, "type", fw, problems)
        if ftype and ftype not in FACT_TYPES:
            problems.append(f"{fw}: type must be one of {tuple(FACT_TYPES)}")
        desc = _str(fr, "description", fw, problems)
        fsource = _str(fr, "source", fw, problems)
        if fsource and fsource not in FACT_SOURCES:
            problems.append(f"{fw}: source must be one of {FACT_SOURCES}")
        unit = fr.get("unit")
        if unit is not None and (not isinstance(unit, str) or unit not in FACT_UNITS):
            problems.append(f"{fw}: unit must be one of {FACT_UNITS}")
            unit = None
        elif unit is not None and ftype not in ("int", "float"):
            problems.append(f"{fw}: only a number fact (int or float) has a unit")
            unit = None
        facts.append(Fact(name, ftype, desc, fsource, unit))
    declared = {f.name: f for f in facts}
    if len(declared) != len(facts):
        problems.append(f"{where}: duplicate fact names in context_needed")
    if not facts:
        problems.append(f"{where}: context_needed must list the facts the trigger uses")

    inv = raw.get("investigate", {})
    steps = _strs(inv, "steps", f"{where} investigate", problems)
    if not steps:
        problems.append(f"{where}: investigate.steps must not be empty")
    calcs = _strs(inv, "calcs", f"{where} investigate", problems) if "calcs" in inv else ()

    tr = raw.get("trigger", {})
    expr_src = _str(tr, "expr", f"{where} trigger", problems)
    trigger_text = _str(tr, "text", f"{where} trigger", problems)
    basis = ""
    if "basis" in tr:
        basis = _str(tr, "basis", f"{where} trigger", problems)
        if basis and not CITATION.search(basis) and not basis.startswith(DESIGN_CHOICE):
            problems.append(
                f"{where}: trigger.basis must cite a [@source] for its thresholds or start"
                f" with {DESIGN_CHOICE!r}"
            )
    expr: Expression | None = None
    if expr_src:
        try:
            expr = parse(expr_src)
        except ExpressionError as exc:
            problems.append(f"{where}: {exc}")
    if expr is not None:
        undeclared = expr.names - declared.keys()
        if undeclared:
            problems.append(f"{where}: trigger uses undeclared facts {sorted(undeclared)}")
        unused = declared.keys() - expr.names
        if unused:
            problems.append(f"{where}: context_needed facts not used by trigger {sorted(unused)}")

    fd = raw.get("finding", {})
    finding = _str(fd, "pattern", f"{where} finding", problems)
    if finding.rstrip().endswith("?"):
        problems.append(
            f"{where}: finding.pattern states what tools found; it must not be a question"
        )
    for ph in PLACEHOLDER.findall(finding):
        if ph not in declared:
            problems.append(f"{where}: finding placeholder {{{ph}}} is not a declared fact")

    q = raw.get("question", {})
    pattern = _str(q, "pattern", f"{where} question", problems)
    why = _str(q, "why_it_matters", f"{where} question", problems)
    if pattern and not pattern.rstrip().endswith("?"):
        problems.append(f"{where}: question.pattern must be a question ending in '?'")
    for ph in PLACEHOLDER.findall(pattern):
        if ph not in declared:
            problems.append(f"{where}: question placeholder {{{ph}}} is not a declared fact")

    resolving = _str(
        raw.get("resolving_evidence", {}), "text", f"{where} resolving_evidence", problems
    )

    reopen: list[ReopenRule] = []
    for i, rr in enumerate(raw.get("reopen", [])):
        rw = f"{where} reopen[{i}]"
        fact = _str(rr, "fact", rw, problems)
        change = _str(rr, "change", rw, problems)
        if fact and fact not in declared:
            problems.append(f"{rw}: fact {fact!r} is not declared")
        if change and change not in REOPEN_CHANGES:
            problems.append(f"{rw}: change must be one of {REOPEN_CHANGES}")
        thr = rr.get("threshold", 0.0)
        if change in ("relative", "absolute"):
            if not isinstance(thr, (int, float)) or isinstance(thr, bool) or thr <= 0:
                problems.append(f"{rw}: threshold must be a positive number")
                thr = 0.0
            elif fact in declared and declared[fact].type not in ("int", "float"):
                problems.append(f"{rw}: {change} change needs a numeric fact")
        reopen.append(ReopenRule(fact, change, float(thr)))
    if not reopen:
        problems.append(f"{where}: needs at least one reopen rule")

    kn = _strs(raw, "knowledge", where, problems)
    for k in kn:
        if k not in knowledge:
            problems.append(f"{where}: knowledge doc {k!r} not found in knowledge/")
    if not kn:
        problems.append(f"{where}: must reference at least one knowledge doc")
    srcs = _strs(raw, "sources", where, problems)
    if not srcs:
        problems.append(f"{where}: must cite at least one source")

    fixtures: list[Fixture] = []
    for i, fx in enumerate(raw.get("fixtures", [])):
        xw = f"{where} fixtures[{i}]"
        name = _str(fx, "name", xw, problems)
        exp = _str(fx, "expect", xw, problems)
        try:
            outcome = Outcome(exp)
        except ValueError:
            problems.append(f"{xw}: expect must be one of {[o.value for o in Outcome]}")
            continue
        ffacts = fx.get("facts", {})
        if not isinstance(ffacts, dict):
            problems.append(f"{xw}: facts must be a table")
            continue
        for fname, fval in ffacts.items():
            if fname not in declared:
                problems.append(f"{xw}: fact {fname!r} is not declared")
            elif declared[fname].type in FACT_TYPES:
                ok = FACT_TYPES[declared[fname].type]
                if (isinstance(fval, bool) and bool not in ok) or not isinstance(fval, ok):
                    problems.append(f"{xw}: fact {fname!r} should be {declared[fname].type}")
        fixtures.append(Fixture(name, outcome, ffacts))
    have = {f.expect for f in fixtures}
    for need in Outcome:
        if need not in have:
            problems.append(f"{where}: needs a fixture expecting {need.value!r}")

    if len(problems) > before or expr is None:
        return None
    return Check(
        id=cid,
        title=_str(raw, "title", where, problems),
        version=version,
        severity=severity,
        kind=kind,
        hypothesis_kind=hyp_kind,
        pack_id=pack_id,
        applies_when=applies,
        target_tags=tags,
        context_needed=tuple(facts),
        investigate=steps,
        calcs=calcs,
        trigger=expr,
        trigger_text=trigger_text,
        finding_pattern=finding,
        question_pattern=pattern,
        why_it_matters=why,
        resolving_evidence=resolving,
        reopen=tuple(reopen),
        knowledge=kn,
        sources=srcs,
        fixtures=tuple(fixtures),
        trigger_basis=basis,
    )


def _load_exam(path: Path, problems: list[str]) -> ExamSpec:
    raw = _read_toml(path, problems)
    thr = raw.get("pass_threshold")
    if not isinstance(thr, float) or not 0.5 <= thr <= 1.0:
        problems.append("exam/spec.toml: pass_threshold must be a float in [0.5, 1.0]")
        thr = 1.0
    n = raw.get("items_per_run")
    if not isinstance(n, int) or isinstance(n, bool) or n < 5:
        problems.append("exam/spec.toml: items_per_run must be an int >= 5")
        n = 5
    fams: list[ExamFamily] = []
    seen: set[str] = set()
    for i, fr in enumerate(raw.get("family", [])):
        w = f"exam/spec.toml family[{i}]"
        fid = _str(fr, "id", w, problems)
        if fid in seen:
            problems.append(f"{w}: duplicate id {fid!r}")
        seen.add(fid)
        pf = fr.get("planted_flaw", False)
        if not isinstance(pf, bool):
            problems.append(f"{w}: planted_flaw must be true/false")
            pf = False
        fams.append(
            ExamFamily(
                id=fid,
                judgement=_str(fr, "judgement", w, problems),
                setup=_str(fr, "setup", w, problems),
                randomized=_strs(fr, "randomized", w, problems),
                correct_answer=_str(fr, "correct_answer", w, problems),
                answer_check=_str(fr, "answer_check", w, problems),
                planted_flaw=pf,
            )
        )
    if len(fams) < 3:
        problems.append("exam/spec.toml: needs at least 3 item families")
    return ExamSpec(float(thr), int(n), tuple(fams))


def load_pack(path: Path | str, known_sources: Mapping[str, Source] | None = None) -> Pack:
    """Load one pack folder. Raises PackError listing every problem found.

    ``known_sources`` holds sources from packs this one depends on, so a
    check may cite a source its dependency already lists.
    """
    root = Path(path)
    problems: list[str] = []
    manifest = _read_toml(root / "pack.toml", problems)
    pid = _str(manifest, "id", "pack.toml", problems)
    if pid and not PACK_ID.match(pid):
        problems.append("pack.toml: id must be snake_case")
    if pid and root.name != pid:
        problems.append(f"pack.toml: folder name {root.name!r} must equal id {pid!r}")
    version = _str(manifest, "version", "pack.toml", problems)
    if version and not SEMVER.match(version):
        problems.append("pack.toml: version must be semver (x.y.z)")
    domain = manifest.get("domain")
    if not isinstance(domain, int) or isinstance(domain, bool) or domain not in DOMAIN_BY_NUMBER:
        problems.append(
            f"pack.toml: domain must be a roadmap domain number {sorted(DOMAIN_BY_NUMBER)}"
        )
        domain = -1
    wave = manifest.get("wave")
    if wave not in (1, 2, 3):
        problems.append("pack.toml: wave must be 1, 2 or 3")
        wave = 0
    name = _str(manifest, "name", "pack.toml", problems)
    summary = _str(manifest, "summary", "pack.toml", problems)
    prefix = _str(manifest, "check_prefix", "pack.toml", problems)
    depends = (
        _strs(manifest, "depends_on", "pack.toml", problems) if "depends_on" in manifest else ()
    )

    sources = _load_sources(root / "sources.toml", problems)
    docs = _load_knowledge(root / "knowledge", problems)
    all_sources: dict[str, Source] = dict(known_sources or {})
    all_sources.update(sources)
    for d in docs:
        for key in sorted(d.citations - all_sources.keys()):
            problems.append(f"knowledge/{d.name}.md: cites unknown source [@{key}]")

    checks: list[Check] = []
    check_files = sorted((root / "checks").glob("*.toml"))
    if not check_files:
        problems.append("checks/: no checks")
    for cf in check_files:
        c = _load_check(cf, pid, prefix, {d.name for d in docs}, problems)
        if c is None:
            continue
        for key in c.sources:
            if key not in all_sources:
                problems.append(f"checks/{cf.name}: cites unknown source {key!r}")
        for key in sorted(c.basis_citations - all_sources.keys()):
            problems.append(f"checks/{cf.name}: trigger.basis cites unknown source [@{key}]")
        checks.append(c)
    exam = _load_exam(root / "exam" / "spec.toml", problems)

    cited: set[str] = set()
    for d in docs:
        cited |= d.citations
    for c in checks:
        cited |= set(c.sources) | c.basis_citations
    for key in sorted(sources.keys() - cited):
        problems.append(f"sources.toml: source {key!r} is never cited")

    if problems:
        raise PackError(pid or root.name, problems)
    return Pack(
        id=pid,
        name=name,
        version=version,
        domain_number=int(domain),
        wave=int(wave),
        summary=summary,
        check_prefix=prefix,
        depends_on=depends,
        path=root,
        sources=sources,
        knowledge_notes=tuple(docs),
        check_list=tuple(checks),
        exam_spec=exam,
    )


CORROBORATION_MINIMUM = 2
"""Independent sources each knowledge claim should cite, so a claim rests on agreement."""


def _author_key(name: str) -> str:
    """An author name folded so spelling variants match.

    Accents, case, dots and middle initials are ignored, so "Robert F. Engle",
    "Robert Engle" and "robert engle" are one author.
    """
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    parts = ascii_name.lower().replace(".", " ").split()
    words = [w for w in parts if len(w) > 1]
    return " ".join(words or parts)


def independent_sources(keys: Iterable[str], sources: Mapping[str, Source]) -> int:
    """How many independent sources ``keys`` name.

    Sources that share an author count once, including through a chain (A shares an
    author with B, B with C): one research group's papers do not corroborate each other.
    Sources without authors, such as a rule and a regulator's guidance on it, count
    separately. Unknown keys are ignored.
    """
    groups: list[set[str]] = []
    for key in dict.fromkeys(keys):
        src = sources.get(key)
        if src is None:
            continue
        names = {_author_key(a) for a in src.authors} or {f"key:{key}"}
        for g in [g for g in groups if g & names]:
            groups.remove(g)
            names |= g
        groups.append(names)
    return len(groups)


def under_corroborated(
    packs: Iterable[Pack], minimum: int = CORROBORATION_MINIMUM
) -> list[tuple[str, str, str]]:
    """Knowledge claims citing fewer than ``minimum`` independent sources.

    Returns ``(pack_id, "knowledge/<name>.md", claim text)``. Sources of every given
    pack are pooled, so a claim may cite a pack it depends on; pass the dependencies too.
    """
    packs = list(packs)
    pooled: dict[str, Source] = {}
    for p in packs:
        pooled.update(p.sources)
    out: list[tuple[str, str, str]] = []
    for p in packs:
        for note in p.knowledge_notes:
            for claim in note.claims:
                if independent_sources(claim.keys, pooled) < minimum:
                    out.append((p.id, f"knowledge/{note.name}.md", claim.text))
    return out


def builtin_pack_dirs() -> list[Path]:
    """Folders of the packs shipped inside the package."""
    base = Path(str(resources.files("questionme.packs")))
    return sorted(p for p in base.iterdir() if (p / "pack.toml").is_file())


def load_packs(dirs: Iterable[Path | str] | None = None) -> list[Pack]:
    """Load packs in dependency order and check cross-pack rules.

    Check ids must be unique across all packs, and a pack may only depend on
    packs that are present.
    """
    paths = [Path(d) for d in (dirs if dirs is not None else builtin_pack_dirs())]
    manifests: dict[str, tuple[Path, tuple[str, ...]]] = {}
    for p in paths:
        problems: list[str] = []
        m = _read_toml(p / "pack.toml", problems)
        pid = _str(m, "id", "pack.toml", problems) if m else ""
        deps = _strs(m, "depends_on", "pack.toml", problems) if "depends_on" in m else ()
        if problems:
            raise PackError(pid or p.name, [f"{p}: {msg}" for msg in problems])
        if pid in manifests:
            raise PackError(pid, [f"pack id {pid!r} declared by both {manifests[pid][0]} and {p}"])
        manifests[pid] = (p, deps)
    order: list[str] = []
    visiting: set[str] = set()

    def visit(pid: str) -> None:
        if pid in order:
            return
        if pid in visiting:
            raise PackError(pid, [f"dependency cycle through {pid!r}"])
        if pid not in manifests:
            raise PackError(pid, [f"missing dependency {pid!r}"])
        visiting.add(pid)
        for dep in manifests[pid][1]:
            visit(dep)
        visiting.discard(pid)
        order.append(pid)

    for pid in sorted(manifests):
        visit(pid)

    loaded: dict[str, Pack] = {}
    for pid in order:
        path, deps = manifests[pid]
        known: dict[str, Source] = {}
        stack = list(deps)
        while stack:
            d = stack.pop()
            known.update(loaded[d].sources)
            stack.extend(loaded[d].depends_on)
        loaded[pid] = load_pack(path, known)

    seen: dict[str, str] = {}
    dupes: list[str] = []
    for pack in loaded.values():
        for c in pack.checks():
            if c.id in seen:
                dupes.append(f"check id {c.id} in both {seen[c.id]} and {pack.id}")
            seen[c.id] = pack.id
    if dupes:
        raise PackError("*", dupes)
    return [loaded[p] for p in order]


@functools.cache
def _builtin_check_titles() -> dict[str, str]:
    return {c.id: c.title for p in load_packs() for c in p.check_list}


def check_title(check_id: str) -> str | None:
    """The title of a built-in pack check (``FIN-BT-001`` -> what it looks for), loaded once
    per process; ``None`` for a check in a private pack or if the packs cannot be read."""
    try:
        return _builtin_check_titles().get(check_id)
    except Exception:  # a display never fails over a title
        return None
