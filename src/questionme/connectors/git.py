"""Read-only access to local git repositories the user allowed.

Locators:

* ``git:/path/to/repo`` - the repository: HEAD, current branch and recent commits.
* ``git:/path/to/repo@REV`` - one commit: message, author, date and changed files.
* ``git:/path/to/repo@REV:some/file.py`` - a file (or folder listing) as of ``REV``.
* ``git:/path/to/repo@A..B`` - the diff from ``A`` to ``B``.

Only plumbing-style read commands run (``rev-parse``, ``log``, ``cat-file``, ``ls-tree``,
``diff``), with settings that stop a repository's own config from running programs
(fsmonitor, hooks, external diff and textconv drivers, pagers) or reaching the network.
"""

from __future__ import annotations

import asyncio
import os
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from questionme.connectors._common import (
    DEFAULT_MAX_BYTES,
    make_item,
    parse_timestamp,
)
from questionme.connectors.base import (
    AccessDeniedError,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.files import SECRET_DIRS, SECRET_NAME_PATTERNS, is_secret_path
from questionme.schemas import SourceKind, TargetKind, content_hash

SCHEME = "git:"
GIT_TIMEOUT_SECONDS = 30
LOG_LIMIT = 30

#: ``-c`` settings applied to every git call. A repository's own ``.git/config`` can name
#: programs for git to run; these switch every such hook off and forbid network transports.
HARDENING: tuple[str, ...] = (
    "-c", "core.fsmonitor=false",
    "-c", "core.hooksPath=/dev/null",
    "-c", "core.pager=cat",
    "-c", "core.sshCommand=false",
    "-c", "diff.external=",
    "-c", "protocol.allow=never",
    "-c", "credential.helper=",
    "-c", "uploadpack.packObjectsHook=",
    "--no-pager",
    "--no-optional-locks",
)  # fmt: skip

_ENV_DROP = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_CEILING_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_EXTERNAL_DIFF",
    "GIT_PAGER",
    "GIT_SSH",
    "GIT_SSH_COMMAND",
    "GIT_ASKPASS",
    "GIT_CONFIG",
    "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT",
)

#: Pathspecs that keep secret-looking files and folders out of diffs: the same rule as
#: ``files.is_secret_path`` (a secret-looking name anywhere in the path). ``top`` makes
#: them relative to the repository root even when the allowed folder is a subfolder.
_EXCLUDE = ":(top,exclude,glob,icase)**/"
SECRET_PATHSPECS: tuple[str, ...] = tuple(
    spec
    for pattern in SECRET_NAME_PATTERNS
    for spec in (f"{_EXCLUDE}{pattern}", f"{_EXCLUDE}{pattern}/**")
) + tuple(f"{_EXCLUDE}{d}/**" for d in sorted(SECRET_DIRS))

_REV = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./~^{}@+-]{0,199}$")


def _check_rev(rev: str) -> str:
    if not _REV.fullmatch(rev) or ".." in rev or rev.endswith((".lock", "/", ".")):
        raise AccessDeniedError(f"not an acceptable revision: {rev!r}")
    return rev


def _check_path(path: str) -> str:
    if not path:
        return path
    parts = path.split("/")
    if path.startswith("/") or any(p in ("", ".", "..") for p in parts) or "\x00" in path:
        raise AccessDeniedError(f"not an acceptable path in a repository: {path!r}")
    if is_secret_path(path):
        raise AccessDeniedError(f"{path} usually holds secrets and is never read")
    return path


@dataclass(frozen=True)
class GitLocator:
    repo: Path
    rev: str | None = None
    rev_to: str | None = None
    path: str | None = None

    def render(self) -> str:
        out = f"{SCHEME}{self.repo}"
        if self.rev_to is not None:
            return f"{out}@{self.rev}..{self.rev_to}"
        if self.rev is not None:
            out += f"@{self.rev}"
            if self.path is not None:
                out += f":{self.path}"
        return out


def git_locator(
    repo: str | os.PathLike[str], rev: str | None = None, path: str | None = None
) -> str:
    return GitLocator(Path(repo), rev, None, path).render()


