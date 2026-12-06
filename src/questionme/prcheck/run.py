"""One stateless PR check: a review of a pull request's diff in a throwaway data folder.

Stateless means the review starts from nothing each time. It gets a fresh database in a
temporary folder (outside every git working tree), the diff connector as its only connector,
the configured packs, and the exam results the private repo ships so the competence gate
still applies. It never opens the user's own data folder, so it cannot read their answers.
The temporary folder is deleted when the check ends.
"""

from __future__ import annotations

import asyncio
import importlib
import json
import os
import shutil
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter, ValidationError

from questionme.config.secrets import NO_KEYRING_ENV, SecretStore
from questionme.config.settings import PriceOverride, ProviderConfig, Settings, SpendCaps
from questionme.connectors.files import is_secret_path
from questionme.models.base import ModelProvider
from questionme.models.client import ModelClient as Gateway
from questionme.models.client import price_table_from
from questionme.models.registry import build_provider
from questionme.packs.base import Pack
from questionme.prcheck.config import PRCheckConfig, PRCheckConfigError
from questionme.prcheck.diff import (
    DiffConnector,
    KnowledgeNote,
    ParsedDiff,
    PullRequestInfo,
    parse_diff,
    redact,
    root_locator,
)
from questionme.prcheck.payload import (
    PRCheckPayload,
    SettledSummary,
    slim_evidence,
    slim_hypothesis,
    slim_question,
)
from questionme.review.engine import EngineConfig, build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target
from questionme.schemas import (
    Actor,
    ActorKind,
    Evidence,
    ExamResult,
    Finding,
    Hypothesis,
    Question,
    Review,
    ReviewBudget,
    ReviewStatus,
    TargetKind,
)
from questionme.store import Store

ANGLE = (
    "This target is a pull request. It is reviewed statelessly, from its description, its "
    "diff and the owner's private knowledge notes only; the rest of the repository cannot be "
    "read. Look for what the change could break downstream, edge cases and hidden "
    "assumptions it introduces, and contradictions with its stated purpose."
)
CI_ACTOR = Actor(kind=ActorKind.CI, name="questionme-pr-check")


@dataclass
class PRCheckResult:
    pr: PullRequestInfo
    diff: ParsedDiff
    review: Review
    questions: list[Question]
    hypotheses: list[Hypothesis]
    evidence: list[Evidence]
    findings: list[tuple[Finding, Hypothesis]]
    provider: str
    model: str
    pack_refs: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    """Things the comment should say (packs missing, files withheld...)."""

    def payload(self) -> PRCheckPayload:
        kept = {e.id for e in self.evidence}
        return PRCheckPayload(
            repo=self.pr.repo,
            number=self.pr.number,
            head_sha=self.pr.head_sha,
            base_sha=self.pr.base_sha,
            title=" ".join(redact(self.pr.title)[0].split())[:300],
            provider=self.provider,
            model=self.model,
            pack_refs=self.pack_refs,
            review_id=self.review.id,
            depth=self.review.depth,
            stop_reason=self.review.stop_reason,
            iterations=self.review.iterations,
            coverage=self.review.coverage,
            hypotheses=[slim_hypothesis(h, kept) for h in self.hypotheses],
            evidence=[slim_evidence(e) for e in self.evidence],
            questions=[slim_question(q) for q in self.questions],
            settled=[
                SettledSummary(
                    statement=h.statement,
                    outcome=f.outcome,
                    severity=f.severity,
                    summary=f.summary,
                    domains=f.domains,
                )
                for f, h in self.findings
            ],
        )


# --------------------------------------------------------------------------------------
# Inputs: packs, knowledge, exam results, provider
# --------------------------------------------------------------------------------------


def _pack_loader() -> Any | None:
    """W7's ``load_packs`` and ``builtin_pack_dirs``, if the pack loader is installed."""
    try:
        return importlib.import_module("questionme.packs.loader")
    except ImportError:
        return None


def _pack_dirs(folder: Path) -> list[Path]:
    """``folder`` if it is a pack, else the packs directly inside it."""
    if (folder / "pack.toml").is_file():
        return [folder]
    return sorted(p for p in folder.iterdir() if (p / "pack.toml").is_file())


def load_check_packs(config: PRCheckConfig) -> tuple[list[Pack], list[str]]:
    """Built-in packs (if on) plus the private pack folders. Returns packs and notes."""
    notes: list[str] = []
    private: list[Path] = []
    for rel in config.packs.dirs:
        folder = config.resolve(rel)
        if not folder.is_dir():
            raise PRCheckConfigError(f"pack folder {rel!r} does not exist")
        private += _pack_dirs(folder)
    loader = _pack_loader()
    if loader is None:
        if private:
            raise PRCheckConfigError(
                "this QuestionMe version has no pack loader, so the private packs cannot be "
                "read; install a version that includes the packs (W7)"
            )
        notes.append("No packs are installed in this QuestionMe version; only open reasoning ran.")
        return [], notes
    dirs = list(loader.builtin_pack_dirs()) if config.packs.builtin else []
    packs: list[Pack] = list(loader.load_packs([*dirs, *private]))
    if config.packs.thresholds:
        packs = apply_check_thresholds(packs, config)
        changed = sum(len(v) for v in config.packs.thresholds.values())
        notes.append(f"{changed} trigger threshold(s) were changed from the pack defaults.")
    return packs, notes


