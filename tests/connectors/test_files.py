"""Files connector: reads only inside allowed folders, never secrets, never writes."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

import pytest

from questionme.connectors.base import AccessDeniedError, ConnectorError, write_like_methods
from questionme.connectors.files import FilesConnector, file_locator, parse_file_locator
from questionme.schemas import SourceKind, content_hash


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    (root / "notes").mkdir(parents=True)
    (root / "notes" / "thesis.md").write_text("FAKEA thesis: margins expand.\n")
    (root / "data.json").write_text('{"symbol": "FAKEA"}')
    (root / ".env").write_text("TOKEN=placeholder\n")
    (root / "id_ed25519").write_text("not a real key\n")
    (root / ".git").mkdir()
    (root / ".git" / "config").write_text("[remote]\n")
    (root / "node_modules").mkdir()
    (root / "node_modules" / "x.js").write_text("x")
    (tmp_path / "outside.md").write_text("outside")
    return root


def test_reads_a_file_with_citation_hash_and_date(tree: Path) -> None:
    conn = FilesConnector([tree])
    item = asyncio.run(conn.fetch(file_locator(tree / "notes" / "thesis.md")))
    assert item.untrusted
    assert item.source.kind is SourceKind.FILE
    assert item.text == "FAKEA thesis: margins expand.\n"
    assert item.source.content_hash == content_hash(b"FAKEA thesis: margins expand.\n")
    assert item.source.as_of is not None
    assert item.media_type == "text/markdown"


def test_file_url_form_is_accepted(tree: Path) -> None:
    conn = FilesConnector([tree])
    assert conn.can_read(f"file://{tree}/data.json")
    assert parse_file_locator("file://host/share/x") is None
    assert parse_file_locator("file:relative/x") is None


@pytest.mark.parametrize("name", [".env", "id_ed25519", ".git/config", "node_modules/x.js"])
def test_secrets_and_internals_are_refused(tree: Path, name: str) -> None:
    conn = FilesConnector([tree])
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(file_locator(tree / name)))


@pytest.mark.parametrize(
    "name",
    [
        "token.json",
        ".pgpass",
        ".htpasswd",
        "kubeconfig",
        "prod.tfstate",
        "terraform.tfstate.backup",
        "prod.tfvars",
        "office.ovpn",
        "AuthKey_FAKE.p8",
        "putty.ppk",
    ],
)
def test_token_and_password_files_under_plain_names_are_refused(tmp_path: Path, name: str) -> None:
    root = tmp_path / "project"
    root.mkdir()
    (root / name).write_text("placeholder\n")
    (root / "notes.md").write_text("ok\n")
    conn = FilesConnector([root])
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(file_locator(root / name)))
    listed = {r.title for r in asyncio.run(conn.list_items(file_locator(root)))}
    assert listed == {"notes.md"}


def test_paths_outside_the_roots_are_refused_including_dotdot(tree: Path) -> None:
    conn = FilesConnector([tree])
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(file_locator(tree.parent / "outside.md")))
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(f"file:{tree}/notes/../../outside.md"))
    assert not conn.can_read("https://example.invalid/x")


def test_symlinks_cannot_lead_outside(tree: Path) -> None:
    link = tree / "notes" / "escape.md"
    os.symlink(tree.parent / "outside.md", link)
    conn = FilesConnector([tree])
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(file_locator(link)))
    listed = {r.title for r in asyncio.run(conn.list_items(file_locator(tree)))}
    assert "escape.md" not in listed


def test_listing_skips_secrets_and_internals(tree: Path) -> None:
    conn = FilesConnector([tree])
    listed = {r.title for r in asyncio.run(conn.list_items(file_locator(tree)))}
    assert listed == {"thesis.md", "data.json"}
    assert len(asyncio.run(conn.list_items(file_locator(tree), limit=1))) == 1


def test_big_files_are_cut_but_hashed_whole(tree: Path) -> None:
    big = tree / "big.txt"
    body = b"x" * 5000
    big.write_bytes(body)
    conn = FilesConnector([tree], max_bytes=100)
    item = asyncio.run(conn.fetch(file_locator(big)))
    assert item.truncated
    assert item.text == "x" * 100
    assert item.source.content_hash == content_hash(body)


def test_binary_files_have_no_text(tree: Path) -> None:
    blob = tree / "blob.bin"
    blob.write_bytes(b"\x00\x01\x02" * 10)
    item = asyncio.run(FilesConnector([tree]).fetch(file_locator(blob)))
    assert item.text is None
    assert item.media_type == "application/octet-stream"


def test_missing_file_and_folder_errors(tree: Path) -> None:
    conn = FilesConnector([tree])
    with pytest.raises(ConnectorError):
        asyncio.run(conn.fetch(file_locator(tree / "missing.md")))
    with pytest.raises(ConnectorError):
        asyncio.run(conn.fetch(file_locator(tree / "notes")))


def test_no_write_methods(tree: Path) -> None:
    assert write_like_methods(FilesConnector([tree])) == []


def test_skip_folders_are_matched_without_regard_to_case(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    (root / ".GIT").mkdir(parents=True)
    (root / ".GIT" / "config").write_text("[remote]\n")
    (root / ".Ssh").mkdir()
    (root / ".Ssh" / "config").write_text("Host x\n")
    (root / "ok.md").write_text("ok")
    conn = FilesConnector([root])
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(file_locator(root / ".GIT" / "config")))
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(file_locator(root / ".Ssh" / "config")))
    assert {r.title for r in asyncio.run(conn.list_items(file_locator(root)))} == {"ok.md"}


def test_os_errors_become_connector_errors(tree: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    target = tree / "notes" / "thesis.md"

    def deny(self: Path, *args: object, **kwargs: object) -> object:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "open", deny)
    with pytest.raises(ConnectorError, match="Permission denied"):
        asyncio.run(FilesConnector([tree]).fetch(file_locator(target)))


def test_files_inside_secret_named_folders_are_refused(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    (root / "credentials").mkdir(parents=True)
    (root / "credentials" / "prod.txt").write_text("not a real credential\n")
    (root / "ok.md").write_text("ok")
    conn = FilesConnector([root])
    with pytest.raises(AccessDeniedError):
        asyncio.run(conn.fetch(file_locator(root / "credentials" / "prod.txt")))
    assert {r.title for r in asyncio.run(conn.list_items(file_locator(root)))} == {"ok.md"}
