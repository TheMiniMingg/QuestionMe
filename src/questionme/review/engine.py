"""Assembling a review engine from a model provider, connectors, packs and calculations.

Other workstreams plug in here:

* **Model provider (W2).** Pass ``provider`` and ``model``. Until W2's settings exist, the
  MCP server and CLI get them from an engine factory (see ``questionme.review.service``).
* **Connectors (W4, W5 free data).** Any objects satisfying ``connectors/base.Connector``.
* **Packs (W7).** Any objects satisfying ``packs/base.Pack`` (W7's ``load_packs()``).
* **Calculations and sandbox (W5).** A ``CalcRegistry`` and optionally a ``SandboxRunner``.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from questionme.connectors.base import Connector
from questionme.memory.hooks import MemoryHooks
from questionme.memory.reopen import ReopenCheck
from questionme.models.base import ModelProvider
from questionme.packs.base import Pack
from questionme.review.base import HypothesisGenerator
from questionme.review.budget import BudgetMeter
from questionme.review.llm import ModelClient
from questionme.review.loop import ExamPolicy, LoopSettings, ReviewEngine
from questionme.review.packs import PackCheckGenerator, PackEvaluator, PackIndex, RoutingEvaluator
from questionme.review.steps import (
    ModelAsker,
    ModelClarifier,
    ModelEvaluator,
    ModelFramer,
    ModelHypothesisGenerator,
    ModelSelfAnswerCheck,
    ToolInvestigator,
)
from questionme.review.tools import ToolBox
from questionme.sandbox.base import CalcRegistry, SandboxRunner
from questionme.schemas import Review
from questionme.store import Store


@dataclass
class EngineConfig:
    """What a review needs besides the store and the review itself."""

    provider: ModelProvider
    model: str
    connectors: Sequence[Connector] = ()
    packs: Sequence[Pack] = ()
    calc: CalcRegistry | None = None
    sandbox: SandboxRunner | None = None
    model_code: bool = True
    """Offer model-written calculations when ``sandbox`` runs them under OS isolation."""
    require_exams: bool = True
    """Only switch on domains whose exam the model has passed (Roadmap v3 competence gate)."""
    settings: LoopSettings = field(default_factory=LoopSettings)
    log_dir: Path | None = None
    memory: bool = True
    """Carry memory across reviews (resume, stale propagation, dedup, reopen thresholds)."""


def build_engine(
    store: Store,
    review: Review,
    config: EngineConfig,
    *,
    cancel_event: threading.Event | None = None,
) -> ReviewEngine:
    """A fresh engine for one review run (components hold per-run state)."""
    meter = BudgetMeter(review.budget)
    toolbox = ToolBox(
        config.connectors,
        calc=config.calc,
        sandbox=config.sandbox,
        meter=meter,
        model_code=config.model_code,
    )
    client = ModelClient(
        config.provider, config.model, store=store, meter=meter, review_id=review.id
    )
    index = PackIndex(config.packs)
    pack_eval = PackEvaluator(index, toolbox=toolbox, client=client)
    investigator = ToolInvestigator(client, toolbox, guidance=index.guidance)
    model_eval = ModelEvaluator(client, investigator_notes=investigator.notes)
    generators: list[HypothesisGenerator] = []
    if len(index):
        generators.append(PackCheckGenerator(index, client=client))
    generators.append(
        ModelHypothesisGenerator(client, knowledge=index.knowledge_digest if len(index) else None)
    )
    memory = (
        MemoryHooks(
            store,
            facts_for=lambda hid: pack_eval.facts.get(hid),
            reopen_rule_for=_reopen_rule(index),
        )
        if config.memory
        else None
    )
    return ReviewEngine(
        framer=ModelFramer(client, toolbox, store=store),
        generators=generators,
        investigator=investigator,
        evaluator=RoutingEvaluator(pack_eval, model_eval),
        asker=ModelAsker(client, toolbox, question_hint=pack_eval.question_hint),
        meter=meter,
        toolbox=toolbox,
        self_answer=ModelSelfAnswerCheck(client, toolbox),
        clarifier=ModelClarifier(client),
        exam_policy=ExamPolicy(
            store, config.provider.name, config.model, required=config.require_exams
        ),
        tool_fact_gaps=pack_eval.tool_fact_gaps,
        settings=config.settings,
        cancel_event=cancel_event,
        log_dir=config.log_dir or store.path.parent / "review-logs",
        memory=memory,
    )


def _reopen_rule(index: PackIndex) -> Callable[[str], ReopenCheck | None]:
    """A check's ``should_reopen`` (W7's loader objects have it), if it has one."""

    def rule(check_id: str) -> ReopenCheck | None:
        found = index.check(check_id)
        if found is None:
            return None
        should_reopen = getattr(found[1], "should_reopen", None)
        if not callable(should_reopen):
            return None
        return lambda old, new: bool(should_reopen(old, new))

    return rule
