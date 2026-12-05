"""The help manual (src/questionme/help/): both languages say the same things in the same
order, every command and flag it names exists, every link leads somewhere, the Chinese
follows the house terms, and the public manual never names the private add-on."""

from __future__ import annotations

import re
import shlex
from collections import Counter
from typing import Any

import pytest
import typer

from questionme import help as manual_text
from questionme.help import Block, Manual

LANGS = ("en", "zh-CN")


def manuals() -> dict[str, Manual]:
    return {lang: manual_text.manual(lang) for lang in LANGS}


def every_text(m: Manual) -> list[str]:
    """Every piece of inline Markdown in a manual (not code blocks)."""
    out: list[str] = []
    for blocks in [m.intro, *(s.blocks for s in m.sections)]:
        for b in blocks:
            if b.kind != "code":
                out += [b.text, *b.items, *(c for row in b.rows for c in row)]
    out += [s.title for s in m.sections]
    return [t for t in out if t]


def shape(b: Block) -> tuple[object, ...]:
    if b.kind == "table":
        return (b.kind, len(b.rows), tuple(len(r) for r in b.rows))
    if b.kind in ("bullets", "numbered"):
        return (b.kind, len(b.items))
    return (b.kind,)


def test_both_languages_have_the_same_sections_in_the_same_shape() -> None:
    en, zh = manuals()["en"], manuals()["zh-CN"]
    assert en.title
    assert zh.title
    assert en.intro
    assert zh.intro
    assert [s.id for s in en.sections] == [s.id for s in zh.sections]
    assert len({s.id for s in en.sections}) == len(en.sections)
    assert len(en.sections) >= 15
    for a, b in zip(en.sections, zh.sections, strict=True):
        assert a.blocks, a.id
        assert [shape(x) for x in a.blocks] == [shape(x) for x in b.blocks], a.id


def test_commands_and_code_are_the_same_in_both_languages() -> None:
    en, zh = manuals()["en"], manuals()["zh-CN"]

    def spans(m: Manual, section_id: str) -> Counter[str]:
        section = m.section(section_id)
        assert section is not None
        found: Counter[str] = Counter()
        for b in section.blocks:
            for text in [
                b.text if b.kind != "code" else "",
                *b.items,
                *(c for r in b.rows for c in r),
            ]:
                found.update(manual_text.code_spans(text))
        return found

    def commands(m: Manual, section_id: str) -> list[str]:
        section = m.section(section_id)
        assert section is not None
        return [
            line.split("#", 1)[0].rstrip()
            for b in section.blocks
            if b.kind == "code"
            for line in b.text.splitlines()
        ]

    for s in en.sections:
        assert spans(en, s.id) == spans(zh, s.id), s.id
        assert commands(en, s.id) == commands(zh, s.id), s.id


def test_every_link_leads_somewhere() -> None:
    from questionme.interfaces.cli.commands.app_settings import catalog

    app_parts = {"model", "spending", "background", "display", "app", "health", "about"}
    parts = app_parts | {g.id for g in catalog()}
    for lang, m in manuals().items():
        ids = {s.id for s in m.sections}
        for text in every_text(m):
            for target in manual_text.links(text):
                if target.startswith("#"):
                    assert target[1:] in ids, (lang, target)
                elif target.startswith(manual_text.APP_SCHEME):
                    where = target.removeprefix(manual_text.APP_SCHEME)
                    head, _, part = where.partition("/")
                    assert head in {"questions", "watching", "review", "settings"}, (lang, target)
                    if part:
                        assert head == "settings", (lang, target)
                        assert part in parts, (lang, target)
                else:
                    assert target.startswith("https://"), (lang, target)


def _cli() -> Any:
    """The command tree. Typer ships its own copy of click, so groups are found by what they
    can do (list their commands), not by click's class."""
    from questionme.interfaces.cli.app import build_app

    root = typer.main.get_command(build_app(plugins=False))
    assert hasattr(root, "list_commands")
    return root


