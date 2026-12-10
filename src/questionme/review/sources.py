"""The source check: before a review asks any model anything, check that the sources it needs
can be read, are fresh and are allowed, and raise each gap as the review's first question:
"I couldn't read X, so Y went unchecked", with the fix.

Why: a review that could not read part of what it reviews still finishes and still asks
questions, so the gap is silent. A sign-in that expired, a key for the wrong environment, a
server that is down or a feed that stopped updating would leave whole parts unchecked while
the result looks complete.

How, with no model call and nothing paid:

* **Before the review** (:meth:`SourceCheck.before`): the target's own reads (a Mingstreet
  target's read plan, a folder's listing, a file, a repository) are made through the
  review's toolbox. The review then reuses them from the toolbox, so nothing is read twice.
  A read that fails is sorted by :func:`questionme.connectors.health.classify_error`; a
  locator nothing can read is explained from the connectors that exist (not set up, not
  allowed, a source policy). Daily market data older than the last full trading session,
  and a source's own ``STALE`` warning, are raised as stale.
* **When nothing of the target could be read**, the review stops there: the model would
  only be paid to say it has nothing to look at.
* **After the review** (:meth:`SourceCheck.after`): reads the model planned that failed
  because the source was down or refused the key (not because the locator was wrong) are
  raised too, so a gap found halfway is not silent either.

Each problem becomes a question (:func:`record`) on its own hypothesis and evidence, with
provenance ``questionme``/``source-check`` and check ids ``QM-SRC-<ISSUE>``. It is shown
before every other question (:func:`source_first`). A problem already asked and still open is
carried, not asked twice; one the user answered is asked again only after the source read
fine in a later review and broke again (``Review.sources_read``). An open one whose source
reads fine again is marked stale (``stale_since``) so it reads as possibly settled.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from questionme.connectors import mingstreet
from questionme.connectors.base import Connector
from questionme.connectors.health import (
    AlreadyFailedError,
    Failure,
    SourceDownError,
    classify_error,
    down_key,
    error_detail,
)
from questionme.connectors.mcp_client import parse_mcp_locator
from questionme.i18n import N_, list_sep, tr, use_language
from questionme.review.source_marks import (
    FINGERPRINT_PREFIX,
    MODEL,
    PROVIDER,
    TRADE_SOURCE,
    is_source_question,
    issue_label,
    source_first,
)
from questionme.review.tools import ToolBox, ToolCall, ToolKind
from questionme.schemas import (
    SEVERITY_RANK,
    CheckedItem,
    Domain,
    Evidence,
    EvidenceStatus,
    Hypothesis,
    HypothesisKind,
    HypothesisStatus,
    Question,
    QuestionCategory,
    QuestionKind,
    QuestionProvenance,
    QuestionStatus,
    Review,
    Severity,
    SourceIssue,
    SourceKind,
    SourceProblem,
    SourceRef,
    Target,
    Verification,
    VerificationMethod,
    utcnow,
)
from questionme.schemas.review import MAX_SOURCE_PROBLEMS
from questionme.store import Store, VersionConflictError

log = logging.getLogger(__name__)

__all__ = [
    "CHECK_IDS",
    "MODEL",
    "PROVIDER",
    "SourceCheck",
    "fingerprint",
    "is_source_question",
    "mark_recovered",
    "record",
    "source_first",
]

#: The check id each kind of source problem is raised under.
CHECK_IDS: dict[SourceIssue, str] = {
    issue: f"QM-SRC-{issue.value.upper()}" for issue in SourceIssue
}

#: Free-data locator schemes and the connector that reads each.
FREE_DATA_SCHEMES: dict[str, str] = {
    "fred": "fred",
    "alfred": "fred",
    "edgar": "edgar",
    "treasury": "treasury",
    "bls": "bls",
    "bea": "bea",
    "cftc": "cftc",
    "finra": "finra",
    "fedreg": "fedreg",
}

#: Free-data sources that do not run until set up (a contact or a key), as opposed to those
#: that run unless the user turned them off.
NEEDS_SETUP = frozenset({"edgar", "bea"})

#: Locator schemes a connector reads, and the connector's name.
_SCHEME_SOURCES: dict[str, str] = {
    "file": "files",
    "git": "git",
    "github": "github",
    "https": "web",
    "http": "web",
    "mingstreet": f"mcp:{mingstreet.SERVER_NAME}",
    **FREE_DATA_SCHEMES,
}

#: Names that are the same in every language.
_PROPER_NAMES: dict[str, str] = {
    "fred": "FRED",
    "edgar": "SEC EDGAR",
    "bls": "BLS",
    "bea": "BEA",
    "cftc": "CFTC",
    "finra": "FINRA",
    "github": "GitHub",
    f"mcp:{mingstreet.SERVER_NAME}": "Mingstreet",
}

_LABELS: dict[str, str] = {
    "files": N_("your files"),
    "git": N_("the git repository"),
    "web": N_("the website"),
    "treasury": N_("US Treasury data"),
    "fedreg": N_("the Federal Register"),
}

#: A warning a source puts in its own answer to say its data is stale (``STALE_SOURCE``).
_STALE_WARNING = re.compile(r"^\s*STALE\b|^\s*STALE_", re.IGNORECASE)

#: How long after a session's close its data may still be missing before it counts: the
#: site builds that follow a close take a while.
SESSION_GRACE = timedelta(hours=6)

#: Data that missed this many full trading sessions is raised as high.
STALE_HIGH_SESSIONS = 3

#: Most failed reads named as checked on one question.
MAX_CHECKED = 5


# --------------------------------------------------------------------------------------
# Telling source questions apart
# --------------------------------------------------------------------------------------


def fingerprint(issue: SourceIssue, source: str) -> str:
    return f"{FINGERPRINT_PREFIX}{issue.value}:{source}"[:200]


def reason_text(problem: SourceProblem) -> str:
    """A recorded problem's reason in the current language."""
    return tr(problem.reason) if problem.reason else issue_label(problem.issue.value)


def problem_line(problem: SourceProblem) -> str:
    """``label (reason)`` for one recorded problem, in the current language: the form the
    question itself uses ("I couldn't read X (why)")."""
    return source_label(problem.source) + tr(" ({detail})", detail=reason_text(problem))


def _fingerprint_source(fp: str | None) -> str | None:
    if not fp or not fp.startswith(FINGERPRINT_PREFIX):
        return None
    _, _, source = fp[len(FINGERPRINT_PREFIX) :].partition(":")
    return source or None


