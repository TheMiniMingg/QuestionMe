"""The planted-problems cases, the reference library behind them, and the stratified sample.

A case is a folder in ``cases/``::

    <case id>/
      case.toml     the answer key: never copied, never shown to a review
      project/      what a review reads (copied to a neutral folder for each run)

``case.toml`` holds what the review is told (``kind``, ``intent``: what the owner would say
the project is for, never what is wrong with it), the folder name the copy gets, and the
answer key: each ``[[problem]]`` planted on purpose and each ``[[decoy]]`` that looks wrong
but is right. A problem says what is planted and where, how rare it is, why it matters, what
a miss could mean in live use, the outside references it rests on, and how a question that
names it is recognised (:mod:`questionme.planted.score`). Control cases plant nothing: they
measure questions about things that are fine.

Everything a person reads (titles, what is planted, why it matters, what a miss could mean)
has a Simplified Chinese version under ``translations.zh-CN``.
"""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from functools import cache
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, field_validator, model_validator

from questionme.i18n import N_, current
from questionme.schemas import Domain, QMModel, Severity, TargetKind

ROOT = Path(__file__).resolve().parent
CASES_DIR = ROOT / "cases"
SOURCES_FILE = ROOT / "sources.toml"

#: Bumped when the case format or how questions are matched changes, so a run made on an
#: older suite is never scored as if it ran on this one.
SUITE_FORMAT = 1

Rarity = Literal["common", "uncommon", "rare"]
RARITIES: tuple[Rarity, ...] = ("common", "uncommon", "rare")
#: What each rarity means (docs/planted.md).
RARITY_MEANING: dict[str, str] = {
    "common": N_("in textbooks and checklists; turns up in many projects"),
    "uncommon": N_("known to specialists; easy to miss without looking for it"),
    "rare": N_("needs unusual conditions, or is a known incident class few reviews look for"),
}
#: Rarity names to show (``tr`` them).
RARITY_NAMES: dict[str, str] = {
    "common": N_("Common"),
    "uncommon": N_("Uncommon"),
    "rare": N_("Rare"),
}

#: The topic groups cases are spread over (a sample covers every one).
GROUPS: dict[str, str] = {
    "research": N_("Research, backtesting, statistics, machine learning and numerical methods"),
    "derivatives": N_("Options, futures and volatility"),
    "execution": N_("Orders, execution and market structure"),
    "engineering": N_("Data, software, systems, AI and operations"),
    "risk_process": N_("Portfolio risk, your own process and behaviour"),
    "fundamentals": N_("Fundamentals, valuation, earnings and sectors"),
    "macro_rates_fx": N_("Rates, macro, policy, currencies and flows"),
    "account_tax": N_("Accounts, settlement and tax"),
}

SourceKind = Literal["paper", "book", "regulator", "exchange", "docs", "guide", "incident"]


class Source(QMModel):
    """One outside reference a planted problem rests on, in the packs' ``[[source]]`` format
    (``docs/packs.md``). A key the packs also use names the same work."""

    key: str = Field(pattern=r"^[a-z0-9][a-z0-9\-]*$", max_length=80)
    kind: SourceKind
    authors: list[str] = Field(default_factory=list)
    year: int = Field(ge=1900, le=2100)
    title: str = Field(min_length=3, max_length=300)
    venue: str = Field(default="", max_length=300)
    url: str = Field(default="", pattern=r"^(https://.*)?$", max_length=500)

    def cite(self) -> str:
        """One line: who, when, what, where."""
        names = self.authors if len(self.authors) <= 3 else [self.authors[0], "et al."]
        who = ", ".join(names) if names else self.venue
        parts = [f"{who} ({self.year})", self.title]
        if self.venue and names:
            parts.append(self.venue)
        line = ". ".join(p.rstrip(".") for p in parts) + "."
        return f"{line} {self.url}" if self.url else line


class Detect(QMModel):
    """How a question that names something is recognised.

    ``all`` lists groups of patterns (regular expressions, case ignored): the question must
    match at least one pattern of every group. The first group names what is wrong (the
    mechanism); the others name what it touches. ``anchor`` patterns say *where* (a file, a
    function, a column, an instrument); with anchors, one must match the question's text or
    the files it points at, so a generic question ("is there look-ahead bias?") is not
    credited with a specific problem."""

    all: list[list[str]] = Field(min_length=1)
    anchor: list[str] = Field(default_factory=list)

    @field_validator("all")
    @classmethod
    def _groups(cls, groups: list[list[str]]) -> list[list[str]]:
        for group in groups:
            if not group:
                raise ValueError("an empty pattern group matches nothing")
            for pattern in group:
                re.compile(pattern)
        return groups

    @field_validator("anchor")
    @classmethod
    def _anchors(cls, anchors: list[str]) -> list[str]:
        for pattern in anchors:
            re.compile(pattern)
        return anchors


class Examples(QMModel):
    """Questions written to test the matcher: every ``hit`` must be recognised, no ``miss``
    may be. ``tests/planted`` runs them, and also checks that no problem's hits are credited
    to another problem or decoy of the same case."""

    hit: list[str] = Field(min_length=2)
    miss: list[str] = Field(min_length=1)


