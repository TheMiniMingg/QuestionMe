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
    assert pack.ref == load_pack(CORE).ref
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


def test_render_fills_known_and_marks_missing_facts() -> None:
    packs = {p.id: p for p in load_packs()}
    cr001 = packs["core_reasoning"].check("FIN-CR-001")
    text = cr001.render_finding({"key_assumptions": 3})
    assert "of 3 assumptions" in text
    assert "{" not in text
    assert "not measured" in text


def test_reopen_when_the_outcome_flips_below_the_rule_threshold() -> None:
    packs = {p.id: p for p in load_packs()}
    ps018 = packs["probability"].check("FIN-PS-018")
    old = {"p_value": 0.01, "effect_per_trade": 0.0013, "cost_per_trade": 0.0015}
    new = {**old, "effect_per_trade": 0.00151}  # moves less than the rule, crosses the cost
    assert not any(rule.fires(old, new) for rule in ps018.reopen)
    assert ps018.should_reopen(old, new)
    # A move that keeps the outcome and stays under the rule does not reopen.
    assert not ps018.should_reopen(old, {**old, "effect_per_trade": 0.0014})


def test_star_and_numbered_bullets_must_cite(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    doc = root / "knowledge" / "edge_cases.md"
    doc.write_text(doc.read_text() + "* Uncited star claim.\n1. Uncited numbered claim.\n")
    found = [p for p in problems(root) if "uncited claim" in p]
    assert len(found) == 2


def test_empty_check_file_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    (root / "checks" / "FIN-CR-999.toml").write_text("# truncated\n")
    assert any("empty check file" in p for p in problems(root))


def test_manifest_name_and_summary_are_required(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    manifest = root / "pack.toml"
    text = manifest.read_text()
    manifest.write_text(
        text.replace('name = "Core reasoning: logic, edge cases and assumptions"\n', "")
    )
    assert any("'name'" in p for p in problems(root))


def test_same_pack_id_twice_is_rejected(tmp_path: Path) -> None:
    a = copy_core(tmp_path / "a")
    b = copy_core(tmp_path / "b")
    with pytest.raises(PackError, match="declared by both"):
        load_packs([a, b])


def test_bad_manifest_in_load_packs_is_a_pack_error(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    manifest = root / "pack.toml"
    manifest.write_text(manifest.read_text() + 'depends_on = "probability"\n')
    with pytest.raises(PackError, match="depends_on"):
        load_packs([root])
    manifest.write_text("id = [unclosed\n")
    with pytest.raises(PackError):
        load_packs([root])
    manifest.unlink()
    with pytest.raises(PackError, match="missing"):
        load_packs([root])


def test_reopen_with_wrong_fact_type_is_a_typed_error() -> None:
    from questionme.packs.loader import FactTypeError

    packs = {p.id: p for p in load_packs()}
    ps002 = packs["probability"].check("FIN-PS-002")
    with pytest.raises(FactTypeError):
        ps002.should_reopen({"n_outcomes": "12"}, {"n_outcomes": "20"})


def test_private_packs_load_beside_builtin_ones(tmp_path: Path) -> None:
    private = tmp_path / "private_pack"
    shutil.copytree(CORE, private)
    manifest = private / "pack.toml"
    text = manifest.read_text().replace('id = "core_reasoning"', 'id = "private_pack"')
    manifest.write_text(
        text.replace('check_prefix = "FIN-CR"', 'check_prefix = "PRV-CR"')
        + ('depends_on = ["core_reasoning"]\n')
    )
    for f in (private / "checks").glob("*.toml"):
        new = f.with_name(f.name.replace("FIN-CR", "PRV-CR"))
        new.write_text(f.read_text().replace("FIN-CR", "PRV-CR"))
        f.unlink()
    packs = load_packs([*builtin_pack_dirs(), private])
    assert "private_pack" in {p.id for p in packs}


def _set_basis(root: Path, basis: str) -> Path:
    """Replace FIN-CR-002's trigger basis (or add one) with `basis`."""
    f = root / "checks" / "FIN-CR-002.toml"
    lines = [ln for ln in f.read_text().splitlines() if not ln.startswith("basis = ")]
    text = "\n".join(lines) + "\n"
    f.write_text(
        text.replace(
            'text = "Some boundary or invalid-input cases have no test or recorded run."',
            'text = "Some boundary or invalid-input cases have no test or recorded run."\n'
            f"basis = {basis!r}",
        )
    )
    assert f.read_text().count("basis = ") == 1
    return f


def test_trigger_basis_citing_a_source_loads(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    _set_basis(root, "Any untested boundary counts [@myers-2011-testing, ch. 4].")
    check = load_pack(root).check("FIN-CR-002")
    assert check.basis_citations == {"myers-2011-testing"}


def test_trigger_basis_as_design_choice_loads(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    _set_basis(root, "Design choice: one untested boundary is enough to ask.")
    check = load_pack(root).check("FIN-CR-002")
    assert check.trigger_basis.startswith("Design choice:")
    assert check.basis_citations == frozenset()


def test_trigger_basis_needs_a_source_or_a_design_choice(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    _set_basis(root, "Seems about right.")
    assert any("trigger.basis must cite" in p for p in problems(root))


def test_trigger_basis_with_unknown_source_is_rejected(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    _set_basis(root, "From [@nowhere-2020].")
    assert any("trigger.basis cites unknown source [@nowhere-2020]" in p for p in problems(root))


def test_source_cited_only_by_a_trigger_basis_counts_as_cited(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    src = root / "sources.toml"
    src.write_text(
        src.read_text()
        + (
            '\n[[source]]\nkey = "basis-only"\nkind = "guide"\nyear = 2020\n'
            'title = "Threshold source"\nurl = "https://example.org/"\n'
        )
    )
    _set_basis(root, "Threshold from [@basis-only].")
    assert load_pack(root).check("FIN-CR-002").basis_citations == {"basis-only"}


def test_citation_may_carry_a_locator(tmp_path: Path) -> None:
    root = copy_core(tmp_path)
    doc = root / "knowledge" / "edge_cases.md"
    doc.write_text(doc.read_text() + "- A located claim. [@myers-2011-testing, ch. 4, p. 85]\n")
    assert load_pack(root).ref == load_pack(CORE).ref
    doc.write_text(doc.read_text() + "- Unknown, located. [@not-a-source, sec. 2]\n")
    assert any("unknown source [@not-a-source]" in p for p in problems(root))


def test_independent_sources_merge_shared_authors() -> None:
    from questionme.packs.loader import Source, independent_sources

    sources = {
        "a1": Source("a1", "A", 2001, "paper", ("Ann Lee", "Bo Chan")),
        "a2": Source("a2", "B", 2005, "paper", ("bo  chan",)),
        "a3": Source("a3", "C", 2007, "paper", ("Cy Dee", "Ann Lee")),
        "accent": Source("accent", "D", 2018, "book", ("Marcos López de Prado",)),
        "plain": Source("plain", "E", 2014, "paper", ("Marcos Lopez de Prado", "Dee Fox")),
        "rule": Source("rule", "Rule", 2020, "regulator"),
        "guide": Source("guide", "Guide", 2021, "regulator"),
    }
    assert independent_sources(["a1", "a2"], sources) == 1
    # Chained co-authorship: a2 and a3 share no author but both share one with a1.
    assert independent_sources(["a2", "a3", "a1"], sources) == 1
    assert independent_sources(["a1", "accent"], sources) == 2
    assert independent_sources(["accent", "plain"], sources) == 1
    initials = {
        "e82": Source("e82", "ARCH", 1982, "paper", ("Robert F. Engle",)),
        "e01": Source("e01", "GARCH 101", 2001, "paper", ("Robert Engle",)),
    }
    assert independent_sources(["e82", "e01"], initials) == 1
    assert independent_sources(["rule", "guide"], sources) == 2
    assert independent_sources(["rule", "rule", "missing"], sources) == 1


def test_under_corroborated_lists_single_source_claims(tmp_path: Path) -> None:
    from questionme.packs.loader import under_corroborated

    root = copy_core(tmp_path)
    doc = root / "knowledge" / "edge_cases.md"
    doc.write_text(
        doc.read_text()
        + "- A single-source claim. [@heuer-1999-psychology]\n"
        + "- A corroborated claim. [@heuer-1999-psychology]\n"
        + "  [@nickerson-1998-confirmation, p. 177]\n"
    )
    pack = load_pack(root)
    claims = {c.text: c.keys for n in pack.knowledge_notes for c in n.claims}
    assert claims["- A single-source claim. [@heuer-1999-psychology]"] == ("heuer-1999-psychology",)
    gaps = [text for _pid, _path, text in under_corroborated([pack])]
    assert "- A single-source claim. [@heuer-1999-psychology]" in gaps
    assert not any(t.startswith("- A corroborated claim.") for t in gaps)
