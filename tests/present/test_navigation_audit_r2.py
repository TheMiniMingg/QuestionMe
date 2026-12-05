"""Question formats and navigation audit, round 2 (2026-12-04): every question says where it
points (the file and line, the page, the data series) on every surface, with links, and
the local web page shows the lines around the marked ones.

Before this round no surface named the file, line, page or series a question was about:
only "About: <target>". Each test here failed before the fix.
"""

from __future__ import annotations

import json
import subprocess
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import pytest
from typer.testing import CliRunner

from present_fakes import fetched, sources
from questionme.config.display import DisplaySettings, Editor, save_display
from questionme.config.paths import data_dir
from questionme.i18n import ZH_CN, use_language
from questionme.interfaces.cli.app import build_app
from questionme.interfaces.cli.commands.review import print_where
from questionme.interfaces.web import WebApp, make_server
from questionme.present import PresentationOut, build_presentation, html
from questionme.present.data import DataSources
from questionme.present.where import (
    CONTEXT_LINES,
    HEAD_LINES,
    LABEL_CHARS,
    WHY_EVIDENCE,
    WHY_MARKED,
    WHY_TARGET,
    Place,
    PlaceKind,
    excerpt_window,
    place_for,
    question_places,
    read_local,
)
from questionme.review.render import question_view
from questionme.schedule.delivery import question_block, where_line
from questionme.schemas import (
    Evidence,
    EvidenceStatus,
    Presentation,
    Question,
    SourceKind,
    SourceRef,
    Target,
    TargetKind,
    Verification,
    VerificationMethod,
)
from questionme.store import Store

from factories import hypothesis, question, review

SHA = "0123456789abcdef0123456789abcdef01234567"

# --------------------------------------------------------------------------------------
# Locators become places with links
# --------------------------------------------------------------------------------------


def test_github_file_links_to_the_marked_lines() -> None:
    one = place_for(f"github:acme/engine@{SHA}:src/signal.py", (14, 14))
    assert one is not None
    assert one.kind == PlaceKind.FILE
    assert one.label == "src/signal.py, line 14"
    assert one.url == f"https://github.com/acme/engine/blob/{SHA}/src/signal.py#L14"
    assert one.revision == SHA
    many = place_for(f"github:acme/engine@{SHA}:src/signal.py", (3, 7))
    assert many is not None
    assert many.url is not None
    assert many.url.endswith("#L3-L7")
    assert many.label == "src/signal.py, lines 3 to 7"


def test_github_changes_link_to_their_pages() -> None:
    pr = place_for("github:acme/engine/pull/7")
    assert pr is not None
    assert pr.url == "https://github.com/acme/engine/pull/7/files"
    assert pr.label == "acme/engine pull request #7"
    cmp = place_for(f"github:acme/engine@{SHA[:7]}..{SHA[7:14]}")
    assert cmp is not None
    assert cmp.kind == PlaceKind.CHANGE
    assert cmp.url == f"https://github.com/acme/engine/compare/{SHA[:7]}...{SHA[7:14]}"


def test_local_git_file_has_path_line_revision_and_editor_links() -> None:
    p = place_for(f"git:/Users/me/code/engine@{SHA}:src/signal.py", (14, 16))
    assert p is not None
    assert p.path == "/Users/me/code/engine/src/signal.py"
    assert p.path_line == "/Users/me/code/engine/src/signal.py:14"
    assert p.url == "file:///Users/me/code/engine/src/signal.py"
    assert p.revision == SHA
    assert p.editor_url("vscode") == "vscode://file/Users/me/code/engine/src/signal.py:14"
    assert p.editor_url("cursor") == "cursor://file/Users/me/code/engine/src/signal.py:14"
    assert p.editor_url(None) is None
    assert p.editor_url("emacs") is None
    repo = place_for("git:/Users/me/code/engine")
    assert repo is not None
    assert repo.kind == PlaceKind.REPO
    assert repo.label == "engine"
    # A repository opens as a folder in the editor (no line).
    assert repo.editor_url("vscode") == "vscode://file/Users/me/code/engine"


def test_paths_with_spaces_are_encoded_in_links() -> None:
    p = place_for("file:/Users/me/My Code/a b.py", (2, 2))
    assert p is not None
    assert p.url == "file:///Users/me/My%20Code/a%20b.py"
    assert p.editor_url("vscode") == "vscode://file/Users/me/My%20Code/a%20b.py:2"
    assert p.path_line == "/Users/me/My Code/a b.py:2"


