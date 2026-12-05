"""``questionme scan``: list what QuestionMe can see, then watch what you pick.

Scanning makes no model call and changes nothing; picking allows (when needed) and watches.
The private add-on's lists (Top Picks, positions, engines) appear only where it is offered,
and the public build never names it.
"""

from __future__ import annotations

import asyncio
import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest

from questionme.config.paths import data_dir
from questionme.config.settings import (
    ModelChoice,
    ProviderKind,
    Settings,
    load_settings,
    save_settings,
)
from questionme.connectors.base import AccessDeniedError, FetchedItem
from questionme.connectors.github import GitHubConnector
from questionme.connectors.registry import FetchOutcome
from questionme.i18n import set_language
from questionme.schedule import scan as sc
from questionme.schedule.watch import WatchSettings, watch, watch_settings
from questionme.schemas import (
    Actor,
    ActorKind,
    BudgetUsage,
    Review,
    ReviewBudget,
    ReviewStatus,
    SourceKind,
    SourceRef,
    StopReason,
    Target,
    TargetKind,
    utcnow,
)
from questionme.store import Store

MOCK = ModelChoice(provider=ProviderKind.MOCK, model="mock")


def settings(**connectors: Any) -> Settings:
    out = Settings(default_model=MOCK, connectors=connectors)
    save_settings(out)
    return load_settings()


def run(cfg: Settings, **kwargs: Any) -> sc.ScanResult:
    return asyncio.run(sc.scan(data_dir(), cfg, **kwargs))


def group(result: sc.ScanResult, gid: str) -> sc.ScanGroup:
    found = [g for g in result.groups if g.id == gid]
    assert found, f"no {gid} group in {[g.id for g in result.groups]}"
    return found[0]


def item(result: sc.ScanResult, locator: str) -> sc.ScanItem:
    found = [i for i in result.items if i.locator == locator]
    assert len(found) == 1, f"{locator}: {[i.locator for i in result.items]}"
    return found[0]


def finished(store: Store, target_id: str, usd: str, *, days_ago: int = 1) -> None:
    when = utcnow() - timedelta(days=days_ago)
    store.reviews.add(
        Review(
            id=Review.make_id(),
            target_id=target_id,
            requested_by=Actor(kind=ActorKind.USER),
            status=ReviewStatus.DONE,
            started_at=when - timedelta(minutes=5),
            finished_at=when,
            stop_reason=StopReason.NO_MATERIAL_CHANGE,
            budget=ReviewBudget(max_cost_usd=Decimal("5")),
            budget_used=BudgetUsage(cost_usd=Decimal(usd)),
        )
    )


@pytest.fixture
def code(tmp_path: Path) -> Path:
    """An allowed folder holding two projects, a plain folder and some to skip."""
    root = tmp_path / "code"
    (root / "alpha" / ".git").mkdir(parents=True)
    (root / "beta").mkdir()
    (root / "beta" / "pyproject.toml").write_text("[project]\nname = 'beta'\n")
    (root / "notes").mkdir()  # no project marker: not listed
    (root / "nested" / "gamma").mkdir(parents=True)  # two levels down: listed
    (root / "nested" / "gamma" / "README.md").write_text("# gamma\n")
    (root / ".hidden" / "proj").mkdir(parents=True)
    (root / ".hidden" / "proj" / "package.json").write_text("{}")
    (root / "node_modules" / "dep").mkdir(parents=True)
    (root / "node_modules" / "dep" / "package.json").write_text("{}")
    (root / "credentials").mkdir()  # a secret-looking name: never listed
    (root / "credentials" / "README.md").write_text("no\n")
    return root.resolve()


# -- the lists ---------------------------------------------------------------------------


def test_folders_list_the_root_and_the_projects_inside_it(code: Path) -> None:
    result = run(settings(files_roots=[str(code)]), offline=True)
    folders = group(result, "folders")
    names = [i.name for i in folders.items]
    assert names == ["code", "alpha", "beta", "gamma"]
    root = folders.items[0]
    assert root.locator == f"file:{code}"
    assert root.allowed
    assert root.state == "new"
    assert root.watchable
    # A git folder inside an allowed folder is read as files there, so it is never shown as
    # "not allowed" though only the folder was allowed.
    alpha = item(result, f"file:{code / 'alpha'}")
    assert alpha.allowed
    assert alpha.facts == {"git": True}
    assert "notes" not in names
    assert "proj" not in names
    assert "dep" not in names
    assert "credentials" not in names