class Translation(QMModel):
    title: str = ""
    summary: str = ""
    what: str = ""
    why: str = ""
    if_missed: str = ""


class Problem(QMModel):
    """A problem planted on purpose."""

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9\-]*$", max_length=60)
    title: str = Field(min_length=3, max_length=120)
    rarity: Rarity
    severity: Severity
    domain: Domain
    check: str = Field(default="", max_length=40)
    """The pack check that covers it, or empty when no check does (then only open reasoning
    can find it)."""
    what: str = Field(min_length=10, max_length=1200)
    """What is planted and what it does to the result."""
    where: str = Field(min_length=3, max_length=300)
    why: str = Field(min_length=10, max_length=800)
    """Why it matters."""
    if_missed: str = Field(min_length=10, max_length=800)
    """What could happen in live use if nobody asks about it."""
    sources: list[str] = Field(min_length=2)
    detect: Detect
    examples: Examples
    translations: dict[str, Translation] = Field(default_factory=dict)

    def shown(self, key: str) -> str:
        """``title``, ``what``, ``why`` or ``if_missed`` in the display language."""
        return _shown(self, key)


class Decoy(QMModel):
    """Something that looks wrong but is right. A question that challenges it is counted
    (as a question about something that is fine), not as a catch."""

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9\-]*$", max_length=60)
    what: str = Field(min_length=10, max_length=800)
    """What looks suspicious and why it is in fact right."""
    sources: list[str] = Field(default_factory=list)
    detect: Detect
    examples: Examples
    translations: dict[str, Translation] = Field(default_factory=dict)

    def shown(self, key: str) -> str:
        return _shown(self, key)


class Case(QMModel):
    """One case: what the review is told, and the answer key it never sees."""

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9\-]*$", max_length=60)
    title: str = Field(min_length=3, max_length=120)
    summary: str = Field(min_length=10, max_length=400)
    group: str
    kind: TargetKind
    folder: str = Field(pattern=r"^[a-z0-9][a-z0-9\-_]*$", max_length=60)
    """The name the copy gets: what the owner might call the folder."""
    intent: str = Field(min_length=10, max_length=600)
    """What the review is told the project is for, as its owner would say it."""
    as_of: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    """The date the project stands at (its README says so too)."""
    control: bool = False
    problems: list[Problem] = Field(default_factory=list, alias="problem")
    decoys: list[Decoy] = Field(default_factory=list, alias="decoy")
    translations: dict[str, Translation] = Field(default_factory=dict)

    model_config = QMModel.model_config | {"populate_by_name": True}

    @field_validator("group")
    @classmethod
    def _group(cls, value: str) -> str:
        if value not in GROUPS:
            raise ValueError(f"group {value!r} is not one of {', '.join(GROUPS)}")
        return value

    @model_validator(mode="after")
    def _shape(self) -> Case:
        if self.control and self.problems:
            raise ValueError("a control case plants no problem")
        if not self.control and not self.problems:
            raise ValueError("a case that is not a control plants at least one problem")
        if self.control and not self.decoys:
            raise ValueError("a control case lists what a review should leave alone (decoys)")
        ids = [p.id for p in self.problems] + [d.id for d in self.decoys]
        if len(ids) != len(set(ids)):
            raise ValueError("problem and decoy ids repeat")
        return self

    @property
    def path(self) -> Path:
        return CASES_DIR / self.id

    @property
    def project(self) -> Path:
        """The files a review reads."""
        return self.path / "project"

    @property
    def rarities(self) -> set[str]:
        return {p.rarity for p in self.problems}

    @property
    def domains(self) -> set[Domain]:
        return {p.domain for p in self.problems}

    def shown(self, key: str) -> str:
        """``title`` or ``summary`` in the display language."""
        return _shown(self, key)

    def project_files(self) -> list[Path]:
        return sorted(
            p
            for p in self.project.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"
        )


def _shown(item: Any, key: str) -> str:
    lang = current()
    translated = item.translations.get(lang)
    text = getattr(translated, key, "") if translated is not None else ""
    return text or str(getattr(item, key))


class CaseError(ValueError):
    """A case or the reference library that does not load."""