@pytest.mark.parametrize(
    ("locator", "label", "url"),
    [
        ("fred:DGS10", "FRED series DGS10", "https://fred.stlouisfed.org/series/DGS10"),
        ("fred:search?text=rates", "FRED search", None),
        (
            "bls:CUUR0000SA0",
            "BLS series CUUR0000SA0",
            "https://data.bls.gov/timeseries/CUUR0000SA0",
        ),
        (
            "fedreg:doc/2026-01234",
            "Federal Register document 2026-01234",
            "https://www.federalregister.gov/d/2026-01234",
        ),
        (
            "edgar:filing/320193/0000320193-26-000010/aapl-10k.htm",
            "SEC filing 0000320193-26-000010 (aapl-10k.htm)",
            "https://www.sec.gov/Archives/edgar/data/320193/000032019326000010/aapl-10k.htm",
        ),
        (
            "edgar:submissions/AAPL",
            "SEC filings of AAPL",
            "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=AAPL",
        ),
        ("treasury:yield_curve", "US Treasury data", None),
        ("https://example.com/notes/rates", None, "https://example.com/notes/rates"),
        (
            "mcp:mingstreet/get_top_picks",
            "Mingstreet get_top_picks()",
            "https://mingstreet.app/?tab=picks",
        ),
        (
            "mcp:mingstreet/get_feature?feature_id=engines",
            None,
            "https://mingstreet.app/?tab=engines",
        ),
        (
            "mingstreet:engine/swing",
            "Mingstreet engine swing",
            "https://mingstreet.app/?tab=engines",
        ),
    ],
)
def test_data_and_pages_link_to_their_sites(
    locator: str, label: str | None, url: str | None
) -> None:
    p = place_for(locator)
    assert p is not None, locator
    if label is not None:
        assert p.label == label
    assert p.url == url


@pytest.mark.parametrize(
    "locator",
    [
        "calc:0193aa01",
        "tool:0193aa01",
        "javascript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "https://user:secret@example.com/x",
        "https://example.com/a b",
        "https://example.com/\x1b[31mred",
        'https://example.com/"onmouseover="x',
        "ftp://example.com/x",
        "file:relative/path.py",
        "git:relative@abc:x.py",
    ],
)
def test_no_link_from_unsafe_or_unknown_locators(locator: str) -> None:
    p = place_for(locator)
    assert p is None or p.url is None or p.url.startswith(("https://", "file:///")), p
    if p is not None and p.url:
        assert "secret" not in p.url
        assert "\x1b" not in p.url
        assert '"' not in p.url


def test_labels_and_paths_carry_no_control_characters_and_stay_short() -> None:
    p = place_for("file:/tmp/a\x1b[31m\u202eb.py", (1, 1))
    assert p is not None
    assert "\x1b" not in p.label
    assert "\u202e" not in p.label
    assert p.path is not None
    assert "\x1b" not in p.path
    assert "\x1b" not in p.view()["locator"]
    long = place_for("file:/" + "/".join(["folder"] * 40) + "/file.py", (3, 3))
    assert long is not None
    assert len(long.label) <= LABEL_CHARS
    assert long.label.startswith("…")
    assert long.label.endswith("file.py, line 3")


def test_chinese_labels() -> None:
    with use_language(ZH_CN):
        p = place_for(f"git:/Users/me/code/engine@{SHA}:src/signal.py", (14, 16))
        fred = place_for("fred:DGS10")
    assert p is not None
    assert p.label == "src/signal.py，第 14 至 16 行"  # noqa: RUF001
    assert fred is not None
    assert fred.label == "FRED 数据序列 DGS10"


# --------------------------------------------------------------------------------------
# A question's places
# --------------------------------------------------------------------------------------


def _code_presentation(locator: str, mark: int = 4) -> Presentation:
    data, refs = sources()
    items = dict(data.fetched)
    items[refs["code"]] = fetched(locator, text="\n".join(f"line {i}" for i in range(1, 31)))
    data = DataSources(calcs=data.calcs, fetched=items, evidence=data.evidence)
    return build_presentation(
        PresentationOut(
            format="code",
            title="The earnings check",
            mark_note="the spot",
            request={"ref": refs["code"], "start": mark - 2, "end": mark + 2, "mark": [mark]},
        ),
        data,
    )


