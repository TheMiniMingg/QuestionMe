"""Roadmap v3 operator controls that were missing (roadmap coverage audit, round 1):

* **Scope**: topics and files a review covers or leaves out, per review (CLI, MCP) and as
  standing defaults in settings, enforced in code (topics before the exam gate, files at
  the connectors).
* **Preview**: scope, what it may read, models and estimated cost before an on-demand run,
  on by default; the estimate never exceeds the review's cap.
"""

from __future__ import annotations

import asyncio
import json
from decimal import Decimal
from pathlib import Path

import pytest
import typer
from typer.testing import CliRunner

from questionme.config.settings import ProviderKind, ReviewDefaults, Settings, save_settings
from questionme.connectors.base import AccessDeniedError
from questionme.connectors.files import FilesConnector, file_locator
from questionme.interfaces.cli.app import build_app
from questionme.review.engine import build_engine
from questionme.review.loop import ReviewLoop
from questionme.review.preview import build_preview
from questionme.review.scope import (
    ScopeError,
    ScopeGuard,
    apply_domains,
    path_allowed,
    path_in_target,
    resolve_domain,
)
from questionme.review.service import create_review, resolve_target
from questionme.schemas import (
    Actor,
    BudgetUsage,
    Domain,
    Review,
    ReviewDepth,
    ReviewScope,
    ReviewStatus,
    StopReason,
    TargetKind,
)
from questionme.store import Store
from review_fakes import TRACKER, ScriptedProvider, ready_store, tracker_config, tracker_handlers

runner = CliRunner()
app = build_app()


# --------------------------------------------------------------------------------------
# Topics
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "domain"),
    [
        ("valuation", Domain.VALUATION),
        ("Quant-Backtesting", Domain.QUANT_BACKTESTING),
        ("13", Domain.VALUATION),
        ("0", Domain.CORE_REASONING),
        ("backtesting", Domain.QUANT_BACKTESTING),  # a pack id
        ("data_integrity", Domain.DATA_SYSTEMS_INTEGRITY),
        ("credit_capital_structure", Domain.FIXED_INCOME_CREDIT),  # an old slug
    ],
)
def test_topics_by_slug_number_or_pack_id(text: str, domain: Domain) -> None:
    assert resolve_domain(text) is domain


def test_unknown_topic_says_what_to_type() -> None:
    with pytest.raises(ScopeError, match="no topic named"):
        resolve_domain("astrology")
    with pytest.raises(ScopeError):
        resolve_domain("31")


def test_only_and_skip_topics() -> None:
    mapped = [Domain.QUANT_BACKTESTING, Domain.DATA_SYSTEMS_INTEGRITY]
    on, out = apply_domains(ReviewScope(skip_domains=[Domain.QUANT_BACKTESTING]), mapped)
    assert on == [Domain.DATA_SYSTEMS_INTEGRITY]
    assert out == [Domain.QUANT_BACKTESTING]
    # "Only" adds a topic the map did not pick and leaves the others out.
    on, out = apply_domains(ReviewScope(domains=[Domain.VALUATION]), mapped)
    assert on == [Domain.VALUATION]
    assert out == mapped
    on, out = apply_domains(
        ReviewScope(domains=[Domain.VALUATION], skip_domains=[Domain.VALUATION]), mapped
    )
    assert on == []
    assert set(out) == {*mapped, Domain.VALUATION}


# --------------------------------------------------------------------------------------
# Files
# --------------------------------------------------------------------------------------


def test_paths_inside_the_target() -> None:
    root = file_locator("/work/engine")
    assert path_in_target(file_locator("/work/engine/src/a.py"), root) == "src/a.py"
    assert path_in_target(root, root) is None
    assert path_in_target(file_locator("/elsewhere/b.py"), root) == "elsewhere/b.py"
    assert path_in_target("git:/work/repo@main:src/a.py", None) == "src/a.py"
    assert path_in_target("github:o/r@abc123:tests/t.py", None) == "tests/t.py"
    assert path_in_target("git:/work/repo@a..b", None) is None  # a diff: one item
    assert path_in_target("mcp:mingstreet/get_journal", None) is None
    assert path_in_target("https://example.com/x", None) is None


