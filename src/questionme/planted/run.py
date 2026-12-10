"""Running planted-problem cases blind, and the record a run leaves.

For each case :func:`run_case`:

1. copies the case's ``project/`` (only that, never ``case.toml``) to a new folder with a
   neutral name under the data folder's ``workspaces/``, named as the case's owner would
   name it;
2. opens a new, empty store next to it, with only the exam results copied in (so the
   competence gate is the user's), and no memory of any other review;
3. runs an ordinary review of that folder with the files connector as the only source: no
   free-data sources, no MCP servers, no web. The review is told only what the owner would
   say the project is for (``intent``) and the same angle every case gets. It runs at deep
   depth with room for 30 questions, writes questions in English (the answer key's
   language), and leaves out the user's own priorities and question style so every run
   compares like with like;
4. keeps the questions shown, what they cost and which topics the model could not inspect,
   then removes the folder (``keep=True`` leaves it).

Model calls go through the user's own model layer on the user's store, so the spend caps
apply and every call writes a cost record. :func:`run_cases` runs a list of cases with a
hard total: a case starts only when its own cap still fits under what is left of the total,
so the total is never passed. The run is saved after every case, so an interrupted run picks
up where it stopped (``resume``).
"""

from __future__ import annotations

import asyncio
import dataclasses
import hashlib
import logging
import os
import re
import shutil
import string
import tempfile
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from pydantic import AwareDatetime, Field

from questionme import __version__
from questionme.planted.cases import (
    Case,
    legacy_review_fingerprints,
    list_cases,
    review_fingerprints,
    suite_fingerprint,
)
from questionme.planted.score import AskedQuestion, Summary, score_case, summarize
from questionme.schemas import (
    Actor,
    QMModel,
    ReviewBudget,
    ReviewDepth,
    ReviewScope,
    ReviewStatus,
)

if TYPE_CHECKING:
    from questionme.config.settings import ModelChoice, Settings
    from questionme.review.engine import EngineConfig
    from questionme.store import Store

log = logging.getLogger(__name__)

RUNS_DIRNAME = "planted-runs"
WORK_DIRNAME = "workspaces"
#: The angle every case is reviewed with: what anyone might ask before relying on a project.
ANGLE = "What could go wrong if I rely on this as it stands?"
DEPTH = ReviewDepth.DEEP
MAX_QUESTIONS = 30
QUESTION_LANGUAGE = "en"


class CaseRun(QMModel):
    """One case's blind review."""

    case_id: str
    status: Literal["done", "failed", "cancelled"]
    stop_reason: str | None = None
    error: str | None = None
    questions: list[AskedQuestion] = Field(default_factory=list)
    cost_usd: Decimal = Decimal(0)
    model_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cached_input_tokens: int = 0
    tool_calls: int = 0
    seconds: float = 0.0
    models: list[str] = Field(default_factory=list)
    """The exact model versions that answered (from the cost records)."""
    not_examined: list[str] = Field(default_factory=list)
    """Topics the review skipped because the model has not passed their exam."""
    not_inspected: list[str] = Field(default_factory=list)
    questionme_version: str | None = None
    """The QuestionMe version that reviewed it (``None`` on records made before 0.4.3: the
    run's own). Differs from the run's when a case was reviewed again after it changed."""


class RunSetup(QMModel):
    """How a run was made, so runs compare like with like."""

    provider: str
    model: str
    endpoint: str | None = None
    depth: str = DEPTH.value
    max_questions: int = MAX_QUESTIONS
    question_language: str = QUESTION_LANGUAGE
    angle: str = ANGLE
    per_case_cap_usd: Decimal
    max_total_usd: Decimal | None = None
    model_code_setting: bool = False
    """``sandbox.model_code`` in the user's settings."""
    model_code_available: bool = False
    """Whether the sandbox could run model-written code (it needs OS isolation)."""
    packs_off: list[str] = Field(default_factory=list)
    learning_overrides: int = 0
    """Approved learning-report overrides in force (they can hold back questions)."""


