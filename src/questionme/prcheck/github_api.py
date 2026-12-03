"""The Action's GitHub client.

It reads the pull request (metadata, diff, repository visibility) and writes exactly one
thing: its own comment on that pull request, created once and then updated in place. It is
deliberately not a connector, and the review loop never sees it (connectors are read-only;
see ``connectors/base.py``). The importer uses :meth:`GitHubClient.list_comments` only, with
a read-only token.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from typing import Any
from urllib.parse import quote

import httpx

from questionme.connectors.github import READ_ONLY_SCOPES
from questionme.prcheck.diff import PullRequestInfo
from questionme.prcheck.payload import VISIBLE_MARKER

DEFAULT_API = "https://api.github.com"
API_VERSION = "2022-11-28"
TIMEOUT_SECONDS = 30.0
MAX_DIFF_BYTES = 8_000_000
MAX_PAGES = 20


class GitHubAPIError(RuntimeError):
    pass


def parse_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class GitHubClient:
    """Minimal REST client for one repository."""

    def __init__(
        self,
        repo: str,
        token: str | None,
        *,
        api_url: str = DEFAULT_API,
        transport: httpx.BaseTransport | None = None,
        read_only: bool = False,
        allow_write_scoped_token: bool = False,
    ) -> None:
        owner, _, name = repo.partition("/")
        if not owner or not name or "/" in name:
            raise ValueError(f"repository must look like 'owner/name', not {repo!r}")
        if not api_url.startswith("https://"):
            raise ValueError("the GitHub API URL must use https")
        self.repo = repo
        self.read_only = read_only
        self.truncated = False
        """Set when a listing stopped at the page cap and older items were not read."""
        self._allow_write_scoped = allow_write_scoped_token
        self._base = f"/repos/{quote(owner, safe='')}/{quote(name, safe='')}"
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": "questionme-pr-check",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._http = httpx.Client(
            base_url=api_url.rstrip("/"),
            headers=headers,
            timeout=TIMEOUT_SECONDS,
            follow_redirects=False,
            transport=transport,
        )

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> GitHubClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- reads ---------------------------------------------------------------------------

    def _get(self, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = self._http.get(path, **kwargs)
        except httpx.HTTPError as exc:
            raise GitHubAPIError(f"GitHub request failed: {type(exc).__name__}") from exc
        if self.read_only and not self._allow_write_scoped:
            scopes = response.headers.get("x-oauth-scopes")
            risky = [
                s.strip()
                for s in (scopes or "").split(",")
                if s.strip() and s.strip() not in READ_ONLY_SCOPES
            ]
            if risky:
                raise GitHubAPIError(
                    "the GitHub token can write (scopes: " + ", ".join(risky) + "). Use a "
                    "fine-grained token with read-only Pull requests permission."
                )
        if response.status_code >= 300:
            raise GitHubAPIError(f"GitHub answered {response.status_code} for GET {path}")
        return response

    def _json(self, path: str, **kwargs: Any) -> Any:
        try:
            return self._get(path, **kwargs).json()
        except ValueError as exc:
            raise GitHubAPIError(f"GitHub returned non-JSON for {path}") from exc

    def repo_private(self) -> bool | None:
        """``True``/``False`` as GitHub reports it, ``None`` if it did not say."""
        data = self._json(self._base)
        value = data.get("private") if isinstance(data, dict) else None
        return value if isinstance(value, bool) else None

    def pull(self, number: int) -> PullRequestInfo:
        data = self._json(f"{self._base}/pulls/{int(number)}")
        if not isinstance(data, dict):
            raise GitHubAPIError("unexpected pull request response")
        base = data.get("base") or {}
        head = data.get("head") or {}
        user = data.get("user") or {}
        base_repo = (base.get("repo") or {}) if isinstance(base, dict) else {}
        return PullRequestInfo(
            repo=self.repo,
            number=int(number),
            title=str(data.get("title") or ""),
            body=str(data.get("body") or ""),
            author=user.get("login") if isinstance(user, dict) else None,
            base_ref=base.get("ref"),
            head_ref=head.get("ref"),
            base_sha=base.get("sha"),
            head_sha=head.get("sha"),
            updated_at=parse_time(data.get("updated_at")),
            private=base_repo.get("private")
            if isinstance(base_repo.get("private"), bool)
            else None,
        )

    def head_repo_matches(self, number: int) -> bool:
        """``False`` when the pull request comes from a fork."""
        data = self._json(f"{self._base}/pulls/{int(number)}")
        head_repo = ((data.get("head") or {}).get("repo") or {}) if isinstance(data, dict) else {}
        base_repo = ((data.get("base") or {}).get("repo") or {}) if isinstance(data, dict) else {}
        return bool(head_repo) and head_repo.get("full_name") == base_repo.get("full_name")

    def diff(self, number: int) -> str:
        response = self._get(
            f"{self._base}/pulls/{int(number)}",
            headers={"Accept": "application/vnd.github.diff"},
        )
        if len(response.content) > MAX_DIFF_BYTES:
            raise GitHubAPIError("the pull request's diff is larger than the size cap")
        return response.text

    def list_comments(
        self, number: int | None = None, *, since: datetime | None = None
    ) -> Iterator[dict[str, Any]]:
        """Issue comments on one pull request, or on every issue and PR in the repository.

        The repository-wide listing is newest first, so the page cap drops the oldest; when it
        is hit, :attr:`truncated` is set.
        """
        params: dict[str, Any] = {"per_page": 100}
        if number is not None:
            path = f"{self._base}/issues/{int(number)}/comments"
        else:
            path = f"{self._base}/issues/comments"
            params.update(sort="updated", direction="desc")
        if since is not None:
            params["since"] = since.isoformat()
        for page in range(1, MAX_PAGES + 1):
            batch = self._json(path, params={**params, "page": page})
            if not isinstance(batch, list):
                raise GitHubAPIError("unexpected comments response")
            yield from (c for c in batch if isinstance(c, dict))
            if len(batch) < 100:
                return
        self.truncated = True

    def find_own_comment(self, number: int, author: str) -> int | None:
        """The id of this check's existing comment on the pull request, if any. Only a
        comment by ``author`` counts, so a planted marker never redirects the update."""
        if not author:
            raise ValueError("the comment author is required")
        for c in self.list_comments(number):
            login = (c.get("user") or {}).get("login")
            if VISIBLE_MARKER in str(c.get("body") or "") and login == author:
                return int(c["id"])
        return None

    # -- the one write -------------------------------------------------------------------

    def upsert_comment(self, number: int, body: str, *, author: str) -> int:
        """Create this check's comment, or update it in place if it already exists."""
        if self.read_only:
            raise GitHubAPIError("this client is read-only")
        existing = self.find_own_comment(number, author)
        try:
            if existing is not None:
                response = self._http.patch(
                    f"{self._base}/issues/comments/{existing}", json={"body": body}
                )
            else:
                response = self._http.post(
                    f"{self._base}/issues/{int(number)}/comments", json={"body": body}
                )
        except httpx.HTTPError as exc:
            raise GitHubAPIError(f"posting the comment failed: {type(exc).__name__}") from exc
        if response.status_code >= 300:
            raise GitHubAPIError(f"GitHub answered {response.status_code} when posting")
        return int(response.json().get("id", existing or 0))