def test_a_folder_allowed_as_a_git_repository_is_listed_once(code: Path) -> None:
    alpha = code / "alpha"
    result = run(
        settings(files_roots=[str(code)], git_repos=[str(alpha)], web_domains=[]),
        offline=True,
    )
    assert not [g for g in result.groups if g.id == "git"]  # the folder row covers it
    assert item(result, f"git:{alpha}").kind == "git"  # the git spelling, now allowed


def test_a_cap_on_each_folder_says_how_many_more(
    code: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sc, "MAX_PER_ROOT", 2)
    result = run(settings(files_roots=[str(code)]), offline=True)
    folders = group(result, "folders")
    assert len(folders.items) == 2
    assert folders.more == 2


def test_web_tools_and_github_allowed_lists() -> None:
    cfg = settings(
        github_repos=["fake-owner/fake-repo"],
        web_domains=["example.com", "*.example.org"],
        mcp_servers=[
            {"name": "tools", "transport": "stdio", "command": "fake", "allowed_tools": ["a"]}
        ],
    )
    result = run(cfg, offline=True)
    web = group(result, "web")
    assert [i.locator for i in web.items] == ["https://example.com"]  # no wildcard row
    gh = item(result, "github:fake-owner/fake-repo")
    assert gh.allowed
    assert gh.where == "github.com/fake-owner/fake-repo"
    tools = item(result, "mcp:tools")
    assert tools.kind == "tools"
    assert tools.facts == {"tools": 1}


def test_a_github_token_adds_the_repositories_it_can_read_as_not_allowed() -> None:
    cfg = settings(github_repos=["fake-owner/fake-repo"], github_token_secret="FAKE_TOKEN")

    async def lister() -> list[dict[str, Any]]:
        return [
            {"full_name": "Fake-Owner/fake-repo", "private": False},  # allowed already
            {"full_name": "fake-owner/other", "private": True},
            {"full_name": "fake-owner/old", "archived": True},
            {"full_name": "not-a-repo"},
        ]

    result = run(cfg, github_lister=lister)
    gh = group(result, "github")
    assert [i.locator for i in gh.items] == [
        "github:fake-owner/fake-repo",
        "github:fake-owner/other",
    ]
    other = gh.items[1]
    assert not other.allowed
    assert other.facts == {"private": True}
    # Offline, the token is never used.
    called: list[int] = []

    async def counted() -> list[dict[str, Any]]:
        called.append(1)
        return []

    run(cfg, offline=True, github_lister=counted)
    assert called == []


def test_a_github_error_is_shown_on_its_group() -> None:
    from questionme.connectors.base import ConnectorError

    cfg = settings(github_repos=["fake-owner/fake-repo"])

    async def broken() -> list[dict[str, Any]]:
        raise ConnectorError("GitHub said 401")

    gh = group(run(cfg, github_lister=broken), "github")
    assert gh.error == "GitHub said 401"
    assert [i.locator for i in gh.items] == ["github:fake-owner/fake-repo"]

    async def odd() -> list[dict[str, Any]]:
        raise RuntimeError("token=placeholder-secret")

    gh = group(run(cfg, github_lister=odd), "github")
    assert gh.error == "unexpected RuntimeError"  # never the text of an unknown error


def test_an_empty_setup_lists_nothing_and_still_prices_a_review() -> None:
    result = run(settings())
    assert result.groups == []
    assert result.costs.basis in ("typical", "guess")
    data = result.as_dict()
    assert data["schema"] == 1
    assert data["groups"] == []
    assert data["costs"]["weekly_per_month"] == "4.33"


# -- states and costs --------------------------------------------------------------------