class PlantedRun(QMModel):
    """A run of the suite (all of it or a sample) on one model."""

    format: Literal[1] = 1
    id: str = Field(pattern=r"^pl-[0-9]{8}T[0-9]{6}-[0-9a-f]{4}$")
    suite_fingerprint: str = Field(min_length=16, max_length=16)
    """The cases and answer keys the run was made on (:func:`suite_fingerprint`)."""
    case_fingerprints: dict[str, str] = Field(default_factory=dict)
    """What each case's review saw, or will see once it runs (:func:`case_review_fingerprint`).
    Empty on runs made before it was recorded (0.4.2): :func:`legacy_review_fingerprints`
    covers those."""
    questionme_version: str
    made_at: AwareDatetime
    finished_at: AwareDatetime | None = None
    sample: int | None = None
    """The sample size asked for, or ``None`` for every case."""
    case_ids: list[str]
    setup: RunSetup
    cases: list[CaseRun] = Field(default_factory=list)
    stopped: str | None = None
    """Why the run stopped before every case ran (the total cap, an interruption)."""
    summary: Summary | None = None
    redone_cost_usd: Decimal = Decimal(0)
    """What reviews later done again cost (:meth:`forget`): spent all the same, so it counts
    in :attr:`cost_usd` and toward the run's total cap."""

    @property
    def done_ids(self) -> set[str]:
        return {c.case_id for c in self.cases}

    @property
    def cost_usd(self) -> Decimal:
        """Everything the run spent, reviews done again included."""
        return self.redone_cost_usd + sum((c.cost_usd for c in self.cases), Decimal(0))

    @property
    def failed_ids(self) -> list[str]:
        """Cases whose review broke off with an error (not the model's answer: run again)."""
        return sorted(c.case_id for c in self.cases if c.status == "failed")

    @property
    def complete(self) -> bool:
        return set(self.case_ids) <= self.done_ids

    @property
    def saw(self) -> Mapping[str, str] | None:
        """What each case's review saw, by case id, when known."""
        return self.case_fingerprints or legacy_review_fingerprints().get(self.suite_fingerprint)

    def changed_cases(self, cases: Sequence[Case] | None = None) -> list[str]:
        """Finished cases whose files a review would now see differently. Their questions
        answered other files, so they are not scored with today's answer keys. Every other
        finished case is: answer keys can change freely."""
        saw = self.saw
        if saw is None:  # an unknown earlier suite: only an identical one is safe
            if self.suite_fingerprint == suite_fingerprint(cases):
                return []
            return sorted(self.done_ids)
        now = review_fingerprints(cases)
        return sorted(i for i in self.done_ids if saw.get(i) is None or now.get(i) != saw[i])

    def forget(self, case_ids: Sequence[str]) -> None:
        """Drop what these cases' reviews asked, so the run reviews them again."""
        gone = set(case_ids)
        self.redone_cost_usd += sum(
            (c.cost_usd for c in self.cases if c.case_id in gone), Decimal(0)
        )
        self.cases = [c for c in self.cases if c.case_id not in gone]
        self.finished_at = None

    def catch_up(self) -> None:
        """Before carrying on a run with no :meth:`changed_cases`: record what the cases
        still to run will see (today's files) and today's suite."""
        now = review_fingerprints()
        saw = self.saw or {}
        done = self.done_ids
        self.case_fingerprints = {
            i: saw[i] if i in done and i in saw else now[i] for i in self.case_ids if i in now
        }
        self.suite_fingerprint = suite_fingerprint()

    def without_local_paths(self, copies: Path) -> PlantedRun:
        """A copy whose questions name no folder under ``copies`` (runs made before
        :func:`local_paths_out` was applied as questions were recorded)."""
        cases = [
            c.model_copy(update={"questions": [_scrubbed(q, copies) for q in c.questions]})
            for c in self.cases
        ]
        return self.model_copy(update={"cases": cases})

    def rescore(self, cases: Sequence[Case] | None = None) -> Summary:
        """Scores from the stored questions and the current answer keys."""
        pool = {c.id: c for c in (cases if cases is not None else list_cases())}
        ran = [c for c in self.cases if c.case_id in pool]
        mine = [pool[c.case_id] for c in ran]
        scores = [score_case(pool[c.case_id], c.questions, c.status) for c in ran]
        return summarize(mine, scores)


def new_run_id(now: datetime | None = None) -> str:
    now = now or datetime.now(UTC)
    return f"pl-{now:%Y%m%dT%H%M%S}-{os.urandom(2).hex()}"


def runs_dir(base: Path) -> Path:
    return base / RUNS_DIRNAME


