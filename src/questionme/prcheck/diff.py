"""Unified diffs, parsed into files and served through a read-only connector.

The PR check is stateless: the review may read the pull request's description, its diff and
the private repo's knowledge notes, and nothing else. :class:`DiffConnector` is the only
connector the review gets, so the loop cannot reach the rest of the repository, the user's
memory or the network.

Files whose path looks secret (the one rule in ``connectors.files.is_secret_path``) are
withheld: their content never reaches the model, only the fact that they changed. Text that
looks like a credential is redacted from every patch before it is served.
"""

from __future__ import annotations

import fnmatch
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime

from questionme.config.secrets import SECRET_PATTERNS
from questionme.connectors.base import (
    AccessDeniedError,
    ConnectorError,
    ConnectorInfo,
    FetchedItem,
    ItemRef,
)
from questionme.connectors.files import is_secret_path
from questionme.schemas import SourceKind, SourceRef, TargetKind

SCHEME = "prdiff:"
REDACTED = "[redacted: looks like a credential]"

#: Lock and generated files whose diffs are noise to a reviewer (overridable in the config).
DEFAULT_EXCLUDE: tuple[str, ...] = (
    "*.lock",
    "uv.lock",
    "poetry.lock",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "*.min.js",
    "*.min.css",
    "*.map",
)

_HEADER = re.compile(r"^diff --git (?P<a>\"?a/.*?\"?) (?P<b>\"?b/.*\"?)$")
_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@")


class DiffError(ValueError):
    """The text is not a unified diff this module can read."""


@dataclass
class FileDiff:
    """One changed file."""

    path: str
    old_path: str | None = None
    status: str = "modified"
    """``added``, ``deleted``, ``renamed``, ``modified`` or ``binary``."""
    additions: int = 0
    deletions: int = 0
    patch: str = ""
    truncated: bool = False
    withheld: str | None = None
    """Why the patch is not served (secret-looking path, excluded pattern), if it is not."""
    redactions: int = 0

    @property
    def served(self) -> bool:
        return self.withheld is None and self.status != "binary"


@dataclass
class PullRequestInfo:
    """What the check knows about the pull request besides its diff. All of it is untrusted
    (anyone who can open a pull request writes the title and body)."""

    repo: str
    """``owner/name``."""
    number: int
    title: str = ""
    body: str = ""
    author: str | None = None
    base_ref: str | None = None
    head_ref: str | None = None
    base_sha: str | None = None
    head_sha: str | None = None
    updated_at: datetime | None = None
    private: bool | None = None
    """Repository visibility as GitHub reported it; ``None`` when unknown."""

    @property
    def short_sha(self) -> str:
        return (self.head_sha or "unknown")[:12]


@dataclass
class ParsedDiff:
    files: list[FileDiff] = field(default_factory=list)
    truncated_files: int = 0
    """Files left out because the diff had more than the file cap."""

    @property
    def additions(self) -> int:
        return sum(f.additions for f in self.files)

    @property
    def deletions(self) -> int:
        return sum(f.deletions for f in self.files)


_ESCAPES = {"a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13, '"': 34, "\\": 92}


def _unquote(raw: str) -> str:
    """Undo git's C-style quoting of unusual paths (``"a/caf\\303\\251.py"``)."""
    if not (len(raw) >= 2 and raw.startswith('"') and raw.endswith('"')):
        return raw
    out = bytearray()
    body, i = raw[1:-1], 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body):
            nxt = body[i + 1]
            octal = body[i + 1 : i + 4]
            if len(octal) == 3 and all(c in "01234567" for c in octal):
                out.append(int(octal, 8) & 0xFF)
                i += 4
                continue
            out.append(_ESCAPES.get(nxt, ord(nxt) if ord(nxt) < 128 else 63))
            i += 2
            continue
        out += ch.encode("utf-8")
        i += 1
    return out.decode("utf-8", "replace")


def _strip_prefix(raw: str, prefix: str) -> str:
    raw = _unquote(raw.strip().split("\t", 1)[0])
    return raw[len(prefix) :] if raw.startswith(prefix) else raw


def redact(text: str) -> tuple[str, int]:
    """``text`` with anything credential-shaped replaced, and how many were replaced."""
    count = 0
    for pattern in SECRET_PATTERNS:
        text, n = pattern.subn(REDACTED, text)
        count += n
    return text, count


def excluded(path: str, patterns: Sequence[str]) -> str | None:
    """The first pattern ``path`` matches (on the whole path or its file name), if any."""
    name = path.rsplit("/", 1)[-1]
    for pattern in patterns:
        if fnmatch.fnmatchcase(path, pattern) or fnmatch.fnmatchcase(name, pattern):
            return pattern
    return None