def apply_check_thresholds(packs: Sequence[Pack], config: PRCheckConfig) -> list[Pack]:
    """The packs with the config's own thresholds; one no check has stops the check."""
    from questionme.packs.thresholds import ThresholdError, with_overrides

    try:
        # The loader's packs (frozen dataclasses), typed here as the review's protocol.
        applied, _ = with_overrides(packs, config.packs.thresholds, strict=True)  # type: ignore[arg-type]
    except ThresholdError as exc:
        raise PRCheckConfigError(f"packs.thresholds: {exc}") from exc
    return list(applied)  # type: ignore[arg-type]


def load_knowledge(config: PRCheckConfig) -> list[KnowledgeNote]:
    """Markdown notes from the knowledge folders, skipping anything secret-looking."""
    notes: list[KnowledgeNote] = []
    for rel in config.packs.knowledge:
        folder = config.resolve(rel)
        if not folder.is_dir():
            raise PRCheckConfigError(f"knowledge folder {rel!r} does not exist")
        base = folder.resolve()
        for path in sorted(folder.rglob("*.md")):
            relative = path.relative_to(folder).as_posix()
            if is_secret_path(relative) or path.is_symlink():
                continue
            resolved = path.resolve()
            if base not in resolved.parents:
                continue
            notes.append(KnowledgeNote(name=relative, text=path.read_text(encoding="utf-8")))
    return notes


def load_exam_results(config: PRCheckConfig) -> list[ExamResult]:
    if not config.review.exam_results:
        return []
    path = config.resolve(config.review.exam_results)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        results = TypeAdapter(list[ExamResult]).validate_python(raw)
    except FileNotFoundError as exc:
        raise PRCheckConfigError(f"exam results file {path.name} not found") from exc
    except (json.JSONDecodeError, ValidationError) as exc:
        raise PRCheckConfigError(f"exam results file {path.name} is not valid: {exc}") from exc
    # Every run is kept, the failed ones too: the competence gate pools them per topic.
    return results


def check_published_exams(config: PRCheckConfig) -> list[ExamResult]:
    """The exam runs published with QuestionMe that count for the check's model and server
    (none when ``review.published_exams`` is off)."""
    from questionme.exams.published import endpoint_for, load_published

    if not config.review.published_exams:
        return []
    kind = config.model.provider.value
    return list(load_published().runs_for(kind, endpoint_for(kind, config.model.base_url)))


def check_settings(config: PRCheckConfig) -> Settings:
    """Settings for the check's model layer: the provider, its price when the config gives
    one, and ``max_cost_usd`` as the review's cap. No monthly or per-call cap: the check
    keeps no records between runs, so only the per-PR cap can be enforced."""
    kind = config.model.provider
    prices = (
        [
            PriceOverride(
                provider=kind,
                model=config.model.model,
                input_per_mtok=config.model.price_in,
                output_per_mtok=config.model.price_out,
            )
        ]
        if config.model.price_in is not None and config.model.price_out is not None
        else []
    )
    return Settings(
        providers={kind: ProviderConfig(base_url=config.model.base_url)},
        spend=SpendCaps(
            per_review_usd=config.review.max_cost_usd, monthly_usd=None, per_call_usd=None
        ),
        prices=prices,
    )


def build_check_provider(
    config: PRCheckConfig, environ: dict[str, str] | None = None
) -> ModelProvider:
    """The configured provider, with its key from the environment (a GitHub secret).

    The keychain is never used here: the Action runs on a fresh runner.
    """
    env = dict(os.environ if environ is None else environ)
    env[NO_KEYRING_ENV] = "1"
    kind = config.model.provider
    return build_provider(kind, check_settings(config), SecretStore(environ=env))


def unpriced_note(config: PRCheckConfig) -> str | None:
    """A note for the comment when the check's model has no known price."""
    settings = check_settings(config)
    kind = config.model.provider
    found = price_table_from(settings).lookup(
        kind.value, config.model.model, base_url=config.model.base_url
    )
    if found is not None:
        return None
    return (
        f"QuestionMe has no price for {config.model.model}, so every call was costed at the "
        f"highest rate against max_cost_usd (${config.review.max_cost_usd}). Set price_in and "
        "price_out under [model] in the config, from the provider's price page."
    )


# --------------------------------------------------------------------------------------
# The check
# --------------------------------------------------------------------------------------


