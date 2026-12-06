"""The suite's generated pages, in English and Simplified Chinese.

``docs/planted-catalogue*.md`` lists every case: what was planted, where, why it matters,
what a miss could mean live and the outside references behind it. ``docs/planted-scorecard*``
shows the shipped runs side by side. A test fails when a page is out of date with the cases
or the shipped runs; regenerate them with :data:`DOC_COMMAND`.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from questionme.i18n import N_, labelled, term, tr, use_language

DOC_COMMAND = "questionme planted doc --write docs"

_KIND = {"repo": N_("a repository"), "document": N_("documents")}


def _domain_names() -> dict[str, str]:
    from questionme.packs.loader import load_packs

    return {
        p.domain.value if hasattr(p.domain, "value") else str(p.domain): p.name
        for p in load_packs()
    }


def catalogue_markdown() -> str:
    """Every case and what was planted in it, in the display language."""
    from questionme.i18n import current
    from questionme.planted.cases import (
        GROUPS,
        RARITIES,
        RARITY_MEANING,
        RARITY_NAMES,
        list_cases,
        load_sources,
    )

    zh = current() != "en"
    names = {} if zh else _domain_names()

    def domain(value: str) -> str:
        return term(value) if zh else names.get(value, term(value))

    cases = list_cases()
    sources = load_sources()
    problems = [(c, p) for c in cases for p in c.problems]
    lines = [
        tr("# Planted-problems catalogue"),
        "",
        "<!-- "
        + tr("Generated from the cases by `{command}`. Do not edit by hand.", command=DOC_COMMAND)
        + " -->",
        "",
        tr(
            "{cases} case(s) with {problems} planted problem(s), and {controls} control "
            "case(s) with nothing planted. Each case is a small project; a review reads it "
            "blind, with nothing in it hinting at what was planted. What the suite is and how "
            "to run it: [planted.md](planted.md).",
            cases=sum(1 for c in cases if not c.control),
            problems=len(problems),
            controls=sum(1 for c in cases if c.control),
        ),
        "",
        "| "
        + " | ".join(
            [
                tr("Topic group"),
                *(tr(RARITY_NAMES[r]) for r in RARITIES),
                tr("No check written for it"),
            ]
        )
        + " |",
        "|" + "---|" * (2 + len(RARITIES)),
    ]
    for g, title in GROUPS.items():
        in_group = [p for c, p in problems if c.group == g]
        lines.append(
            "| "
            + " | ".join(
                [
                    tr(title),
                    *(str(sum(1 for p in in_group if p.rarity == r)) for r in RARITIES),
                    str(sum(1 for p in in_group if not p.check)),
                ]
            )
            + " |"
        )
    lines += [""]
    for r in RARITIES:
        lines.append("- " + labelled(f"**{tr(RARITY_NAMES[r])}**", tr(RARITY_MEANING[r])))
    lines.append("")
    for g, title in GROUPS.items():
        lines += [f"## {tr(title)}", ""]
        for c in sorted((c for c in cases if c.group == g), key=lambda c: (c.control, c.id)):
            lines += [f"### {c.shown('title')} · `{c.id}`", "", c.shown("summary"), ""]
            lines.append(
                tr(
                    "Reviewed as {kind} in a folder named `{folder}`, as of {as_of}.",
                    kind=tr(_KIND[c.kind.value if hasattr(c.kind, "value") else str(c.kind)]),
                    folder=c.folder,
                    as_of=c.as_of,
                )
            )
            lines.append("")
            if c.control:
                lines += [tr("A control: nothing is planted in it."), ""]
            for p in c.problems:
                lines.append(
                    f"**{labelled(tr(RARITY_NAMES[p.rarity]), p.shown('title'))}** "
                    + tr(
                        "({id}; topic: {topic}; check: {check})",
                        id=f"`{p.id}`",
                        topic=domain(p.domain.value),
                        check=f"`{p.check}`" if p.check else tr("none (open reasoning)"),
                    )
                )
                lines.append("")
                lines.append("- " + labelled(tr("What"), p.shown("what")))
                lines.append("- " + labelled(tr("Where"), p.where))
                lines.append("- " + labelled(tr("Why it matters"), p.shown("why")))
                lines.append("- " + labelled(tr("If missed live"), p.shown("if_missed")))
                lines.append("- " + tr("Sources:"))
                for key in p.sources:
                    lines.append(f"  - {sources[key].cite()}")
                lines.append("")
            for d in c.decoys:
                lines.append("- " + labelled(tr("Fine as it is"), d.shown("what")))
            if c.decoys:
                lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def scorecard_page() -> str:
    from questionme.planted.publish import load_shipped, scorecard_markdown

    body = scorecard_markdown(load_shipped().runs).rstrip("\n")
    title, _, rest = body.partition("\n")
    note = (
        "<!-- "
        + tr(
            "Generated from the shipped runs by `{command}`. Do not edit by hand.",
            command=DOC_COMMAND,
        )
        + " -->"
    )
    return f"{title}\n\n{note}\n{rest}\n"


#: Each generated page: its file name in docs/, its language and what writes it.
PAGES: dict[str, tuple[str, Callable[[], str]]] = {
    "planted-catalogue.md": ("en", catalogue_markdown),
    "planted-catalogue.zh-CN.md": ("zh-CN", catalogue_markdown),
    "planted-scorecard.md": ("en", scorecard_page),
    "planted-scorecard.zh-CN.md": ("zh-CN", scorecard_page),
}


def render(name: str) -> str:
    language, make = PAGES[name]
    with use_language(language):
        return make()


def write_all(folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for name in PAGES:
        path = folder / name
        path.write_text(render(name), encoding="utf-8")
        written.append(path)
    return written