@pytest.mark.parametrize(
    ("scope", "path", "ok"),
    [
        (ReviewScope(skip_paths=["tests/*"]), "tests/a/b.py", False),
        (ReviewScope(skip_paths=["tests/*"]), "src/tests.py", True),
        (ReviewScope(skip_paths=["*.ipynb"]), "notebooks/x.ipynb", False),
        (ReviewScope(skip_paths=["node_modules"]), "web/node_modules/a.js", False),
        (ReviewScope(skip_paths=["data/raw/"]), "data/raw/2026.csv", False),
        (ReviewScope(paths=["src/*"]), "src/engine/rules.py", True),
        (ReviewScope(paths=["src/*"]), "README.md", False),
        (ReviewScope(paths=["*.py"], skip_paths=["*_test.py"]), "a_test.py", False),
        (ReviewScope(paths=["*.py"]), None, True),  # not a file: never limited
    ],
)
def test_file_patterns(scope: ReviewScope, path: str | None, ok: bool) -> None:
    assert path_allowed(scope, path) is ok


def _folder(tmp_path: Path) -> Path:
    root = tmp_path / "engine"
    (root / "src").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "src" / "rules.py").write_text("THRESHOLD = 3\n")
    (root / "tests" / "test_rules.py").write_text("assert True\n")
    (root / "README.md").write_text("engine\n")
    return root


def test_guard_never_lists_or_reads_files_outside_the_scope(tmp_path: Path) -> None:
    root = _folder(tmp_path)
    inner = FilesConnector([root])
    guard = ScopeGuard(inner, ReviewScope(skip_paths=["tests/*"]), file_locator(root))
    listed = asyncio.run(guard.list_items(file_locator(root)))
    names = sorted(Path(r.locator.removeprefix("file:")).name for r in listed)
    assert names == ["README.md", "rules.py"]
    with pytest.raises(AccessDeniedError, match="outside this review's scope"):
        asyncio.run(guard.fetch(file_locator(root / "tests" / "test_rules.py")))
    assert not guard.can_read(file_locator(root / "tests" / "test_rules.py"))
    item = asyncio.run(guard.fetch(file_locator(root / "src" / "rules.py")))
    assert "THRESHOLD" in (item.text or "")

    only = ScopeGuard(inner, ReviewScope(paths=["src/*"]), file_locator(root))
    listed = asyncio.run(only.list_items(file_locator(root)))
    assert [Path(r.locator).name for r in listed] == ["rules.py"]
    # A folder on the way to an included file can still be listed.
    assert asyncio.run(only.list_items(file_locator(root / "src")))


def test_guard_listing_is_not_used_up_by_skipped_files(tmp_path: Path) -> None:
    root = tmp_path / "web"
    (root / "node_modules").mkdir(parents=True)
    for i in range(150):
        (root / "node_modules" / f"m{i:03}.js").write_text("x")
    (root / "app.py").write_text("print(1)\n")
    guard = ScopeGuard(
        FilesConnector([root]), ReviewScope(skip_paths=["node_modules"]), file_locator(root)
    )
    listed = asyncio.run(guard.list_items(file_locator(root), limit=100))
    assert [Path(r.locator).name for r in listed] == ["app.py"]


# --------------------------------------------------------------------------------------
# In a review
# --------------------------------------------------------------------------------------


def _run(store: Store, scope: ReviewScope | None = None, **overrides: object) -> Review:
    provider = ScriptedProvider(tracker_handlers())
    target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE, tags=["backtest", "engine"])
    review = create_review(store, target, requested_by=Actor.user(), scope=scope)
    engine = build_engine(store, review, tracker_config(provider, **overrides))
    return asyncio.run(ReviewLoop(store, engine).run(review.id))