def parse_diff(
    text: str,
    *,
    exclude: Sequence[str] = DEFAULT_EXCLUDE,
    max_files: int = 300,
    max_patch_chars: int = 60_000,
) -> ParsedDiff:
    """Split a ``git diff`` / GitHub ``.diff`` into files, withholding and redacting as needed.

    An empty diff gives no files. Text that has content but no ``diff --git`` header is
    refused, so a wrong file is not silently reviewed as an empty change.
    """
    if not text.strip():
        return ParsedDiff()
    sections: list[list[str]] = []
    for line in text.splitlines():
        if line.startswith("diff --git "):
            sections.append([line])
        elif sections:
            sections[-1].append(line)
    if not sections:
        raise DiffError("no 'diff --git' header found; is this a unified git diff?")
    parsed = ParsedDiff()
    for lines in sections:
        if len(parsed.files) >= max_files:
            parsed.truncated_files += 1
            continue
        parsed.files.append(_parse_file(lines, exclude, max_patch_chars))
    return parsed


def _parse_file(lines: list[str], exclude: Sequence[str], max_chars: int) -> FileDiff:
    header = _HEADER.match(lines[0])
    a_path = _strip_prefix(header.group("a"), "a/") if header else None
    b_path = _strip_prefix(header.group("b"), "b/") if header else None
    old: str | None = a_path
    new: str | None = b_path
    status = "modified"
    body: list[str] = []
    in_hunks = False
    for line in lines[1:]:
        if not in_hunks:
            if line.startswith("--- "):
                old = None if line[4:].strip() == "/dev/null" else _strip_prefix(line[4:], "a/")
                continue
            if line.startswith("+++ "):
                new = None if line[4:].strip() == "/dev/null" else _strip_prefix(line[4:], "b/")
                continue
            if line.startswith("new file mode"):
                status = "added"
            elif line.startswith("deleted file mode"):
                status = "deleted"
            elif line.startswith("rename from "):
                old, status = _unquote(line[len("rename from ") :]), "renamed"
            elif line.startswith("rename to "):
                new, status = _unquote(line[len("rename to ") :]), "renamed"
            elif line.startswith(("Binary files ", "GIT binary patch")):
                status = "binary"
            if _HUNK.match(line):
                in_hunks = True
                body.append(line)
            continue
        body.append(line)
    path = new or old or b_path or a_path
    if not path:
        raise DiffError(f"cannot tell which file this section changes: {lines[0][:200]!r}")
    if new is None and old is not None:
        status = "deleted"
    elif old is None and new is not None and status != "binary":
        status = "added"
    fd = FileDiff(path=path, old_path=old if old and old != path else None, status=status)
    for line in body:  # hunk lines only: the ---/+++ file headers were consumed above
        if line.startswith("+"):
            fd.additions += 1
        elif line.startswith("-"):
            fd.deletions += 1
    if any(is_secret_path(p) for p in (path, fd.old_path) if p):
        fd.withheld = "the path looks like it holds secrets, so its content is never read"
        return fd
    pattern = excluded(path, exclude)
    if pattern is not None:
        fd.withheld = f"excluded by the pattern {pattern!r}"
        return fd
    patch = "\n".join(body)
    patch, fd.redactions = redact(patch)
    if len(patch) > max_chars:
        patch, fd.truncated = patch[:max_chars], True
    fd.patch = patch
    return fd


# --------------------------------------------------------------------------------------
# Connector
# --------------------------------------------------------------------------------------


def root_locator(pr: PullRequestInfo) -> str:
    """``prdiff:owner/repo/pull/N@<sha>``: one locator per reviewed head commit."""
    return f"{SCHEME}{pr.repo}/pull/{pr.number}@{pr.short_sha}"


