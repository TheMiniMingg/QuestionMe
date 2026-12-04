"""Where a question points: the file and lines, page, data series or repository it is about,
as places you can open.

Every place comes from a locator QuestionMe itself read (a source on the question's
evidence, the code excerpt it shows, the reviewed target), never from text a model wrote,
and every link is built here from that locator:

* ``https://`` pages: GitHub (a file at the exact commit with its lines, a pull request, a
  commit or comparison), FRED and BLS series, Federal Register documents, SEC filings and
  company pages, Mingstreet pages, and web pages that were read;
* local files and repositories: the path (``/abs/path:12``, which terminals and editors
  open at the line), a ``file://`` link, and an editor link (``vscode://file/...:12``) when
  there is a line to jump to;
* a call to another MCP server has no page of its own and is shown as text.

The question's own locations come first (the lines a code excerpt marks), then the sources
of the evidence it cites, then the target it is about.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import quote, urlsplit, urlunsplit

from questionme.i18n import N_, tr
from questionme.review.untrusted import clean

#: The most places shown for one question (the first ones are the most precise).
MAX_PLACES = 6
LABEL_CHARS = 90

#: Editors a local file can be opened in at its line, and the link each understands.
EDITORS: dict[str, str] = {
    "vscode": "vscode://file{path}:{line}",
    "cursor": "cursor://file{path}:{line}",
}
DEFAULT_EDITOR = "vscode"

#: The Mingstreet site, and the page each read-only tool reads (from its ``list_features``:
#: every feature names its page, ``/?tab=<feature id>``, and the tool that reads it).
MINGSTREET_SITE = "https://mingstreet.app"
MINGSTREET_TOOL_PAGES: dict[str, str] = {
    "get_top_picks": "picks",
    "get_track_record": "track",
    "get_book_exposure": "my-trades",
    "get_stock": "stock",
    "get_stock_grades": "tickers",
    "compare_stocks": "compare",
    "price_strategy": "strategies",
    "value_stock": "valuation-lab",
    "get_prediction_markets": "prediction-markets",
    "get_odds_reactions": "prediction-markets",
    "get_ai_launches": "ai-disruption",
    "get_site_settings": "owner-settings",
    "get_running_costs": "running-costs",
    "get_data_health": "update-checker",
}
MINGSTREET_TARGET_PAGES = {"engine": "engines", "top_pick": "picks", "stock": "stock"}

_FEATURE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
_SERIES = re.compile(r"^[A-Za-z0-9_]{1,64}$")
_FEDREG_DOC = re.compile(r"^[0-9]{4}-[0-9]{3,6}$")
_CIK_OR_TICKER = re.compile(r"^[A-Za-z0-9.\-]{1,12}$")
_ACCESSION = re.compile(r"^[0-9]{10}-?[0-9]{2}-?[0-9]{6}$")
_DOC = re.compile(r"^[A-Za-z0-9._\-]{1,200}$")


class PlaceKind:
    """What kind of place a locator is (plain strings, stored nowhere)."""

    FILE = "file"
    REPO = "repo"
    CHANGE = "change"
    PAGE = "page"
    DATA = "data"
    CALL = "call"


@dataclass(frozen=True)
class Place:
    """One place a question points at."""

    kind: str
    label: str
    """Short words: ``src/engine/signal.py, line 4`` or ``FRED series DGS10``."""
    locator: str
    url: str | None = None
    """An ``https://`` page, or ``file://`` for something on this computer."""
    path: str | None = None
    """The local path, for files and repositories on this computer."""
    lines: tuple[int, int] | None = None
    revision: str | None = None
    """The commit it was read at, when it is not the working copy."""
    why: str = ""
    """Why it is listed: the marked lines, the evidence, the reviewed target."""
    extra: dict[str, str] = field(default_factory=dict)

    @property
    def path_line(self) -> str | None:
        """``/abs/path:12``: what terminals and editors open at the line."""
        if self.path is None:
            return None
        return f"{self.path}:{self.lines[0]}" if self.lines else self.path

    def editor_url(self, editor: str | None = DEFAULT_EDITOR) -> str | None:
        """A link that opens the local file in ``editor`` at the line, or the local
        repository as a folder (``None`` for anything else, or no editor)."""
        if editor is None or editor not in EDITORS or self.path is None:
            return None
        path = quote(self.path, safe="/._-~")
        if self.kind == PlaceKind.REPO:
            return EDITORS[editor].split("{path}")[0] + path
        if self.kind != PlaceKind.FILE:
            return None
        line = self.lines[0] if self.lines else 1
        return EDITORS[editor].format(path=path, line=line)

    def view(self, editor: str | None = DEFAULT_EDITOR) -> dict[str, Any]:
        """As data (for JSON and the MCP server): every field, plus the editor link."""
        out: dict[str, Any] = {
            "kind": self.kind,
            "label": self.label,
            "locator": clean(self.locator),
        }
        if self.url:
            out["url"] = self.url
        if self.path:
            out["path"] = self.path_line
        if self.lines:
            out["lines"] = list(self.lines)
        if self.revision:
            out["revision"] = self.revision
        if self.why:
            out["why"] = self.why
        link = self.editor_url(editor)
        if link:
            out["editor_url"] = link
        return out


