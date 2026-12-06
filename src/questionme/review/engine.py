"""Assembling a review engine from a model provider, connectors, packs and calculations.

Other workstreams plug in here:

* **Model provider (W2).** Pass ``provider`` and ``model``. Until W2's settings exist, the
  MCP server and CLI get them from an engine factory (see ``questionme.review.service``).
* **Connectors (W4, W5 free data).** Any objects satisfying ``connectors/base.Connector``.
* **Packs (W7).** Any objects satisfying ``packs/base.Pack`` (W7's ``load_packs()``).
* **Calculations and sandbox (W5).** A ``CalcRegistry`` and optionally a ``SandboxRunner``.
"""

from __future__ import annotations

import importlib
import logging
import posixpath
import threading
import weakref
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from questionme.config.paths import UnsafeLocationError
from questionme.config.priorities import Priority
from questionme.config.secrets import SecretStore
from questionme.config.settings import REVIEW_STEPS, ProviderKind, Settings
from questionme.connectors.base import (
    AccessDeniedError,
    Connector,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.snapshots import BLOB_DIRNAME, BlobStore
from questionme.memory.hooks import MemoryHooks
from questionme.memory.reopen import ReopenCheck
from questionme.models.base import ModelProvider
from questionme.models.client import ModelClient as Gateway
from questionme.packs.base import Pack
from questionme.review.base import HypothesisGenerator
from questionme.review.budget import BudgetMeter
from questionme.review.llm import ModelClient, StepRoute
from questionme.review.loop import ExamPolicy, LoopSettings, ReviewEngine
from questionme.review.packs import PackCheckGenerator, PackEvaluator, PackIndex, RoutingEvaluator
from questionme.review.scope import ScopeGuard, has_paths
from questionme.review.sources import SourceCheck
from questionme.review.steps import (
    ModelAsker,
    ModelClarifier,
    ModelEvaluator,
    ModelFramer,
    ModelHypothesisGenerator,
    ModelSelfAnswerCheck,
    ModelSharpener,
    ToolInvestigator,
)
from questionme.review.tools import ToolBox
from questionme.sandbox.base import CalcRegistry, SandboxRunner
from questionme.schemas import ExamResult, Review, ReviewScope
from questionme.store import Store

log = logging.getLogger(__name__)


@dataclass
class EngineConfig:
    """What a review needs besides the store and the review itself."""

    provider: ModelProvider
    model: str
    connectors: Sequence[Connector] = ()
    packs: Sequence[Pack] = ()
    exam_packs: Sequence[Pack] | None = None
    """The packs whose exams gate the topics (default: ``packs``). Reviews pass every
    installed pack here, including those the user turned off, so turning a pack off never
    changes which exam a topic needs."""
    calc: CalcRegistry | None = None
    sandbox: SandboxRunner | None = None
    model_code: bool = True
    """Offer model-written calculations when ``sandbox`` runs them under OS isolation."""
    require_exams: bool = True
    """Only switch on domains whose exam the model has passed (Roadmap v3 competence gate)."""
    published_exams: Sequence[ExamResult] = ()
    """Exam runs published with QuestionMe that count for this setup, pooled with the stored
    ones (:func:`questionme.exams.published.published_for_review`)."""
    settings: LoopSettings = field(default_factory=LoopSettings)
    log_dir: Path | None = None
    gateway: Gateway | None = None
    """The model layer's client. When set, every model call goes through it, so the user's
    spend caps and source policies apply and it writes the cost records."""
    provider_kind: ProviderKind | None = None
    """Which configured provider ``provider`` is (needed with ``gateway``)."""
    step_routes: Mapping[str, StepRoute] = field(default_factory=dict)
    """Steps with a model of their own (``review:<step>`` in ``step_models``), keyed by step.
    Every model the review uses must pass a topic's exam for the topic to be inspected."""
    memory: bool = True
    """Carry memory across reviews (resume, stale propagation, dedup, reopen thresholds)."""
    priorities: Sequence[Priority] = ()
    """The user's priorities (``settings.priorities``): told to the model, enforced by code."""
    question_language: str = "en"
    """The language questions and findings are written in (``display.question_language``)."""
    question_style: Sequence[str] = ()
    """The user's own guidance on how questions are written (``settings.question_style``)."""
    scope_defaults: ReviewScope | None = None
    """Topics and files every review leaves out (``review`` in settings), added to each
    review's own scope."""
    keep_copies: bool = True
    """Keep a copy of each item read in the data folder's ``blobs/`` (deduplicated), so
    ``questionme replay`` can run the review again on exactly what it saw."""
    check_sources: bool = True
    """Check the sources the review needs before any model call and raise each gap as a
    question shown first (``review/sources.py``). Replays turn it off: they read saved
    copies, not the sources."""


def build_engine(
    store: Store,
    review: Review,
    config: EngineConfig,
    *,
    cancel_event: threading.Event | None = None,
) -> ReviewEngine:
    """A fresh engine for one review run (components hold per-run state)."""
    meter = BudgetMeter(review.budget)
    configured: Sequence[Connector] = config.connectors
    connectors: Sequence[Connector] = configured
    scope = review.scope.merged(config.scope_defaults) if config.scope_defaults else review.scope
    target_sources: list[str] = []
    allowed: Callable[[Sequence[str]], bool] | None = None
    carried: set[str] = set()  # sources of content carried from earlier reviews
    if config.gateway is not None:
        if config.provider_kind is None or any(
            r.provider_kind is None for r in config.step_routes.values()
        ):
            raise ValueError("EngineConfig.gateway needs provider_kind on every model")
        gateway = config.gateway
        # What one step reads can reach every later step's prompt, so content is read only
        # when every model this review uses may see it.
        kinds = {config.provider_kind, *(r.provider_kind for r in config.step_routes.values())}

        # Content a source policy keeps from these models is never read, so it can never end
        # up in a prompt; the gateway still checks every call as a second line.
        def _allowed(srcs: Sequence[str]) -> bool:
            return all(gateway.sources_allowed(k, srcs) for k in kinds if k is not None)

        allowed = _allowed
        connectors = [PolicyGuard(c, _allowed) for c in connectors]
        target = store.targets.get(review.target_id)
        if target is not None:
            target_sources = policy_sources(target.locator)
    if has_paths(scope):
        # Files outside the user's patterns are never listed or read (see review/scope.py).
        scoped_target = store.targets.get(review.target_id)
        target_locator = scoped_target.locator if scoped_target is not None else None
        connectors = [ScopeGuard(c, scope, target_locator) for c in connectors]
    toolbox = ToolBox(
        connectors,
        calc=config.calc,
        sandbox=config.sandbox,
        meter=meter,
        model_code=config.model_code,
        copies=_copies(store) if config.keep_copies else None,
    )
    client = ModelClient(
        config.provider,
        config.model,
        store=store,
        meter=meter,
        review_id=review.id,
        gateway=config.gateway,
        provider_kind=config.provider_kind,
        sources=lambda: [*target_sources, *sources_read(toolbox), *sorted(carried)],
        routes=config.step_routes,
    )
    index = PackIndex(config.packs)
    pack_eval = PackEvaluator(index, toolbox=toolbox, client=client)
    investigator = ToolInvestigator(client, toolbox, guidance=index.guidance)
    model_eval = ModelEvaluator(
        client,
        investigator_notes=investigator.notes,
        language=config.question_language,
        background=index.background if len(index) else None,
    )
    generators: list[HypothesisGenerator] = []
    pack_checks = PackCheckGenerator(index, client=client) if len(index) else None
    if pack_checks is not None:
        generators.append(pack_checks)
    generators.append(
        ModelHypothesisGenerator(
            client,
            # Known failure modes, leaving out the checks already proposed, the ones picked
            # and waiting their turn (the pack step proposes them next), the ones that hold
            # with no facts, and the ones the model judged not to apply to this target.
            knowledge=(
                lambda domains, proposed: index.knowledge_digest(
                    domains,
                    skip={
                        *proposed,
                        *pack_checks.chosen,
                        *pack_checks.cleared,
                        *pack_checks.declined,
                    },
                )
            )
            if pack_checks is not None
            else None,
            priorities=config.priorities,
        )
    )
    memory = (
        MemoryHooks(
            store,
            facts_for=lambda hid: pack_eval.facts.get(hid),
            reopen_rule_for=_reopen_rule(index),
            shown_facts_for=_shown_facts(index),
            allowed=allowed,
        )
        if config.memory
        else None
    )
    if memory is not None:
        # What memory carries in from earlier reviews is declared like what this review
        # reads, so the model layer checks it against the source policies too.
        carried = memory.carried_sources
    return ReviewEngine(
        framer=ModelFramer(client, toolbox, store=store),
        generators=generators,
        investigator=investigator,
        evaluator=RoutingEvaluator(pack_eval, model_eval),
        asker=ModelAsker(
            client,
            toolbox,
            question_hint=pack_eval.question_hint,
            priorities=config.priorities,
            check_categories=pack_eval.check_categories,
            language=config.question_language,
            background=index.background if len(index) else None,
        ),
        meter=meter,
        toolbox=toolbox,
        self_answer=ModelSelfAnswerCheck(client, toolbox),
        sharpener=ModelSharpener(client, language=config.question_language),
        clarifier=ModelClarifier(client, language=config.question_language),
        exam_policy=_exam_policy(store, config),
        tool_fact_gaps=pack_eval.tool_fact_gaps,
        settings=config.settings,
        cancel_event=cancel_event,
        log_dir=config.log_dir or store.path.parent / "review-logs",
        memory=memory,
        priorities=config.priorities,
        question_style=config.question_style,
        scope=scope,
        source_check=(
            SourceCheck(toolbox, configured, language=config.question_language)
            if config.check_sources
            else None
        ),
        language=config.question_language,
    )


def _copies(store: Store) -> BlobStore | None:
    """The saved-copies folder next to ``store`` (``None`` if it cannot be used)."""
    try:
        return BlobStore(store.path.parent / BLOB_DIRNAME)
    except (OSError, UnsafeLocationError) as exc:
        log.warning("reads will not be kept for replays: %s", exc)
        return None


def review_models(config: EngineConfig) -> list[tuple[str, str]]:
    """(provider name, model) of every model a review with ``config`` calls."""
    used: list[tuple[str, str]] = []
    if any(step not in config.step_routes for step in REVIEW_STEPS):
        used.append((config.provider.name, config.model))
    for route in config.step_routes.values():
        if (route.provider.name, route.model) not in used:
            used.append((route.provider.name, route.model))
    return used


def _exam_policy(store: Store, config: EngineConfig) -> ExamPolicy:
    """Topics are inspected only when every model the review uses passed their exam."""
    (provider, model), *also = review_models(config)
    return ExamPolicy(
        store,
        provider,
        model,
        also=also,
        required=config.require_exams,
        packs=config.packs if config.exam_packs is None else config.exam_packs,
        published=config.published_exams,
    )


def _source_of(locator: str) -> str:
    """A locator as a source name: without its arguments."""
    return locator.split("?", 1)[0]


def policy_sources(locator: str) -> list[str]:
    """The names a source policy may be keyed by for ``locator``.

    Different spellings of the same content must meet the same policy, so paths are
    normalised (``a/../b`` is ``b``), and a ``git:`` or ``github:`` locator also names its
    repository and the file path inside it without the ``@ref``. ``file:///x`` is
    ``file:/x``, and ``mingstreet:`` targets are read through ``mcp:mingstreet``.
    """
    base = _source_of(locator).strip()
    out = [base]
    scheme, sep, rest = base.partition(":")
    if not sep:
        return out
    if scheme == "file":
        path = rest[2:] if rest.startswith("///") else rest
        out.append(f"file:{posixpath.normpath(path)}")
    elif scheme in ("git", "github"):
        repo, at, after = rest.partition("@")
        repo = posixpath.normpath(repo) if scheme == "git" else repo.rstrip("/")
        out.append(f"{scheme}:{repo}")
        if at:
            _, colon, path = after.partition(":")
            if colon and path:
                out.append(f"{scheme}:{posixpath.normpath(posixpath.join(repo, path))}")
    elif scheme == "mingstreet":
        out.append("mcp:mingstreet")
    return list(dict.fromkeys(out))


class PolicyGuard:
    """A read-only connector wrapper that refuses what a source policy keeps from the model.

    Only the four read methods of the connector protocol are exposed.
    """

    def __init__(self, inner: Connector, allowed: Callable[[list[str]], bool]) -> None:
        self._inner = inner
        self._allowed = allowed

    def _ok(self, locator: str) -> bool:
        return self._allowed([self._inner.name, *policy_sources(locator)])

    def _refuse(self, locator: str) -> AccessDeniedError:
        return AccessDeniedError(
            f"{_source_of(locator)} is not read: a source policy in your settings keeps it "
            "from this model"
        )

    @property
    def name(self) -> str:
        return self._inner.name

    def info(self) -> ConnectorInfo:
        return self._inner.info()

    def can_read(self, locator: str) -> bool:
        return self._inner.can_read(locator) and self._ok(locator)

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        if not self._ok(locator):
            raise self._refuse(locator)
        refs = await self._inner.list_items(locator, limit=limit)
        return [r for r in refs if self._ok(r.locator)]

    async def fetch(self, locator: str) -> FetchedItem:
        if not self._ok(locator):
            raise self._refuse(locator)
        item = await self._inner.fetch(locator)
        # Checked again against where the content really came from (a redirect, say).
        if item.source.locator != locator and not self._ok(item.source.locator):
            raise self._refuse(item.source.locator)
        return item


def sources_read(toolbox: ToolBox) -> list[str]:
    """Where the content in the next prompt may have come from: each connector that
    returned something, and each locator it read (without arguments), so a source policy
    on a whole connector (``mcp:mingstreet``) or on one tool of it
    (``mcp:mingstreet/get_journal``) both match."""
    out: set[str] = set()
    for call in toolbox.calls:
        if not call.ok or call.connector is None:
            continue
        out.add(call.connector)
        if call.locator:
            out.update(policy_sources(call.locator))
    return sorted(out)


def default_engine_factory(
    store: Store, review: Review, cancel_event: threading.Event | None = None
) -> ReviewEngine:
    """The engine ``questionme setup`` configures: the model from the user's settings,
    called through the model layer, with every connector, calculation and pack installed.

    Packs are the built-in ones from W7's loader (none if a build ships without it).
    """
    from questionme.config.settings import load_settings

    return build_engine(
        store, review, settings_engine_config(store, load_settings()), cancel_event=cancel_event
    )


def settings_engine_config(
    store: Store, settings: Settings, *, connectors: Sequence[Connector] | None = None
) -> EngineConfig:
    """The engine setup ``settings`` describe, with its model layer on ``store`` (so spend
    limits and cost records are the user's). ``connectors`` replaces every configured
    source (a replay serves saved copies instead)."""
    from questionme.connectors.registry import build_registry
    from questionme.exams.published import published_for_review
    from questionme.models.registry import build_client

    choice = settings.model_for("review")
    secrets = SecretStore()
    gateway = _shared_gateway(store, settings, lambda: build_client(store, settings, secrets))
    routes = {
        step: StepRoute(gateway.provider(own.provider), own.model, own.provider)
        for step in REVIEW_STEPS
        if (own := settings.review_model_for(step)) != choice
    }
    if connectors is None:
        sources: list[Connector] = list(
            build_registry(settings.connector_settings(), secrets=secrets.lookup).connectors
        )
        sources += _free_data(settings, secrets)
    else:
        sources = list(connectors)
    calc, sandbox = _calc(settings)
    installed = _installed_packs(settings)
    return EngineConfig(
        provider=gateway.provider(choice.provider),
        model=choice.model,
        connectors=sources,
        packs=_review_packs(settings, installed),
        exam_packs=installed,
        calc=calc,
        sandbox=sandbox,
        gateway=gateway,
        provider_kind=choice.provider,
        step_routes=routes,
        model_code=settings.sandbox.model_code,
        priorities=settings.priorities,
        question_language=settings.display.questions_in(),
        question_style=settings.question_style,
        scope_defaults=settings.review.scope(),
        published_exams=published_for_review(settings),
    )


_GATEWAYS: weakref.WeakKeyDictionary[Store, dict[str, Gateway]] = weakref.WeakKeyDictionary()
_GATEWAYS_LOCK = threading.Lock()


def _shared_gateway(store: Store, settings: Settings, build: Callable[[], Gateway]) -> Gateway:
    """One model-layer client per store and settings, shared by every review in this
    process, so reviews running at once see each other's reserved spend."""
    key = settings.model_dump_json()
    with _GATEWAYS_LOCK:
        per_store = _GATEWAYS.setdefault(store, {})
        if key not in per_store:
            per_store.clear()  # settings changed: older clients are not used again
            per_store[key] = build()
        return per_store[key]


def _optional(module: str, attr: str) -> Any:
    """``module.attr`` when that workstream is installed, else ``None``. A module that is
    installed but fails to import is logged, not mistaken for a missing one."""
    try:
        loaded = importlib.import_module(module)
    except ModuleNotFoundError as exc:
        if exc.name is not None and module.startswith(exc.name):
            return None
        log.warning("could not load %s: %s", module, exc)
        return None
    except ImportError as exc:
        log.warning("could not load %s: %s", module, exc)
        return None
    return getattr(loaded, attr, None)


def _free_data(settings: Settings, secrets: SecretStore) -> list[Connector]:
    """The free-data sources (keyless ones always, SEC EDGAR once its contact is set),
    minus any listed in ``free_data.disabled``; read-only like every connector."""
    from questionme.connectors.free_data import free_data_connectors

    return list(free_data_connectors(settings, secrets=secrets))


def _calc(settings: Settings) -> tuple[CalcRegistry, SandboxRunner]:
    """Tested calculations, and the sandbox; model-written code only if the user allows it."""
    from questionme.calc import registry
    from questionme.sandbox import default_runner

    return registry(), default_runner(allow_model_code=settings.sandbox.model_code)


def _optional_packs(thresholds: Mapping[str, Mapping[str, float]] | None = None) -> list[Pack]:
    """The built-in packs, with the user's own thresholds applied. An override that names no
    check or key is skipped here (``questionme doctor`` reports it), so a pack update that
    renames one never stops reviews."""
    load = _optional("questionme.packs.loader", "load_packs")
    packs: list[Pack] = list(load()) if load is not None else []
    if packs and thresholds:
        from questionme.packs.thresholds import with_overrides

        applied, problems = with_overrides(packs, thresholds)  # type: ignore[arg-type]
        for problem in problems:
            log.warning("threshold setting skipped: %s", problem)
        packs = list(applied)
    return packs


def _installed_packs(settings: Settings) -> list[Pack]:
    """Every installed pack, on or off: the built-in ones and the user's own folders."""
    try:
        from questionme.packs.configured import load_installed
    except ImportError:  # pragma: no cover - packs always ship today
        return _optional_packs()
    return list(load_installed(settings))  # type: ignore[arg-type]


def _review_packs(settings: Settings, installed: Sequence[Pack] | None = None) -> list[Pack]:
    """The packs the user's reviews use: built-in and their own folders, minus the packs
    and checks they turned off, with their own thresholds (``questionme packs``)."""
    try:
        from questionme.packs.configured import review_packs
    except ImportError:  # pragma: no cover - packs always ship today
        return _optional_packs(settings.thresholds)
    return list(review_packs(settings, installed=installed))  # type: ignore[arg-type]


def _shown_facts(index: PackIndex) -> Callable[[str], tuple[str, ...]]:
    """The facts a check's finding and question show: its answer to the user."""
    from questionme.packs.loader import PLACEHOLDER

    def shown(check_id: str) -> tuple[str, ...]:
        found = index.check(check_id)
        if found is None:
            return ()
        check = found[1]
        text = f"{getattr(check, 'finding_pattern', '')} {getattr(check, 'question_pattern', '')}"
        return tuple(dict.fromkeys(PLACEHOLDER.findall(text)))

    return shown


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
