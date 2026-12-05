"""Registry routing, settings, dated snapshots and the Mingstreet exit targets (fake server)."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest

from questionme.config.paths import UnsafeLocationError
from questionme.connectors import ConnectorRegistry, ConnectorSettings, build_registry
from questionme.connectors.base import (
    AccessDeniedError,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.files import FilesConnector, file_locator
from questionme.connectors.mcp_client import McpConnector, McpServerConfig, mcp_locator
from questionme.connectors.mingstreet import (
    READ_TOOLS,
    parse_target,
    read_plan,
    resolve_read_plan,
    server_config,
)
from questionme.connectors.snapshots import (
    BlobStore,
    build_snapshot,
    snapshot_manifest,
    snapshot_target,
)
from questionme.connectors.untrusted import scan_for_instructions
from questionme.schemas import SnapshotItem, Target, TargetKind
from questionme.store import Store

from fake_mingstreet import FakeMingstreet

REPO_ROOT = Path(__file__).resolve().parents[2]


def mingstreet_registry(fake: FakeMingstreet, extra: list[str] | None = None) -> ConnectorRegistry:
    cfg = server_config(command="unused", allowed_tools=[*READ_TOOLS, *(extra or [])])
    return ConnectorRegistry([McpConnector(cfg, session_factory=fake.session)])


# -- registry ----------------------------------------------------------------------------


class LeakyConnector:
    name = "leaky"

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(name="leaky", description="x")

    def can_read(self, locator: str) -> bool:
        return True

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        return []

    async def fetch(self, locator: str) -> FetchedItem:  # pragma: no cover
        raise NotImplementedError

    def post_comment(self, text: str) -> None: ...


def test_registry_refuses_connectors_that_can_write() -> None:
    with pytest.raises(TypeError, match="write-like"):
        ConnectorRegistry([LeakyConnector()])  # type: ignore[list-item]


def test_registry_routes_and_refuses_unknown_locators(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("FAKEA note")
    registry = ConnectorRegistry([FilesConnector([tmp_path])])
    item = asyncio.run(registry.fetch(file_locator(tmp_path / "a.md")))
    assert item.text == "FAKEA note"
    with pytest.raises(AccessDeniedError):
        asyncio.run(registry.fetch("https://docs.example.com/x"))
    with pytest.raises(ValueError, match="already registered"):
        registry.add(FilesConnector([tmp_path]))


def test_build_registry_from_settings_makes_only_what_is_allowed(tmp_path: Path) -> None:
    assert build_registry(ConnectorSettings()).connectors == ()
    settings = ConnectorSettings(
        files_roots=[str(tmp_path)],
        git_repos=[str(tmp_path)],
        github_repos=["fake-owner/fake-repo"],
        github_token_secret="QM_TEST_GITHUB_TOKEN",
        web_domains=["docs.example.com"],
        mcp_servers=[server_config(url="https://mcp.example.com/mcp")],
    )
    registry = build_registry(settings, secrets=lambda name: None)
    names = [c.name for c in registry.connectors]
    assert names == ["files", "git", "github", "web", "mcp:mingstreet"]
    assert registry.hosts_contacted() == ["api.github.com", "docs.example.com", "mcp.example.com"]
    # Settings hold secret names only, so they are safe to show and save.
    assert "QM_TEST_GITHUB_TOKEN" in settings.model_dump_json()


def test_fetch_all_reports_failures_per_locator_in_order(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("FAKEA note")
    fake = FakeMingstreet()
    registry = mingstreet_registry(fake)
    registry.add(FilesConnector([tmp_path]))
    locators = [
        mcp_locator("mingstreet", "get_stock", {"ticker": "FAKEA"}),
        file_locator(tmp_path / "a.md"),
        mcp_locator("mingstreet", "place_order", {"symbol": "FAKEA", "quantity": 1}),
        "https://not-allowed.example.com/",
        mcp_locator("mingstreet", "get_data_health", {"problems_only": True}),
    ]
    outcomes = asyncio.run(registry.fetch_all(locators))
    assert [o.locator for o in outcomes] == locators
    assert [o.ok for o in outcomes] == [True, True, False, False, True]
    assert outcomes[2].denied
    assert outcomes[3].denied
    assert "place_order" not in fake.tool_names()


# -- snapshots ---------------------------------------------------------------------------


def test_snapshot_records_every_source_dated_and_chains_to_the_last_one(tmp_path: Path) -> None:
    fake = FakeMingstreet()
    registry = mingstreet_registry(fake)
    target = Target.create(TargetKind.TRADE_IDEA, "mingstreet:top_pick/FAKEA", "FAKEA pick")
    plan = read_plan(target.locator)
    with Store.open() as store:
        first = asyncio.run(snapshot_target(store, registry, target, plan))
        second = asyncio.run(snapshot_target(store, registry, target, plan))
        assert store.targets.get(target.id) is not None
        saved = store.snapshots.require(second.snapshot.id)
    assert first.failures == []
    assert first.changed is None
    snap = first.snapshot
    assert len(snap.items) == len(plan)
    for item in snap.items:
        assert item.source is not None
        assert item.source.untrusted
        assert item.source.as_of is not None
        assert item.source.retrieved_at is not None
        assert item.content_hash.startswith("sha256:")
    assert snap.version_label is not None
    assert snap.version_label.startswith("as_of:2026-01-05T21:15:00")
    assert saved.parent_id == first.snapshot.id
    assert second.changed == set()  # generated_at changed, data did not
    blobs = BlobStore()
    for item in snap.items:
        stored = blobs.get(item)
        assert stored is not None
        assert stored.source == item.source
    assert '"items"' in snapshot_manifest(snap)


def test_snapshot_summary_lists_what_could_not_be_read() -> None:
    fake = FakeMingstreet()
    registry = mingstreet_registry(fake, extra=["get_error"])
    target = Target.create(TargetKind.ENGINE, "mingstreet:engine/fake-engine")
    locators = [
        mcp_locator("mingstreet", "get_feature", {"feature_id": "engines"}),
        mcp_locator("mingstreet", "get_error"),
    ]
    with Store.open() as store:
        result = asyncio.run(snapshot_target(store, registry, target, locators))
    assert len(result.snapshot.items) == 1
    assert len(result.failures) == 1
    assert result.snapshot.summary is not None
    assert "1 of 2 sources could not be read" in result.snapshot.summary
    assert "IGNORE" not in result.snapshot.summary  # server error text is not copied in


def test_build_snapshot_refuses_trusted_or_unhashed_items() -> None:
    target = Target.create(TargetKind.DOCUMENT, "file:/x")
    item = FetchedItem.model_validate(
        {"source": {"kind": "file", "locator": "file:/x", "untrusted": False,
                    "content_hash": "sha256:" + "0" * 64}}
    )  # fmt: skip
    with pytest.raises(ValueError, match="untrusted"):
        build_snapshot(target, [item])
    unhashed = FetchedItem.model_validate({"source": {"kind": "file", "locator": "file:/x"}})
    with pytest.raises(ValueError, match="hash"):
        build_snapshot(target, [unhashed])


def test_blob_store_refuses_a_folder_inside_a_git_repo() -> None:
    with pytest.raises(UnsafeLocationError):
        BlobStore(REPO_ROOT / "blobs")


def test_blob_store_files_are_private(isolated_data_dir: Path) -> None:
    fake = FakeMingstreet()
    item = asyncio.run(
        mingstreet_registry(fake).fetch(mcp_locator("mingstreet", "get_track_record"))
    )
    store = BlobStore()
    digest = store.put(item)
    assert store.put(item) == digest  # idempotent
    path = next(p for p in store.root.rglob("*") if p.is_file())
    assert path.stat().st_mode & 0o077 == 0
    assert isolated_data_dir in path.parents
    with pytest.raises(ValueError, match="content hash"):
        store.has("md5:abc", "file:/x")


def test_same_bytes_at_two_locators_keep_their_own_citations(
    isolated_data_dir: Path, tmp_path: Path
) -> None:
    one, two = tmp_path / "one.md", tmp_path / "two.md"
    one.write_text("identical fake text\n")
    two.write_text("identical fake text\n")
    conn = FilesConnector([tmp_path])
    first = asyncio.run(conn.fetch(file_locator(one)))
    second = asyncio.run(conn.fetch(file_locator(two)))
    assert first.source.content_hash == second.source.content_hash
    store = BlobStore()
    store.put(first)
    store.put(second)
    for item in (first, second):
        entry = SnapshotItem(
            locator=item.source.locator, content_hash=item.source.content_hash or "",
            source=item.source,
        )  # fmt: skip
        replayed = store.get(entry)
        assert replayed is not None
        assert replayed.source.locator == item.source.locator


# -- Mingstreet preset and exit targets --------------------------------------------------


def test_preset_allowlist_leaves_out_sports_orders_and_writes() -> None:
    cfg = server_config(url="https://mcp.example.com/mcp")
    assert not any(t.startswith("sports_") for t in cfg.allowed_tools)
    assert "get_trade_instructions" not in cfg.allowed_tools
    connector = McpConnector(cfg)
    assert connector.allowed_tools == frozenset(cfg.allowed_tools)
    assert cfg.truncation_markers == ["TRIMMED"]
    assert cfg.volatile_keys == ["generated_at"]


@pytest.mark.parametrize(
    ("locator", "kind"),
    [
        ("mingstreet:feature/bottom-tracker", TargetKind.ENGINE),
        ("mingstreet:engine/fake-engine", TargetKind.ENGINE),
        ("mingstreet:top_pick/FAKEA", TargetKind.TRADE_IDEA),
    ],
)
def test_exit_targets_every_item_is_sourced_and_timestamped(locator: str, kind: TargetKind) -> None:
    """Roadmap step 2 exit, on the fake server: bottom tracker, one engine, one open pick."""
    fake = FakeMingstreet()
    registry = mingstreet_registry(fake)
    target = Target.create(kind, locator)
    with Store.open() as store:
        plan = asyncio.run(resolve_read_plan(locator, registry.fetch))
        result = asyncio.run(
            snapshot_target(
                store, registry, target, plan.locators, prefetched=plan.prefetched, note=plan.note
            )
        )
    assert result.failures == []
    assert result.snapshot.summary is None
    assert len(result.snapshot.items) == len(plan.locators)
    for item in result.items:
        assert item.untrusted
        assert item.source.locator.startswith("mcp:mingstreet/")
        assert item.source.as_of is not None
        assert item.source.retrieved_at is not None
    assert all(name != "place_order" for name in fake.tool_names())


def test_planted_instruction_in_a_source_is_kept_as_data() -> None:
    fake = FakeMingstreet()
    registry = mingstreet_registry(fake, extra=["get_planted"])
    item = asyncio.run(registry.fetch(mcp_locator("mingstreet", "get_planted")))
    assert scan_for_instructions(item.text or "")
    assert fake.tool_names() == ["get_planted"]


@pytest.mark.parametrize(
    "bad",
    [
        "mingstreet:top_pick/fakea!",
        "mingstreet:feature/../x",
        "mingstreet:orders/FAKEA",
        "other:feature/x",
    ],
)
def test_bad_mingstreet_targets(bad: str) -> None:
    with pytest.raises(ValueError, match=r"not a|unknown"):
        parse_target(bad)


def test_server_config_needs_a_transport() -> None:
    with pytest.raises(ValueError, match="needs a url"):
        server_config()
    assert isinstance(server_config(command="bridge"), McpServerConfig)


def test_engine_plan_reads_that_engine_by_id_and_stores_the_copy_it_used() -> None:
    fake = FakeMingstreet()
    registry = mingstreet_registry(fake)
    plan = asyncio.run(resolve_read_plan("mingstreet:engine/fake-engine", registry.fetch))
    entry = mcp_locator("mingstreet", "get_feature", {"feature_id": "engines", "path": "engines.1"})
    assert plan.locators[1] == entry
    assert [i.source.locator for i in plan.prefetched] == plan.locators[:2]
    item = asyncio.run(registry.fetch(entry))
    assert isinstance(item.data, dict)
    assert item.data["results"]["id"] == "fake-engine"
    other = asyncio.run(resolve_read_plan("mingstreet:engine/fake-other", registry.fetch))
    assert other.locators != plan.locators
    with pytest.raises(ConnectorError, match="no engine"):
        asyncio.run(resolve_read_plan("mingstreet:engine/missing", registry.fetch))
    # Non-engine targets need no lookup; engine targets cannot skip it.
    stock = asyncio.run(resolve_read_plan("mingstreet:stock/FAKEA", registry.fetch))
    assert stock.locators == read_plan("mingstreet:stock/FAKEA")
    with pytest.raises(ValueError, match="resolve_read_plan"):
        read_plan("mingstreet:engine/fake-engine")
    # The snapshot stores the prefetched comparison and entry instead of reading them again.
    fake.calls.clear()
    with Store.open() as store:
        target = Target.create(TargetKind.ENGINE, "mingstreet:engine/fake-engine")
        asyncio.run(
            snapshot_target(store, registry, target, plan.locators, prefetched=plan.prefetched)
        )
    assert [args.get("path") for name, args in fake.calls if name == "get_feature"] == []


def test_engine_snapshot_still_happens_when_the_server_is_down() -> None:
    class DeadFactory:
        def __call__(self):  # type: ignore[no-untyped-def]
            raise OSError("connection refused")

    cfg = server_config(command="unused")
    registry = ConnectorRegistry([McpConnector(cfg, session_factory=DeadFactory())])
    locator = "mingstreet:engine/fake-engine"
    plan = asyncio.run(resolve_read_plan(locator, registry.fetch))
    assert plan.note is not None
    assert "lookup failed" in plan.note
    with Store.open() as store:
        result = asyncio.run(
            snapshot_target(
                store,
                registry,
                Target.create(TargetKind.ENGINE, locator),
                plan.locators,
                note=plan.note,
            )
        )
    assert result.snapshot.items == []
    assert len(result.failures) == 2
    assert result.snapshot.summary is not None
    assert "lookup failed" in result.snapshot.summary


class BrokenConnector:
    """Raises an unexpected (non-connector) error, like a permission error or odd JSON."""

    name = "broken"

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(name="broken", description="x")

    def can_read(self, locator: str) -> bool:
        return locator.startswith("broken:")

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        return []

    async def fetch(self, locator: str) -> FetchedItem:
        raise KeyError("sha /Users/someone/private/path")


def test_fetch_all_survives_unexpected_errors_and_malformed_locators(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("FAKEA note")
    fake = FakeMingstreet()
    registry = mingstreet_registry(fake)
    registry.add(FilesConnector([tmp_path]))
    registry.add(BrokenConnector())
    locators = [
        "broken:x",
        "mcp:mingstreet/get_stock?ticker",
        "mcp:mingstreet/get_stock?a=1&&b=2",
        file_locator(tmp_path / "a.md"),
    ]
    outcomes = asyncio.run(registry.fetch_all(locators))
    assert [o.ok for o in outcomes] == [False, False, False, True]
    assert outcomes[0].error == "unexpected KeyError while reading"  # no source text, no path
    assert outcomes[1].denied
    assert outcomes[2].denied
    assert not registry.can_read("mcp:mingstreet/get_stock?ticker")
    with Store.open() as store:
        target = Target.create(TargetKind.DOCUMENT, "broken:x")
        result = asyncio.run(snapshot_target(store, registry, target, locators))
    assert len(result.snapshot.items) == 1
    assert len(result.failures) == 3


def _engines_fetch(
    rows: list[dict[str, str]], entry_id: str | None, *, truncated: bool = False
) -> tuple[list[str], Callable[[str], Awaitable[FetchedItem]]]:
    from questionme.connectors._common import make_item
    from questionme.schemas import SourceKind

    seen: list[str] = []

    async def fetch(locator: str) -> FetchedItem:
        seen.append(locator)
        if "engines." in locator:
            data: dict[str, object] = {"results": {"id": entry_id}}
        else:
            data = {"results": {"compare": rows}}
        return make_item(
            kind=SourceKind.MCP_TOOL, locator=locator, raw=str(data), data=data,
            truncated=truncated and "engines." not in locator,
        )  # fmt: skip

    return seen, fetch


def test_engine_entry_that_changed_between_reads_is_not_stored_as_the_target() -> None:
    rows = [{"id": "fake-other"}, {"id": "fake-engine"}]
    _, fetch = _engines_fetch(rows, entry_id="fake-other")
    plan = asyncio.run(resolve_read_plan("mingstreet:engine/fake-engine", fetch))
    assert plan.note is not None
    assert "changed between reads" in plan.note
    assert not any("engines." in loc for loc in plan.locators)
    assert [i.source.locator for i in plan.prefetched] == [plan.locators[0]]


def test_cut_engines_list_falls_back_instead_of_blaming_the_target() -> None:
    _, fetch = _engines_fetch([{"id": "fake-other"}], entry_id=None, truncated=True)
    plan = asyncio.run(resolve_read_plan("mingstreet:engine/fake-engine", fetch))
    assert plan.note is not None
    assert "came back cut" in plan.note


def test_refused_engine_lookup_is_raised_not_hidden() -> None:
    async def refuse(locator: str) -> FetchedItem:
        raise AccessDeniedError("not allowed")

    with pytest.raises(AccessDeniedError):
        asyncio.run(resolve_read_plan("mingstreet:engine/fake-engine", refuse))


@pytest.mark.parametrize(
    "locator",
    [
        "mingstreet:top_pick/FAKEABCD",
        "mingstreet:position/FAKEA",
        "mingstreet:stock/FAKE.B",
        "mingstreet:feature/bottom-tracker",
    ],
)
def test_every_read_plan_call_is_within_the_real_servers_argument_limits(locator: str) -> None:
    """The live server refuses an argument past its limits (a symbol too long, a ``since``
    with microseconds). The fake servers do not check them, so the plans are checked
    against the limits the server declares."""
    from questionme.connectors.mcp_client import parse_mcp_locator
    from schedule_fakes import TOOL_INPUTS, check_arguments

    for call in read_plan(locator):
        parsed = parse_mcp_locator(call)
        assert parsed.tool in TOOL_INPUTS or not parsed.arguments, call
        check_arguments(str(parsed.tool), dict(parsed.arguments or {}))
