"""Read-only access to GitHub repositories the user allowed, through the REST API.

Locators:

* ``github:owner/repo`` - the repository and its recent commits.
* ``github:owner/repo@REF`` - one commit with its changed files.
* ``github:owner/repo@REF:path/to/file`` - a file (or folder listing) at ``REF``.
* ``github:owner/repo@A..B`` - the comparison from ``A`` to ``B``.
* ``github:owner/repo/pull/N`` - a pull request with its changed files.

The HTTP layer only has a GET method. Use a fine-grained token with read-only "Contents" and
"Pull requests" permissions. A classic token whose scopes allow writing (``repo``,
``public_repo``, ``workflow``, any ``write:`` or ``admin:`` scope) is refused unless the user
explicitly allows it, because QuestionMe must never hold a key that can change a target.
"""

from __future__ import annotations

import base64
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import httpx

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
from questionme.connectors.files import is_secret_path
from questionme.schemas import SourceKind, TargetKind, content_hash

SCHEME = "github:"
DEFAULT_API = "https://api.github.com"
API_VERSION = "2022-11-28"
TIMEOUT_SECONDS = 30.0
COMPARE_FILE_CAP = 300
PULL_FILE_CAP = 3000

_NAME = r"[A-Za-z0-9](?:[A-Za-z0-9._-]{0,99})"
_REPO = re.compile(rf"^({_NAME})/({_NAME})")
_REF = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./+-]{0,199}$")

#: Classic-token scopes that allow writing somewhere. Seeing any of them refuses the token.
#: Classic token scopes that only read. Any other scope (``repo``, ``user``, ``project``,
#: ``gist``, ``write:*``, ``admin:*``, ``codespace``, ``notifications``, scopes GitHub adds
#: later...) is treated as able to write, so an unknown scope is refused rather than trusted.
READ_ONLY_SCOPES = frozenset(
    {
        "read:org",
        "read:user",
        "user:email",
        "read:public_key",
        "read:gpg_key",
        "read:ssh_signing_key",
        "read:repo_hook",
        "read:packages",
        "read:discussion",
        "read:project",
        "read:audit_log",
        "read:enterprise",
    }
)

TokenProvider = Callable[[], str | None]


def _check_ref(ref: str) -> str:
    if not _REF.fullmatch(ref) or ".." in ref:
        raise AccessDeniedError(f"not an acceptable ref: {ref!r}")
    return ref


@dataclass(frozen=True)
class GitHubLocator:
    owner: str
    repo: str
    ref: str | None = None
    ref_to: str | None = None
    path: str | None = None
    pull: int | None = None

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.repo}"

    def render(self) -> str:
        out = f"{SCHEME}{self.full_name}"
        if self.pull is not None:
            return f"{out}/pull/{self.pull}"
        if self.ref_to is not None:
            return f"{out}@{self.ref}..{self.ref_to}"
        if self.ref is not None:
            out += f"@{self.ref}"
            if self.path is not None:
                out += f":{self.path}"
        return out


def parse_github_locator(locator: str) -> GitHubLocator:
    if not locator.startswith(SCHEME):
        raise AccessDeniedError(f"not a github locator: {locator!r}")
    rest = locator[len(SCHEME) :]
    match = _REPO.match(rest)
    if not match:
        raise AccessDeniedError(f"not a github repository: {rest!r}")
    owner, repo = match.group(1), match.group(2)
    tail = rest[match.end() :]
    if not tail:
        return GitHubLocator(owner, repo)
    pull = re.fullmatch(r"/pull/([1-9][0-9]{0,9})", tail)
    if pull:
        return GitHubLocator(owner, repo, pull=int(pull.group(1)))
    if not tail.startswith("@"):
        raise AccessDeniedError(f"cannot read {locator!r}")
    spec = tail[1:]
    if ".." in spec and ":" not in spec:
        a, _, b = spec.partition("..")
        return GitHubLocator(owner, repo, _check_ref(a), _check_ref(b))
    ref, sep, path = spec.partition(":")
    if sep:
        parts = path.split("/")
        if not path or path.startswith("/") or any(p in ("", ".", "..") for p in parts):
            raise AccessDeniedError(f"not an acceptable path: {path!r}")
        if is_secret_path(path):
            raise AccessDeniedError(f"{path} usually holds secrets and is never read")
    return GitHubLocator(owner, repo, _check_ref(ref), None, path if sep else None)


