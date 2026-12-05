"""The Mac app's Help carries the same manual as the web page: HelpText.swift is written from
src/questionme/help/ by macos/scripts/gen_help.py, and must match it."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "macos" / "scripts" / "gen_help.py"
SOURCES = ROOT / "macos" / "Sources"


def _gen():
    spec = importlib.util.spec_from_file_location("gen_help", SCRIPT)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_app_carries_the_manual_as_written() -> None:
    gen = _gen()
    assert gen.OUT.read_text(encoding="utf-8") == gen.swift_source(), (
        "Run python3 macos/scripts/gen_help.py after changing the manual."
    )


def test_check_mode_says_when_it_is_out_of_date(tmp_path, monkeypatch) -> None:
    gen = _gen()
    stale = tmp_path / "HelpText.swift"
    stale.write_text("// old\n", encoding="utf-8")
    monkeypatch.setattr(gen, "OUT", stale)
    assert gen.main(["--check"]) == 1
    assert gen.main([]) == 0
    assert gen.main(["--check"]) == 0


def test_help_is_in_the_sidebar_under_settings() -> None:
    sidebar = (SOURCES / "QuestionMe" / "Sidebar.swift").read_text(encoding="utf-8")
    labels = re.findall(r'Label\(tr\("([^"]+)"\)', sidebar)
    assert labels.index("Help") == labels.index("Settings") + 1
    model = (SOURCES / "QuestionMe" / "AppModel.swift").read_text(encoding="utf-8")
    assert re.search(r"enum Section[^{]*\{[^}]*\bhelp\b", model)


def test_the_swift_reader_knows_every_kind_of_block_the_manual_uses() -> None:
    """The Swift reader mirrors the Python one (src/questionme/help/__init__.py)."""
    from questionme import help as manual_text

    kinds = {
        b.kind
        for lang in manual_text.FILES
        for s in manual_text.manual(lang).sections
        for b in s.blocks
    }
    swift = (SOURCES / "QuestionMeCore" / "HelpManual.swift").read_text(encoding="utf-8")
    assert kinds == {"heading", "paragraph", "note", "bullets", "numbered", "code", "table"}
    for kind in kinds:
        assert re.search(rf"\bcase {kind}\(", swift), kind