def _evidence(t: Target, locator: str, kind: SourceKind = SourceKind.GIT) -> Evidence:
    return Evidence(
        id=Evidence.make_id(),
        target_id=t.id,
        summary=f"Read {locator}",
        status=EvidenceStatus.UNCHECKED,
        sources=[SourceRef(kind=kind, locator=locator, excerpt="the read lines")],
        verification=Verification(
            method=VerificationMethod.TOOL, check_ref="tool:0193aa04", scope="test"
        ),
    )


def _stored(
    store: Store,
    *,
    target_locator: str,
    evidence_locators: list[str],
    presentation: Presentation | None = None,
) -> Question:
    t = store.targets.add(
        Target.create(TargetKind.ENGINE, target_locator, "Signal engine", declared_intent="x")
    )
    evs = [store.evidence.add(_evidence(t, loc)) for loc in evidence_locators]
    h = store.hypotheses.add(hypothesis(t))
    rv = store.reviews.add(review(t))
    q = question(t, [e.id for e in evs], h.id)
    q = store.questions.add(
        Question.model_validate(
            q.model_copy(update={"presentation": presentation, "review_id": rv.id}).model_dump()
        )
    )
    store.reviews.update(rv.model_copy(update={"question_ids": [q.id]}))
    return q


def test_question_points_at_marked_lines_then_evidence_then_target() -> None:
    code = f"git:/Users/me/code/engine@{SHA}:src/signal.py"
    with Store.open() as store:
        q = _stored(
            store,
            target_locator="git:/Users/me/code/engine",
            evidence_locators=[code, "fred:DGS10"],
            presentation=_code_presentation(code, mark=14),
        )
        places = question_places(store, q)
    # The code excerpt's marked line and the evidence on the same file are one entry.
    assert [(p.label, p.why) for p in places] == [
        ("src/signal.py, line 14", WHY_MARKED),
        ("FRED series DGS10", WHY_EVIDENCE),
        ("engine", WHY_TARGET),
    ]


def test_a_plain_question_still_says_where_it_points() -> None:
    with Store.open() as store:
        q = _stored(
            store,
            target_locator="github:acme/engine",
            evidence_locators=[f"github:acme/engine@{SHA}:src/sizing.py"],
        )
        places = question_places(store, q)
    assert [p.url for p in places] == [
        f"https://github.com/acme/engine/blob/{SHA}/src/sizing.py",
        "https://github.com/acme/engine",
    ]


def test_excerpt_window() -> None:
    assert excerpt_window(200, (50, 52)) == (50 - CONTEXT_LINES, 52 + CONTEXT_LINES)
    assert excerpt_window(200, (2, 2)) == (1, 2 + CONTEXT_LINES)
    assert excerpt_window(200, None) == (1, HEAD_LINES)
    # A file that got shorter since the review: its end, never an empty window.
    first, last = excerpt_window(10, (50, 50))
    assert 1 <= first <= last == 10


# --------------------------------------------------------------------------------------
# Every surface
# --------------------------------------------------------------------------------------


def test_claude_and_json_get_where_with_editor_links() -> None:
    code = f"git:/Users/me/code/engine@{SHA}:src/signal.py"
    with Store.open() as store:
        q = _stored(
            store,
            target_locator="git:/Users/me/code/engine",
            evidence_locators=[code],
            presentation=_code_presentation(code, mark=14),
        )
        view = question_view(q, store=store, editor="vscode")
        no_editor = question_view(q, store=store, editor=None)
    first = view["where"][0]
    assert first["path"] == "/Users/me/code/engine/src/signal.py:14"
    assert first["lines"] == [14, 14]
    assert first["revision"] == SHA
    assert first["editor_url"] == "vscode://file/Users/me/code/engine/src/signal.py:14"
    assert first["why"] == "the marked lines"
    assert "editor_url" not in no_editor["where"][0]
    json.dumps(view)  # plain data


def test_terminal_prints_where_to_look(capsys: pytest.CaptureFixture[str]) -> None:
    place = place_for(f"git:/Users/me/code/engine@{SHA}:src/signal.py", (14, 14), why=WHY_MARKED)
    assert place is not None
    print_where([place.view()])
    out = capsys.readouterr().out
    assert "where to look:" in out
    assert "/Users/me/code/engine/src/signal.py:14 (the marked lines)" in out
    assert "src/signal.py, line 14" not in out  # said once, as the path a terminal opens