class GitHubConnector:
    """Reads repositories, commits, files and pull requests. GET requests only."""

    name = "github"

    def __init__(
        self,
        repos: Sequence[str],
        *,
        token: TokenProvider | None = None,
        api_url: str = DEFAULT_API,
        allow_write_scoped_token: bool = False,
        max_bytes: int = DEFAULT_MAX_BYTES,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._repos = frozenset(r.strip().lower() for r in repos)
        self._token = token
        self._api = api_url.rstrip("/")
        if not self._api.startswith("https://"):
            raise ValueError("the GitHub API URL must use https")
        self._allow_write_scoped = allow_write_scoped_token
        self._max_bytes = max_bytes
        self._transport = transport

    def info(self) -> ConnectorInfo:
        host = httpx.URL(self._api).host
        return ConnectorInfo(
            name=self.name,
            description="GitHub repositories, commits, files and pull requests (read-only).",
            target_kinds=[TargetKind.REPO, TargetKind.CODE_CHANGE, TargetKind.DOCUMENT],
            sends_content_to=[host],
        )

    def parse(self, locator: str) -> GitHubLocator:
        loc = parse_github_locator(locator)
        if loc.full_name.lower() not in self._repos:
            raise AccessDeniedError(f"{loc.full_name} is not an allowed repository")
        return loc

    def can_read(self, locator: str) -> bool:
        try:
            self.parse(locator)
        except AccessDeniedError:
            return False
        return True

    # -- HTTP (GET only) ----------------------------------------------------------------

    def _client(self) -> httpx.AsyncClient:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": "questionme",
        }
        token = self._token() if self._token else None
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return httpx.AsyncClient(
            base_url=self._api,
            headers=headers,
            timeout=TIMEOUT_SECONDS,
            follow_redirects=False,
            transport=self._transport,
        )

    def _check_scopes(self, response: httpx.Response) -> None:
        scopes = response.headers.get("x-oauth-scopes")
        if scopes is None or self._allow_write_scoped:
            return
        found = [s.strip() for s in scopes.split(",") if s.strip()]
        risky = [s for s in found if s not in READ_ONLY_SCOPES]
        if risky:
            raise AccessDeniedError(
                "the GitHub token can write (scopes: "
                + ", ".join(risky)
                + "). Use a fine-grained token with read-only Contents and Pull requests "
                "permissions."
            )

    async def _get(
        self, client: httpx.AsyncClient, path: str, params: dict[str, Any] | None = None
    ) -> tuple[Any, str]:
        """GET ``path``; returns (decoded JSON, hash of the body). Oversized bodies fail."""
        try:
            response = await client.get(path, params=params)
        except httpx.HTTPError as exc:
            raise ConnectorError(f"GitHub request failed: {type(exc).__name__}") from exc
        self._check_scopes(response)
        if response.status_code in (401, 403, 404):
            raise AccessDeniedError(
                f"GitHub answered {response.status_code} for {path} "
                "(missing, private, or the token lacks read access)"
            )
        if response.status_code >= 300:
            raise ConnectorError(f"GitHub answered {response.status_code} for {path}")
        body = response.content
        if len(body) > self._max_bytes:
            raise ConnectorError(f"GitHub response for {path} is larger than the size cap")
        try:
            return response.json(), content_hash(body)
        except ValueError as exc:
            raise ConnectorError(f"GitHub returned non-JSON for {path}") from exc

    def _repo_path(self, loc: GitHubLocator) -> str:
        return f"/repos/{quote(loc.owner, safe='')}/{quote(loc.repo, safe='')}"

    async def _commit(self, client: httpx.AsyncClient, loc: GitHubLocator, ref: str) -> Any:
        data, _ = await self._get(client, f"{self._repo_path(loc)}/commits/{quote(ref)}")
        return data

    # -- reads --------------------------------------------------------------------------

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        loc = self.parse(locator)
        async with self._client() as client:
            if loc.pull is not None:
                pr, _ = await self._get(client, f"{self._repo_path(loc)}/pulls/{loc.pull}")
                head = _dig(pr, "head", "sha")
                if not isinstance(head, str):
                    raise ConnectorError(f"pull request {loc.pull} has no head commit")
                refs: list[ItemRef] = []
                page = 1
                while len(refs) < limit and page <= PULL_FILE_CAP // 100:
                    batch, _ = await self._get(
                        client,
                        f"{self._repo_path(loc)}/pulls/{loc.pull}/files",
                        {"per_page": 100, "page": page},
                    )
                    if not isinstance(batch, list):
                        break
                    for f in batch:
                        name = str(f.get("filename") or "")
                        # Deleted files do not exist at the head, so they are not listed.
                        if name and f.get("status") != "removed" and not is_secret_path(name):
                            ref_loc = GitHubLocator(loc.owner, loc.repo, head, None, name)
                            refs.append(ItemRef(locator=ref_loc.render(), title=name))
                    if len(batch) < 100:
                        break
                    page += 1
                return refs[:limit]
            ref = loc.ref or "HEAD"
            commit = await self._commit(client, loc, ref)
            sha = commit["sha"]
            path = loc.path or ""
            data, _ = await self._get(
                client, f"{self._repo_path(loc)}/contents/{quote(path)}", {"ref": sha}
            )
        entries = data if isinstance(data, list) else [data]
        refs = []
        for entry in entries:
            name = str(entry.get("path", ""))
            if not name or is_secret_path(name):
                continue
            refs.append(
                ItemRef(
                    locator=GitHubLocator(loc.owner, loc.repo, sha, None, name).render(),
                    title=name,
                    size_bytes=entry.get("size"),
                    media_type="inode/directory" if entry.get("type") == "dir" else None,
                )
            )
        return refs[:limit]

    async def account_repos(self, *, limit: int = 60) -> list[dict[str, Any]]:
        """The repositories the token can read, most recently pushed first: names and a few
        facts only (``full_name``, ``private``, ``archived``, ``pushed_at``), never their
        content. For ``questionme scan``, which lists them so you can pick some to allow.
        Needs a token (without one there is no "your" list), and refuses one that can
        write, as every read does."""
        if self._token is None or not self._token():
            return []
        out: list[dict[str, Any]] = []
        async with self._client() as client:
            page = 1
            while len(out) < limit and page <= 5:
                batch, _ = await self._get(
                    client,
                    "/user/repos",
                    {"per_page": 100, "page": page, "sort": "pushed", "direction": "desc"},
                )
                if not isinstance(batch, list):
                    raise ConnectorError("GitHub listed repositories in an unexpected shape")
                for repo in batch:
                    if not isinstance(repo, dict) or not isinstance(repo.get("full_name"), str):
                        continue
                    out.append(
                        {
                            "full_name": repo["full_name"],
                            "private": bool(repo.get("private")),
                            "archived": bool(repo.get("archived")),
                            "pushed_at": repo.get("pushed_at"),
                        }
                    )
                if len(batch) < 100:
                    break
                page += 1
        return out[:limit]

    async def fetch(self, locator: str) -> FetchedItem:
        loc = self.parse(locator)
        try:
            async with self._client() as client:
                if loc.pull is not None:
                    return await self._pull(client, loc)
                if loc.ref_to is not None:
                    return await self._compare(client, loc)
                if loc.ref is None:
                    return await self._overview(client, loc)
                if loc.path is None:
                    return await self._show_commit(client, loc)
                return await self._file(client, loc)
        except (KeyError, TypeError, AttributeError, IndexError, ValueError) as exc:
            # An answer that is not shaped as documented (or a changed API).
            raise ConnectorError(
                f"GitHub answered {locator} in an unexpected shape ({type(exc).__name__})"
            ) from exc

    async def _overview(self, client: httpx.AsyncClient, loc: GitHubLocator) -> FetchedItem:
        repo, _ = await self._get(client, self._repo_path(loc))
        commits, _ = await self._get(client, f"{self._repo_path(loc)}/commits", {"per_page": 20})
        head = commits[0] if commits else None
        lines = [
            f"repository: {repo.get('full_name')}",
            f"default branch: {repo.get('default_branch')}",
            f"visibility: {repo.get('visibility')}",
            f"pushed at: {repo.get('pushed_at')}",
            "",
            "recent commits (newest first):",
        ]
        for c in commits:
            date = c.get("commit", {}).get("committer", {}).get("date")
            lines.append(f"{c.get('sha')} {date} {_first_line(c.get('commit', {}).get('message'))}")
        return make_item(
            kind=SourceKind.GITHUB,
            locator=loc.render(),  # "the repository now", not one commit
            raw="\n".join(lines),
            title=loc.full_name,
            as_of=parse_timestamp(head["commit"]["committer"]["date"]) if head else None,
            data={"repository": _pick(repo, _REPO_KEYS)},
        )

    async def _show_commit(self, client: httpx.AsyncClient, loc: GitHubLocator) -> FetchedItem:
        assert loc.ref is not None
        commit = await self._commit(client, loc, loc.ref)
        info = commit.get("commit", {})
        files = commit.get("files", []) or []
        lines = [
            f"commit {commit.get('sha')}",
            f"author: {info.get('author', {}).get('name')}",
            f"date: {info.get('committer', {}).get('date')}",
            "",
            str(info.get("message", "")),
            "",
            "files:",
            *(
                f"{f.get('status')} {f.get('filename')} +{f.get('additions')} -{f.get('deletions')}"
                for f in files
            ),
        ]
        return make_item(
            kind=SourceKind.GITHUB,
            locator=GitHubLocator(loc.owner, loc.repo, commit["sha"]).render(),
            raw="\n".join(lines),
            title=f"{loc.full_name}@{str(commit['sha'])[:12]}",
            as_of=parse_timestamp(info.get("committer", {}).get("date")),
        )

    async def _file(self, client: httpx.AsyncClient, loc: GitHubLocator) -> FetchedItem:
        assert loc.ref is not None
        assert loc.path is not None
        commit = await self._commit(client, loc, loc.ref)
        sha = commit["sha"]
        when = parse_timestamp(commit.get("commit", {}).get("committer", {}).get("date"))
        data, _ = await self._get(
            client, f"{self._repo_path(loc)}/contents/{quote(loc.path)}", {"ref": sha}
        )
        target = GitHubLocator(loc.owner, loc.repo, sha, None, loc.path).render()
        if isinstance(data, list):
            listing = "\n".join(f"{e.get('path')}\t{e.get('type')}\t{e.get('size')}" for e in data)
            return make_item(
                kind=SourceKind.GITHUB, locator=target, raw=listing, title=loc.path, as_of=when
            )
        if data.get("encoding") != "base64" or data.get("content") is None:
            raise ConnectorError(f"{loc.path} has no inline content (too large or not a file)")
        raw = base64.b64decode(data["content"])
        return make_item(
            kind=SourceKind.GITHUB,
            locator=target,
            raw=raw,
            title=f"{loc.path} @ {sha[:12]}",
            as_of=when,
        )

    async def _compare(self, client: httpx.AsyncClient, loc: GitHubLocator) -> FetchedItem:
        assert loc.ref is not None
        assert loc.ref_to is not None
        # Pin the head first and compare against that SHA, so the cited head is the one
        # whose diff is shown even if the branch moves meanwhile.
        head = await self._commit(client, loc, loc.ref_to)
        head_sha = str(head["sha"])
        data, _ = await self._get(
            client, f"{self._repo_path(loc)}/compare/{quote(loc.ref)}...{quote(head_sha)}"
        )
        commits = data.get("commits") or []
        files = data.get("files") or []
        total = data.get("total_commits")
        # The API lists at most 250 commits (oldest first) and 300 files.
        cut = (isinstance(total, int) and total > len(commits)) or len(files) >= COMPARE_FILE_CAP
        lines = [
            f"status: {data.get('status')}, ahead by {data.get('ahead_by')}, "
            f"behind by {data.get('behind_by')}, {total} commits",
            "commits:",
        ]
        lines += [f"{c.get('sha')} {_first_line(_dig(c, 'commit', 'message'))}" for c in commits]
        if cut:
            lines.append("(the GitHub API cut this comparison; not every commit or file is shown)")
        lines.append("files:")
        lines += _file_patches(files)
        base_sha = _dig(data, "merge_base_commit", "sha") or loc.ref
        return make_item(
            kind=SourceKind.GITHUB,
            locator=GitHubLocator(loc.owner, loc.repo, str(base_sha), head_sha).render(),
            raw="\n".join(lines),
            title=f"{loc.full_name} {loc.ref}..{loc.ref_to}",
            as_of=parse_timestamp(_dig(head, "commit", "committer", "date")),
            media_type="text/x-diff",
            truncated=cut,
        )

    async def _pull_files(
        self, client: httpx.AsyncClient, loc: GitHubLocator, *, max_files: int = PULL_FILE_CAP
    ) -> tuple[list[dict[str, Any]], bool]:
        """A pull request's files, paged; (files, whether more exist than were read)."""
        files: list[dict[str, Any]] = []
        page = 1
        while len(files) < max_files:
            batch, _ = await self._get(
                client,
                f"{self._repo_path(loc)}/pulls/{loc.pull}/files",
                {"per_page": 100, "page": page},
            )
            if not isinstance(batch, list) or not batch:
                return files, False
            files.extend(batch)
            if len(batch) < 100:
                return files[:max_files], len(files) > max_files
            page += 1
        return files[:max_files], True

    async def _pull(self, client: httpx.AsyncClient, loc: GitHubLocator) -> FetchedItem:
        assert loc.pull is not None
        pr, _ = await self._get(client, f"{self._repo_path(loc)}/pulls/{loc.pull}")
        files, more = await self._pull_files(client, loc)
        changed = pr.get("changed_files")
        cut = more or (isinstance(changed, int) and changed > len(files))
        lines = [
            f"pull request #{pr.get('number')}: {pr.get('title')}",
            f"state: {pr.get('state')} merged: {pr.get('merged')}",
            f"author: {_dig(pr, 'user', 'login')}",
            f"base: {_dig(pr, 'base', 'ref')} head: {_dig(pr, 'head', 'sha')}",
            f"updated: {pr.get('updated_at')}",
            f"files changed: {changed} (shown: {len(files)})",
            "",
            str(pr.get("body") or ""),
            "",
            "files:",
            *_file_patches(files),
        ]
        return make_item(
            kind=SourceKind.GITHUB,
            locator=loc.render(),
            raw="\n".join(lines),
            title=f"{loc.full_name}#{loc.pull}",
            as_of=parse_timestamp(pr.get("updated_at")),
            media_type="text/x-diff",
            data={"pull": _pick(pr, _PR_KEYS) | {"head_sha": _dig(pr, "head", "sha")}},
            truncated=cut,
        )


def _file_patches(files: Sequence[dict[str, Any]]) -> list[str]:
    """Per-file headers and patches; secret-looking files get a header only."""
    lines: list[str] = []
    for f in files:
        name = str(f.get("filename") or "")
        lines.append(f"--- {f.get('status')} {name}")
        if is_secret_path(name):
            lines.append("(content not read: secret-looking file)")
        elif f.get("patch"):
            lines.append(str(f["patch"]))
    return lines


def _dig(data: Any, *keys: str) -> Any:
    """Nested ``.get`` that tolerates missing keys and ``null`` values."""
    for key in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


_REPO_KEYS = ("full_name", "default_branch", "visibility", "pushed_at", "archived")
_PR_KEYS = ("number", "state", "merged", "draft", "updated_at", "merged_at")


def _pick(data: dict[str, Any], keys: Sequence[str]) -> dict[str, Any]:
    return {k: data.get(k) for k in keys}


def _first_line(message: object) -> str:
    lines = str(message or "").splitlines()
    return lines[0] if lines else ""
