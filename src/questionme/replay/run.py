"""Running one replay: a review of a past moment, in a store of its own.

:func:`run_replay` takes a :class:`~questionme.replay.cases.ReplayInput` (never the answer
key), wraps every connector in a :class:`~questionme.replay.pointintime.PointInTimeConnector`
for the case's moment, and runs the ordinary review loop against it. Look-ahead is closed off
on every path the review has:

* **Reads.** Only point-in-time connectors are given to the engine; free-data sources, web
  pages and anything else unwrapped are left out.
* **Context.** Context facts known only after the moment are held back and listed in the
  result, not shown.
* **Memory.** The review runs in a new, empty store, so no answer, question or finding from a
  later review can carry over. Only passed exam results are copied in, from ``exams_from``.
* **The moment itself.** The review is told the moment and that later data is unavailable.

What it cannot close off: what the model learned in training, and knowledge written into
packs after the moment. Reports name both (see ``docs/replay.md``).
"""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from pydantic import Field

from questionme.config.paths import data_dir
from questionme.config.priorities import Priority
from questionme.config.settings import ProviderKind
from questionme.connectors._common import make_item
from questionme.connectors.base import (
    Connector,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.models.base import ModelProvider
from questionme.models.client import ModelClient as Gateway
from questionme.packs.base import Pack
from questionme.replay.cases import ContextFact, ReplayInput
from questionme.replay.pointintime import AsOfRule, PointInTimeConnector, Provenance, zone
from questionme.review.engine import EngineConfig, build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.sandbox.base import CalcRegistry, SandboxRunner
from questionme.schemas import (
    Actor,
    ExamResult,
    QMModel,
    ReviewBudget,
    ReviewDepth,
    SourceKind,
    TargetKind,
)
from questionme.store import Store

SCHEME = "replay:"


def replay_notice(moment: datetime) -> str:
    stamp = moment.isoformat().replace("+00:00", "Z")
    return (
        f"This is a replay. Treat {stamp} as now. Data from after that moment is not "
        "available: reads are answered as of then, and later data is refused. Ask what a "
        "careful reviewer would have asked at that moment."
    )


class ContextConnector:
    """Serves the case itself as the review's target: ``replay:<case id>``.

    Listing the target gives the case document (the moment, the decision and the context
    facts known by then) followed by the case's starting reads, which the toolbox routes to
    the point-in-time connectors.
    """

    def __init__(self, case: ReplayInput) -> None:
        self.case = case
        self.root = f"{SCHEME}{case.case_id}"
        self.document = f"{self.root}/case.md"

    @property
    def name(self) -> str:
        return "replay"

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(name=self.name, description="The replayed case: decision and context.")

    def can_read(self, locator: str) -> bool:
        return locator == self.root or locator.startswith(f"{self.root}/")

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        refs = [ItemRef(locator=self.document, title="the case", media_type="text/markdown")]
        refs += [ItemRef(locator=loc) for loc in self.case.starting_reads]
        return refs[:limit]

    async def fetch(self, locator: str) -> FetchedItem:
        if locator not in (self.root, self.document):
            raise ConnectorError(f"no item {locator}")
        return make_item(
            kind=SourceKind.FILE,
            locator=self.document,
            raw=case_document(self.case),
            title=self.case.title,
            as_of=self.case.as_of,
            media_type="text/markdown",
        )


def _fact_line(f: ContextFact) -> str:
    when = f.as_of.isoformat().replace("+00:00", "Z") if f.has_time else f.as_of.date().isoformat()
    return f"- {f.fact} (source: {f.source}; known {when})"


def case_document(case: ReplayInput) -> str:
    lines = [
        f"# {case.title}",
        "",
        replay_notice(case.as_of),
        "",
        f"Target: {case.target_name}",
        "",
        "## Decision under review",
        case.decision,
    ]
    facts = case.visible_context()
    if facts:
        lines += ["", "## Context known at that moment", *(_fact_line(f) for f in facts)]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------------------


@dataclass
class ReplaySetup:
    """What a replay needs besides the case. ``connectors`` are the live (or recorded)
    sources; each is wrapped in the point-in-time rules for the case's moment."""

    provider: ModelProvider
    model: str
    connectors: Sequence[Connector]
    rules: Sequence[AsOfRule]
    packs: Sequence[Pack] = ()
    calc: CalcRegistry | None = None
    sandbox: SandboxRunner | None = None
    require_exams: bool = True
    exams_from: Store | None = None
    """Passed exam results are copied from here (the user's own store), read-only."""
    published_exams: Sequence[ExamResult] = ()
    """Exam runs published with QuestionMe that count, pooled with ``exams_from``'s (the
    caller passes :func:`questionme.exams.published.published_for_review` of the user's
    settings, as reviews do)."""
    depth: ReviewDepth = ReviewDepth.STANDARD
    budget: ReviewBudget | None = None
    max_questions: int | None = None
    gateway: Gateway | None = None
    provider_kind: ProviderKind | None = None
    work_dir: Path | None = None
    """Where the replay's own store and logs go; a new folder under the data folder's
    ``replays/`` by default. Never inside a git repository."""
    keep_store: bool = False
    priorities: Sequence[Priority] = ()
    """The user's priorities (``settings.priorities``), so a replay weighs severity the way
    their real reviews do."""


class ReplayQuestion(QMModel):
    id: str
    text: str
    why_it_matters: str
    severity: str
    domains: list[str] = Field(default_factory=list)
    check_id: str | None = None
    priorities: list[str] = Field(default_factory=list)
    """The user's priorities it touches (its severity is at least theirs)."""


class ServedReadOut(QMModel):
    locator: str
    read: str
    provenance: Provenance
    as_of: datetime | None = None


class RefusalOut(QMModel):
    locator: str
    reason: str
    detail: str = ""
    """What was found (for the report; never shown to the review)."""


class ReplayRun(QMModel):
    """One replay's outcome: the questions shown, and how the past was rebuilt."""

    case_id: str
    as_of: datetime
    status: str
    stop_reason: str | None = None
    error: str | None = None
    questions: list[ReplayQuestion] = Field(default_factory=list)
    reads: list[ServedReadOut] = Field(default_factory=list)
    refused: list[RefusalOut] = Field(default_factory=list)
    held_back_context: list[str] = Field(default_factory=list)
    tool_calls: int = 0
    cost_usd: str = "0"
    model: str = ""
    pack_refs: list[str] = Field(default_factory=list)
    store_dir: str | None = None

    @property
    def rebuilt_reads(self) -> int:
        return sum(1 for r in self.reads if r.provenance is Provenance.REBUILT)


def _copy_exams(source: Store, target: Store, provider: str) -> None:
    # Every run, the failed ones too: the competence gate pools them per topic.
    for result in source.exam_results.find(provider=provider):
        if target.exam_results.get(result.id) is None:
            target.exam_results.add(result)


def _work_dir(setup: ReplaySetup, case_id: str) -> Path:
    if setup.work_dir is not None:
        setup.work_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix=f"{_safe(case_id)}-", dir=setup.work_dir))
    base = data_dir() / "replays"
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=f"{_safe(case_id)}-", dir=base))