def test_a_left_out_topic_is_never_questioned_and_says_so() -> None:
    with Store.open() as store:
        ready_store(store)
        review = _run(store, ReviewScope(skip_domains=[Domain.DATA_SYSTEMS_INTEGRITY]))
        assert review.status is ReviewStatus.DONE, review.error
        assert review.scope.skip_domains == [Domain.DATA_SYSTEMS_INTEGRITY]
        cov = review.coverage
        assert cov is not None
        assert cov.left_out == [Domain.DATA_SYSTEMS_INTEGRITY]
        assert Domain.DATA_SYSTEMS_INTEGRITY not in cov.not_inspected
        assert Domain.DATA_SYSTEMS_INTEGRITY not in cov.not_examined
        assert Domain.DATA_SYSTEMS_INTEGRITY not in cov.questioned
        questions = [store.questions.require(i) for i in review.question_ids]
        assert questions
        assert all(Domain.DATA_SYSTEMS_INTEGRITY not in q.domains for q in questions)
        assert all(not (q.provenance.check_id or "").startswith("DATA-INT") for q in questions)

        from questionme.review.render import review_view

        view = review_view(store, review)
        assert "Left out as you asked: " in view["coverage"]
        assert view["scope"] == {"skip_domains": ["data_systems_integrity"]}


def test_standing_defaults_apply_to_every_review() -> None:
    with Store.open() as store:
        ready_store(store)
        defaults = ReviewScope(skip_domains=[Domain.QUANT_BACKTESTING])
        review = _run(store, None, scope_defaults=defaults)
        assert review.status is ReviewStatus.DONE, review.error
        assert review.scope.empty  # the review's own scope stays as asked
        assert review.coverage is not None
        assert review.coverage.left_out == [Domain.QUANT_BACKTESTING]


def test_file_patterns_wrap_every_connector(tmp_path: Path) -> None:
    root = _folder(tmp_path)
    with Store.open() as store:
        target = resolve_target(store, str(root))
        review = create_review(
            store, target, requested_by=Actor.user(), scope=ReviewScope(skip_paths=["tests/*"])
        )
        provider = ScriptedProvider(tracker_handlers())
        engine = build_engine(
            store, review, tracker_config(provider, connectors=[FilesConnector([root])])
        )
        assert engine.toolbox is not None
        conns = list(engine.toolbox.connectors)
        assert conns
        assert all(isinstance(c, ScopeGuard) for c in conns)
        assert not engine.toolbox.connectors[0].can_read(
            file_locator(root / "tests" / "test_rules.py")
        )


# --------------------------------------------------------------------------------------
# Preview
# --------------------------------------------------------------------------------------


def _mock_settings(**review: object) -> Settings:
    settings = Settings.model_validate(
        {"default_model": {"provider": "mock", "model": "mock-1"}, "review": review}
    )
    save_settings(settings)
    return settings


def test_preview_says_scope_reads_models_and_a_capped_estimate() -> None:
    settings = _mock_settings(skip_domains=["valuation"], skip_paths=["node_modules"])
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        preview = build_preview(
            store,
            settings,
            target,
            depth=ReviewDepth.QUICK,
            max_questions=None,
            scope=ReviewScope(skip_paths=["tests/*"]),
        )
    assert preview.questions == (3, 5)
    assert preview.scope.skip_domains == [Domain.VALUATION]
    assert preview.scope.skip_paths == ["tests/*", "node_modules"]
    assert preview.models == ["mock mock-1"]
    assert preview.topics_on == []  # no exam passed yet
    assert preview.topics_waiting >= 29  # every topic but the one left out
    assert Decimal(0) < preview.cost_low <= preview.cost_high <= preview.cap
    assert preview.cap == settings.spend.per_review_usd
    text = "\n".join(preview.lines())
    assert "About to review" in text
    assert "estimated cost" in text
    assert "this review stops at $2.00" in text
    assert "never reads files matching: tests/* node_modules" in text
    data = preview.as_dict()
    assert data["review_cap_usd"] == "2.00"
    assert data["scope"]["skip_paths"] == ["tests/*", "node_modules"]
    json.dumps(data)  # plain data for the MCP result