# --------------------------------------------------------------------------------------
# Naming sources
# --------------------------------------------------------------------------------------


def scheme_of(locator: str) -> str | None:
    scheme, sep, _ = locator.strip().partition(":")
    return scheme.lower() if sep and scheme.isalpha() else None


def readable_kind(locator: str) -> bool:
    """True when ``locator`` is something a connector reads (as opposed to a decision or a
    trade, which QuestionMe holds itself)."""
    scheme = scheme_of(locator)
    return scheme is not None and (scheme in _SCHEME_SOURCES or scheme == "mcp")


def source_of(locator: str, connector: str | None = None) -> str:
    """The source a read belongs to, as a stable key: its connector's name, or one website
    (``web:<host>``) for the web reader, which reads them all."""
    scheme = scheme_of(locator)
    if connector == "web" or (connector is None and scheme in ("http", "https")):
        return down_key("web", locator)
    if connector:
        return connector
    if scheme == "mcp":
        try:
            return f"mcp:{parse_mcp_locator(locator).server}"
        except Exception:
            return "mcp"
    if scheme is None:
        return locator.split("?", 1)[0][:200]
    return _SCHEME_SOURCES.get(scheme, scheme)


def source_label(source: str) -> str:
    """A source as a reader knows it, in the current language."""
    if source in _PROPER_NAMES:
        return _PROPER_NAMES[source]
    if source in _LABELS:
        return tr(_LABELS[source])
    if source.startswith("mcp:"):
        return tr("the {name} MCP server", name=source[4:])
    if source.startswith(TRADE_SOURCE):
        return tr("the trade source {name}", name=source[len(TRADE_SOURCE) :])
    if source.startswith("web:"):
        return source[len("web:") :]  # the website's own name
    return source


def _source_kind(source: str) -> SourceKind:
    if source == "files" or source.startswith(TRADE_SOURCE):
        return SourceKind.FILE
    if source == "git":
        return SourceKind.GIT
    if source == "github":
        return SourceKind.GITHUB
    if source == "web" or source.startswith("web:"):
        return SourceKind.URL
    if source.startswith("mcp:"):
        return SourceKind.MCP_TOOL
    return SourceKind.FREE_DATA


# --------------------------------------------------------------------------------------
# What went wrong, and how to fix it
# --------------------------------------------------------------------------------------


@dataclass
class _Found:
    """A problem while it is being gathered (texts are written when it is recorded)."""

    issue: SourceIssue
    source: str
    reason: str
    """``N_`` text: why, in a few words."""
    locators: list[str] = field(default_factory=list)
    details: list[str] = field(default_factory=list)
    refs: list[str] = field(default_factory=list)
    """``tool:<call id>`` of the reads behind it."""
    severity: Severity = Severity.MEDIUM
    whole_target: bool = False
    own: bool = False
    """It is about the target's own reads (else a read the model planned)."""
    fix_hint: dict[str, str] = field(default_factory=dict)
    """Extra facts the fix names (a tool, an allowlist value)."""
    as_of: datetime | None = None
    sessions: int = 0
    wide: bool = False
    """It is about the source itself, not this target (a sign-in, a server that is down,
    data that stopped updating, a source not set up): every target that reads the source
    meets it, so one open question covers them all instead of one per target."""

    rows: list[tuple[str, str, str | None]] = field(default_factory=list)
    """(locator, what happened, ref) for each read, in order: what "already checked" shows.
    An empty detail is a read not tried, because the source had already failed."""

    def add(self, locator: str, detail: str, ref: str | None) -> None:
        if locator and locator not in self.locators:
            self.locators.append(locator)
            self.rows.append((locator, detail, ref))
        if detail and detail not in self.details:
            self.details.append(detail)
        if ref and ref not in self.refs:
            self.refs.append(ref)


def _ask_line(issue: SourceIssue) -> str:
    if issue is SourceIssue.KEY:
        return tr("Can you fix the key or sign-in so it can be read next time?")
    if issue is SourceIssue.BLOCKED:
        return tr("Should QuestionMe be allowed to read it?")
    return tr("Is it working again, or does it need fixing?")