def test_rows_say_watched_reviewed_or_new_with_their_own_costs(code: Path) -> None:
    cfg = settings(files_roots=[str(code)], web_domains=["example.com"])
    with Store.open(data_dir()) as store:
        beta = Target.create(TargetKind.REPO, f"file:{code / 'beta'}", "beta")
        store.targets.add(beta)
        finished(store, beta.id, "0.40")
        finished(store, beta.id, "0.90", days_ago=2)
        alpha = Target.create(TargetKind.REPO, f"git:{code / 'alpha'}", "alpha")
        store.targets.add(alpha)
        watch(store, alpha, WatchSettings())
        page = Target.create(TargetKind.OTHER, "https://example.com/pricing", "pricing")
        store.targets.add(page)
        finished(store, page.id, "0.30")
    result = run(cfg, offline=True)
    b = item(result, f"file:{code / 'beta'}")
    assert b.state == "reviewed"
    assert (b.cost_low, b.cost_high) == (Decimal("0.40"), Decimal("0.90"))
    assert b.last_review_usd == Decimal("0.40")
    # Watched as git:, listed as file: (the other spelling of the same folder).
    a = item(result, f"file:{code / 'alpha'}")
    assert a.state == "watched"
    assert a.target_id == alpha.id
    # A page reviewed before shows in its group though no list names it.
    p = item(result, "https://example.com/pricing")
    assert p.state == "reviewed"
    assert p.kind == "web"
    assert [i.locator for i in result.pickable()] == [
        f"file:{code}",
        f"file:{code / 'beta'}",
        f"file:{code / 'nested' / 'gamma'}",
        "https://example.com",
        "https://example.com/pricing",
    ]
    # Three reviews with a cost: the general range comes from them (no guess).
    assert result.costs.basis == "history"
    assert result.costs.history_count == 3
    assert (result.costs.review_low, result.costs.review_high) == (
        Decimal("0.30"),
        Decimal("0.90"),
    )
    new = item(result, f"file:{code}")
    assert (new.cost_low, new.cost_high) == (Decimal("0.30"), Decimal("0.90"))


def test_costs_never_go_above_the_limit_for_scheduled_reviews(code: Path) -> None:
    from questionme.schedule.settings import load_schedule_settings, save_schedule_settings

    cfg = settings(files_roots=[str(code)])
    sched = load_schedule_settings(data_dir()).model_copy(
        update={"review_cost_usd": Decimal("0.50")}
    )
    save_schedule_settings(sched, data_dir())
    with Store.open(data_dir()) as store:
        t = Target.create(TargetKind.REPO, f"file:{code}", "code")
        store.targets.add(t)
        for usd in ("0.20", "1.40", "3.00"):
            finished(store, t.id, usd)
    result = run(cfg, offline=True)
    assert result.costs.scheduled_cap == Decimal("0.50")
    assert result.costs.review_high == Decimal("0.50")
    root = item(result, f"file:{code}")
    assert (root.cost_low, root.cost_high) == (Decimal("0.20"), Decimal("0.50"))
    assert root.last_review_usd in {Decimal("0.20"), Decimal("1.40"), Decimal("3.00")}
    low, high = sc.month_range([root])
    assert (low, high) == (Decimal("0.87"), Decimal("2.17"))  # x 52/12, rounded up


def test_scanning_makes_no_model_call_and_changes_nothing(code: Path) -> None:
    cfg = settings(files_roots=[str(code)], github_repos=["fake-owner/fake-repo"])
    before = load_settings().model_dump(mode="json")
    run(cfg, offline=True)
    with Store.open(data_dir()) as store:
        assert store.cost_records.find() == []
        assert store.targets.find() == []
        assert store.reviews.find() == []
    assert load_settings().model_dump(mode="json") == before


# -- trades: information only ----------------------------------------------------------


def test_trade_sources_show_for_information_only() -> None:
    now = utcnow()
    cfg = Settings(
        default_model=MOCK,
        trades={
            "enabled": True,
            "sources": [
                {
                    "name": "webull",
                    "kind": "webull_mcp",
                    "consented_at": now.isoformat(),
                    "key_secret": "FAKE_WEBULL_KEY",
                    "secret_secret": "FAKE_WEBULL_SECRET",
                    "webull_paper": True,
                },
                {
                    "name": "exports",
                    "kind": "file",
                    "path": "/tmp/fake-exports",
                    "consented_at": now.isoformat(),
                },
                {
                    "name": "off",
                    "kind": "file",
                    "path": "/tmp/fake-exports",
                    "enabled": False,
                    "consented_at": now.isoformat(),
                },
            ],
        },
    )
    save_settings(cfg)
    result = run(load_settings(), offline=True)
    trades = group(result, "trades")
    assert [i.name for i in trades.items] == ["webull", "exports"]
    assert all(not i.watchable for i in trades.items)
    assert trades.items[0].facts == {"broker": "webull_mcp", "paper": True}
    assert result.pickable() == []
    with pytest.raises(AssertionError):
        group(run(Settings(default_model=MOCK), offline=True), "trades")