def _ctx(command: Any) -> Any:
    return type(command).context_class(command)


def _is_group(command: Any) -> bool:
    return hasattr(command, "list_commands")


#: Commands another 0.4.2 change adds: checked once they exist.
PENDING = {"scan"}


def _command_lines(m: Manual) -> list[str]:
    """Every `questionme ...` the manual shows: in code spans, and code blocks' lines."""
    out: list[str] = []
    for text in every_text(m):
        out += [c for c in manual_text.code_spans(text) if c.startswith("questionme ")]
    for blocks in [m.intro, *(s.blocks for s in m.sections)]:
        for b in blocks:
            if b.kind == "code":
                out += [
                    line.split("#", 1)[0].strip()
                    for line in b.text.splitlines()
                    if line.startswith("questionme ")
                ]
    return out


def test_every_command_and_option_it_names_exists() -> None:
    root = _cli()
    checked = 0
    for line in _command_lines(manuals()["en"]):
        words = shlex.split(line.replace("…", "x"))[1:]
        name = words[0]
        if name.startswith("--"):
            assert name in {"--help", *(o for p in root.params for o in p.opts)}, line
            continue
        command = root.get_command(_ctx(root), name)
        if command is None and name in PENDING:
            continue
        assert command is not None, line
        rest = words[1:]
        while _is_group(command) and rest and not rest[0].startswith(("-", "<")):
            sub = command.get_command(_ctx(command), rest[0])
            assert sub is not None, line
            command, rest = sub, rest[1:]
        options = {"--help", *(o for p in command.params for o in [*p.opts, *p.secondary_opts])}
        for word in rest:
            if word.startswith("--"):
                assert word.split("=", 1)[0] in options, (line, word)
        checked += 1
    assert checked > 60


def test_the_commands_table_lists_every_command_people_use() -> None:
    root = _cli()
    ctx = _ctx(root)
    shown = set()
    section = manuals()["en"].section("commands")
    assert section is not None
    for b in section.blocks:
        for row in b.rows[1:]:
            spans = manual_text.code_spans(row[0])
            shown |= {s.split()[1] for s in spans if s.startswith("questionme ")}
    visible = {
        name
        for name in root.list_commands(ctx)
        if not getattr(root.get_command(ctx, name), "hidden", False)
    }
    # The rest are for tools, not people: the MCP server, the page server, the PR check's
    # Action, and the alias of `questionme open`.
    missing = visible - shown - {"mcp", "web", "pr-check", "unwatch", "resume", "import"}
    assert not missing, missing


def test_no_private_add_on_in_the_public_manual() -> None:
    for lang in LANGS:
        text = manual_text.text(lang).lower()
        for word in ("mingstreet", "top pick", "top_pick", "decision_sweep", "stonks"):
            assert word not in text, (lang, word)


def test_the_chinese_follows_the_house_terms() -> None:
    zh = manual_text.text("zh-CN")
    for banned in ("摘要", "审核", "提供商", "审阅"):
        assert banned not in zh, banned
    for word in ("评审", "能力测验", "花费上限", "晨报", "钥匙串", "服务商", "关注", "事件"):
        assert word in zh, word
    # A paragraph of Chinese is one line, so no line break turns into a stray space.
    for line in zh.splitlines():
        assert not re.search(r"[一-鿿] [一-鿿]", line), line


def test_tables_and_code_are_safe_for_both_readers() -> None:
    for lang in LANGS:
        raw = manual_text.text(lang)
        assert "\t" not in raw
        assert '"""#' not in raw
        assert "\\#" not in raw
        for m in manuals().values():
            for blocks in [m.intro, *(s.blocks for s in m.sections)]:
                for b in blocks:
                    for row in b.rows:
                        for cell in row:
                            assert cell.count("`") % 2 == 0, (lang, cell)  # no | inside code
        for line in raw.splitlines():
            if line.startswith("## "):
                assert re.match(r"^## .+ \{#[a-z0-9-]+\}$", line), line