def _fix(found: _Found, label: str, unchecked: str) -> str:
    """What to do about ``found``, in the current language."""
    source, issue = found.source, found.issue
    mingstreet_server = source == f"mcp:{mingstreet.SERVER_NAME}"
    os_refused = found.reason == N_("this computer did not let QuestionMe read it")
    if source.startswith(TRADE_SOURCE) and issue is not SourceIssue.STALE and not os_refused:
        # The broker's own fix (a Webull key for the other environment, a clock that is
        # off) when QuestionMe recognises what it said; else the source's keys.
        name = source[len(TRADE_SOURCE) :]
        if found.fix_hint.get("text"):
            return found.fix_hint["text"]
        if issue is SourceIssue.KEY:
            return tr(
                "Enter its keys again: `questionme trades keys {name}` (or Settings, Trade "
                "reading in the Mac app), then read trades again with `questionme trades sync "
                "--source {name}`.",
                name=name,
            )
        return tr(
            "Read its trades by hand to see the whole error: `questionme trades sync --source "
            "{name}`. If it keeps failing, check the source's settings (`questionme trades "
            "list`).",
            name=name,
        )
    if issue is SourceIssue.STALE:
        if found.as_of is None:
            return tr(
                "{source} says its own data is stale. Check that its updates are running, "
                "then review again.",
                source=label,
            )
        return tr(
            "Check that {source} is still updating: its newest data is from {as_of}. Review "
            "again after it updates.",
            source=label,
            as_of=_when(found.as_of),
        )
    if issue is SourceIssue.KEY:
        if mingstreet_server:
            return tr(
                "Sign in to Mingstreet again: in the Mac app, Settings, Background work, Sign "
                "in; or run `questionme setup` in Terminal. Then review again."
            )
        if source.startswith("mcp:"):
            if found.reason == N_("its key is not stored"):
                return tr(
                    "Store its key: run `questionme setup`, or set the secret its settings name "
                    "(Settings, What QuestionMe may read, MCP servers). Then review again."
                )
            return tr(
                "Sign in again or store a working key for {source}: run `questionme setup`. "
                "Then review again.",
                source=label,
            )
        if source == "github":
            return tr(
                "Store a GitHub token that can read it: Settings, Keys and tokens, or "
                "`questionme setup --more-keys`. Then review again."
            )
        if source in FREE_DATA_SCHEMES.values():
            return tr(
                "Store a free key for {source}: run `questionme setup --more-keys` (or "
                "Settings, Keys and tokens). If one is stored, it may be wrong or revoked: "
                "enter it again. Then review again.",
                source=label,
            )
        return tr(
            "Check the key or sign-in for {source} (Settings, Keys and tokens), then review again.",
            source=label,
        )
    if issue is SourceIssue.BLOCKED:
        hint = found.fix_hint
        if found.reason == N_("it refused the read") and source.startswith("web:"):
            return tr(
                "{source} refused to show the page to QuestionMe (it may need a login or block "
                "automated readers). Review a page it shows to everyone, or leave it out.",
                source=label,
            )
        if os_refused:
            return tr(
                "The files are there, but this computer refused to let QuestionMe open them. "
                "On a Mac, folders such as Documents, Desktop and Downloads need permission: "
                "in System Settings, Privacy & Security, Full Disk Access, turn on the program "
                "that runs QuestionMe ({program}), or the QuestionMe app if the review started "
                "there. Otherwise check the files' permissions. Then review again.",
                program=_program(),
            )
        if "allow" in hint:
            return tr(
                "Let QuestionMe read it: `questionme allow {value}` (or Settings, What "
                "QuestionMe may read). Then review again.",
                value=hint["allow"],
            )
        if "tool" in hint:
            return tr(
                "Allow the tool {tool} for {source}: Settings, What QuestionMe may read, MCP "
                "servers, Tools it may call. Or leave it off, and {unchecked} stays unchecked.",
                tool=hint["tool"],
                source=label,
                unchecked=unchecked,
            )
        if "policy" in hint:
            return tr(
                "A source policy in your settings keeps {source} from the model this review "
                "uses (Settings, What QuestionMe may read, Which models may see a source). "
                "Change it there, or review with a model it allows.",
                source=label,
            )
        if mingstreet_server:
            return tr(
                "Connect Mingstreet: in the Mac app, Settings, Background work, Connect and "
                "sign in; or run `questionme setup` in Terminal."
            )
        if source.startswith("mcp:"):
            return tr(
                "Set up the MCP server {name}: Settings, What QuestionMe may read, MCP servers.",
                name=source[4:],
            )
        if source in NEEDS_SETUP:
            return tr(
                "Set it up in Settings, What QuestionMe may read, or run `questionme setup "
                "--more-keys` (it asks for what {source} needs). Then review again.",
                source=label,
            )
        if source in FREE_DATA_SCHEMES.values():
            return tr(
                "It is turned off in Settings, What QuestionMe may read, Free public data "
                "sources turned off. Turn it back on to let reviews read it, or leave it off."
            )
        return tr("Let QuestionMe read it in Settings, What QuestionMe may read.")
    # Unreadable.
    network = found.reason in (N_("it could not be reached"), N_("it did not answer in time"))
    if network and source.startswith("web:"):
        return tr(
            "Check this computer's internet connection. If {source} itself is down, review "
            "again once it is back.",
            source=label,
        )
    if found.reason == N_("it is not there (moved or deleted?)") and source == "github":
        return tr(
            "GitHub did not show it. If the repository is private, store a GitHub token that "
            "can read it (Settings, Keys and tokens, or `questionme setup --more-keys`). If it "
            "moved or was renamed, review it at its new place (`questionme review "
            "<owner/repo>`)."
        )
    if network:
        return tr(
            "Check this computer's internet connection and {source}'s address in settings. "
            "If {source} itself is down, review again once it is back.",
            source=label,
        )
    if found.fix_hint.get("empty"):
        if source == "files":
            return tr(
                "The folder is there but holds nothing QuestionMe reads: it is empty, or has "
                "only hidden, ignored or secret-looking files, which are never read. Add what "
                "it should review, or review the folder that holds it."
            )
        return tr(
            "{source} answered, but with nothing to read there. Check that the review points "
            "at the right place, then review again.",
            source=label,
        )
    if found.reason == N_("it is not there (moved or deleted?)"):
        return tr(
            "It is not where the review looked. If it moved, review it at its new place "
            "(`questionme review <new place>`); if it is gone, stop watching it "
            "(`questionme unwatch <name>`, or Watching in the Mac app)."
        )
    return tr(
        "{source} is having trouble ({reason}). Review again later; if it keeps happening, "
        "check {source} and its settings, or tell whoever runs it.",
        source=label,
        reason=tr(found.reason),
    )


def _program() -> str:
    """The program running this review, as the Mac's privacy settings list it."""
    import sys

    return sys.executable or "python3"


def _when(moment: datetime) -> str:
    from questionme.i18n import fmt_market_time

    return fmt_market_time(moment)


# --------------------------------------------------------------------------------------
# The check
# --------------------------------------------------------------------------------------