# -- the private add-on's lists ----------------------------------------------------------


def _addon_answers(locators: list[str]) -> list[FetchOutcome]:
    def ok(loc: str, results: Any) -> FetchOutcome:
        return FetchOutcome(
            locator=loc,
            item=FetchedItem(
                source=SourceRef(kind=SourceKind.MCP_TOOL, locator=loc), data={"results": results}
            ),
        )

    picks = {
        "picks": [
            {"symbol": "FAKEA", "side": "call", "group": "momentum"},
            {"symbol": "$fakeb", "side": "put"},
            {"symbol": "FAKEA", "side": "call"},  # twice: one row
            {"symbol": "not a symbol!"},
        ],
        "total_picks": 5,
    }
    book = {
        "by_stock": [
            {"symbol": "FAKEC", "trades": [{"made_by": "Engine One"}, {"made_by": "Engine Two"}]},
            {"symbol": "FAKED", "trades": "odd"},
        ]
    }
    engines = {"compare": [{"id": "trend", "name": "Trend", "open": 3}, "...2 more items"]}
    return [ok(locators[0], picks), ok(locators[1], book), ok(locators[2], engines)]


def _with_addon(**connectors: Any) -> Settings:
    from questionme.onboarding import mingstreet as ms

    save_settings(
        ms.with_mingstreet(
            Settings(default_model=MOCK, connectors=connectors), "https://mcp.example.test/mcp"
        )
    )
    return load_settings()


def test_the_addon_lists_show_only_where_it_is_offered() -> None:
    cfg = _with_addon()
    seen: list[list[str]] = []

    async def fetch_all(locators: Any) -> list[FetchOutcome]:
        seen.append(list(locators))
        return _addon_answers(list(locators))

    result = run(cfg, mcp_fetch_all=fetch_all)
    assert len(seen) == 1
    assert all(loc.startswith("mcp:mingstreet/") for loc in seen[0])
    picks = group(result, "picks")
    assert [i.locator for i in picks.items] == [
        "mingstreet:top_pick/FAKEA",
        "mingstreet:top_pick/FAKEB",
    ]
    assert picks.items[0].facts == {"side": "call", "group": "momentum"}
    assert picks.more == 3
    pos = group(result, "positions")
    assert pos.items[0].facts == {"trades": 2, "engines": ["Engine One", "Engine Two"]}
    assert pos.items[1].facts == {"trades": 0, "engines": []}
    eng = group(result, "engines")
    assert [(i.locator, i.facts) for i in eng.items] == [("mingstreet:engine/trend", {"open": 3})]
    # The add-on's own tool server is not listed again as a plain tool server.
    assert not [g for g in result.groups if g.id == "tools"]
    # Offline, nothing is asked of it.
    seen.clear()
    offline = run(cfg, offline=True, mcp_fetch_all=fetch_all)
    assert seen == []
    assert not [g for g in offline.groups if g.id == "picks"]


def test_an_addon_read_that_fails_shows_on_its_group() -> None:
    cfg = _with_addon()

    async def fetch_all(locators: Any) -> list[FetchOutcome]:
        return [FetchOutcome(locator=loc, error="sign in again") for loc in locators]

    result = run(cfg, mcp_fetch_all=fetch_all)
    assert group(result, "picks").error == "sign in again"
    assert group(result, "engines").items == []

    async def odd(locators: Any) -> list[FetchOutcome]:
        return [
            FetchOutcome(
                locator=loc,
                item=FetchedItem(
                    source=SourceRef(kind=SourceKind.MCP_TOOL, locator=loc), data={"results": [1]}
                ),
            )
            for loc in locators
        ]

    result = run(cfg, mcp_fetch_all=odd)
    assert group(result, "picks").error == "the answer had an unexpected shape"


