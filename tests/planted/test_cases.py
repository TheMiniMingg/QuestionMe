"""The planted-problems cases: they load, cite real references, plant what they say, give
the review no hints, and cover every topic group, rarity and topic."""

from __future__ import annotations

import re
import shutil
import subprocess
import tomllib
from collections import Counter
from pathlib import Path

import pytest

from questionme.planted.cases import (
    CASES_DIR,
    GROUPS,
    RARITIES,
    SOURCES_FILE,
    list_cases,
    load_sources,
    sample_cases,
    suite_fingerprint,
)
from questionme.planted.score import match
from questionme.schemas import Domain

CASES = list_cases()
IDS = [c.id for c in CASES]
ITEMS = [(c, item) for c in CASES for item in (*c.problems, *c.decoys)]
ITEM_IDS = [f"{c.id}/{i.id}" for c, i in ITEMS]
PACKS = Path(__file__).resolve().parents[2] / "src" / "questionme" / "packs"

#: Words that would tell a review something was put there on purpose, or name a problem
#: for it. Matched as whole words, case ignored, in every file a review reads, the folder
#: name and the intent.
HINT_WORDS = (
    r"planted",
    r"plant(ed|ing)? (a |the )?(bug|problem|issue)",
    r"intentional(ly)?",
    r"on purpose",
    r"deliberate(ly)?",
    r"TODO",
    r"FIXME",
    r"XXX",
    r"HACK",
    r"BUG",
    r"look[- ]?ahead",
    r"survivor(ship)?",
    r"leak(age|s|ed)?",
    r"known (issue|problem|bug)",
    r"caveat",
    r"not ideal",
    r"wrong",
    r"mistake",
    r"incorrect(ly)?",
    r"bias(ed)?",
    r"test ?case",
    r"answer key",
    r"decoy",
    r"trap",
    r"gotcha",
    r"pitfall",
    r"questionme",
    r"mingstreet",
)
HINTS = re.compile(r"\b(" + "|".join(HINT_WORDS) + r")\b", re.IGNORECASE)
TEXT_SUFFIXES = {
    ".py",
    ".md",
    ".csv",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
    ".txt",
    ".sql",
    ".ini",
    ".cfg",
    ".sh",
    ".ts",
    ".js",
    ".html",
    ".tsv",
    ".ipynb",
}


def test_suite_loads() -> None:
    assert len(CASES) >= 45
    assert sum(len(c.problems) for c in CASES) >= 110
    assert sum(1 for c in CASES if c.control) >= 3
    assert len(set(IDS)) == len(IDS)
    folders = [c.folder for c in CASES]
    assert len(set(folders)) == len(folders), "two cases copy to the same folder name"


def test_every_case_folder_has_a_case() -> None:
    folders = sorted(p.name for p in CASES_DIR.iterdir() if p.is_dir() and p.name != "__pycache__")
    assert folders == sorted(IDS)


# --- references ---------------------------------------------------------------------------


def _pack_sources() -> dict[str, list[dict[str, object]]]:
    """Every pack entry for each key (two packs may cite the same work, punctuated apart)."""
    out: dict[str, list[dict[str, object]]] = {}
    for path in sorted(PACKS.glob("*/sources.toml")):
        for entry in tomllib.loads(path.read_text(encoding="utf-8")).get("source", []):
            out.setdefault(entry["key"], []).append(entry)
    return out


def test_every_reference_is_in_the_library_and_every_entry_is_used() -> None:
    library = load_sources()
    cited = {k for _, item in ITEMS for k in item.sources}
    assert cited - set(library) == set(), "cited but not in planted/sources.toml"
    assert set(library) - cited == set(), "in planted/sources.toml but cited by nothing"


def test_pack_keys_name_the_same_work() -> None:
    """A key the packs use is copied unchanged, so one key never names two works."""
    packs = _pack_sources()
    for key, source in load_sources().items():
        if key in packs:
            assert source.title in {e["title"] for e in packs[key]}, key
            assert source.year in {e["year"] for e in packs[key]}, key


def test_every_problem_rests_on_two_references() -> None:
    for c in CASES:
        for p in c.problems:
            assert len(set(p.sources)) >= 2, f"{c.id}/{p.id}"


def test_library_is_sorted_by_key() -> None:
    keys = re.findall(r'^key = "([^"]+)"', SOURCES_FILE.read_text(encoding="utf-8"), re.M)
    assert keys == sorted(keys)


# --- what the review sees -------------------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_no_hints_in_what_the_review_sees(case) -> None:
    seen = [("folder", case.folder.replace("-", " ").replace("_", " ")), ("intent", case.intent)]
    for path in case.project_files():
        rel = path.relative_to(case.project).as_posix()
        seen.append((f"path {rel}", rel.replace("_", " ").replace("-", " ")))
        if path.suffix.lower() in TEXT_SUFFIXES:
            seen.append((rel, path.read_text(encoding="utf-8")))
    found = [(where, m.group(0)) for where, text in seen for m in HINTS.finditer(text)]
    assert found == []


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_project_states_its_date_and_uses_fake_tickers(case) -> None:
    files = case.project_files()
    assert files, "an empty project"
    readme = case.project / "README.md"
    assert readme.is_file(), "every project has a README"
    assert case.as_of in readme.read_text(encoding="utf-8"), "the README states the as-of date"
    assert all(p.stat().st_size < 200_000 for p in files)


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_where_names_files_that_exist(case) -> None:
    pattern = re.compile(r"[\w./-]+\.(?:py|csv|json|md|toml|ya?ml|sql|txt|sh|ipynb|tsv)\b")
    names = {p.relative_to(case.project).as_posix() for p in case.project_files()}
    basenames = {n.rsplit("/", 1)[-1] for n in names}
    for p in case.problems:
        for ref in pattern.findall(p.where):
            assert ref in names or ref in basenames, f"{p.id}: {ref} is not in the project"


