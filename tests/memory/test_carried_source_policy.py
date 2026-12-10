"""Content carried from earlier reviews meets the user's source policies too.

Focused data and privacy audit, pass 2 (2026-12-04): what memory carries into a new review
(questions answered before, the user's answers, resumed hypotheses, valued questions) was
sent to the model with only this review's own sources declared, so a ``never`` or
``local_only`` policy on a source only an earlier review read was never checked for it.
"""

from __future__ import annotations

import asyncio

from questionme.config.settings import ModelChoice, ProviderKind, Settings, SourcePolicy
from questionme.memory.hooks import MemoryHooks
from questionme.models import ModelClient as Gateway
from questionme.review.base import ReviewContext
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.service import create_review, resolve_target, respond
from questionme.schemas import (
    Actor,
    HypothesisStatus,
    Question,
    ResponseKind,
    ReviewStatus,
    SourceKind,
    SourceRef,
    Target,
    TargetKind,
)
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_config, tracker_handlers

from factories import evidence, hypothesis, question, review

ME = Actor.user()
SECRET = "mcp:journal/get_journal"
SECRET_TEXT = "Does the private journal call on FAKECO still hold after the guidance cut?"
PUBLIC_TEXT = "Which feed does the close price come from, and when is it final?"


def _seed(store: Store, t: Target) -> dict[str, str]:
    """An earlier review of ``t``: one line of work from a secret source, one public."""
    earlier = store.reviews.add(review(t))
    ids: dict[str, str] = {"earlier": earlier.id}
    for name, locator, text in (
        ("secret", f"{SECRET}?limit=5", SECRET_TEXT),
        ("public", f"{TRACKER}/fills.json", PUBLIC_TEXT),
    ):
        kind = SourceKind.MCP_TOOL
        ev = store.evidence.add(
            evidence(t).model_copy(
                update={"sources": [SourceRef(kind=kind, locator=locator, excerpt=text)]}
            )
        )
        h = store.hypotheses.add(
            hypothesis(t, HypothesisStatus.UNRESOLVED, [ev.id]).model_copy(
                update={"review_id": earlier.id, "statement": f"{name}: {text}"}
            )
        )
        q = store.questions.add(
            question(t, [ev.id], h.id).model_copy(update={"review_id": earlier.id, "text": text})
        )
        respond(store, q.id, ResponseKind.GOOD_QUESTION, responder=ME)
        respond(store, q.id, ResponseKind.THUMBS_UP, responder=ME, note=f"{name} answer noted")
        ids[name] = q.id
    return ids


def _no_secret(srcs: object) -> bool:
    return not any(str(s).startswith("mcp:journal") for s in srcs)  # type: ignore[attr-defined]


def _after_frame(store: Store, t: Target, earlier: str, hooks: MemoryHooks) -> ReviewContext:
    resumed = store.reviews.add(review(t).model_copy(update={"resumed_from": earlier}))
    return hooks.after_frame(ReviewContext(review=resumed, target=t))


def _texts(ctx: ReviewContext) -> str:
    return "\n".join(
        [
            *(a.text for a in ctx.answered_before),
            *(c.statement for c in ctx.claims),
            *(h.statement for h in ctx.hypotheses),
            *(s for e in ctx.evidence for src in e.sources for s in [src.excerpt or ""]),
            *(v.text for v in ctx.writing.valued_here),
            *ctx.writing.your_answers,
        ]
    )


def test_memory_leaves_out_what_a_policy_keeps_from_this_model() -> None:
    with Store.open() as store:
        t = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        ids = _seed(store, t)
        hooks = MemoryHooks(store, allowed=_no_secret)
        ctx = _after_frame(store, t, ids["earlier"], hooks)

        shown = _texts(ctx)
        assert SECRET_TEXT not in shown
        assert "secret answer" not in shown
        # The public line of work still comes through, in every part memory fills.
        assert [a.text for a in ctx.answered_before] == [PUBLIC_TEXT]
        assert [v.text for v in ctx.writing.valued_here] == [PUBLIC_TEXT]
        assert any("public answer noted" in c.statement for c in ctx.claims)
        assert [h.statement for h in ctx.hypotheses] == [f"public: {PUBLIC_TEXT}"]
        # What was carried is declared, and what was withheld is counted once per item.
        assert f"{TRACKER}/fills.json" in hooks.carried_sources
        assert not any(s.startswith("mcp:journal") for s in hooks.carried_sources)
        assert hooks.report()["withheld_by_source_policy"] == 3  # question, answer, hypothesis
        assert ctx.writing.valued_shape.count == 2  # counts only, never the text


def test_without_a_policy_memory_carries_everything_as_before() -> None:
    with Store.open() as store:
        t = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        ids = _seed(store, t)
        hooks = MemoryHooks(store)
        ctx = _after_frame(store, t, ids["earlier"], hooks)
        assert SECRET_TEXT in _texts(ctx)
        assert {a.text for a in ctx.answered_before} == {SECRET_TEXT, PUBLIC_TEXT}
        assert len(ctx.hypotheses) == 2
        assert hooks.report()["withheld_by_source_policy"] == 0
        assert SECRET in hooks.carried_sources


def _review_prompts(policy: dict[str, SourcePolicy]) -> tuple[ReviewStatus, str, list[list[str]]]:
    provider = ScriptedProvider(tracker_handlers())
    settings = Settings(
        default_model=ModelChoice(provider=ProviderKind.MOCK, model="mock-1"),
        source_policies=policy,
    )
    declared: list[list[str]] = []
    with Store.open() as store:
        ready_store(store)
        gateway = Gateway(store, settings, {ProviderKind.MOCK: provider})
        complete = gateway.complete

        async def spy(request, *, provider=None, sources=(), **rest):  # type: ignore[no-untyped-def]
            declared.append(list(sources))
            return await complete(request, provider=provider, sources=sources, **rest)

        gateway.complete = spy  # type: ignore[method-assign]
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
        _seed(store, target)
        r = create_review(store, target, requested_by=ME)
        engine = build_engine(
            store, r, tracker_config(provider, gateway=gateway, provider_kind=ProviderKind.MOCK)
        )
        done = asyncio.run(ReviewLoop(store, engine).run(r.id))
        prompts = "\n".join(m.content for req in provider.requests for m in req.messages)
        return done.status, prompts, declared


def test_a_never_policy_keeps_an_earlier_answer_out_of_every_prompt() -> None:
    status, prompts, declared = _review_prompts({"mcp:journal": SourcePolicy.NEVER})
    assert status is ReviewStatus.DONE
    assert SECRET_TEXT not in prompts
    assert "secret answer noted" not in prompts
    assert PUBLIC_TEXT in prompts  # the rest of memory still reaches the model
    assert not any(s.startswith("mcp:journal") for srcs in declared for s in srcs)


def test_carried_content_is_declared_so_the_model_layer_checks_it() -> None:
    status, prompts, declared = _review_prompts({})
    assert status is ReviewStatus.DONE
    assert SECRET_TEXT in prompts
    # The prompts that carry it name where it came from, like what this review read.
    assert any(SECRET in srcs for srcs in declared)


def test_an_answer_carries_the_sources_of_the_question_it_quotes() -> None:
    with Store.open() as store:
        t = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        ids = _seed(store, t)
        q: Question = store.questions.require(ids["secret"])
        (claim,) = [c for c in store.claims.find(target_id=t.id) if q.text in c.statement]
        hooks = MemoryHooks(store, allowed=_no_secret)
        # The claim's own source is the user; what it quotes came from the journal.
        assert SECRET in hooks._claim_sources(claim)
