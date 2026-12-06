"""Read-only access to local folders the user allowed.

Locators are ``file:/absolute/path`` (``file:///absolute/path`` also works). Only paths under
an allowed root are readable, after symlinks are resolved, so a link cannot lead outside.
Files that usually hold secrets (``.env``, private keys, ``.netrc``...) and git internals are
refused even inside an allowed root.
"""

from __future__ import annotations

import fnmatch
import os
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path

from questionme.connectors._common import DEFAULT_MAX_BYTES, file_digest, make_item
from questionme.connectors.base import (
    AccessDeniedError,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.schemas import SourceKind, TargetKind

SCHEME = "file:"

#: File names never read, even inside an allowed folder (matched case-insensitively).
SECRET_NAME_PATTERNS: tuple[str, ...] = (
    ".env",
    ".env.*",
    "*.env",
    ".envrc",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.keystore",
    "*.jks",
    "id_rsa*",
    "id_dsa*",
    "id_ecdsa*",
    "id_ed25519*",
    ".netrc",
    "_netrc",
    ".npmrc",
    ".pypirc",
    ".git-credentials",
    "credentials",
    "credentials.json",
    "*credentials*.json",
    "secrets.*",
    "*.secret",
    "*.secrets",
    "service-account*.json",
    "*.kdbx",
    "*.keychain",
    "*.keychain-db",
    # Tokens, passwords and keys under names that do not say "secret".
    "token.json",
    ".pgpass",
    ".htpasswd",
    ".boto",
    "kubeconfig",
    "*.kubeconfig",
    "*.tfstate",
    "*.tfstate.*",
    "*.tfvars",
    "*.ovpn",
    "*.p8",
    "*.ppk",
)

#: Folder names never entered (git internals can hold tokens; the rest is noise).
SKIP_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        ".DS_Store",
        ".ssh",
        ".gnupg",
        ".aws",
        ".docker",
        ".kube",
    }
)

#: Folders whose contents are never read by any connector (files, git or GitHub), because
#: they hold keys, tokens or git internals.
SECRET_DIRS: frozenset[str] = frozenset({".git", ".ssh", ".gnupg", ".aws", ".docker", ".kube"})


_SKIP_LOWER = frozenset(d.lower() for d in SKIP_DIRS)
_SECRET_DIRS_LOWER = frozenset(d.lower() for d in SECRET_DIRS)


def is_secret_name(name: str) -> bool:
    lower = name.lower()
    return any(fnmatch.fnmatchcase(lower, pattern) for pattern in SECRET_NAME_PATTERNS)


def is_secret_path(path: str) -> bool:
    """True if any part of a ``/``-separated path is a secret-looking name or folder.

    The one rule every connector uses, so a file refused here is refused everywhere: read
    directly, listed, or shown in a diff or pull request.
    """
    return any(
        part.lower() in _SECRET_DIRS_LOWER or is_secret_name(part)
        for part in path.split("/")
        if part
    )


def parse_file_locator(locator: str) -> Path | None:
    """The absolute path in a ``file:`` locator, or ``None`` if it is not one."""
    if not locator.startswith(SCHEME):
        return None
    rest = locator[len(SCHEME) :]
    if rest.startswith("//"):
        rest = rest[2:]
        if not rest.startswith("/"):
            return None  # file://host/... is not a local path
    if not rest.startswith("/") and not (os.name == "nt" and len(rest) > 2 and rest[1] == ":"):
        return None
    return Path(rest)


def file_locator(path: str | os.PathLike[str]) -> str:
    return SCHEME + str(Path(path))