def test_a_closed_pick_shows_only_while_watched() -> None:
    cfg = _with_addon()
    with Store.open(data_dir()) as store:
        closed = Target.create(TargetKind.OTHER, "mingstreet:top_pick/FAKEZ", "Top Pick FAKEZ")
        store.targets.add(closed)
        finished(store, closed.id, "0.50")
        kept = Target.create(TargetKind.OTHER, "mingstreet:top_pick/FAKEY", "Top Pick FAKEY")
        store.targets.add(kept)
        watch(store, kept, WatchSettings())

    async def fetch_all(locators: Any) -> list[FetchOutcome]:
        return _addon_answers(list(locators))

    picks = [i.locator for i in group(run(cfg, mcp_fetch_all=fetch_all), "picks").items]
    assert "mingstreet:top_pick/FAKEY" in picks
    assert "mingstreet:top_pick/FAKEZ" not in picks


def test_the_public_build_never_names_the_addon(code: Path) -> None:
    cfg = settings(files_roots=[str(code)])
    with Store.open(data_dir()) as store:
        # Even a target left from an earlier install is not shown where it is not offered.
        old = Target.create(TargetKind.OTHER, "mingstreet:top_pick/FAKEA", "Top Pick FAKEA")
        store.targets.add(old)
        finished(store, old.id, "0.50")
    called: list[int] = []

    async def fetch_all(locators: Any) -> list[FetchOutcome]:
        called.append(1)
        return []

    result = run(cfg, mcp_fetch_all=fetch_all)
    assert called == []
    text = json.dumps(result.as_dict()) + sc.costs_note(result.costs)
    text += "".join(sc.item_detail(i) + sc.item_cost(i) for i in result.items)
    assert "mingstreet" not in text.lower()
    picked = sc.watch_picks(data_dir(), cfg, ["mingstreet:top_pick/FAKEA"])
    assert picked[0].error == "QuestionMe cannot watch this kind"


# -- picking -----------------------------------------------------------------------------


def test_picking_watches_and_allows_what_was_not_allowed(code: Path) -> None:
    cfg = settings(files_roots=[str(code)], github_repos=["fake-owner/fake-repo"])
    picked = sc.watch_picks(
        data_dir(),
        cfg,
        [
            str(code / "beta"),  # a path, as the terminal takes it
            "fake-owner/other",  # owner/repo: not allowed yet
            "github:fake-owner/fake-repo",
        ],
    )
    assert [p.error for p in picked] == [None, None, None]
    assert [p.allowed_now for p in picked] == [False, True, False]
    assert picked[1].locator == "github:fake-owner/other"
    assert picked[1].name == "fake-owner/other"
    assert "fake-owner/other" in load_settings().connector_settings().github_repos
    with Store.open(data_dir()) as store:
        for p in picked:
            assert p.target_id is not None
            target = store.targets.get(p.target_id)
            assert target is not None
            assert watch_settings(target) is not None
        assert store.reviews.find() == []  # picking starts no review
        assert store.cost_records.find() == []
    # Picking one that is watched already keeps its options.
    again = sc.watch_picks(data_dir(), load_settings(), [str(code / "beta")])
    assert again[0].already
    assert again[0].target_id == picked[0].target_id


def test_picking_keeps_a_folder_watched_under_its_other_spelling(code: Path) -> None:
    cfg = settings(files_roots=[str(code)])
    with Store.open(data_dir()) as store:
        t = Target.create(TargetKind.REPO, f"git:{code / 'alpha'}", "alpha")
        store.targets.add(t)
        watch(store, t, WatchSettings(weekly=False))
    picked = sc.watch_picks(data_dir(), cfg, [f"file:{code / 'alpha'}"])
    assert picked[0].already
    assert picked[0].target_id == t.id
    with Store.open(data_dir()) as store:
        kept = store.targets.get(t.id)
        assert kept is not None
        ws = watch_settings(kept)
        assert ws is not None
        assert ws.weekly is False


def test_picking_refuses_what_cannot_be_watched() -> None:
    cfg = settings(
        mcp_servers=[
            {"name": "tools", "transport": "stdio", "command": "fake", "allowed_tools": ["a"]}
        ]
    )
    picked = sc.watch_picks(
        data_dir(),
        cfg,
        ["trades:webull", "mcp:missing", "/no/such/folder", "mcp:tools"],
    )
    assert picked[0].error == "QuestionMe cannot watch this kind"
    assert picked[1].error == "no connected tool server named 'missing'"
    assert picked[2].error == "No such folder or file: /no/such/folder"
    assert picked[3].error is None
    with Store.open(data_dir()) as store:
        assert len([t for t in store.targets.find() if watch_settings(t) is not None]) == 1