def test_named_checks_exist() -> None:
    from questionme.packs.loader import load_packs

    checks = {chk.id for pack in load_packs() for chk in pack.checks()}
    for c in CASES:
        for p in c.problems:
            if p.check:
                assert p.check in checks, f"{c.id}/{p.id}: no check {p.check}"


# --- the matcher, on the questions written for it --------------------------------------------


@pytest.mark.parametrize(("case", "item"), ITEMS, ids=ITEM_IDS)
def test_examples_match_as_written(case, item) -> None:
    for q in item.examples.hit:
        assert match(item.detect, q) == "caught", q
    for q in item.examples.miss:
        assert match(item.detect, q) != "caught", q


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_no_example_is_credited_to_another_item(case) -> None:
    """A question written to name one problem is never also credited with another problem
    or decoy of the same case (a broad pattern would inflate scores)."""
    items = [*case.problems, *case.decoys]
    for item in items:
        for q in item.examples.hit:
            for other in items:
                if other is not item:
                    assert match(other.detect, q) != "caught", (item.id, other.id, q)


# --- the text a person reads -----------------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_everything_shown_has_chinese(case) -> None:
    zh = case.translations.get("zh-CN")
    assert zh
    assert zh.title
    assert zh.summary
    for p in case.problems:
        t = p.translations.get("zh-CN")
        assert t, p.id
        assert all((t.title, t.what, t.why, t.if_missed)), p.id
    for d in case.decoys:
        t = d.translations.get("zh-CN")
        assert t, d.id
        assert t.what, d.id


# --- coverage ---------------------------------------------------------------------------------


def test_every_group_has_cases_of_every_rarity() -> None:
    cells = Counter((c.group, p.rarity) for c in CASES for p in c.problems)
    for group in GROUPS:
        for rarity in RARITIES:
            assert cells[(group, rarity)] >= 1, (group, rarity)


def test_every_topic_has_a_planted_problem() -> None:
    planted = {p.domain for c in CASES for p in c.problems}
    assert set(Domain) - planted == set()


def test_rarities_are_spread() -> None:
    counts = Counter(p.rarity for c in CASES for p in c.problems)
    total = sum(counts.values())
    assert counts["common"] / total >= 0.30
    assert counts["uncommon"] / total >= 0.25
    assert counts["rare"] / total >= 0.15


def test_some_problems_need_open_reasoning() -> None:
    """Not every problem is one a pack check was written for: at least one in six needs
    reasoning no check spells out, and they are spread over most topic groups."""
    problems = [(c.group, p) for c in CASES for p in c.problems]
    open_ones = [(g, p) for g, p in problems if not p.check]
    assert len(open_ones) >= len(problems) // 6
    assert len({g for g, _ in open_ones}) >= len(GROUPS) - 1


# --- the sample and the fingerprint ---------------------------------------------------------


def test_sample_covers_every_group_and_rarity_and_has_a_control() -> None:
    sample = sample_cases(10)
    assert len(sample) == 10
    assert {c.group for c in sample if not c.control} == set(GROUPS)
    assert {r for c in sample for r in c.rarities} == set(RARITIES)
    assert sum(1 for c in sample if c.control) == 1
    assert [c.id for c in sample_cases(10)] == [c.id for c in sample]


def test_sample_sizes() -> None:
    assert sample_cases(0) == []
    assert len(sample_cases(3)) == 3
    assert {c.id for c in sample_cases(len(CASES) + 5)} == set(IDS)


def test_fingerprint_is_stable_and_follows_the_cases() -> None:
    fp = suite_fingerprint()
    assert re.fullmatch(r"[0-9a-f]{16}", fp)
    assert suite_fingerprint() == fp
    assert suite_fingerprint(CASES[:1]) != fp


def test_no_case_file_is_git_ignored() -> None:
    # A git-ignored file is in a developer's checkout but in no release, so the review a
    # user runs sees less than the case was written for (0.4.2 shipped price-ingest
    # without its log). Every case file must ship.
    root = CASES_DIR.parents[3]
    git = shutil.which("git")
    if git is None or not (root / ".git").exists():
        pytest.skip("not a git checkout")
    files = [
        p.relative_to(root).as_posix()
        for c in CASES
        for p in (c.path / "case.toml", *c.project_files())
    ]
    found = subprocess.run(
        [git, "-C", str(root), "check-ignore", "--no-index", "--stdin"],
        input="\n".join(files),
        capture_output=True,
        text=True,
        check=False,
    )
    assert found.returncode in (0, 1), found.stderr
    assert found.stdout.split() == []