# --------------------------------------------------------------------------------------
# Locator -> place
# --------------------------------------------------------------------------------------


def _lines_label(lines: tuple[int, int] | None) -> str:
    if lines is None:
        return ""
    a, b = lines
    return tr(", line {line}", line=a) if a == b else tr(", lines {start} to {end}", start=a, end=b)


def _short_path(path: str, limit: int = LABEL_CHARS - 30) -> str:
    """``path`` cut from the left at a folder boundary, so the file name and the folders
    nearest it show whole (``…/strategies/signal.py``), never half a folder name."""
    if len(path) <= limit:
        return path
    parts = path.split("/")
    kept = parts[-1]
    for part in reversed(parts[:-1]):
        if len(kept) + len(part) + 3 > limit:
            break
        kept = f"{part}/{kept}"
    if len(kept) + 2 > limit:  # one very long file name: its end, which has the extension
        return "…" + kept[-(limit - 1) :]
    return "…/" + kept


def _file_url(path: str) -> str | None:
    if not path.startswith("/"):
        return None
    return "file://" + quote(path, safe="/._-~")


def _safe_web(url: str) -> str | None:
    """``url`` if it is a plain http(s) link with no credentials in it."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    if parts.username or parts.password:
        return None
    if any(ord(c) <= 0x20 or ord(c) == 0x7F or c in "\"'<>\\" for c in url):
        return None
    return urlunsplit(parts)


def _github(locator: str, lines: tuple[int, int] | None) -> Place | None:
    from questionme.connectors.base import AccessDeniedError
    from questionme.connectors.github import parse_github_locator

    try:
        loc = parse_github_locator(locator)
    except AccessDeniedError:
        return None
    base = f"https://github.com/{quote(loc.owner)}/{quote(loc.repo)}"
    name = loc.full_name
    if loc.pull is not None:
        return Place(
            PlaceKind.CHANGE,
            tr("{repo} pull request #{number}", repo=name, number=loc.pull),
            locator,
            url=f"{base}/pull/{loc.pull}/files",
        )
    if loc.ref_to is not None:
        return Place(
            PlaceKind.CHANGE,
            tr(
                "{repo} changes {start}..{end}",
                repo=name,
                start=loc.ref[:12] if loc.ref else "",
                end=loc.ref_to[:12],
            ),
            locator,
            url=f"{base}/compare/{quote(loc.ref or '')}...{quote(loc.ref_to)}",
        )
    if loc.ref is not None and loc.path is not None:
        anchor = ""
        if lines:
            anchor = f"#L{lines[0]}" if lines[0] == lines[1] else f"#L{lines[0]}-L{lines[1]}"
        return Place(
            PlaceKind.FILE,
            _short_path(loc.path) + _lines_label(lines),
            locator,
            url=f"{base}/blob/{quote(loc.ref)}/{quote(loc.path)}{anchor}",
            lines=lines,
            revision=loc.ref,
            extra={"repo": name},
        )
    if loc.ref is not None:
        return Place(
            PlaceKind.CHANGE,
            tr("{repo} at {ref}", repo=name, ref=loc.ref[:12]),
            locator,
            url=f"{base}/tree/{quote(loc.ref)}",
            revision=loc.ref,
        )
    return Place(PlaceKind.REPO, name, locator, url=base)


def _git(locator: str, lines: tuple[int, int] | None) -> Place | None:
    rest = locator[len("git:") :]
    if not rest.startswith("/"):
        return None
    at = rest.rfind("@")
    repo, spec = (rest[:at], rest[at + 1 :]) if at > 0 else (rest, "")
    if spec and ".." in spec and ":" not in spec:
        a, _, b = spec.partition("..")
        name = PurePosixPath(repo).name
        return Place(
            PlaceKind.CHANGE,
            tr("{repo} changes {start}..{end}", repo=name, start=a[:12], end=b[:12]),
            locator,
            url=_file_url(repo),
            path=repo,
        )
    rev, sep, inner = spec.partition(":")
    if sep and inner:
        path = str(PurePosixPath(repo) / inner)
        return Place(
            PlaceKind.FILE,
            _short_path(inner) + _lines_label(lines),
            locator,
            url=_file_url(path),
            path=path,
            lines=lines,
            revision=rev or None,
            extra={"repo": PurePosixPath(repo).name},
        )
    return Place(
        PlaceKind.REPO,
        PurePosixPath(repo).name or repo,
        locator,
        url=_file_url(repo),
        path=repo,
        revision=rev or None,
    )


def _file(locator: str, lines: tuple[int, int] | None) -> Place | None:
    path = locator[len("file:") :]
    if not path.startswith("/"):
        return None
    return Place(
        PlaceKind.FILE,
        _short_path(path) + _lines_label(lines),
        locator,
        url=_file_url(path),
        path=path,
        lines=lines,
    )


def _web(locator: str) -> Place | None:
    url = _safe_web(locator)
    if url is None:
        return None
    from questionme.schemas.target import short_locator

    return Place(PlaceKind.PAGE, short_locator(url), locator, url=url)


def _free_data(locator: str) -> Place | None:
    scheme, _, rest = locator.partition(":")
    head = rest.split("?", 1)[0]
    if scheme in ("fred", "alfred"):
        series = re.split(r"[@/]", head, maxsplit=1)[0]
        if not _SERIES.fullmatch(series) or series == "search":
            return Place(PlaceKind.DATA, tr("FRED search"), locator)
        return Place(
            PlaceKind.DATA,
            tr("FRED series {id}", id=series.upper()),
            locator,
            url=f"https://fred.stlouisfed.org/series/{series.upper()}",
        )
    if scheme == "bls":
        series = head.split("/", 1)[0].upper()
        if not _SERIES.fullmatch(series):
            return Place(PlaceKind.DATA, tr("BLS data"), locator)
        return Place(
            PlaceKind.DATA,
            tr("BLS series {id}", id=series),
            locator,
            url=f"https://data.bls.gov/timeseries/{series}",
        )
    if scheme == "fedreg":
        parts = head.split("/")
        if len(parts) >= 2 and parts[0] == "doc" and _FEDREG_DOC.fullmatch(parts[1]):
            return Place(
                PlaceKind.PAGE,
                tr("Federal Register document {id}", id=parts[1]),
                locator,
                url=f"https://www.federalregister.gov/d/{parts[1]}",
            )
        return Place(PlaceKind.DATA, tr("Federal Register"), locator)
    if scheme == "edgar":
        parts = head.split("/")
        if len(parts) >= 3 and parts[0] == "filing" and _CIK_OR_TICKER.fullmatch(parts[1]):
            cik, acc = parts[1], parts[2]
            if cik.isdigit() and _ACCESSION.fullmatch(acc):
                folder = (
                    f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}"
                )
                doc = parts[3] if len(parts) > 3 and _DOC.fullmatch(parts[3]) else None
                return Place(
                    PlaceKind.PAGE,
                    tr("SEC filing {id}", id=acc) + (f" ({doc})" if doc else ""),
                    locator,
                    url=f"{folder}/{doc}" if doc else f"{folder}/",
                )
        if len(parts) >= 2 and parts[0] in ("submissions", "facts", "concept"):
            company = parts[1]
            if _CIK_OR_TICKER.fullmatch(company):
                return Place(
                    PlaceKind.PAGE,
                    tr("SEC filings of {company}", company=company.upper()),
                    locator,
                    url="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK="
                    + quote(company),
                )
        return Place(PlaceKind.DATA, tr("SEC EDGAR data"), locator)
    names = {
        "treasury": N_("US Treasury data"),
        "cftc": N_("CFTC Commitments of Traders data"),
        "finra": N_("FINRA short-sale data"),
        "bea": N_("BEA data"),
    }
    if scheme in names:
        return Place(PlaceKind.DATA, tr(names[scheme]), locator)
    return None


def _mingstreet_page(feature: str) -> str | None:
    if not _FEATURE.fullmatch(feature):
        return None
    return f"{MINGSTREET_SITE}/?tab={feature}"


def _mingstreet_target(locator: str) -> Place | None:
    kind, _, key = locator[len("mingstreet:") :].partition("/")
    feature = key if kind == "feature" else MINGSTREET_TARGET_PAGES.get(kind)
    if feature is None:
        return None
    label = {
        "feature": N_("Mingstreet page {name}"),
        "engine": N_("Mingstreet engine {name}"),
        "top_pick": N_("Mingstreet Top Pick {name}"),
        "stock": N_("Mingstreet stock {name}"),
    }[kind]
    return Place(PlaceKind.PAGE, tr(label, name=key), locator, url=_mingstreet_page(feature))


def _mcp(locator: str) -> Place | None:
    from questionme.connectors.base import AccessDeniedError
    from questionme.connectors.mcp_client import parse_mcp_locator

    try:
        loc = parse_mcp_locator(locator)
    except AccessDeniedError:
        return None
    args = loc.arguments or {}
    shown = ", ".join(f"{k}={str(v)[:24]}" for k, v in list(args.items())[:3])
    call = f"{loc.tool}({shown})" if loc.tool else ""
    if loc.server == "mingstreet" and loc.tool:
        feature = (
            str(args.get("feature_id") or args.get("feature") or "")
            if loc.tool == "get_feature"
            else MINGSTREET_TOOL_PAGES.get(loc.tool, "")
        )
        url = _mingstreet_page(feature) if feature else None
        label = tr("Mingstreet {call}", call=call)
        return Place(PlaceKind.PAGE if url else PlaceKind.CALL, label, locator, url=url)
    label = f"{loc.server}: {call}" if call else loc.server
    return Place(PlaceKind.CALL, label[:LABEL_CHARS], locator)


def place_for(locator: str, lines: tuple[int, int] | None = None, *, why: str = "") -> Place | None:
    """The place ``locator`` names, with a link where it has one; ``None`` for a
    calculation (``calc:``) or a locator this module does not know."""
    loc = locator.strip()
    place: Place | None
    if loc.startswith("github:"):
        place = _github(loc, lines)
    elif loc.startswith("git:"):
        place = _git(loc, lines)
    elif loc.startswith("file:"):
        place = _file(loc, lines)
    elif loc.startswith(("https://", "http://")):
        place = _web(loc)
    elif loc.startswith("mingstreet:"):
        place = _mingstreet_target(loc)
    elif loc.startswith("mcp:"):
        place = _mcp(loc)
    elif loc.startswith(("calc:", "tool:", "user:", "model:")):
        place = None
    else:
        place = _free_data(loc)
    if place is None:
        return None
    # Labels and paths come from locators, which can carry text a model or a source wrote:
    # no control characters reach a terminal, page or notification.
    label = clean(place.label)
    label = label if len(label) <= LABEL_CHARS else label[: LABEL_CHARS - 1] + "…"
    return Place(
        kind=place.kind,
        label=label,
        locator=place.locator,
        url=place.url,
        path=clean(place.path) if place.path else None,
        lines=place.lines,
        revision=place.revision,
        why=why or place.why,
        extra=place.extra,
    )


# --------------------------------------------------------------------------------------
# A question's places
# --------------------------------------------------------------------------------------

WHY_MARKED = N_("the marked lines")
WHY_ASKED = N_("what it asks about")
WHY_SHOWN = N_("the data shown")
WHY_EVIDENCE = N_("evidence it rests on")
WHY_TARGET = N_("what was reviewed")


def _add(out: list[Place], place: Place | None) -> None:
    if place is None:
        return
    for i, have in enumerate(out):
        if have.locator != place.locator or have.lines == place.lines:
            if have.locator == place.locator:
                return  # the same place again
            continue
        # One file named with and without lines: the precise entry stays, once. Different
        # lines in one file are different places.
        if have.lines is None:
            out[i] = place
            return
        if place.lines is None:
            return
    out.append(place)


def presentation_places(presentation: Any) -> list[Place]:
    """Places a question's presentation points at: a code excerpt's file and marked lines."""
    out: list[Place] = []
    if presentation is None:
        return out
    if presentation.format == "code":
        spec = presentation.spec
        locator = str(spec.get("locator") or "")
        marked = [int(m) for m in spec.get("marked") or [] if isinstance(m, int)]
        if locator and marked:
            _add(out, place_for(locator, (min(marked), max(marked)), why=WHY_MARKED))
    for source in presentation.sources:
        if source.title and not source.ref.startswith("calc:"):
            _add(out, place_for(source.title, why=WHY_SHOWN))
    return out


def question_places(store: Any, question: Any, *, limit: int = MAX_PLACES) -> list[Place]:
    """Where ``question`` points, most precise first: the lines its code excerpt marks, the
    places it names (``points``), the data its picture shows, the sources of the evidence it
    cites, then its target."""
    shown = presentation_places(question.presentation)
    out = [p for p in shown if p.why == WHY_MARKED]
    for point in getattr(question, "points", None) or []:
        _add(out, place_for(point.locator, point.lines, why=WHY_ASKED))
    for place in shown:
        _add(out, place)
    for eid in question.evidence_ids:
        ev = store.evidence.get(eid)
        if ev is None:
            continue
        for source in ev.sources:
            _add(out, place_for(source.locator, why=WHY_EVIDENCE))
    target = store.targets.get(question.target_id)
    if target is not None:
        _add(out, place_for(target.locator, why=WHY_TARGET))
    return out[:limit]


def places_view(
    places: Sequence[Place], editor: str | None = DEFAULT_EDITOR
) -> list[dict[str, Any]]:
    return [p.view(editor) for p in places]


def default_editor(base: Any = None) -> str | None:
    """The editor from the display settings (``None`` when it is set to none)."""
    from questionme.config.display import load_display

    editor = load_display(base).editor.value
    return editor if editor in EDITORS else None


#: Lines of context shown around the lines a question points at.
CONTEXT_LINES = 12
#: Lines shown from the top of a file when the question names no line.
HEAD_LINES = 60


def read_local(locator: str, base: Any = None) -> str | None:
    """The text of a local file or a file in a local repository at the revision the review
    read, through the same allowlisted, read-only connectors a review uses (nothing over the
    network). ``None`` when the settings do not allow it or it cannot be read."""
    import asyncio

    from questionme.config.settings import load_settings
    from questionme.connectors.registry import ConnectorSettings, build_registry

    if not locator.startswith(("file:", "git:")):
        return None
    try:
        conn = load_settings(base).connector_settings()
        local = ConnectorSettings(files_roots=conn.files_roots, git_repos=conn.git_repos)
        registry = build_registry(local)
        if not registry.can_read(locator):
            return None
        item = asyncio.run(registry.fetch(locator))
    except Exception:  # the page says it could not be read
        return None
    return item.text


def excerpt_window(total: int, lines: tuple[int, int] | None) -> tuple[int, int]:
    """1-based first and last line to show from a file of ``total`` lines."""
    if total <= 0:
        return (1, 0)
    if lines is None:
        return (1, min(total, HEAD_LINES))
    # A file that got shorter since the review still shows its end, never an empty window.
    a = min(max(1, lines[0]), total)
    b = min(max(a, lines[1]), total)
    return (max(1, a - CONTEXT_LINES), min(total, b + CONTEXT_LINES))