def test_preview_estimate_uses_past_reviews_and_never_exceeds_the_cap() -> None:
    settings = _mock_settings()
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        for cost in ("0.40", "0.60", "5.00"):
            review = create_review(store, target, requested_by=Actor.user())
            store.reviews.update(
                review.model_copy(
                    update={
                        "status": ReviewStatus.DONE,
                        "stop_reason": StopReason.NO_MATERIAL_CHANGE,
                        "budget_used": BudgetUsage(cost_usd=Decimal(cost)),
                    }
                )
            )
        preview = build_preview(
            store,
            settings,
            target,
            depth=ReviewDepth.STANDARD,
            max_questions=4,
            scope=ReviewScope(),
        )
    assert preview.questions == (4, 4)
    assert preview.cost_low == Decimal("0.40")
    assert preview.cost_high == Decimal("2.00")  # capped: $5 was never possible now
    assert "last 3 reviews" in preview.cost_basis


def test_the_typical_estimate_counts_each_calls_thinking() -> None:
    """The measured review size had a person answering each step, so it holds no thinking.
    Opus 5.5 thinks about 2,700 tokens a call (its exam run) and cannot turn it off: at 40
    to 80 calls that is most of a review's cost."""
    from questionme.review.preview import estimate

    settings = Settings.model_validate(
        {"default_model": {"provider": "anthropic", "model": "claude-opus-5-5"}}
    )
    with Store.open() as store:
        low, high, basis = estimate(store, settings, ReviewDepth.STANDARD, Decimal(100))
    # 150,000 in and 10,000 + 40 x 2,700 out at $4 / $20; 500,000 in and 30,000 + 80 x 2,700.
    assert low == Decimal("2.96")
    assert high == Decimal("6.92")
    assert "your model's price" in basis
    save_settings(settings)
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        preview = build_preview(
            store, settings, target, depth=ReviewDepth.STANDARD, max_questions=None,
            scope=ReviewScope(),
        )  # fmt: skip
    assert preview.reaches_cap
    text = "\n".join(preview.lines())
    assert "will likely stop at $2.00" in text
    assert "$2.00 to $2.00" not in text
    assert preview.as_dict()["likely_stops_at_cap"] is True


def test_preview_with_the_month_used_up_warns() -> None:
    settings = _mock_settings()
    settings = settings.model_copy(
        update={"spend": settings.spend.model_copy(update={"monthly_usd": Decimal(0)})}
    )
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        preview = build_preview(
            store, settings, target, depth=ReviewDepth.STANDARD, max_questions=None,
            scope=ReviewScope(),
        )  # fmt: skip
    assert preview.cap == 0
    assert preview.cost_high == 0
    assert any("used up" in n for n in preview.notes)


def _real_model_settings() -> Settings:
    settings = Settings.model_validate(
        {"default_model": {"provider": "anthropic", "model": "claude-sonnet-5-5"}}
    )
    save_settings(settings)
    return settings


def test_preview_warns_when_no_exam_is_passed_yet() -> None:
    """Check finding H1: a new user's review asks nothing about its subject until the exams
    are taken; the preview says so before anything is spent (not for the mock provider,
    which takes no exams)."""
    with Store.open() as store:
        target = resolve_target(store, TRACKER, kind=TargetKind.ENGINE)
        real = build_preview(
            store, _real_model_settings(), target, depth=ReviewDepth.QUICK,
            max_questions=None, scope=ReviewScope(),
        )  # fmt: skip
        mock = build_preview(
            store, _mock_settings(), target, depth=ReviewDepth.QUICK,
            max_questions=None, scope=ReviewScope(),
        )  # fmt: skip
    assert real.topics_on == []
    assert any("No topic's exam is passed" in n for n in real.notes)
    assert "questionme exams run" in "\n".join(real.lines())
    assert not any("No topic's exam is passed" in n for n in mock.notes)