def test_show_command_lists_where_for_plain_and_formatted_questions() -> None:
    code = f"git:/Users/me/code/engine@{SHA}:src/signal.py"
    with Store.open() as store:
        plain = _stored(store, target_locator="fred:DGS10", evidence_locators=["fred:DGS10"])
        coded = _stored(
            store,
            target_locator="git:/Users/me/code/engine",
            evidence_locators=[code],
            presentation=_code_presentation(code, mark=14),
        )
    runner = CliRunner()
    app = build_app(plugins=False)
    out = runner.invoke(app, ["show", plain.id])
    assert out.exit_code == 0, out.output
    # The question itself comes first, as it does for a question with a picture.
    assert out.output.startswith(plain.text)
    assert "FRED series DGS10" in out.output
    assert "fred.stlouisfed.org/series/DGS10" in out.output
    out = runner.invoke(app, ["show", coded.id, "--json"])
    assert out.exit_code == 0, out.output
    data = json.loads(out.output)
    assert data["where"][0]["path"] == "/Users/me/code/engine/src/signal.py:14"
    saved = Path(data["html"]).read_text(encoding="utf-8")
    assert "Where to look" in saved
    # A saved page opens from disk, so it may link the file itself.
    assert 'href="file:///Users/me/code/engine/src/signal.py"' in saved


def test_digest_lists_where_to_look_with_safe_markdown() -> None:
    with Store.open() as store:
        q = _stored(
            store,
            target_locator="git:/Users/me/code/engine",
            evidence_locators=[f"github:acme/engine@{SHA}:src/sig*nal_[x].py", "fred:DGS10"],
        )
        block = question_block(store, q, 1)
    line = next(x for x in block.splitlines() if "Where to look:" in x)
    # Markdown in a label is escaped; links are wrapped in <> so a ")" cannot end them.
    assert r"sig\*nal\_\[x\].py" in line
    assert "(<https://github.com/acme/engine/blob/" in line
    assert "[FRED series DGS10](<https://fred.stlouisfed.org/series/DGS10>)" in line
    assert "(`/Users/me/code/engine`)" in line


def test_where_line_backticks_cannot_break_out() -> None:
    p = Place(PlaceKind.FILE, "a.py", "file:/x/a`b.py", path="/x/a`b.py", lines=(1, 1))
    line = where_line([p])
    assert line is not None
    assert "(`/x/ab.py:1`)" in line


def test_where_fragment_links() -> None:
    gh = place_for(f"github:acme/engine@{SHA}:src/signal.py", (14, 14), why=WHY_EVIDENCE)
    local = place_for(f"git:/Users/me/e@{SHA}:a.py", (3, 3), why=WHY_MARKED)
    assert gh is not None
    assert local is not None
    served = html.where_fragment([gh, local], context=lambda i: f"/where/q/{i}", editor="cursor")
    assert 'href="/where/q/0"' in served
    assert 'href="/where/q/1"' in served
    assert 'target="_blank" rel="noopener noreferrer"' in served
    assert "cursor://file/Users/me/e/a.py:3" in served
    assert "file://" not in served  # browsers refuse file links from a served page
    alone = html.where_fragment([local], file_links=False)
    assert "file://" not in alone
    saved = html.where_fragment([gh, local])
    assert 'href="file:///Users/me/e/a.py"' in saved
    assert f'href="https://github.com/acme/engine/blob/{SHA}/src/signal.py#L14"' in saved


def test_where_fragment_escapes_labels() -> None:
    p = Place(PlaceKind.CALL, '<img src=x onerror="1">', "mcp:x/y")
    out = html.where_fragment([p])
    assert "<img" not in out
    assert "&lt;img" in out


# --------------------------------------------------------------------------------------
# The local web page: the context page
# --------------------------------------------------------------------------------------


def _git_repo(root: Path) -> tuple[Path, str]:
    repo = root / "engine"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "signal.py").write_text(
        "\n".join(f"line_{i} = {i}" for i in range(1, 41)) + "\n", encoding="utf-8"
    )
    env = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", "HOME": str(root)}
    run = {"cwd": repo, "check": True, "capture_output": True, "env": env}
    subprocess.run(["git", "init", "-q"], **run)  # type: ignore[call-overload]
    subprocess.run(["git", "add", "-A"], **run)  # type: ignore[call-overload]
    subprocess.run(  # type: ignore[call-overload]
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "x"],
        **run,
    )
    sha = subprocess.run(["git", "rev-parse", "HEAD"], **run).stdout.decode().strip()  # type: ignore[call-overload]
    # Change the working copy: the page must show the lines the review read.
    (repo / "src" / "signal.py").write_text("changed\n", encoding="utf-8")
    return repo, sha