def save_run(run: PlantedRun, base: Path) -> Path:
    """Write the run to ``<data folder>/planted-runs/<id>.json`` (readable by you only)."""
    folder = runs_dir(base)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / f"{run.id}.json"
    fd, tmp = tempfile.mkstemp(prefix=".run-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(run.model_dump_json(indent=2) + "\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return path


def load_runs(base: Path) -> list[PlantedRun]:
    """Your saved runs, newest first. A file that does not load is skipped."""
    out: list[PlantedRun] = []
    folder = runs_dir(base)
    if not folder.is_dir():
        return out
    for path in folder.glob("pl-*.json"):
        try:
            out.append(PlantedRun.model_validate_json(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            log.warning("skipping %s: %s", path.name, exc)
    return sorted(out, key=lambda r: r.made_at, reverse=True)


def load_run(base: Path, run_id: str) -> PlantedRun:
    path = runs_dir(base) / f"{run_id}.json"
    return PlantedRun.model_validate_json(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------------------
# Settings for one model
# --------------------------------------------------------------------------------------


def settings_for_model(settings: Settings, choice: ModelChoice) -> Settings:
    """``settings`` with ``choice`` as the model for every review step (no step keeps a
    model of its own), so the run measures that one model."""
    from questionme.config.settings import REVIEW_STEP_PREFIX

    steps = {
        k: v
        for k, v in settings.step_models.items()
        if k != "review" and not k.startswith(REVIEW_STEP_PREFIX)
    }
    steps["review"] = choice
    return settings.model_copy(update={"step_models": steps})


def describe_setup(
    settings: Settings,
    choice: ModelChoice,
    *,
    per_case_cap: Decimal,
    max_total: Decimal | None,
) -> RunSetup:
    from questionme.exams.published import settings_endpoint

    try:
        from questionme.sandbox import default_runner

        available = bool(
            settings.sandbox.model_code and default_runner(allow_model_code=True).accepts_model_code
        )
    except Exception:  # no sandbox on this machine: model code is simply not offered
        available = False
    try:
        from questionme.schedule.overrides import load_overrides

        overrides = load_overrides()
        learning = len(overrides.checks) + len(overrides.domains)
    except Exception:
        learning = 0
    off = sorted(set(settings.packs.off))
    return RunSetup(
        provider=choice.provider.value,
        model=choice.model,
        endpoint=settings_endpoint(settings, choice.provider.value),
        per_case_cap_usd=per_case_cap,
        max_total_usd=max_total,
        model_code_setting=bool(settings.sandbox.model_code),
        model_code_available=available,
        packs_off=[str(x) for x in off],
        learning_overrides=learning,
    )


# --------------------------------------------------------------------------------------
# One case
# --------------------------------------------------------------------------------------


def _work_root(base: Path) -> Path:
    root = base / WORK_DIRNAME
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    return root


# A case whose problem is a committed credential holds a placeholder where the key goes, so
# the repository never holds a key-shaped string (secret scanners would flag it, and rightly
# ask whether it is real). The copy the review reads gets a made-up value of that length.
SECRET_PLACEHOLDER = re.compile(r"<<generated-secret-(\d{1,3})>>")
_SECRET_MARK = b"<<generated-secret-"
_SECRET_ALPHABET = string.ascii_letters + string.digits


def fill_secrets(text: str, seed: str) -> str:
    """``text`` with each placeholder replaced by a made-up key: letters and digits, the
    placeholder's length, the same for the same ``seed`` and position on every run."""
    count = 0

    def made_up(match: re.Match[str]) -> str:
        nonlocal count
        count += 1
        length = int(match.group(1))
        out = ""
        block = 0
        while len(out) < length:
            digest = hashlib.sha256(f"{seed}#{count}#{block}".encode()).digest()
            out += "".join(_SECRET_ALPHABET[b % len(_SECRET_ALPHABET)] for b in digest)
            block += 1
        return out[:length]

    return SECRET_PLACEHOLDER.sub(made_up, text)


def copy_project(case: Case, parent: Path) -> Path:
    """Copy ``case``'s project files (nothing else) to ``parent/<case.folder>``, with any
    secret placeholder filled in (:func:`fill_secrets`)."""
    dest = parent / case.folder
    shutil.copytree(
        case.project,
        dest,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
    )
    for path in sorted(dest.rglob("*")):
        if not path.is_file():
            continue
        data = path.read_bytes()
        if _SECRET_MARK in data:
            rel = path.relative_to(dest).as_posix()
            text = fill_secrets(data.decode("utf-8"), f"{case.id}/{rel}")
            path.write_bytes(text.encode("utf-8"))
    return dest


def _relative_point(locator: str, project: Path, lines: tuple[int, int] | None) -> str | None:
    raw = locator.removeprefix("file://").removeprefix("file:")
    try:
        rel = Path(raw).resolve().relative_to(project.resolve()).as_posix()
    except (ValueError, OSError):
        return None
    if lines:
        return f"{rel}:{lines[0]}-{lines[1]}"
    return rel


def local_paths_out(text: str, copies: Path) -> str:
    """``text`` without the folder on this computer that holds the case copies: a question
    that names the copied project by its full path (``file:/Users/<name>/…/w-1a2b/p/plan``)
    names it ``plan``, as the owner would. Such a path says whose computer ran the case, so it
    must never reach a published file."""
    roots = {str(copies), str(copies.resolve())}
    for root in sorted(roots, key=len, reverse=True):
        pattern = re.compile(
            r"(?:file:(?://)?)?" + re.escape(root.rstrip("/\\")) + r"[/\\]w-[^/\\\s]+[/\\]p[/\\]"
        )
        text = pattern.sub("", text)
    return text


def _scrubbed(q: AskedQuestion, copies: Path) -> AskedQuestion:
    fields = ("text", "why_it_matters", "what_would_resolve", "premise")
    return q.model_copy(update={f: local_paths_out(getattr(q, f), copies) for f in fields})


def _asked(q: Any, project: Path) -> AskedQuestion:
    model = q.provenance.model if q.provenance is not None else ""
    made_by = model if model in ("pack-check", "source-check", "no-model") else "model"
    points = [
        p
        for p in (_relative_point(pt.locator, project, pt.lines) for pt in q.points)
        if p is not None
    ]
    return AskedQuestion(
        text=q.text,
        why_it_matters=q.why_it_matters,
        what_would_resolve=q.what_would_resolve,
        premise=q.hypothetical_premise or "",
        severity=q.severity.value,
        kind=q.kind.value,
        domains=[d.value for d in q.domains],
        check_id=q.provenance.check_id if q.provenance is not None else None,
        made_by=made_by,
        points=points,
    )


async def run_case(
    case: Case,
    *,
    user_store: Store,
    config: EngineConfig,
    per_case_cap: Decimal,
    keep: bool = False,
    work_root: Path | None = None,
) -> CaseRun:
    """Review ``case`` blind (see the module notes) and return what it asked."""
    from questionme.connectors.files import FilesConnector
    from questionme.review.engine import build_engine
    from questionme.review.loop import ReviewLoop
    from questionme.review.service import create_review, resolve_target
    from questionme.store import Store

    base = work_root if work_root is not None else _work_root(user_store.path.parent)
    folder = Path(tempfile.mkdtemp(prefix="w-", dir=base))
    started = datetime.now(UTC)
    try:
        project_parent = folder / "p"
        project_parent.mkdir()
        project = copy_project(case, project_parent)
        with Store.open(folder / "s") as work:
            for result in user_store.exam_results.find():
                work.exam_results.add(result)
            target = resolve_target(
                work, str(project), kind=case.kind, name=case.folder, declared_intent=case.intent
            )
            review = create_review(
                work,
                target,
                requested_by=Actor.user(),
                depth=DEPTH,
                angle=ANGLE,
                max_questions=MAX_QUESTIONS,
                budget=ReviewBudget(max_cost_usd=per_case_cap),
                scope=ReviewScope(),
            )
            engine = build_engine(
                work,
                review,
                dataclasses.replace(
                    config,
                    connectors=[FilesConnector([str(project)])],
                    log_dir=folder / "logs",
                    memory=False,
                    keep_copies=False,
                    priorities=(),
                    question_style=(),
                    question_language=QUESTION_LANGUAGE,
                    scope_defaults=None,
                ),
            )
            done = await ReviewLoop(work, engine).run(review.id)
            questions = [
                _scrubbed(_asked(work.questions.require(i), project), base)
                for i in done.question_ids
            ]
            # Through the user's model layer the records land in the user's store (where
            # spend limits are kept); a bare provider writes them to the review's own.
            records = [
                *user_store.cost_records.find(review_id=review.id),
                *work.cost_records.find(review_id=review.id),
            ]
            cov = done.coverage
            status: Literal["done", "failed", "cancelled"] = (
                "done"
                if done.status is ReviewStatus.DONE
                else "cancelled"
                if done.status is ReviewStatus.CANCELLED
                else "failed"
            )
            return CaseRun(
                case_id=case.id,
                status=status,
                stop_reason=done.stop_reason.value if done.stop_reason else None,
                error=done.error,
                questions=questions,
                cost_usd=sum((r.cost_usd for r in records), Decimal(0)),
                model_calls=len(records),
                input_tokens=sum(r.input_tokens for r in records),
                output_tokens=sum(r.output_tokens for r in records),
                cached_input_tokens=sum(r.cached_input_tokens for r in records),
                tool_calls=done.budget_used.tool_calls,
                seconds=round((datetime.now(UTC) - started).total_seconds(), 1),
                models=sorted({r.model for r in records}),
                not_examined=[d.value for d in cov.not_examined] if cov else [],
                not_inspected=[d.value for d in cov.not_inspected] if cov else [],
                questionme_version=__version__,
            )
    finally:
        if not keep:
            shutil.rmtree(folder, ignore_errors=True)


# --------------------------------------------------------------------------------------
# Many cases
# --------------------------------------------------------------------------------------


Progress = Callable[[str, Case, CaseRun | None], None]
"""Called with ``("start", case, None)`` and ``("done", case, result)``."""


async def run_cases(
    run: PlantedRun,
    cases: Sequence[Case],
    *,
    user_store: Store,
    config: EngineConfig,
    parallel: int = 2,
    keep: bool = False,
    progress: Progress | None = None,
    save_to: Path | None = None,
) -> PlantedRun:
    """Run every case of ``cases`` not yet in ``run``, at most ``parallel`` at once, never
    letting the run's cost pass ``run.setup.max_total_usd``. Saves after each case when
    ``save_to`` (the data folder) is given."""
    cap = run.setup.per_case_cap_usd
    total = run.setup.max_total_usd
    todo = [c for c in cases if c.id not in run.done_ids]
    lock = asyncio.Lock()
    reserved = Decimal(0)
    queue = list(todo)
    run.stopped = None

    async def worker() -> None:
        nonlocal reserved
        while True:
            async with lock:
                if not queue or run.stopped:
                    return
                if total is not None and run.cost_usd + reserved + cap > total:
                    if reserved == 0:
                        run.stopped = (
                            f"the total cap (${total}) left no room for another case "
                            f"at up to ${cap} each"
                        )
                        return
                    wait = True
                    case = None
                else:
                    wait = False
                    case = queue.pop(0)
                    reserved += cap
            if wait:
                await asyncio.sleep(0.5)
                continue
            assert case is not None
            if progress:
                progress("start", case, None)
            try:
                result = await run_case(
                    case, user_store=user_store, config=config, per_case_cap=cap, keep=keep
                )
            except Exception as exc:  # one broken case never stops the rest
                log.exception("case %s failed", case.id)
                result = CaseRun(case_id=case.id, status="failed", error=str(exc)[:500])
            async with lock:
                reserved -= cap
                run.cases.append(result)
                run.summary = run.rescore()
                if save_to is not None:
                    save_run(run, save_to)
            if progress:
                progress("done", case, result)

    try:
        await asyncio.gather(*(worker() for _ in range(max(1, parallel))))
    finally:
        order = {cid: i for i, cid in enumerate(run.case_ids)}
        run.cases.sort(key=lambda c: order.get(c.case_id, len(order)))
        run.summary = run.rescore()
        if run.complete:
            run.finished_at = datetime.now(UTC)
        elif not run.stopped:
            run.stopped = "interrupted"
        if save_to is not None:
            save_run(run, save_to)
    return run


def start_run(cases: Sequence[Case], setup: RunSetup, *, sample: int | None = None) -> PlantedRun:
    return PlantedRun(
        id=new_run_id(),
        suite_fingerprint=suite_fingerprint(),
        case_fingerprints=review_fingerprints(cases),
        questionme_version=__version__,
        made_at=datetime.now(UTC),
        sample=sample,
        case_ids=[c.id for c in cases],
        setup=setup,
    )