def test_cli_review_yes_still_warns_before_anything_is_spent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`--yes` (what the Mac app runs) skips the preview, so the note is printed on its own
    before the review is created."""
    _real_model_settings()
    monkeypatch.setattr("questionme.review.service.get_engine_factory", lambda: _Factory())

    def stop(*args: object, **kwargs: object) -> object:
        raise typer.Exit(code=5)

    monkeypatch.setattr("questionme.review.service.create_review", stop)
    result = runner.invoke(app, ["review", TRACKER, "--yes"])
    assert result.exit_code == 5, result.output
    assert "No topic's exam is passed for your model yet" in result.output
    assert "About to review" not in result.output


# --------------------------------------------------------------------------------------
# Command line and settings
# --------------------------------------------------------------------------------------


class _Factory:
    def __call__(self, *args: object) -> object:  # pragma: no cover - never runs a review
        raise AssertionError("not expected to run")


def test_cli_preview_can_be_declined(monkeypatch: pytest.MonkeyPatch) -> None:
    _mock_settings()
    monkeypatch.setattr("questionme.interfaces.cli.commands.review._at_terminal", lambda: True)
    monkeypatch.setattr("questionme.review.service.get_engine_factory", lambda: _Factory())
    result = runner.invoke(app, ["review", TRACKER, "--skip-domain", "13"], input="n\n")
    assert result.exit_code == 0, result.output
    assert "About to review" in result.output
    assert "leaves out: valuation" in result.output.lower()
    assert "Not started." in result.output
    with Store.open() as store:
        assert store.reviews.count() == 0


def test_cli_rejects_an_unknown_topic() -> None:
    _mock_settings()
    result = runner.invoke(app, ["review", TRACKER, "--skip-domain", "astrology", "--yes"])
    assert result.exit_code == 2
    assert "no topic named" in result.output


def test_settings_set_preview_and_standing_skips() -> None:
    _mock_settings()
    assert runner.invoke(app, ["settings", "set", "preview", "off"]).exit_code == 0
    result = runner.invoke(app, ["settings", "set", "skip-domains", "valuation, 3"])
    assert result.exit_code == 0, result.output
    result = runner.invoke(app, ["settings", "set", "skip-files", "node_modules, *.ipynb"])
    assert result.exit_code == 0, result.output
    from questionme.config.settings import load_settings

    review = load_settings().review
    assert review == ReviewDefaults(
        preview=False,
        skip_domains=[Domain.VALUATION, Domain.QUANT_BACKTESTING],
        skip_paths=["node_modules", "*.ipynb"],
    )
    shown = runner.invoke(app, ["settings"]).output
    assert "Reviews you start:" in shown
    assert "node_modules, *.ipynb" in shown
    assert runner.invoke(app, ["settings", "reset", "skip-files"]).exit_code == 0
    assert load_settings().review.skip_paths == []
    assert runner.invoke(app, ["settings", "set", "skip-domains", "none"]).exit_code == 0
    assert load_settings().review.skip_domains == []
    bad = runner.invoke(app, ["settings", "set", "preview", "maybe"])
    assert bad.exit_code == 2


def test_provider_kind_values_match_exam_rows() -> None:
    # The preview looks exam rows up by provider name; settings store the same value.
    assert ProviderKind.MOCK.value == "mock"


# --------------------------------------------------------------------------------------
# MCP
# --------------------------------------------------------------------------------------


def _call(server: object, name: str, **args: object) -> dict:
    import anyio
    from mcp.shared.memory import create_connected_server_and_client_session

    async def go() -> object:
        async with create_connected_server_and_client_session(server) as client:  # type: ignore[arg-type]
            return await client.call_tool(name, args)

    result = anyio.run(go)
    return json.loads(result.content[0].text)  # type: ignore[attr-defined]


def test_mcp_preview_only_starts_nothing() -> None:
    from questionme.interfaces.mcp_server import create_server

    _mock_settings()
    with Store.open() as store:
        server = create_server(store)
        out = _call(server, "review_target", target=TRACKER, preview_only=True)
        assert out["started"] is False
        assert out["preview"]["review_cap_usd"] == "2.00"
        assert store.reviews.count() == 0

        bad = _call(server, "review_target", target=TRACKER, skip_domains=["astrology"])
        assert "no topic named" in json.dumps(bad)
        assert store.reviews.count() == 0
