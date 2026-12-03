"""Turning what a person types into a locator the connectors read.

People name a target the way they know it: ``~/code/engine``, ``owner/repo`` or a GitHub
link. The connectors only read their own forms (``file:``, ``git:``, ``github:``, ``mcp:``,
``mingstreet:`` and ``https://`` pages), so :func:`to_locator` maps one to the other. It
never reads a file's content and never decides what is allowed: the connectors still check
every locator against the user's allowlists.
"""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

from questionme.connectors.files import file_locator
from questionme.connectors.git import git_locator
from questionme.connectors.github import GitHubLocator

_SCHEMES = ("file:", "git:", "github:", "mcp:", "mingstreet:", "http://", "https://")
_OWNER = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})"
_NAME = r"[A-Za-z0-9._-]{1,100}"
_SHORT = re.compile(
    rf"^(?:(?:www\.)?github\.com/)?({_OWNER})/({_NAME})(?:/pull/([1-9][0-9]{{0,9}}))?/?$"
)
_PATHLIKE = ("/", "~", "./", "../")
_GITHUB_HOSTS = frozenset({"github.com", "www.github.com"})


def _github_url(text: str) -> str | None:
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") or (parts.hostname or "") not in _GITHUB_HOSTS:
        return None
    segments = [unquote(s) for s in parts.path.split("/") if s]
    if len(segments) < 2:
        return None
    owner, repo = segments[0], segments[1].removesuffix(".git")
    if not re.fullmatch(_OWNER, owner) or not re.fullmatch(_NAME, repo):
        return None
    rest = segments[2:]
    loc = GitHubLocator(owner, repo)
    if len(rest) >= 2 and rest[0] == "pull" and rest[1].isdigit():
        loc = GitHubLocator(owner, repo, pull=int(rest[1]))
    elif len(rest) >= 2 and rest[0] == "commit":
        loc = GitHubLocator(owner, repo, rest[1])
    elif len(rest) >= 2 and rest[0] == "compare" and "..." in rest[1]:
        a, _, b = rest[1].partition("...")
        loc = GitHubLocator(owner, repo, a, b)
    elif len(rest) >= 3 and rest[0] in ("blob", "tree"):
        # A branch name with a slash is ambiguous in these links; the first part is taken.
        loc = GitHubLocator(owner, repo, rest[1], None, "/".join(rest[2:]))
    elif len(rest) == 2 and rest[0] == "tree":
        loc = GitHubLocator(owner, repo, rest[1])
    return loc.render()


def to_locator(text: str) -> str:
    """The connector locator for ``text``, or ``text`` unchanged if it already is one.

    * A GitHub link (repository, pull request, commit, comparison, file or folder) becomes a
      ``github:`` locator; ``owner/repo`` does too, unless a folder of that name exists here.
    * A path (one that exists, or that starts with ``/``, ``~``, ``./`` or ``../``) becomes
      ``git:`` when it is a folder holding ``.git`` and ``file:`` otherwise. Paths are made
      absolute and ``~`` is expanded. ``owner/repo/pull/N`` is a pull request.
    * Anything else is returned stripped, for the registry to accept or refuse.
    """
    loc = text.strip()
    if loc.startswith(("github.com/", "www.github.com/")):
        github = _github_url("https://" + loc)
        if github is not None:
            return github
    github = _github_url(loc)
    if github is not None:
        return github
    if loc.startswith(_SCHEMES):
        return loc
    path = Path(loc).expanduser()
    try:
        exists = path.exists()
    except OSError:
        exists = False
    if exists or loc.startswith(_PATHLIKE):
        path = path.resolve()
        if path.is_dir() and (path / ".git").exists():
            return git_locator(path)
        return file_locator(path)
    short = _SHORT.fullmatch(loc)
    if short:
        owner, repo, pull = short.group(1), short.group(2).removesuffix(".git"), short.group(3)
        return GitHubLocator(owner, repo, pull=int(pull) if pull else None).render()
    return loc