def _safe(text: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in text)[:60]


async def run_replay(case: ReplayInput, setup: ReplaySetup) -> ReplayRun:
    """Review ``case`` as of its moment, with only what was knowable then."""
    if not isinstance(case, ReplayInput):  # the answer key must never reach the engine
        raise TypeError("run_replay takes a ReplayInput, not a whole case")
    day_tz = zone(case.day_tz)
    wrapped = [
        PointInTimeConnector(c, case.as_of, setup.rules, day_tz=day_tz) for c in setup.connectors
    ]
    connectors: list[Connector] = [ContextConnector(case), *wrapped]
    folder = _work_dir(setup, case.case_id)
    try:
        with Store.open(folder) as store:
            if setup.exams_from is not None:
                _copy_exams(setup.exams_from, store, setup.provider.name)
            target = resolve_target(
                store,
                f"{SCHEME}{case.case_id}",
                kind=TargetKind.DECISION,
                name=case.target_name,
                declared_intent=case.decision,
            )
            review = create_review(
                store,
                target,
                requested_by=Actor.user(),
                depth=setup.depth,
                angle=replay_notice(case.as_of),
                max_questions=setup.max_questions,
                budget=setup.budget,
            )
            engine = build_engine(
                store,
                review,
                EngineConfig(
                    provider=setup.provider,
                    model=setup.model,
                    connectors=connectors,
                    packs=setup.packs,
                    calc=setup.calc,
                    sandbox=setup.sandbox,
                    model_code=setup.sandbox is not None,
                    require_exams=setup.require_exams,
                    log_dir=folder / "review-logs",
                    gateway=setup.gateway,
                    provider_kind=setup.provider_kind,
                    memory=False,
                    priorities=setup.priorities,
                    published_exams=setup.published_exams,
                    # Recorded reads from a past date: their age is the point, not a gap.
                    check_sources=False,
                ),
            )
            done = await ReviewLoop(store, engine).run(review.id)
            questions = [store.questions.require(i) for i in done.question_ids]
            return ReplayRun(
                case_id=case.case_id,
                as_of=case.as_of,
                status=done.status.value,
                stop_reason=done.stop_reason.value if done.stop_reason else None,
                error=done.error,
                questions=[
                    ReplayQuestion(
                        id=q.id,
                        text=q.text,
                        why_it_matters=q.why_it_matters,
                        severity=q.severity.value,
                        domains=[d.value for d in q.domains],
                        check_id=q.provenance.check_id,
                        priorities=list(q.priorities),
                    )
                    for q in questions
                ],
                reads=[
                    ServedReadOut(
                        locator=s.locator, read=s.read, provenance=s.provenance, as_of=s.as_of
                    )
                    for w in wrapped
                    for s in w.served
                ],
                refused=[
                    RefusalOut(locator=r.locator, reason=r.reason, detail=r.detail)
                    for w in wrapped
                    for r in w.refusals
                ],
                held_back_context=[f.fact for f in case.held_back_context()],
                tool_calls=done.budget_used.tool_calls,
                cost_usd=str(done.budget_used.cost_usd),
                model=setup.model,
                pack_refs=sorted({ref for q in questions for ref in q.provenance.pack_refs}),
                store_dir=str(folder) if setup.keep_store else None,
            )
    finally:
        if not setup.keep_store:
            shutil.rmtree(folder, ignore_errors=True)