def test_picking_an_addon_item_where_it_is_offered() -> None:
    cfg = _with_addon()
    picked = sc.watch_picks(data_dir(), cfg, ["mingstreet:top_pick/FAKEA", "mingstreet:nonsense/x"])
    assert picked[0].error is None
    assert picked[0].name == "Top Pick FAKEA"
    assert picked[1].error


# -- words ---------------------------------------------------------------------------------


def test_row_words_in_english_and_chinese(code: Path) -> None:
    row = sc.ScanItem(
        locator="github:fake-owner/other",
        name="fake-owner/other",
        kind="github",
        allowed=False,
        facts={"private": True},
        cost_low=Decimal("0.80"),
        cost_high=Decimal("1.00"),
        last_review_usd=Decimal("0.90"),
    )
    assert sc.item_detail(row) == (
        "private · new · not allowed yet: watching it lets QuestionMe read it"
    )
    assert sc.item_cost(row) == "about $0.80 to $1.00 a review (its last review cost $0.90)"
    assert sc.money_range(Decimal("1"), Decimal("1")) == "$1.00"
    set_language("zh-CN")
    try:
        assert "尚未允许读取" in sc.item_detail(row)
        assert sc.money_range(Decimal("0.8"), Decimal("1")) == "$0.80 至 $1.00"
    finally:
        set_language("en")


# -- GitHub: the token's own list -------------------------------------------------------


def _github(repos: list[dict[str, Any]], scopes: str | None = None) -> tuple[Any, list[Any]]:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        headers = {"x-oauth-scopes": scopes} if scopes is not None else {}
        page = int(request.url.params.get("page", "1"))
        return httpx.Response(200, json=repos[(page - 1) * 100 : page * 100], headers=headers)

    return httpx.MockTransport(handler), requests


def test_account_repos_lists_names_only_and_needs_a_token() -> None:
    repos = [
        {"full_name": f"fake-owner/r{i}", "private": i % 2 == 0, "pushed_at": None}
        for i in range(130)
    ]
    transport, requests = _github(repos)
    no_token = GitHubConnector([], transport=transport)
    assert asyncio.run(no_token.account_repos()) == []
    assert requests == []
    conn = GitHubConnector([], token=lambda: "placeholder", transport=transport)
    out = asyncio.run(conn.account_repos(limit=120))
    assert len(out) == 120
    assert out[0] == {
        "full_name": "fake-owner/r0",
        "private": True,
        "archived": False,
        "pushed_at": None,
    }
    assert [r.url.path for r in requests] == ["/user/repos", "/user/repos"]
    assert requests[0].url.params["sort"] == "pushed"


def test_account_repos_refuses_a_token_that_can_write() -> None:
    transport, _ = _github([{"full_name": "fake-owner/r"}], scopes="repo")
    conn = GitHubConnector([], token=lambda: "placeholder", transport=transport)
    with pytest.raises(AccessDeniedError, match="can write"):
        asyncio.run(conn.account_repos())


# -- audit round 1 -------------------------------------------------------------------------


def test_a_website_the_web_reader_refuses_gets_no_row() -> None:
    result = run(settings(web_domains=["192.0.2.7", "example.com"]), offline=True)
    assert [i.locator for i in group(result, "web").items] == ["https://example.com"]


def test_the_token_list_shows_sixty_and_says_how_many_more() -> None:
    cfg = settings(github_token_secret="FAKE_TOKEN")

    async def lister() -> list[dict[str, Any]]:
        return [{"full_name": f"fake-owner/r{i}"} for i in range(75)]

    gh = group(run(cfg, github_lister=lister), "github")
    assert len(gh.items) == sc.MAX_GITHUB
    assert gh.more == 15


def test_targets_reviewed_before_are_capped_per_group(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sc, "MAX_KNOWN", 2)
    cfg = settings()
    folder = tmp_path / "loose"
    folder.mkdir()
    with Store.open(data_dir()) as store:
        for i in range(3):
            page = Target.create(TargetKind.OTHER, f"https://example.com/p{i}", f"p{i}")
            store.targets.add(page)
            finished(store, page.id, "0.30")
        t = Target.create(TargetKind.REPO, f"file:{folder}", "loose")
        store.targets.add(t)
        finished(store, t.id, "0.30")
    result = run(cfg, offline=True)
    web = group(result, "web")
    assert len(web.items) == 2
    assert web.more == 1
    loose = item(result, f"file:{folder}")
    assert loose.kind == "folder"  # a folder, though no allowed folder lists it
    assert not loose.allowed  # nothing allows it now: picking it would