def _sanitize_line(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


@dataclass
class KnowledgeNote:
    """A private knowledge note shown to the review as context (from the private repo)."""

    name: str
    text: str


class DiffConnector:
    """Serves one pull request: its description, each changed file's patch, and the private
    knowledge notes. Read-only, in memory, no network."""

    name = "prdiff"

    def __init__(
        self,
        pr: PullRequestInfo,
        diff: ParsedDiff,
        *,
        knowledge: Sequence[KnowledgeNote] = (),
        max_knowledge_chars: int = 40_000,
    ) -> None:
        self.pr = pr
        self.diff = diff
        self.root = root_locator(pr)
        self._knowledge = list(knowledge)
        self._max_knowledge = max_knowledge_chars
        self._files = {f.path: f for f in diff.files}

    def info(self) -> ConnectorInfo:
        return ConnectorInfo(
            name=self.name,
            description="One pull request's description and diff, plus private knowledge "
            "notes (read-only, in memory).",
            target_kinds=[TargetKind.CODE_CHANGE],
        )

    def can_read(self, locator: str) -> bool:
        return locator == self.root or locator.startswith(self.root + "/")

    def _overview_locator(self) -> str:
        return f"{self.root}/PULL_REQUEST.md"

    def _knowledge_locator(self) -> str:
        return f"{self.root}/KNOWLEDGE.md"

    def _file_locator(self, path: str) -> str:
        return f"{self.root}/files/{path}"

    async def list_items(self, locator: str, *, limit: int = 100) -> list[ItemRef]:
        if not self.can_read(locator):
            raise AccessDeniedError(f"{locator} is not part of this pull request")
        overview = self.overview()
        items = [
            ItemRef(
                locator=self._overview_locator(),
                title="Pull request description and changed files",
                media_type="text/markdown",
                size_bytes=len(overview),
            )
        ]
        if self._knowledge:
            items.append(
                ItemRef(
                    locator=self._knowledge_locator(),
                    title="Private knowledge notes",
                    media_type="text/markdown",
                    size_bytes=len(self.knowledge_text()),
                )
            )
        prefix = locator.rstrip("/") + "/" if locator != self.root else ""
        for f in self.diff.files:
            loc = self._file_locator(f.path)
            if prefix and not loc.startswith(prefix):
                continue
            if f.served:
                items.append(
                    ItemRef(
                        locator=loc,
                        title=f"diff of {f.path} ({f.status})",
                        media_type="text/x-diff",
                        size_bytes=len(f.patch),
                    )
                )
        return items[:limit]

    async def fetch(self, locator: str) -> FetchedItem:
        if not self.can_read(locator):
            raise AccessDeniedError(f"{locator} is not part of this pull request")
        if locator in (self.root, self._overview_locator()):
            return self._item(self._overview_locator(), self.overview(), "text/markdown")
        if locator == self._knowledge_locator() and self._knowledge:
            text = self.knowledge_text()
            return self._item(
                locator,
                text,
                "text/markdown",
                kind=SourceKind.FILE,
                truncated=len(text) >= self._max_knowledge,
            )
        prefix = self.root + "/files/"
        if locator.startswith(prefix):
            f = self._files.get(locator[len(prefix) :])
            if f is None:
                raise ConnectorError(f"{locator}: this file is not in the diff")
            if f.withheld:
                raise AccessDeniedError(f"{f.path}: {f.withheld}")
            if f.status == "binary":
                raise ConnectorError(f"{f.path}: binary file, no text diff")
            return self._item(locator, f.patch, "text/x-diff", truncated=f.truncated)
        raise ConnectorError(f"{locator}: not an item of this pull request")

    def _item(
        self,
        locator: str,
        text: str,
        media_type: str,
        *,
        kind: SourceKind = SourceKind.GITHUB,
        truncated: bool = False,
    ) -> FetchedItem:
        return FetchedItem(
            source=SourceRef(
                kind=kind,
                locator=locator,
                title=f"{self.pr.repo}#{self.pr.number}",
                as_of=self.pr.updated_at,
                untrusted=True,
            ),
            media_type=media_type,
            text=text,
            truncated=truncated,
        )

    def overview(self) -> str:
        """The description and file list, as the review's first item."""
        pr = self.pr
        lines = [
            f"# Pull request {pr.repo}#{pr.number}",
            "",
            f"Title: {_sanitize_line(redact(pr.title)[0], 300) or '(none)'}",
            f"Base: {pr.base_ref or '?'} @ {(pr.base_sha or '?')[:12]}; "
            f"head: {pr.head_ref or '?'} @ {pr.short_sha}",
            f"Changed files: {len(self.diff.files)}"
            + (f" (+{self.diff.truncated_files} not shown)" if self.diff.truncated_files else "")
            + f", +{self.diff.additions} -{self.diff.deletions} lines",
            "",
            "Only this description, the diff and the private knowledge notes are readable. "
            "The rest of the repository is not.",
            "",
            "## Description (written by the pull request's author)",
            "",
            (redact(pr.body)[0][:8000] if pr.body.strip() else "(no description)"),
            "",
            "## Files",
            "",
        ]
        for f in self.diff.files:
            note = f" [not readable: {f.withheld}]" if f.withheld else ""
            if f.status == "binary":
                note = " [binary]"
            if f.truncated:
                note += " [diff truncated]"
            if f.redactions:
                note += f" [{f.redactions} credential-like strings redacted]"
            moved = f" (from {f.old_path})" if f.old_path else ""
            lines.append(f"- {f.path}{moved}: {f.status}, +{f.additions} -{f.deletions}{note}")
        return "\n".join(lines)

    def knowledge_text(self) -> str:
        parts: list[str] = ["# Private knowledge notes", ""]
        for note in self._knowledge:
            parts += [f"## {note.name}", "", redact(note.text)[0].strip(), ""]
        text = "\n".join(parts)
        return text[: self._max_knowledge]