class SourceCheck:
    """Checks the sources one review needs. Build one per review, with its toolbox and the
    connectors as configured (before any guard), which explain why a locator is unreadable."""

    def __init__(
        self,
        toolbox: ToolBox,
        connectors: Sequence[Connector] = (),
        *,
        now: datetime | None = None,
        language: str | None = None,
    ) -> None:
        self.toolbox = toolbox
        self.connectors = list(connectors)
        self._now = now
        self.language = language
        """The language questions are written in: QuestionMe's own words about a read
        (``the tool ... is not on the allowed list``) are kept in it."""
        self.found: list[_Found] = []
        self.whole_target = False
        """Nothing of the target itself could be read for a source reason: the review stops
        before any model call."""
        self._own_calls = 0
        """How many toolbox calls the check itself made (later ones are the review's)."""
        self._gone: set[str] = set()
        """Reads that failed because the target moved on (a pick off the current list):
        a fact about the target, not a source problem."""
        self._seen_after = 0

    # -- before the review --------------------------------------------------------------

    async def before(self, target: Target) -> list[_Found]:
        """Read what the target stands for, and gather what failed or came back stale."""
        with use_language(self.language):
            return await self._before(target)

    async def _before(self, target: Target) -> list[_Found]:
        start = len(self.toolbox.calls)
        locator = target.locator
        if not readable_kind(locator):
            self._own_calls = len(self.toolbox.calls)
            return []
        reads: list[str] = []
        skip: set[str] = set()
        read_ok: bool | None = None
        if locator.startswith(mingstreet.TARGET_SCHEME):
            reads = await self._mingstreet_reads(target)
        elif not self.toolbox.can_read(locator):
            self._unreadable(locator, own=True)
        else:
            skip, read_ok = await self._probe(locator)
            reads = [locator]
        calls = self.toolbox.calls[start:]
        skip |= {c.ref for c in calls if c.locator in self._gone}
        for call in calls:
            if not call.ok and call.ref not in skip:
                self._failed_call(call, own=True)
        self._stale(calls, own=True)
        ok = any(c.ok and c.kind in (ToolKind.FETCH, ToolKind.LIST) for c in calls)
        if read_ok is not None:
            ok = read_ok
        if not ok and self.found and (reads or not self.toolbox.can_read(locator)):
            self.whole_target = True
            for f in self.found:
                if f.own:
                    f.whole_target = True
                    f.severity = Severity.HIGH
        self._own_calls = len(self.toolbox.calls)
        return list(self.found)

    async def _probe(self, locator: str) -> tuple[set[str], bool]:
        """List the target; read it too when the listing is only the target itself (a
        file, a web page: listing those reads nothing) or failed (it may not be a folder).
        Returns the failed calls that say nothing (a listing failure the read explains) and
        whether the target itself was read."""
        listing = await self.toolbox.list_items(locator, limit=200)
        items = (listing.items or []) if listing.ok else []
        itself = len(items) == 1 and _same(items[0].locator, locator)
        if items and not itself:
            return set(), True
        fetched = await self.toolbox.fetch(locator)
        if listing.ok and not items and not fetched.ok:
            # Listed fine but holds nothing to read (an empty folder, or only files that are
            # never read): reading it as one item then fails as "not there", which it is not.
            exc = self.toolbox.failures.get(fetched.call.ref)
            failure = classify_error(exc, own_read=True) if exc is not None else None
            if failure is None or failure.reason == N_("it is not there (moved or deleted?)"):
                source = source_of(locator, listing.call.connector)
                f = self._get(
                    SourceIssue.UNREADABLE,
                    source,
                    N_("there is nothing in it QuestionMe can read"),
                    own=True,
                )
                f.fix_hint["empty"] = "1"
                f.add(locator, tr("it listed no items"), listing.call.ref)
                return {fetched.call.ref}, False
        if listing.ok:
            return set(), fetched.ok
        if fetched.ok:
            return {listing.call.ref}, True  # not a folder: read fine as one item
        fetch_exc = self.toolbox.failures.get(fetched.call.ref)
        if isinstance(fetch_exc, SourceDownError):
            return set(), False  # the listing's failure put the source out of reach
        # Both failed: keep the error that says more. "Not there" from reading a folder as
        # one item says less than a listing refused by the computer or the source.
        missing = N_("it is not there (moved or deleted?)")
        listing_exc = self.toolbox.failures.get(listing.call.ref)
        said = (
            classify_error(listing_exc, own_read=True, connector=listing.call.connector)
            if listing_exc is not None
            else None
        )
        if said is not None and said.reason != missing:
            got = (
                classify_error(fetch_exc, own_read=True, connector=fetched.call.connector)
                if fetch_exc is not None
                else None
            )
            if got is None or got.reason == missing:
                return {fetched.call.ref}, False
        return {listing.call.ref}, False

    async def _mingstreet_reads(self, target: Target) -> list[str]:
        """Make the reads a Mingstreet target stands for (the same the review frames from)."""
        from questionme.connectors.base import ConnectorError, FetchedItem

        async def fetch(loc: str) -> FetchedItem:
            outcome = await self.toolbox.fetch(loc)
            if not outcome.ok or outcome.item is None:
                raised = self.toolbox.failures.get(outcome.call.ref)
                if isinstance(raised, ConnectorError):
                    raise raised
                raise ConnectorError(outcome.call.error or f"could not read {loc}")
            return outcome.item

        try:
            plan = await mingstreet.resolve_read_plan(target.locator, fetch)
        except (ConnectorError, ValueError) as exc:
            # A failed lookup read is examined with the other calls; an unknown engine id
            # or target kind is not a source problem.
            log.info("no read plan for %s: %s", target.locator, exc)
            return []
        self._gone.update(plan.gone)
        done = {i.source.locator for i in plan.prefetched}
        for loc in plan.locators:
            if loc in done:
                continue
            if not self.toolbox.can_read(loc):
                self._unreadable(loc, own=True, target=target)
                continue
            await self.toolbox.fetch(loc)
        return list(plan.locators)

    # -- after the review ---------------------------------------------------------------

    def after(self) -> list[_Found]:
        """Problems in the reads the review made after the check (the model's own plans):
        only a source that is down or refused the key, never a locator that was wrong."""
        with use_language(self.language):
            return self._after()

    def _after(self) -> list[_Found]:
        known = {(f.issue, f.source) for f in self.found}
        new: list[_Found] = []
        calls = self.toolbox.calls[max(self._own_calls, self._seen_after) :]
        self._seen_after = len(self.toolbox.calls)
        before = len(self.found)
        for call in calls:
            if not call.ok and call.locator not in self._gone:
                if self.toolbox.brief_drop(call):
                    # The source dropped for a while and read fine again: not a problem to
                    # ask the user about (on 2026-12-09 Mingstreet dropped for 18 seconds).
                    continue
                self._failed_call(call, own=False)
        self._stale(calls, own=False)
        for f in self.found[before:]:
            if (f.issue, f.source) not in known:
                new.append(f)
        return new

    def sources_read(self) -> list[str]:
        """The sources this review read something from."""
        out: list[str] = []
        for call in self.toolbox.calls:
            readable = call.kind in (ToolKind.FETCH, ToolKind.LIST)
            if not (call.ok and call.connector and readable and call.locator):
                continue
            source = source_of(call.locator, call.connector)
            if source not in out:
                out.append(source)
        return out[:100]

    # -- gathering ----------------------------------------------------------------------

    def _get(self, issue: SourceIssue, source: str, reason: str, *, own: bool) -> _Found:
        for f in self.found:
            if f.issue is issue and f.source == source:
                f.own = f.own or own
                return f
        f = _Found(issue=issue, source=source, reason=reason, own=own)
        self.found.append(f)
        return f

    def _failed_call(self, call: ToolCall, *, own: bool) -> None:
        if call.kind not in (ToolKind.FETCH, ToolKind.LIST) or not call.locator:
            return
        if call.redirected_to is not None and call.redirected_to in self.toolbox.fetched:
            return  # Mingstreet named the tool for it, and that read worked
        exc = self.toolbox.failures.get(call.ref)
        if isinstance(exc, AlreadyFailedError):
            return  # the same read failed earlier in this review: counted there
        if isinstance(exc, SourceDownError):
            # Not tried again: counted where it first failed; name the read it cost.
            for f in self.found:
                if f.source == exc.connector and f.issue in (
                    SourceIssue.KEY,
                    SourceIssue.UNREADABLE,
                ):
                    f.add(call.locator, "", call.ref)
                    break
            return
        if exc is None:
            if call.connector is None:  # nothing can read it
                self._unreadable(call.locator, own=own, ref=call.ref)
            return
        failure: Failure | None = classify_error(exc, own_read=own, connector=call.connector)
        if failure is None:
            return
        source = source_of(call.locator, call.connector)
        found = self._get(failure.issue, source, failure.reason, own=own)
        found.wide = found.wide or failure.whole_source
        found.add(call.locator, error_detail(exc), call.ref)

    def _unreadable(
        self,
        locator: str,
        *,
        own: bool,
        ref: str | None = None,
        target: Target | None = None,
    ) -> None:
        """Why no connector reads ``locator``, from the connectors that exist."""
        source = source_of(locator)
        scheme = scheme_of(locator)
        if scheme is None or (scheme not in _SCHEME_SOURCES and scheme != "mcp"):
            return  # not a source at all (a model's made-up locator)
        if scheme == "mingstreet" and any(c.name == source for c in self.connectors):
            return  # read through its plan instead; an unknown name is not a source issue
        guarded = self._refused_by_guard(locator)
        if guarded == "scope":
            return  # left out by the user's own scope
        if not own:
            # A read the model planned: the user's settings say what is read, so one they
            # left off (an optional source not set up, one turned off or never allowed, a
            # policy) is their choice, not a gap to ask about.
            return
        if guarded == "policy":
            f = self._get(
                SourceIssue.BLOCKED, source, N_("a source policy keeps it from this model"), own=own
            )
            f.fix_hint["policy"] = "1"
            f.add(locator, tr("a source policy in settings keeps it from this review's model"), ref)
            return
        if scheme == "mcp" or scheme == "mingstreet":
            server = source[4:] if source.startswith("mcp:") else source
            connector = next((c for c in self.connectors if c.name == source), None)
            if connector is not None:
                try:
                    tool = parse_mcp_locator(locator).tool
                except Exception:
                    return
                f = self._get(
                    SourceIssue.BLOCKED, source, N_("a tool it needs is not allowed"), own=own
                )
                if tool:
                    f.fix_hint["tool"] = tool
                f.add(
                    locator,
                    tr(
                        "the tool {tool} is not on the allowed list for {server}",
                        tool=tool,
                        server=server,
                    ),
                    ref,
                )
                return
            f = self._get(SourceIssue.BLOCKED, source, N_("it is not set up"), own=own)
            f.wide = True
            f.add(locator, tr("no MCP server named {server} is set up", server=server), ref)
            return
        if source in FREE_DATA_SCHEMES.values():
            if source in NEEDS_SETUP:
                f = self._get(SourceIssue.KEY, source, N_("it is not set up"), own=own)
            else:
                f = self._get(SourceIssue.BLOCKED, source, N_("it is turned off"), own=own)
            f.wide = True
            f.add(locator, tr("no connector is set up for it"), ref)
            return
        f = self._get(
            SourceIssue.BLOCKED, source, N_("QuestionMe is not allowed to read it"), own=own
        )
        value = _allow_value(locator)
        if value:
            f.fix_hint["allow"] = value
        f.add(locator, tr("it is outside what settings allow QuestionMe to read"), ref)

    def _refused_by_guard(self, locator: str) -> str | None:
        """``policy`` or ``scope`` when a connector could read ``locator`` but a guard in
        the review refuses it; ``None`` otherwise."""
        for layer in self.toolbox.connectors:
            if _can_read(layer, locator):
                continue
            # Guards wrap one another (scope around policy around the connector): the first
            # layer that refuses what the one inside it reads is the one that said no.
            while (inner := getattr(layer, "_inner", None)) is not None:
                if _can_read(inner, locator):
                    return "scope" if type(layer).__name__ == "ScopeGuard" else "policy"
                layer = inner
        return None

    def _stale(self, calls: Iterable[ToolCall], *, own: bool) -> None:
        now = self._now
        for call in calls:
            if not call.ok or call.reused or call.kind is not ToolKind.FETCH or not call.locator:
                continue
            item = self.toolbox.fetched.get(call.ref)
            if item is None:
                continue
            source = source_of(call.locator, call.connector)
            warning = _stale_warning(item.data)
            if warning is not None:
                f = self._get(SourceIssue.STALE, source, N_("it says its data is stale"), own=own)
                f.wide = True
                f.add(
                    call.locator,
                    tr("the source's own warning: {warning}", warning=warning),
                    call.ref,
                )
                continue
            if not own or source != f"mcp:{mingstreet.SERVER_NAME}":
                continue
            tool = _tool_of(call.locator)
            as_of = item.source.as_of
            if tool not in mingstreet.DAILY_TOOLS or as_of is None:
                continue
            read_at = now or item.source.retrieved_at
            missed = sessions_missed(as_of, read_at)
            if missed < 1:
                continue
            f = self._get(
                SourceIssue.STALE, source, N_("its data is older than it should be"), own=own
            )
            f.wide = True
            f.add(
                call.locator,
                tr(
                    "its data is from {as_of}, read {read_at}: {missed} full trading "
                    "session(s) since have no data",
                    as_of=_when(as_of),
                    read_at=_when(read_at),
                    missed=missed,
                ),
                call.ref,
            )
            if f.as_of is None or as_of < f.as_of:
                f.as_of = as_of
            f.sessions = max(f.sessions, missed)
            if missed >= STALE_HIGH_SESSIONS:
                f.severity = Severity.HIGH