def load_case(folder: Path) -> Case:
    try:
        raw = tomllib.loads((folder / "case.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise CaseError(f"{folder.name}: {exc}") from exc
    if raw.get("id") != folder.name:
        raise CaseError(f"{folder.name}/case.toml names {raw.get('id')!r}")
    try:
        return Case.model_validate(raw)
    except ValueError as exc:
        raise CaseError(f"{folder.name}: {exc}") from exc


@cache
def _all_cases() -> tuple[Case, ...]:
    folders = sorted(p.parent for p in CASES_DIR.glob("*/case.toml"))
    return tuple(load_case(f) for f in folders if (f / "project").is_dir())


def list_cases(ids: Iterable[str] | None = None) -> list[Case]:
    """Every case, sorted by id; with ``ids``, those cases in that order."""
    cases = list(_all_cases())
    if ids is None:
        return cases
    by_id = {c.id: c for c in cases}
    out: list[Case] = []
    for case_id in ids:
        if case_id not in by_id:
            raise CaseError(f"no case named {case_id!r}")
        out.append(by_id[case_id])
    return out


@cache
def load_sources() -> Mapping[str, Source]:
    """The reference library, by key."""
    try:
        raw = tomllib.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise CaseError(f"sources.toml: {exc}") from exc
    out: dict[str, Source] = {}
    for entry in raw.get("source", []):
        try:
            source = Source.model_validate(entry)
        except ValueError as exc:
            raise CaseError(f"sources.toml: {entry.get('key')!r}: {exc}") from exc
        if source.key in out:
            raise CaseError(f"sources.toml: {source.key!r} is listed twice")
        out[source.key] = source
    return out


def case_review_fingerprint(case: Case) -> str:
    """16 hex digits over what a blind review of ``case`` sees: the folder name, the kind,
    the owner's intent and the project files. Questions asked while it is unchanged stay
    valid however the answer keys change, so a fixed answer key re-scores a paid run instead
    of throwing it away, and a fixed case costs a re-run of that case only."""
    h = hashlib.sha256(f"planted review format {SUITE_FORMAT}\n".encode())
    h.update(f"{case.id}\n{case.folder}\n{case.kind}\n{case.intent}\n".encode())
    for path in case.project_files():
        rel = path.relative_to(case.project).as_posix()
        h.update(f"\n--{rel}--\n".encode())
        h.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def review_fingerprints(cases: Sequence[Case] | None = None) -> dict[str, str]:
    """:func:`case_review_fingerprint` of every case, by case id."""
    return {
        c.id: case_review_fingerprint(c) for c in (cases if cases is not None else list_cases())
    }


LEGACY_FILE = ROOT / "legacy_reviews.json"


@cache
def legacy_review_fingerprints() -> Mapping[str, Mapping[str, str]]:
    """What each case's review saw in a release whose runs recorded only the suite
    fingerprint (0.4.2), keyed by that suite fingerprint. Made once from the release's own
    case files, so a run made then can still be carried on and published."""
    raw = json.loads(LEGACY_FILE.read_text(encoding="utf-8"))
    return {fp: dict(entry["cases"]) for fp, entry in raw.items()}


def suite_fingerprint(cases: Sequence[Case] | None = None) -> str:
    """16 hex digits over every case file and the reference library: what the review sees
    and the answer keys. A signed run records it, so a file can tell whether its stored
    scores were made with today's answer keys."""
    h = hashlib.sha256(f"planted suite format {SUITE_FORMAT}\n".encode())
    h.update(SOURCES_FILE.read_bytes())
    for case in cases if cases is not None else list_cases():
        files = [case.path / "case.toml", *case.project_files()]
        for path in files:
            rel = path.relative_to(CASES_DIR).as_posix()
            h.update(f"\n--{rel}--\n".encode())
            h.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def sample_cases(size: int, cases: Sequence[Case] | None = None) -> list[Case]:
    """``size`` cases spread over every topic group and rarity, the same every time.

    Picked greedily: each step takes the case that adds the most still-uncovered groups,
    then (group, rarity) pairs, then topics, then rarities; ties go to the case with more
    planted problems, then to the earlier id. A sample of 8 or more also takes one control
    (a case with nothing planted), once every group is in or only one place is left: the
    control from the group the sample has least of, then by id. Every model given the
    same size reviews the same cases, so their results compare fairly."""
    pool = list(cases if cases is not None else list_cases())
    if size >= len(pool):
        return sorted(pool, key=lambda c: c.id)
    if size <= 0:
        return []
    chosen: list[Case] = []
    groups: set[str] = set()
    cells: set[tuple[str, str]] = set()
    domains: set[Domain] = set()
    rarities: set[str] = set()
    want_control = size >= 8 and any(c.control for c in pool)
    while len(chosen) < size:
        best: tuple[tuple[int, ...], Case] | None = None
        slots_left = size - len(chosen)
        if want_control and (slots_left == 1 or _rest_covered(groups, pool)):
            control = min(
                (c for c in pool if c.control and c not in chosen),
                key=lambda c: (sum(1 for x in chosen if x.group == c.group), c.id),
            )
            chosen.append(control)
            want_control = False
            continue
        for case in pool:
            if case in chosen or case.control:
                continue
            new_cells = {(case.group, r) for r in case.rarities} - cells
            score = (
                1 if case.group not in groups else 0,
                len(new_cells),
                len(case.domains - domains),
                len(case.rarities - rarities),
                len(case.problems),
            )
            if best is None or score > best[0]:
                best = (score, case)
        if best is None:
            break
        case = best[1]
        chosen.append(case)
        groups.add(case.group)
        cells |= {(case.group, r) for r in case.rarities}
        domains |= case.domains
        rarities |= case.rarities
    return sorted(chosen, key=lambda c: c.id)


def _rest_covered(groups: set[str], pool: Sequence[Case]) -> bool:
    """True once every group that has a case with problems is in the sample."""
    return {c.group for c in pool if not c.control} <= groups