def test_picking_more_than_the_limits_allow_says_what_would_be_skipped(code: Path) -> None:
    from questionme.schedule.settings import load_schedule_settings, save_schedule_settings

    cfg = settings(files_roots=[str(code)])
    sched = load_schedule_settings(data_dir()).model_copy(update={"max_reviews_per_day": 2})
    save_schedule_settings(sched, data_dir())
    with Store.open(data_dir()) as store:
        t = Target.create(TargetKind.REPO, f"git:{code / 'alpha'}", "alpha")
        store.targets.add(t)
        watch(store, t, WatchSettings())
    result = run(cfg, offline=True)
    assert result.costs.reviews_per_day == 2
    assert result.costs.watched_weekly == 1
    picks = result.pickable()
    assert len(picks) == 3  # code, beta, gamma (alpha is watched)
    assert sc.picked_warnings(picks[:1], result.costs) == []
    words = sc.picked_month_note(picks[:2], result.costs)
    assert "That makes 3 Saturday reviews, over your limit of 2 scheduled reviews a day" in words
    # A month of them over what is left of the monthly limit.
    tight = sc.Costs(**{**result.costs.__dict__, "monthly_cap": Decimal("1.00")})
    (warning,) = sc.picked_warnings(picks[:1], tight)
    assert warning.startswith("Up to $4.33 a month is more than is left of your $1.00")


def test_the_trades_note_is_said_once_under_its_group() -> None:
    assert sc.GROUP_TITLES["trades"] == "Trades"
    assert "12:45 and 16:45 ET" in sc.GROUP_NOTES["trades"]
    row = sc.ScanItem(
        locator="trades:webull",
        name="webull",
        kind="trades",
        watchable=False,
        facts={"broker": "webull_mcp", "paper": False},
    )
    assert sc.item_detail(row) == "Webull (live)"


# -- audit round 2 -------------------------------------------------------------------------


def test_before_setup_there_is_no_crash_and_costs_are_not_known(code: Path) -> None:
    save_settings(Settings(connectors={"files_roots": [str(code)]}))  # no model yet
    result = run(load_settings(), offline=True)
    assert result.costs.basis == "none"
    assert result.costs.review_low is None
    root = item(result, f"file:{code}")
    assert root.cost_low is None
    assert sc.item_cost(root) == ""
    assert "No model is set up yet" in sc.costs_note(result.costs)
    assert result.as_dict()["costs"]["review_low"] is None


def test_addon_items_are_watched_for_saturday_only() -> None:
    cfg = _with_addon()
    picked = sc.watch_picks(data_dir(), cfg, ["mingstreet:position/FAKEC"])
    assert picked[0].error is None
    with Store.open(data_dir()) as store:
        assert picked[0].target_id is not None
        target = store.targets.get(picked[0].target_id)
        assert target is not None
        ws = watch_settings(target)
        assert ws is not None
        assert (ws.changes, ws.weekly) == (False, True)
    row = sc.ScanItem(locator="mingstreet:top_pick/FAKEA", name="Top Pick FAKEA", kind="pick")
    assert "Saturday review only" in sc.item_detail(row)
    assert sc.watch_options("file:/x").changes is True


def test_a_tool_server_allowing_no_tools_cannot_be_picked() -> None:
    cfg = settings(mcp_servers=[{"name": "empty", "transport": "stdio", "command": "fake"}])
    result = run(cfg, offline=True)
    row = item(result, "mcp:empty")
    assert not row.watchable
    assert result.pickable() == []
    (picked,) = sc.watch_picks(data_dir(), cfg, ["mcp:empty"])
    assert picked.error == "'empty' allows no tools, so a review of it reads nothing"


def test_a_row_for_information_only_says_no_state() -> None:
    row = sc.ScanItem(
        locator="mcp:empty", name="empty", kind="tools", watchable=False, facts={"tools": 0}
    )
    assert sc.item_detail(row) == "connected tool server, 0 tool(s) allowed"