def _same(a: str, b: str) -> bool:
    """Two spellings of one locator (a trailing slash, ``file:`` or not)."""

    def norm(x: str) -> str:
        x = x.strip().rstrip("/")
        return x[len("file:") :] if x.startswith("file:") else x

    return norm(a) == norm(b)


def _tool_of(locator: str) -> str | None:
    """The MCP tool a locator calls, or ``None`` when it is not a readable MCP locator."""
    try:
        return parse_mcp_locator(locator).tool
    except Exception:
        return None


def _can_read(connector: Any, locator: str) -> bool:
    try:
        return bool(connector.can_read(locator))
    except Exception:
        return False


def sessions_missed(as_of: datetime, read_at: datetime) -> int:
    """Full trading sessions that ended (at least :data:`SESSION_GRACE` before the read)
    after data from ``as_of`` was built, and began after it too: days the data has nothing
    from. A build during a session counts that session as covered."""
    from questionme.schedule.calendar import MARKET_TZ, MarketCalendar

    calendar = MarketCalendar()
    cutoff = read_at - SESSION_GRACE
    day = cutoff.astimezone(MARKET_TZ).date()
    missed = 0
    for _ in range(40):
        session = calendar.session(day)
        if session is not None:
            open_, close = session
            if close <= cutoff:
                if open_ <= as_of:
                    break
                missed += 1
        day -= timedelta(days=1)
    return missed