def run_pr_check(
    pr: PullRequestInfo,
    diff_text: str,
    config: PRCheckConfig,
    *,
    provider: ModelProvider | None = None,
    packs: Sequence[Pack] | None = None,
    work_dir: Path | None = None,
    keep_data: bool = False,
) -> PRCheckResult:
    """Review one pull request statelessly and return what it asked and settled.

    ``packs`` overrides pack loading (tests). ``work_dir`` is where the throwaway data
    folder is made (default: the system temp folder, or ``$RUNNER_TEMP`` on GitHub).
    """
    diff = parse_diff(
        diff_text,
        exclude=config.diff.patterns,
        max_files=config.diff.max_files,
        max_patch_chars=config.diff.max_patch_chars,
    )
    notes: list[str] = []
    if packs is None:
        loaded, pack_notes = load_check_packs(config)
        notes += pack_notes
    else:
        loaded = apply_check_thresholds(packs, config) if config.packs.thresholds else list(packs)
    knowledge = load_knowledge(config)
    exams = load_exam_results(config)
    provider = provider or build_check_provider(config)
    note = unpriced_note(config)
    if note:
        notes.append(note)
    withheld = [f.path for f in diff.files if f.withheld]
    if withheld:
        notes.append(
            f"{len(withheld)} changed file(s) were not read (secret-looking or excluded paths)."
        )
    if diff.truncated_files:
        notes.append(f"{diff.truncated_files} more file(s) were over the file cap and not read.")

    parent = work_dir or Path(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir())
    data_dir = Path(tempfile.mkdtemp(prefix="questionme-pr-check-", dir=parent))
    try:
        with Store.open(data_dir) as store:
            for result in exams:
                store.exam_results.add(result)
            target = resolve_target(
                store,
                root_locator(pr),
                kind=TargetKind.CODE_CHANGE,
                name=f"{pr.repo}#{pr.number}: {' '.join(redact(pr.title)[0].split())}"[:300],
                tags=["pull_request"],
            )
            review = create_review(
                store,
                target,
                requested_by=CI_ACTOR,
                depth=config.review.depth,
                angle=ANGLE,
                max_questions=config.review.max_questions,
                budget=ReviewBudget(
                    max_tool_calls=config.review.max_tool_calls,
                    max_seconds=config.review.max_seconds,
                    max_cost_usd=config.review.max_cost_usd,
                ),
            )
            connector = DiffConnector(
                pr, diff, knowledge=knowledge, max_knowledge_chars=config.packs.max_knowledge_chars
            )
            # Every call goes through the model layer, so each is checked against what is
            # left of max_cost_usd at its worst case before it is sent, and costed at the
            # model's price (the highest rate when it has none) rather than $0.
            kind = config.model.provider
            gateway = Gateway(store, check_settings(config), {kind: provider})
            engine = build_engine(
                store,
                review,
                EngineConfig(
                    provider=provider,
                    model=config.model.model,
                    gateway=gateway,
                    provider_kind=kind,
                    connectors=[connector],
                    packs=loaded,
                    calc=_calc_registry(),
                    require_exams=config.review.require_exams,
                    published_exams=check_published_exams(config),
                    # The diff comes with the run: no source to fail, and a fix that points
                    # at local settings would not help in a pull request.
                    check_sources=False,
                ),
            )
            done = asyncio.run(ReviewLoop(store, engine).run(review.id))
            questions = [store.questions.require(i) for i in done.question_ids]
            hyp_ids = {q.hypothesis_id for q in questions if q.hypothesis_id}
            hypotheses = [store.hypotheses.require(i) for i in sorted(hyp_ids)]
            evidence_ids = sorted({e for q in questions for e in q.evidence_ids})
            evidence = [store.evidence.require(i) for i in evidence_ids]
            findings = []
            for fid in done.finding_ids:
                f = store.findings.require(fid)
                findings.append((f, store.hypotheses.require(f.hypothesis_id)))
            costs = store.cost_records.find(review_id=review.id)
            model = next((c.model for c in reversed(costs)), None) or next(
                (q.provenance.model for q in questions), config.model.model
            )
            if done.error:
                # A finished review with an error had a step fail; its error says which.
                notes.append(
                    done.error
                    if done.status is ReviewStatus.DONE
                    else f"The review stopped early: {done.error}"
                )
            return PRCheckResult(
                pr=pr,
                diff=diff,
                review=done,
                questions=questions,
                hypotheses=hypotheses,
                evidence=evidence,
                findings=findings,
                provider=provider.name,
                model=model,
                pack_refs=sorted(f"{p.id}@{p.version}" for p in loaded),
                notes=notes,
            )
    finally:
        if not keep_data:
            shutil.rmtree(data_dir, ignore_errors=True)


def _calc_registry() -> Any | None:
    """W5's tested calculations, if installed."""
    try:
        calc = importlib.import_module("questionme.calc")
    except ImportError:  # pragma: no cover - the package always exists
        return None
    factory = getattr(calc, "registry", None)
    return factory() if callable(factory) else None
