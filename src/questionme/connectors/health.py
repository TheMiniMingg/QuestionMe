"""What a failed read says about its source: down, refusing the key, or only a bad locator.

The review's source check (``questionme.review.sources``) raises a source problem only for
failures that say something about the source itself, never for a locator the model got
wrong. This module sorts a connector's error into one of those, by the exception's type
first and then by the words the built-in connectors use in their errors (they never put a
key or a request URL in them). No model is involved and nothing is read.

A failure that is about the whole source (it cannot be reached, it refused the key or the
sign-in, its key is not stored) is marked ``whole_source``: the review's toolbox then stops
calling that source for the rest of the review instead of waiting on it again for each read.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from questionme.connectors.base import AccessDeniedError, ConnectorError
from questionme.i18n import N_
from questionme.schemas import SourceIssue


class SourceDownError(ConnectorError):
    """A read not tried because the same source failed earlier in this review."""

    def __init__(self, connector: str, reason: str) -> None:
        self.connector = connector
        self.reason = reason
        super().__init__(f"not tried again: {connector} failed earlier in this review ({reason})")


class AlreadyFailedError(ConnectorError):
    """A read not tried again because this exact read already failed in this review."""

    def __init__(self, first_ref: str, error: str, first: BaseException | None = None) -> None:
        self.first_ref = first_ref
        self.error = error
        self.first = first
        """What the first try raised, when it raised anything."""
        super().__init__(f"not tried again: this read already failed in this review ({error})")


@dataclass(frozen=True)
class Failure:
    """What a failed read means for its source."""

    issue: SourceIssue
    reason: str
    """Why, in a few words (``it could not be reached``); an English text marked for
    translation, shown with :func:`~questionme.i18n.tr`."""
    whole_source: bool
    """Every read from this source would fail the same way."""


#: (pattern, issue, reason, whole source), tried in order. Each pattern matches the words
#: a built-in connector or an MCP server's transport uses for that failure.
_KEY, _DOWN, _BLOCKED = SourceIssue.KEY, SourceIssue.UNREADABLE, SourceIssue.BLOCKED
_RULES: tuple[tuple[re.Pattern[str], SourceIssue, str, bool], ...] = tuple(
    (re.compile(pattern, re.IGNORECASE), issue, reason, whole)
    for pattern, issue, reason, whole in (
        (r"needs you to sign in again", _KEY, N_("its sign-in expired"), True),
        (
            r"\bsecret '[^']*' for MCP server .* is not set|\bis not set \(secret\b",
            _KEY,
            N_("its key is not stored"),
            True,
        ),
        (
            r"\b(HTTP|answered) (401|403)\b|\bInvalid credentials\b|\bUNAUTHORIZED\b|"
            r"\bx-signature\b|not authori[sz]ed|refused the key\b|"
            r"\btoken (has expired|is invalid)",
            _KEY,
            N_("it refused the key or sign-in"),
            True,
        ),
        (
            r"refused the download without a key|"
            r"needs an? .*\b(API key|key|UserID|credential|contact)\b|\bno UserID\b",
            _KEY,
            N_("it needs a key for this read"),
            False,
        ),
        (
            r"did not answer in time|\btimed out\b|request (to \S+ )?failed\W+\w*Timeout",
            _DOWN,
            N_("it did not answer in time"),
            True,
        ),
        (
            r"could not be reached|"
            r"request (to \S+ )?failed\W+(Connect|Read|Write|Pool|Remote|Network|Proxy)|"
            r"connection refused|nodename nor servname|name or service not known|"
            r"temporary failure in name resolution|network is unreachable|no route to host",
            _DOWN,
            N_("it could not be reached"),
            True,
        ),
        (
            r"\b(HTTP|answered) 429\b|rate.?limit|too many requests",
            _DOWN,
            N_("it is limiting requests"),
            True,
        ),
        (
            # The operating system refused to open a file (on a Mac, a folder such as
            # Documents that this program was not given access to).
            r"\[Errno (1|13)\] (Operation not permitted|Permission denied)|"
            r"cannot read \S.*: (Operation not permitted|Permission denied)",
            _BLOCKED,
            N_("this computer did not let QuestionMe read it"),
            False,
        ),
        (
            r"\b(HTTP|answered)( HTTP)? 5\d\d\b|down for maintenance",
            _DOWN,
            N_("it answered with a server error"),
            True,
        ),
    )
)

#: A safety rule refused the read on purpose: never a source problem.
_SAFETY = re.compile(
    r"usually holds secrets|never read|looks like a write|able to change things|"
    r"token can write",
    re.IGNORECASE,
)

#: What was asked for is not there.
_MISSING = re.compile(
    r"not found|no such|does not exist|is not a readable file|answered 404\b|HTTP 404\b",
    re.IGNORECASE,
)

#: The read itself was wrong (its locator or arguments), or too large to take.
_WRONG_READ = re.compile(
    r"bad (query|series|argument)|not a real date|must be|unknown (view|units|frequency|"
    r"aggregation)|given twice|not allowed (on|here)|over the .* byte cap|response too large|"
    r"larger than the size cap|narrow the call|not an acceptable|malformed|"
    r"not an? (MCP|FRED|git|github|file) locator|no tool ",
    re.IGNORECASE,
)


def down_key(connector: str, locator: str) -> str:
    """What a failure that is about the whole source puts out of reach: the connector,
    except for the web reader, which reads every website: there it is one site
    (``web:<host>``), so one site that is down does not stop reads from the others."""
    if connector == "web":
        from urllib.parse import urlsplit

        try:
            host = urlsplit(locator.strip()).hostname
        except ValueError:
            host = None
        return f"web:{host}" if host else "web"
    return connector


def classify_error(
    error: BaseException | str, *, own_read: bool = False, connector: str | None = None
) -> Failure | None:
    """What ``error`` (an exception a connector raised, or its text) says about the source,
    or ``None`` when it is about the read itself (a wrong locator, a missing item, a safety
    refusal).

    ``connector``: the connector's name, when known (a website's refusal is not about a key).

    ``own_read``: the read is one QuestionMe chose itself (the target's own reads), not one
    a model planned. Then a missing item, an error the server returned for the call or a
    refusal also counts: the read was right, so the source failed it. A safety refusal
    (a file that looks like it holds secrets) never counts.
    """
    from questionme.connectors.mcp_client import McpToolError
    from questionme.connectors.oauth import SignInNeededError

    if isinstance(error, (SourceDownError, AlreadyFailedError)):
        return None  # already counted where it first failed
    if isinstance(error, SignInNeededError):
        return Failure(SourceIssue.KEY, N_("its sign-in expired"), True)
    if isinstance(error, httpx.TimeoutException):
        return Failure(SourceIssue.UNREADABLE, N_("it did not answer in time"), True)
    if isinstance(error, httpx.TransportError):
        return Failure(SourceIssue.UNREADABLE, N_("it could not be reached"), True)
    # The connector's own words only: a tool error's detail is the server's untrusted text,
    # and must not decide that a whole source is down.
    text = error if isinstance(error, str) else f"{type(error).__name__}: {error}"
    if _SAFETY.search(text):
        return None
    for pattern, issue, reason, whole in _RULES:
        if pattern.search(text):
            if issue is SourceIssue.KEY and connector == "web":
                # A website takes no key from QuestionMe: a 401 or 403 is that page refusing.
                if not own_read:
                    return None
                return Failure(SourceIssue.BLOCKED, N_("it refused the read"), False)
            return Failure(issue, reason, whole)
    if not own_read:
        return None
    if isinstance(error, FileNotFoundError) or _MISSING.search(text):
        return Failure(SourceIssue.UNREADABLE, N_("it is not there (moved or deleted?)"), False)
    if isinstance(error, McpToolError) or _WRONG_READ.search(text):
        return Failure(SourceIssue.UNREADABLE, N_("it answered the read with an error"), False)
    if isinstance(error, AccessDeniedError):
        return Failure(SourceIssue.BLOCKED, N_("it refused the read"), False)
    if isinstance(error, (ConnectorError, OSError)):
        return Failure(SourceIssue.UNREADABLE, N_("it failed the read"), False)
    return None


def error_detail(error: BaseException | str, limit: int = 600) -> str:
    """The error as one short line to show (a server's own text is left out: it is
    untrusted, and the connector's message already says what happened)."""
    text = error if isinstance(error, str) else f"{type(error).__name__}: {error}"
    return " ".join(text.split())[:limit]