def _stale_warning(data: Any) -> str | None:
    """A source's own warning that its data is stale (in an MCP envelope's ``warnings``)."""
    if not isinstance(data, dict):
        return None
    warnings = data.get("warnings")
    if not isinstance(warnings, list):
        return None
    for w in warnings:
        if isinstance(w, str) and _STALE_WARNING.search(w):
            return " ".join(w.split())[:200]
    return None


def _allow_value(locator: str) -> str | None:
    """What `questionme allow` takes to let QuestionMe read ``locator``."""
    from urllib.parse import urlsplit

    scheme = scheme_of(locator)
    rest = locator.split(":", 1)[1] if ":" in locator else locator
    if scheme in ("https", "http"):
        return urlsplit(locator).hostname
    if scheme == "github":
        return "/".join(rest.split("@")[0].split("/")[:2]) or None
    if scheme in ("file", "git"):
        return rest.split("@")[0] or None
    return None


# --------------------------------------------------------------------------------------
# Recording
# --------------------------------------------------------------------------------------


@dataclass
class Recorded:
    """What :func:`record` did."""

    problems: list[SourceProblem] = field(default_factory=list)
    asked: list[str] = field(default_factory=list)
    """New questions, by id."""
    carried: list[str] = field(default_factory=list)
    """Earlier questions still open about the same problem, by id."""


def _unchecked(found: _Found, target: Target) -> str:
    name = target.short_name
    if found.whole_target:
        return tr("everything about {name}", name=name)
    if found.source.startswith(TRADE_SOURCE):
        return tr("its new trades and how they compare with their plans")
    if found.own and target.locator.startswith(mingstreet.TARGET_SCHEME):
        parts: list[str] = []
        for loc in found.locators:
            tool = _tool_of(loc)
            if tool is None:
                continue
            label = mingstreet.PLAN_READ_LABELS.get(tool or "")
            text = tr(label) if label else (tool or loc)
            if text not in parts:
                parts.append(text)
        if parts:
            return tr("{parts} for {name}", parts=list_sep().join(parts[:6]), name=name)
    if found.own:
        return tr("everything about {name}", name=name)
    reads = list_sep().join(found.locators[:3])
    return tr("what this review tried to read from it ({reads})", reads=reads)


def _texts(found: _Found, target: Target) -> tuple[str, str, str, str, str]:
    """(label, unchecked, fix, question text, why it matters) in the current language."""
    label = source_label(found.source)
    unchecked = _unchecked(found, target)
    fix = _fix(found, label, unchecked)
    if found.issue is SourceIssue.STALE:
        if found.as_of is not None:
            text = tr(
                "{source}'s data was from {as_of} when I read it, {sessions} full trading "
                "session(s) old, so {unchecked} was checked against old data. Is it still "
                "updating?",
                source=label,
                as_of=_when(found.as_of),
                sessions=found.sessions,
                unchecked=unchecked,
            )
        else:
            text = tr(
                "{source} says its own data is stale, so {unchecked} was checked against old "
                "data. Is it still updating?",
                source=label,
                unchecked=unchecked,
            )
        why = tr(
            "Old data hides what changed since: a price, position or event after it is "
            "missing, so a problem may not show and one already fixed may still look open."
        )
    else:
        text = tr(
            "I couldn't read {source} ({reason}), so {unchecked} went unchecked. {ask}",
            source=label,
            reason=tr(found.reason),
            unchecked=unchecked,
            ask=_ask_line(found.issue),
        )
        if found.source.startswith(TRADE_SOURCE):
            why = tr(
                "Until it can be read, its new trades are not compared with their plans: a "
                "trade that differs from its plan would go unseen."
            )
        elif found.whole_target:
            why = tr(
                "Nothing of it could be read, so the review stopped before asking any model: "
                "it had nothing to check. Until this is fixed, every review of it stops here."
            )
        else:
            why = tr(
                "The rest of this review's questions rest only on what it could read. A "
                "problem in what it could not read would go unseen, while the review looks "
                "complete."
            )
    return label, unchecked, fix, text, why


#: ``read_fine(found, since)``: the source was read without that problem after ``since``
#: (when the user answered the earlier question about it), so a new failure is a new problem.
ReadFine = Callable[["_Found", datetime], bool]


def _decide(
    store: Store, target_id: str, f: _Found, read_fine: ReadFine
) -> tuple[str, Question | None]:
    """``ask``, ``carry`` (an earlier question is still open) or ``skip`` (the user answered
    one, and the source has not read fine since)."""
    # A problem with the source itself is asked once for every target that reads it.
    prior = _latest(store, None if f.wide else target_id, fingerprint(f.issue, f.source))
    if prior is None:
        return "ask", None
    if prior.status in (QuestionStatus.OPEN, QuestionStatus.DEFERRED):
        return "carry", prior
    if read_fine(f, prior.updated_at):
        return "ask", prior
    return "skip", prior


def _ordered(found: Sequence[_Found]) -> list[_Found]:
    return sorted(found, key=lambda f: (not f.own, SEVERITY_RANK[f.severity]))