class LocalGitConnector:
    """Reads commits, files and diffs from allowed local repositories. Never writes."""

    name = "git"

    def __init__(
        self,
        repos: Sequence[str | os.PathLike[str]],
        *,
        max_bytes: int = DEFAULT_MAX_BYTES,
        git_binary: str = "git",
    ) -> None:
        self._repos = tuple(Path(r).expanduser().resolve(strict=False) for r in repos)
        self._max_bytes = max_bytes
        self._git = git_binary
        self._prefixes: dict[Path, str] = {}

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description="Local git repositories (commits, files at a revision, diffs).",
            target_kinds=[TargetKind.REPO, TargetKind.CODE_CHANGE, TargetKind.ENGINE],
            sends_content_to=[],
        )

    # -- locators -----------------------------------------------------------------------

    def parse(self, locator: str) -> GitLocator:
        if not locator.startswith(SCHEME):
            raise AccessDeniedError(f"not a git locator: {locator!r}")
        rest = locator[len(SCHEME) :]
        # Longest allowed repo path that prefixes the locator and ends at '@' or the end.
        for repo in sorted(self._repos, key=lambda p: len(str(p)), reverse=True):
            prefix = str(repo)
            if rest == prefix or rest.startswith(prefix + "@"):
                tail = rest[len(prefix) :]
                break
        else:
            raise AccessDeniedError(f"{rest} is not an allowed repository")
        if not tail:
            return GitLocator(repo)
        spec = tail[1:]
        if ".." in spec and ":" not in spec:
            a, _, b = spec.partition("..")
            return GitLocator(repo, _check_rev(a), _check_rev(b))
        rev, sep, path = spec.partition(":")
        return GitLocator(repo, _check_rev(rev), None, _check_path(path) if sep else None)

    def can_read(self, locator: str) -> bool:
        try:
            self.parse(locator)
        except AccessDeniedError:
            return False
        return True

    # -- running git --------------------------------------------------------------------

    def _cap(self, out: bytes) -> tuple[bytes, bool, str]:
        """(output cut to the size cap, cut or not, hash of the whole output)."""
        return out[: self._max_bytes], len(out) > self._max_bytes, content_hash(out)

    async def _run(self, repo: Path, *args: str) -> bytes:
        """Run one read-only git command and return its whole output."""
        env = {k: v for k, v in os.environ.items() if k not in _ENV_DROP}
        env.update(
            GIT_TERMINAL_PROMPT="0",
            GIT_OPTIONAL_LOCKS="0",
            GIT_CONFIG_NOSYSTEM="1",
            GIT_NO_LAZY_FETCH="1",
            LC_ALL="C",
        )
        try:
            proc = await asyncio.create_subprocess_exec(
                self._git,
                "-C",
                str(repo),
                *HARDENING,
                *args,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
            )
        except OSError as exc:
            raise ConnectorError(f"cannot run git: {exc.strerror or type(exc).__name__}") from exc
        try:
            out, err = await asyncio.wait_for(proc.communicate(), GIT_TIMEOUT_SECONDS)
        except TimeoutError as exc:
            proc.kill()
            await proc.wait()
            raise ConnectorError(f"git {args[0]} timed out in {repo}") from exc
        if proc.returncode != 0:
            message = err.decode("utf-8", "replace").strip().splitlines()
            detail = message[-1] if message else f"exit {proc.returncode}"
            raise ConnectorError(f"git {args[0]} failed in {repo}: {detail[:300]}")
        return out

    async def _prefix(self, repo: Path) -> str:
        """Where the allowed folder sits in its repository ("" for the root, else "a/b/").

        Git works from the repository root, so an allowed subfolder must not open the rest
        of the repository: every read below is confined to this prefix.
        """
        if repo not in self._prefixes:
            out = await self._run(repo, "rev-parse", "--show-prefix")
            self._prefixes[repo] = out.decode("utf-8", "replace").strip()
        return self._prefixes[repo]

    async def _scope(self, repo: Path) -> tuple[str, ...]:
        """Pathspecs limiting a log or diff to the allowed folder."""
        prefix = await self._prefix(repo)
        return (f":(top,literal){prefix}",) if prefix else (":(top)",)

    async def _confine(self, repo: Path, path: str) -> None:
        prefix = await self._prefix(repo)
        if prefix and not (path + "/").startswith(prefix):
            raise AccessDeniedError(f"{path} is outside the allowed folder {prefix.rstrip('/')}")

    async def _commit(self, repo: Path, rev: str) -> tuple[str, datetime | None]:
        out = await self._run(
            repo, "log", "-1", "--no-show-signature", "--format=%H%x00%cI", "--end-of-options",
            rev, "--",
        )  # fmt: skip
        sha, _, date = out.decode().strip().partition("\x00")
        return sha, parse_timestamp(date)

    async def resolve(self, locator: str) -> str:
        """The full commit SHA a locator points at (HEAD for a bare repository locator)."""
        loc = self.parse(locator)
        sha, _ = await self._commit(loc.repo, loc.rev_to or loc.rev or "HEAD")
        return sha

    # -- reads --------------------------------------------------------------------------

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        loc = self.parse(locator)
        rev = loc.rev or "HEAD"
        sha, _ = await self._commit(loc.repo, rev)
        args = ["ls-tree", "-r", "-l", "-z", "--full-tree", sha]
        prefix = await self._prefix(loc.repo)
        if loc.path:
            await self._confine(loc.repo, loc.path)
            args += ["--", loc.path]
        elif prefix:
            args += ["--", prefix]
        out = await self._run(loc.repo, *args)
        refs: list[ItemRef] = []
        # -z: NUL-terminated records and raw (unquoted) paths, so any file name survives.
        for record in out.split(b"\x00"):
            meta, _, raw_path = record.partition(b"\t")
            path = raw_path.decode("utf-8", "replace")
            fields = meta.decode("ascii", "replace").split()
            if len(fields) < 4 or fields[1] != "blob":
                continue
            if is_secret_path(path) or not path.startswith(prefix):
                continue
            size = int(fields[3]) if fields[3].isdigit() else None
            refs.append(
                ItemRef(
                    locator=GitLocator(loc.repo, sha, None, path).render(),
                    title=path,
                    size_bytes=size,
                )
            )
            if len(refs) >= limit:
                break
        return refs

    async def fetch(self, locator: str) -> FetchedItem:
        loc = self.parse(locator)
        if loc.rev_to is not None:
            return await self._diff(loc)
        if loc.rev is None:
            return await self._overview(loc)
        if loc.path is None:
            return await self._show_commit(loc)
        return await self._file(loc)

    async def _overview(self, loc: GitLocator) -> FetchedItem:
        sha, when = await self._commit(loc.repo, "HEAD")
        branch = await self._run(loc.repo, "rev-parse", "--abbrev-ref", "HEAD")
        log = await self._run(
            loc.repo, "log", f"-{LOG_LIMIT}", "--no-show-signature",
            "--format=%H %cI %an%x09%s", sha, "--", *await self._scope(loc.repo),
        )  # fmt: skip
        text = (
            f"repository: {loc.repo}\nbranch: {branch.decode().strip()}\nhead: {sha}\n\n"
            f"recent commits (newest first):\n{log.decode('utf-8', 'replace')}"
        )
        return make_item(
            kind=SourceKind.GIT,
            # The bare repository locator: the overview is "the repo now", not one commit.
            locator=GitLocator(loc.repo).render(),
            raw=text,
            title=f"{loc.repo.name}@{sha[:12]}",
            as_of=when,
        )

    async def _show_commit(self, loc: GitLocator) -> FetchedItem:
        assert loc.rev is not None
        sha, when = await self._commit(loc.repo, loc.rev)
        full = await self._run(
            loc.repo, "log", "-1", "--no-show-signature", "--stat", "--no-color",
            "--format=commit %H%nauthor: %an%ndate: %cI%n%n%B", sha, "--",
            *await self._scope(loc.repo),
        )  # fmt: skip
        out, truncated, digest = self._cap(full)
        return make_item(
            kind=SourceKind.GIT,
            locator=GitLocator(loc.repo, sha).render(),
            raw=out,
            title=f"{loc.repo.name}@{sha[:12]}",
            as_of=when,
            truncated=truncated,
            digest=digest,
        )

    async def _file(self, loc: GitLocator) -> FetchedItem:
        assert loc.rev is not None
        assert loc.path is not None
        await self._confine(loc.repo, loc.path)
        sha, when = await self._commit(loc.repo, loc.rev)
        kind = await self._run(loc.repo, "cat-file", "-t", f"{sha}:{loc.path}")
        if kind.strip() == b"tree":
            refs = await self.list_items(GitLocator(loc.repo, sha, None, loc.path).render())
            listing = "\n".join(f"{r.title}\t{r.size_bytes}" for r in refs)
            return make_item(
                kind=SourceKind.GIT,
                locator=GitLocator(loc.repo, sha, None, loc.path).render(),
                raw=listing,
                title=f"{loc.path}/ @ {sha[:12]}",
                as_of=when,
            )
        # cat-file blob never runs textconv or filter drivers.
        out, truncated, digest = self._cap(
            await self._run(loc.repo, "cat-file", "blob", f"{sha}:{loc.path}")
        )
        return make_item(
            kind=SourceKind.GIT,
            locator=GitLocator(loc.repo, sha, None, loc.path).render(),
            raw=out,
            title=f"{loc.path} @ {sha[:12]}",
            as_of=when,
            truncated=truncated,
            digest=digest,
        )

    async def _diff(self, loc: GitLocator) -> FetchedItem:
        assert loc.rev is not None
        assert loc.rev_to is not None
        base, _ = await self._commit(loc.repo, loc.rev)
        head, when = await self._commit(loc.repo, loc.rev_to)
        scope = await self._scope(loc.repo)
        patch = await self._run(
            loc.repo, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--stat",
            "--patch", base, head, "--", *scope, *SECRET_PATHSPECS,
        )  # fmt: skip
        names = await self._run(
            loc.repo, "diff", "--no-ext-diff", "--no-textconv", "--name-only", "-z", base, head,
            "--", *scope,
        )  # fmt: skip
        hidden = sorted(
            p
            for p in (n.decode("utf-8", "replace") for n in names.split(b"\x00"))
            if p and is_secret_path(p)
        )
        note = b""
        if hidden:
            # Put first, so cutting a long diff never drops it; hashed with the diff.
            note = (
                "secret-looking files changed (content not shown):\n"
                + "".join(f"  {p}\n" for p in hidden)
                + "\n"
            ).encode("utf-8")
        out, truncated, digest = self._cap(note + patch)
        return make_item(
            kind=SourceKind.GIT,
            locator=GitLocator(loc.repo, base, head).render(),
            raw=out,
            title=f"{loc.repo.name} {base[:12]}..{head[:12]}",
            as_of=when,
            media_type="text/x-diff",
            truncated=truncated,
            digest=digest,
        )