class FilesConnector:
    """Reads files and lists folders under the allowed roots. Has no write path."""

    name = "files"

    def __init__(
        self, roots: Sequence[str | os.PathLike[str]], *, max_bytes: int = DEFAULT_MAX_BYTES
    ) -> None:
        self._roots = tuple(Path(r).expanduser().resolve(strict=False) for r in roots)
        self._max_bytes = max_bytes

    @property
    def roots(self) -> tuple[Path, ...]:
        return self._roots

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description="Local files and folders under the allowed roots (read-only).",
            target_kinds=[TargetKind.DOCUMENT, TargetKind.DATASET, TargetKind.REPO],
            sends_content_to=[],
        )

    # -- access checks ------------------------------------------------------------------

    def _resolve(self, locator: str) -> Path:
        path = parse_file_locator(locator)
        if path is None:
            raise AccessDeniedError(f"not a file locator: {locator!r}")
        resolved = path.expanduser().resolve(strict=False)
        if not any(resolved == root or root in resolved.parents for root in self._roots):
            raise AccessDeniedError(f"{resolved} is outside the allowed folders")
        root = next(r for r in self._roots if resolved == r or r in resolved.parents)
        relative = resolved.relative_to(root)
        for part in relative.parts:
            if part.lower() in _SKIP_LOWER:
                raise AccessDeniedError(f"{resolved} is inside a folder that is never read")
        if is_secret_path(relative.as_posix()):
            raise AccessDeniedError(f"{resolved} looks like it holds secrets and is never read")
        return resolved

    def can_read(self, locator: str) -> bool:
        try:
            self._resolve(locator)
        except AccessDeniedError:
            return False
        return True

    # -- reads --------------------------------------------------------------------------

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        base = self._resolve(locator)
        if not base.is_dir():
            if base.is_file():
                return [self._ref(base)]
            raise ConnectorError(f"{base} does not exist")
        try:  # a walk skips folders it cannot open; the folder itself must say so
            with os.scandir(base):
                pass
        except OSError as exc:
            reason = exc.strerror or type(exc).__name__
            raise ConnectorError(f"cannot read {base}: {reason}") from exc
        refs: list[ItemRef] = []
        for path in self._walk(base):
            refs.append(self._ref(path))
            if len(refs) >= limit:
                break
        return refs

    def _walk(self, base: Path) -> Iterable[Path]:
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dirnames[:] = sorted(
                d for d in dirnames if d.lower() not in _SKIP_LOWER and not is_secret_name(d)
            )
            for name in sorted(filenames):
                if is_secret_name(name) or name.lower() in _SKIP_LOWER:
                    continue
                path = Path(dirpath) / name
                if not self.can_read(file_locator(path)):
                    continue  # a symlink pointing outside the roots
                yield path

    def _ref(self, path: Path) -> ItemRef:
        try:
            size = path.stat().st_size
        except OSError:
            size = None
        return ItemRef(locator=file_locator(path), title=path.name, size_bytes=size)

    async def fetch(self, locator: str) -> FetchedItem:
        path = self._resolve(locator)
        if not path.is_file():
            raise ConnectorError(f"{path} is not a readable file")
        try:
            stat = path.stat()
            with path.open("rb") as handle:
                raw = handle.read(self._max_bytes + 1)
            digest = file_digest(path) if len(raw) > self._max_bytes else None
        except OSError as exc:
            reason = exc.strerror or type(exc).__name__
            raise ConnectorError(f"cannot read {path}: {reason}") from exc
        truncated = len(raw) > self._max_bytes
        raw = raw[: self._max_bytes]
        return make_item(
            kind=SourceKind.FILE,
            locator=file_locator(path),
            raw=raw,
            title=path.name,
            as_of=datetime.fromtimestamp(stat.st_mtime, tz=UTC),
            media_type=_media_type(path),
            truncated=truncated,
            digest=digest,
        )


_MEDIA = {
    ".md": "text/markdown",
    ".json": "application/json",
    ".csv": "text/csv",
    ".py": "text/x-python",
    ".ts": "text/typescript",
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".html": "text/html",
    ".yaml": "application/yaml",
    ".yml": "application/yaml",
    ".toml": "application/toml",
}


def _media_type(path: Path) -> str:
    return _MEDIA.get(path.suffix.lower(), "text/plain")