def record(
    store: Store,
    review: Review,
    target: Target,
    found: Sequence[_Found],
    *,
    language: str | None = None,
    already: Iterable[str] = (),
    now: datetime | None = None,
    read_fine: ReadFine | None = None,
) -> Recorded:
    """Store a question for each problem in ``found`` (dedup by fingerprint, see the module
    docstring), written in ``language``. ``already``: fingerprints this review has raised.
    ``read_fine``: how to tell that a source read fine since an answer (default: a later
    review of the target read it with no problem)."""
    now = now or utcnow()
    out = Recorded()
    seen = set(already)

    def by_reviews(f: _Found, since: datetime) -> bool:
        where = None if f.wide else target.id  # the source itself: any target's review
        return _read_fine_since(store, where, f.issue, f.source, since, review.id)

    fine: ReadFine = read_fine or by_reviews
    with use_language(language):
        for f in _ordered(found):
            fp = fingerprint(f.issue, f.source)
            if fp in seen:
                continue
            seen.add(fp)
            label, unchecked, fix, text, why = _texts(f, target)
            detail = "; ".join(f.details)[:1000] or tr(f.reason)
            problem = SourceProblem(
                issue=f.issue,
                source=f.source[:200],
                label=label[:200],
                reason=f.reason[:200],
                locators=[loc[:2000] for loc in f.locators[:12]],
                detail=detail,
                unchecked=unchecked[:1000],
                fix=fix[:2000],
                severity=f.severity,
                whole_target=f.whole_target,
            )
            decision, prior = _decide(store, target.id, f, fine)
            if decision == "carry" and prior is not None:
                problem = problem.model_copy(update={"question_id": prior.id})
                out.carried.append(prior.id)
                if prior.stale_since is not None:
                    _restale(store, prior, None)
            elif decision == "skip":
                pass  # answered, and the source has not read fine since: not asked again
            else:
                q = _ask(store, review, target, f, problem, text=text, why=why, now=now)
                problem = problem.model_copy(update={"question_id": q.id})
                out.asked.append(q.id)
            out.problems.append(problem)
            if len(out.problems) >= MAX_SOURCE_PROBLEMS:
                break
    return out


def _latest(store: Store, target_id: str | None, fp: str) -> Question | None:
    """The newest question with fingerprint ``fp``: on ``target_id``, or on any target."""
    where: dict[str, Any] = {"fingerprint": fp}
    if target_id is not None:
        where["target_id"] = target_id
    found = store.questions.find(order_by="created_at", descending=True, limit=1, **where)
    return found[0] if found else None


def _read_fine_since(
    store: Store,
    target_id: str | None,
    issue: SourceIssue,
    source: str,
    since: datetime,
    current_review: str,
) -> bool:
    """True when a review of the target (``None``: of any target) other than
    ``current_review`` read ``source`` without this kind of problem after ``since`` (the
    answer to the earlier question)."""
    where: dict[str, Any] = {} if target_id is None else {"target_id": target_id}
    for r in store.reviews.find(order_by="created_at", descending=True, limit=200, **where):
        if r.id == current_review:
            continue
        when = r.finished_at or r.started_at or r.created_at
        if when <= since:
            break
        problem_now = any(p.source == source and p.issue is issue for p in r.source_problems)
        if source in r.sources_read and not problem_now:
            return True
    return False


def _restale(store: Store, q: Question, when: datetime | None) -> None:
    for _ in range(3):
        current = store.questions.get(q.id)
        if current is None or current.stale_since == when:
            return
        try:
            store.questions.update(
                current.model_copy(update={"stale_since": when, "updated_at": current.updated_at})
            )
            return
        except VersionConflictError:
            continue


def mark_recovered(
    store: Store,
    target_id: str,
    sources_read: Iterable[str],
    problems: Sequence[SourceProblem],
    *,
    now: datetime | None = None,
) -> list[str]:
    """Open source questions about a source this review read fine (and found no problem
    with) are marked stale: what they rest on changed, so they may be settled. Returns
    their ids. Only a user's tap closes them."""
    read = set(sources_read)
    still = {fingerprint(p.issue, p.source) for p in problems}
    marked: list[str] = []
    for q in store.questions.find(target_id=target_id, status=QuestionStatus.OPEN.value):
        source = _fingerprint_source(q.fingerprint)
        if source is None or not is_source_question(q) or q.stale_since is not None:
            continue
        if source in read and q.fingerprint not in still:
            _restale(store, q, now or utcnow())
            marked.append(q.id)
    return marked


def _ask(
    store: Store,
    review: Review,
    target: Target,
    f: _Found,
    problem: SourceProblem,
    *,
    text: str,
    why: str,
    now: datetime,
) -> Question:
    check_id = CHECK_IDS[f.issue]
    provenance = QuestionProvenance(provider=PROVIDER, model=MODEL, check_id=check_id)
    reads = list_sep().join(problem.locators[:4]) or problem.label
    evidence = Evidence(
        id=Evidence.make_id(),
        target_id=target.id,
        summary=tr(
            "Source check (no model): {source}: {detail}. Reads: {reads}.",
            source=problem.label,
            detail=problem.detail,
            reads=reads,
        )[:4000],
        status=EvidenceStatus.SUPPORTED,
        sources=[
            SourceRef(
                kind=_source_kind(f.source),
                locator=(loc or f.source)[:2000],
                title=problem.label[:500],
                excerpt=problem.detail[:4000],
                retrieved_at=now,
            )
            for loc in (problem.locators[:4] or [f.source])
        ],
        verification=Verification(
            method=VerificationMethod.TOOL,
            check_ref=(f.refs[0] if f.refs else check_id)[:500],
            scope=tr("the reads this review needed from {source}", source=problem.label)[:2000],
        ),
    )
    statement = tr(
        "{source} could not be used as this review needed: {reason}.",
        source=problem.label,
        reason=tr(f.reason),
    )
    cannot = _only_you(f)
    hypothesis = Hypothesis(
        id=Hypothesis.make_id(),
        target_id=target.id,
        review_id=review.id,
        kind=HypothesisKind.UNKNOWN,
        statement=statement[:2000],
        stake=why[:2000],
        stake_severity=f.severity,
        domains=[Domain.DATA_SYSTEMS_INTEGRITY],
        status=HypothesisStatus.UNRESOLVED,
        evidence_ids=[evidence.id],
        provenance=provenance,
        resolution_note=cannot[:4000],
    )
    checked = [
        CheckedItem(what=tr("Read {locator}: {detail}", locator=loc, detail=detail)[:1000], ref=ref)
        for loc, detail, ref in _checked_rows(f)
    ] or [CheckedItem(what=tr("Tried to read {source}", source=problem.label)[:1000], ref=None)]
    question = Question(
        id=Question.make_id(),
        target_id=target.id,
        review_id=review.id,
        hypothesis_id=hypothesis.id,
        kind=QuestionKind.SUBSTANTIVE,
        text=text[:1000],
        why_it_matters=why[:2000],
        what_would_resolve=problem.fix[:2000],
        categories=[QuestionCategory.DATA_INTEGRITY],
        domains=[Domain.DATA_SYSTEMS_INTEGRITY],
        severity=f.severity,
        evidence_ids=[evidence.id],
        checked=checked,
        why_tools_cannot_answer=cannot[:2000],
        provenance=provenance,
        fingerprint=fingerprint(f.issue, f.source),
        created_at=now,
        updated_at=now,
    )
    with store.transaction():
        store.evidence.add(evidence)
        store.hypotheses.add(hypothesis)
        store.questions.add(question)
    return question