def test_the_reader_handles_each_kind_of_block() -> None:
    m = manual_text.parse(
        "# T\n\nIntro line one\nline two.\n\n## A {#a}\n\n### Sub\n\n"
        "- one\n  continued\n- two\n\n1. first\n2. second\n\n"
        "```sh\nquestionme doctor   # check\n```\n\n| H1 | H2 |\n| --- | --- |\n| a | `b` |\n\n"
        "> **Note** text\n> more\n\n第一行\n第二行\n\n## Stray heading without an id\n",
        "en",
    )
    assert m.title == "T"
    assert m.intro == (Block("paragraph", text="Intro line one line two."),)
    (a,) = m.sections
    kinds = [b.kind for b in a.blocks]
    assert kinds == [
        "heading",
        "bullets",
        "numbered",
        "code",
        "table",
        "note",
        "paragraph",
        "paragraph",
    ]
    assert a.blocks[1].items == ("one continued", "two")
    assert a.blocks[4].rows == (("H1", "H2"), ("a", "`b`"))
    assert a.blocks[5].text == "**Note** text more"
    assert a.blocks[6].text == "第一行第二行"  # no space between Chinese lines
    assert a.blocks[7].text == "## Stray heading without an id"


def test_inline_html_escapes_and_only_links_to_sections_and_sites() -> None:
    html = manual_text.inline_html(
        "<b>x</b> **bold** `a<b>` [s](#costs) [w](https://example.com/?a=1&b=2) "
        "[app](questionme-app://settings/spending) [bad](javascript:alert(1))"
    )
    assert "<b>x</b>" not in html
    assert "&lt;b&gt;x&lt;/b&gt;" in html
    assert "<strong>bold</strong>" in html
    assert "<code>a&lt;b&gt;</code>" in html
    assert '<a href="#costs">s</a>' in html
    assert 'href="https://example.com/?a=1&amp;b=2"' in html
    assert "questionme-app" not in html
    assert "javascript" not in html
    assert ">app<" not in html
    assert " app " in html


def test_search_finds_sections_in_either_language() -> None:
    en, zh = manuals()["en"], manuals()["zh-CN"]
    assert [s.id for s in manual_text.matching(en, "webull")][:1] == ["setup"] or any(
        s.id == "trades" for s in manual_text.matching(en, "WEBULL")
    )
    assert any(s.id == "costs" for s in manual_text.matching(zh, "花费上限"))
    assert manual_text.matching(en, "") == en.sections
    assert manual_text.matching(en, "no such words anywhere") == ()


def test_language_codes_pick_a_manual() -> None:
    assert manual_text.language_of("zh_CN") == "zh-CN"
    assert manual_text.language_of("zh-Hans") == "zh-CN"
    assert manual_text.language_of("fr") == "en"
    assert manual_text.language_of(None) == "en"


def test_add_ons_add_sections_after_the_manual(monkeypatch) -> None:
    class EP:
        name = "addon"

        @staticmethod
        def load():
            return lambda lang: (
                "## Extra {#extra}\n\nAdded text.\n\n## Again {#costs}\n\nIgnored."
                if lang == "en"
                else ""
            )

    class Broken:
        name = "broken"

        @staticmethod
        def load():
            raise RuntimeError("no")

    monkeypatch.setattr(manual_text, "entry_points", lambda group: [Broken, EP])
    m = manual_text.with_addons("en")
    assert m.sections[-1].id == "extra"
    assert [s.id for s in m.sections].count("costs") == 1
    assert manual_text.with_addons("zh-CN") == manual_text.manual("zh-CN")


@pytest.mark.parametrize("lang", LANGS)
def test_every_section_has_words_to_search(lang: str) -> None:
    for s in manuals()[lang].sections:
        assert len(s.plain()) > 80, s.id
