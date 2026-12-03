"""The loader rejects malformed packs and reports every problem it finds."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from questionme.packs.loader import PackError, builtin_pack_dirs, load_pack, load_packs

CORE = next(p for p in builtin_pack_dirs() if p.name == "core_reasoning")


def copy_core(tmp_path: Path) -> Path:
    dest = tmp_path / "core_reasoning"
    shutil.copytree(CORE, dest)
    return dest


def problems(path: Path) -> list[str]:
    with pytest.raises(PackError) as exc:
        load_pack(path)
    return exc.value.problems


def test_copy_of_valid_pack_loads(tmp_path: Path) -> None:
    pack = load_pack(copy_core(tmp_path))
    assert pack.ref == "core_reasoning@0.1.0"
    assert pack.check("FIN-CR-001").pack_id == "core_reasoning"


def test_uncited_knowledge_bullet_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    doc = root / "knowledge" / "edge_cases.md"
    doc.write_text(doc.read_text() + "- A claim with no source.\n")
    assert any("uncited claim" in p for p in problems(root))


def test_unknown_citation_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    doc = root / "knowledge" / "edge_cases.md"
    doc.write_text(doc.read_text() + "- Something. [@not-a-source]\n")
    assert any("unknown source [@not-a-source]" in p for p in problems(root))


def test_trigger_with_undeclared_fact_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    f = root / "checks" / "FIN-CR-002.toml"
    f.write_text(
        f.read_text().replace(
            'expr = "boundary_cases_identified > boundary_cases_tested"',
            'expr = "boundary_cases_identified > boundary_cases_tested + mystery"',
        )
    )
    assert any("undeclared facts ['mystery']" in p for p in problems(root))


def test_unsafe_trigger_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    f = root / "checks" / "FIN-CR-002.toml"
    f.write_text(
        f.read_text().replace(
            'expr = "boundary_cases_identified > boundary_cases_tested"',
            "expr = \"__import__('os').system('true') == 0\"",
        )
    )
    assert any("not allowed" in p for p in problems(root))


def test_missing_fixture_outcome_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    f = root / "checks" / "FIN-CR-003.toml"
    text = f.read_text()
    cut = text.index('[[fixtures]]\nname = "contradiction count unknown"')
    f.write_text(text[:cut])
    assert any("needs a fixture expecting 'insufficient_context'" in p for p in problems(root))


def test_finding_must_not_be_a_question(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    f = root / "checks" / "FIN-CR-006.toml"
    text = f.read_text()
    start = text.index("[finding]\npattern = ")
    end = text.index("\n", start + len("[finding]\npattern = "))
    f.write_text(text[:start] + '[finding]\npattern = "Is there an exit?"' + text[end:])
    assert any("must not be a question" in p for p in problems(root))


def test_fact_source_must_be_tool_or_user(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    f = root / "checks" / "FIN-CR-001.toml"
    f.write_text(f.read_text().replace('source = "tool"', 'source = "model"', 1))
    assert any("source must be one of" in p for p in problems(root))


def test_wrong_fixture_type_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    f = root / "checks" / "FIN-CR-001.toml"
    f.write_text(
        f.read_text().replace(
            "facts = { key_assumptions = 3, key_assumptions_sourced = 1 }",
            'facts = { key_assumptions = "three", key_assumptions_sourced = 1 }',
        )
    )
    assert any("should be int" in p for p in problems(root))


def test_never_cited_source_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    src = root / "sources.toml"
    src.write_text(
        src.read_text()
        + (
            '\n[[source]]\nkey = "orphan"\nkind = "guide"\nyear = 2020\n'
            'title = "Unused"\nurl = "https://example.org/"\n'
        )
    )
    assert any("'orphan' is never cited" in p for p in problems(root))


def test_duplicate_check_ids_across_packs_are_rejected(tmp_path: Path) -> None:
    a = copy_core(tmp_path / "a")
    b_root = tmp_path / "b" / "other_pack"
    shutil.copytree(CORE, b_root)
    manifest = b_root / "pack.toml"
    manifest.write_text(manifest.read_text().replace('id = "core_reasoning"', 'id = "other_pack"'))
    with pytest.raises(PackError) as exc:
        load_packs([a, b_root])
    assert any("FIN-CR-001" in p for p in exc.value.problems)


def test_missing_dependency_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    manifest = root / "pack.toml"
    manifest.write_text(manifest.read_text() + 'depends_on = ["nope"]\n')
    with pytest.raises(PackError, match="missing dependency"):
        load_packs([root])


def test_reopen_rules() -> None:
    packs = {p.id: p for p in load_packs()}
    ps002 = packs["probability"].check("FIN-PS-002")
    old = {"n_outcomes": 12, "interval_includes_breakeven": True}
    assert not ps002.should_reopen(old, {"n_outcomes": 14, "interval_includes_breakeven": True})
    assert ps002.should_reopen(old, {"n_outcomes": 20, "interval_includes_breakeven": True})
    assert ps002.should_reopen(old, {"n_outcomes": 12, "interval_includes_breakeven": False})
    # A fact that disappears does not reopen; the evidence goes stale instead.
    assert not ps002.should_reopen(old, {})


def test_missing_facts_split_by_who_can_answer() -> None:
    packs = {p.id: p for p in load_packs()}
    dv002 = packs["derivatives"].check("FIN-DV-002")
    facts = {"short_option_into_expiry": True}
    assert dv002.missing_facts(facts, "tool") == ("distance_in_expected_moves",)
    assert dv002.missing_facts(facts, "user") == ("expiry_plan_stated",)


def test_render_fills_known_and_keeps_unknown_placeholders() -> None:
    packs = {p.id: p for p in load_packs()}
    cr001 = packs["core_reasoning"].check("FIN-CR-001")
    text = cr001.render_finding({"key_assumptions": 3})
    assert "of 3 assumptions" in text and "{key_assumptions_sourced}" in text