def _only_you(f: _Found) -> str:
    """Why the question goes to the user: QuestionMe tried the source itself (when: before
    the review, during it, or in the trade check), and only the user can fix this."""
    if f.source.startswith(TRADE_SOURCE):
        when = tr("QuestionMe tried it itself when it checked for new trades.")
    elif f.own:
        when = tr("QuestionMe tried it itself before reviewing.")
    else:
        when = tr("QuestionMe ran into it in the reads this review made.")
    if f.issue is SourceIssue.KEY:
        only = tr("Only you can enter a key or sign in.")
    elif f.issue is SourceIssue.BLOCKED:
        only = tr("Only you can decide what it may read.")
    else:
        only = tr("Only you can check the source and its settings, or ask whoever runs it.")
    # Chinese sentences follow one another with no space after "。".
    return when + ("" if when.endswith("。") else " ") + only


def _checked_rows(f: _Found) -> list[tuple[str, str, str | None]]:
    """Each read with what happened to it. A read skipped because the source had already
    failed says so, rather than repeating the first read's error."""
    rows: list[tuple[str, str, str | None]] = []
    for loc, detail, ref in f.rows[:MAX_CHECKED]:
        if not detail:
            detail = tr("not tried, since the source had already failed in this review")
        rows.append((loc, detail, ref))
    return rows


# --------------------------------------------------------------------------------------
# Broker trade sources (the scheduled trade check, which uses no model either)
# --------------------------------------------------------------------------------------


def trade_source_target(store: Store, name: str) -> Target:
    from questionme.review.service import resolve_target
    from questionme.schemas import TargetKind

    return resolve_target(
        store,
        f"{TRADE_SOURCE}{name}",
        kind=TargetKind.DATASET,
        name=tr("Trades from {source}", source=name),
        attributes={"schedule_group": "trade", "trade_source": name},
    )


def trade_source_found(name: str, error: str, *, fix: str | None = None) -> _Found:
    """A trade source whose read failed, sorted from the error its adapter raised. ``fix``:
    the broker's own explanation when QuestionMe recognises what it said."""
    failure = classify_error(error, own_read=True)
    issue = failure.issue if failure else SourceIssue.UNREADABLE
    reason = failure.reason if failure else N_("it failed the read")
    found = _Found(issue=issue, source=f"{TRADE_SOURCE}{name}", reason=reason, own=True)
    found.severity = Severity.HIGH if issue is SourceIssue.KEY else Severity.MEDIUM
    found.add("", error_detail(error, 600), None)
    if fix:
        found.fix_hint["text"] = fix
    return found


def record_trade_source(
    store: Store,
    name: str,
    error: str,
    *,
    requested_by: Any,
    fix: str | None = None,
    last_ok: datetime | None = None,
    language: str | None = None,
    now: datetime | None = None,
) -> tuple[str | None, Recorded]:
    """Raise a trade source whose read failed as a question on its own target (one per
    source), like a review's source problem: carried while open, asked again after an answer
    only once the source read fine since (``last_ok``, from the trades database). A review
    is stored only when there is something new to ask. Returns (that review's id, what was
    done)."""
    from questionme.schemas import ReviewDepth, ReviewStatus, StopReason

    now = now or utcnow()
    target = trade_source_target(store, name)
    found = trade_source_found(name, error, fix=fix)

    def read_fine(_found: _Found, since: datetime) -> bool:
        return last_ok is not None and last_ok > since

    decision, prior = _decide(store, target.id, found, read_fine)
    if decision != "ask":
        out = Recorded()
        if decision == "carry" and prior is not None:
            out.carried.append(prior.id)
            if prior.stale_since is not None:
                _restale(store, prior, None)
        return None, out
    with use_language(language):
        angle = tr("Trade check: reading trades from {source} (no model).", source=name)
    review = Review(
        id=Review.make_id(),
        target_id=target.id,
        requested_by=requested_by,
        status=ReviewStatus.RUNNING,
        depth=ReviewDepth.QUICK,
        angle=angle,
        started_at=now,
    )
    store.reviews.add(review)
    out = record(store, review, target, [found], language=language, now=now, read_fine=read_fine)
    with use_language(language):
        note = tr(
            "Incomplete: {sources}. The first question says how to fix it.",
            sources=list_sep().join(problem_line(p) for p in out.problems),
        )
    store.reviews.update(
        Review.model_validate(
            review.model_dump()
            | {
                "status": ReviewStatus.DONE,
                "finished_at": utcnow(),
                "iterations": 1,
                "stop_reason": StopReason.NO_MATERIAL_CHANGE,
                "question_ids": out.asked,
                "carried_question_ids": out.carried,
                "source_problems": [p.model_dump() for p in out.problems],
                "error": note[:4000] if out.problems else None,
            }
        )
    )
    return review.id, out


def trade_source_read(store: Store, name: str, *, now: datetime | None = None) -> list[str]:
    """A trade source read fine: its open source questions may be settled (marked stale).
    Nothing is created for a source that never failed."""
    from questionme.schemas import TargetKind

    target_id = Target.stable_id_for(TargetKind.DATASET, f"{TRADE_SOURCE}{name}")
    if store.targets.get(target_id) is None:
        return []
    return mark_recovered(store, target_id, [f"{TRADE_SOURCE}{name}"], [], now=now)