def _allow(repo: Path) -> None:
    path = data_dir() / "settings.json"
    path.write_text(json.dumps({"connectors": {"git_repos": [str(repo)]}}), encoding="utf-8")


def _coded_question(repo: Path, sha: str) -> Question:
    code = f"git:{repo}@{sha}:src/signal.py"
    with Store.open() as store:
        return _stored(
            store,
            target_locator=f"git:{repo}",
            evidence_locators=[code],
            presentation=_code_presentation(code, mark=20),
        )


def test_context_page_shows_the_lines_the_review_read(tmp_path: Path) -> None:
    repo, sha = _git_repo(tmp_path.resolve())
    _allow(repo)
    q = _coded_question(repo, sha)
    assert read_local(f"git:{repo}@{sha}:src/signal.py") is not None
    app = WebApp()
    page = app.where_page(q.id, "0")
    assert page is not None
    assert "Context" in page
    assert f"Lines {20 - CONTEXT_LINES} to {20 + CONTEXT_LINES} of 40" in page
    assert '<tr class="mark"><td class="ln">20</td><td><code>line_20 = 20</code>' in page
    assert "changed" not in page  # the revision read, not the edited working copy
    assert "What the review read here" in page
    assert "the read lines" in page
    assert "file://" not in page
    assert "vscode://file" in page
    # The review page links each place to its context page.
    assert q.review_id is not None
    assert f'href="/where/{q.id}/0"' in (app.review(q.review_id) or "")


def test_context_page_reads_nothing_the_settings_do_not_allow(tmp_path: Path) -> None:
    repo, sha = _git_repo(tmp_path.resolve())
    q = _coded_question(repo, sha)  # no connectors in the settings
    page = WebApp().where_page(q.id, "0")
    assert page is not None
    assert "line_20" not in page
    assert "QuestionMe cannot show this file" in page


def test_context_page_unknown_places_are_not_found(tmp_path: Path) -> None:
    repo, sha = _git_repo(tmp_path.resolve())
    q = _coded_question(repo, sha)
    app = WebApp()
    assert app.where_page(q.id, "9") is None
    assert app.where_page(q.id, "-1") is None
    assert app.where_page(q.id, "x") is None
    assert app.where_page("qst_nope", "0") is None


@pytest.fixture
def served() -> Iterator[tuple[int, str]]:
    srv, _, url = make_server("127.0.0.1", 0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield srv.server_address[1], url
    finally:
        srv.shutdown()
        srv.server_close()


def _get(port: int, path: str, cookie: str | None = None) -> tuple[int, dict[str, Any], str]:
    import http.client

    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    headers = {"Host": f"127.0.0.1:{port}"}
    if cookie:
        headers["Cookie"] = cookie
    conn.request("GET", path, headers=headers)
    resp = conn.getresponse()
    body = resp.read().decode()
    out = {k.lower(): v for k, v in resp.getheaders()}
    conn.close()
    return resp.status, out, body


def test_context_page_route_needs_the_session(served: tuple[int, str], tmp_path: Path) -> None:
    port, url = served
    repo, sha = _git_repo(tmp_path.resolve())
    q = _coded_question(repo, sha)
    assert _get(port, f"/where/{q.id}/0")[0] == 403
    u = urlsplit(url)
    status, headers, _ = _get(port, f"{u.path}?{u.query}")
    assert status == 303
    cookie = headers["set-cookie"].split(";", 1)[0]
    assert _get(port, f"/where/{q.id}/0", cookie)[0] == 200
    assert _get(port, f"/where/{q.id}/7", cookie)[0] == 404


def test_editor_setting_from_the_web_page() -> None:
    app = WebApp()
    assert 'name="editor" value="cursor"' in app.settings_page()
    form = {"csrf": app.csrf, "action": "save", "editor": "none"}
    assert app.save_settings(form)
    assert app.display().editor == Editor.NONE
    save_display(DisplaySettings(editor=Editor.CURSOR))
    assert WebApp().display().editor == Editor.CURSOR
