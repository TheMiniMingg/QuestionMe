# ruff: noqa: RUF001  (Chinese text uses full-width punctuation on purpose)
"""Question formats and navigation audit, round 4 (2026-12-04): Chinese and edge cases.

Checked in Chinese and English, light and dark, at desktop and phone width, with a long
path, Chinese code, a minified file and long tool calls. Each test here failed before the
fix.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from questionme.config.paths import data_dir
from questionme.i18n import ZH_CN, use_language
from questionme.interfaces.web import CONTEXT_LINE_CHARS, WebApp
from questionme.present.html import where_fragment
from questionme.present.where import LABEL_CHARS, WHY_ASKED, WHY_MARKED, place_for
from questionme.schedule.delivery import where_line
from questionme.schemas import (
    Question,
    QuestionPoint,
    Target,
    TargetKind,
)
from questionme.store import Store

from factories import evidence, hypothesis, question, review

SHA = "0123456789abcdef0123456789abcdef01234567"
LONG = (
    "src/strategies/mean_reversion_with_volatility_targeting_and_regime_filters/"
    "very_long_module_name_for_testing.py"
)


def test_long_paths_are_cut_at_a_folder_never_mid_name() -> None:
    p = place_for(f"git:/Users/me/code/engine@{SHA}:{LONG}", (5, 5))
    assert p is not None
    assert p.label == "…/very_long_module_name_for_testing.py, line 5"
    deep = place_for("file:/" + "/".join(["folder"] * 40) + "/file.py")
    assert deep is not None
    assert deep.label.startswith("…/folder/")
    assert deep.label.endswith("/file.py")
    assert len(deep.label) <= LABEL_CHARS
    # One file name longer than the label: its end, with the extension.
    huge = place_for("file:/x/" + "a" * 150 + ".py")
    assert huge is not None
    assert huge.label.endswith("aaa.py")
    assert len(huge.label) <= LABEL_CHARS
    # The full path stays available to copy.
    assert p.path_line is not None
    assert p.path_line.endswith(f"{LONG}:5")


def test_chinese_uses_full_width_brackets_on_the_page_and_in_the_digest() -> None:
    with use_language(ZH_CN):
        p = place_for(f"git:/Users/me/e@{SHA}:a.py", (3, 3), why=WHY_MARKED)
        q = place_for(f"git:/Users/me/e@{SHA}:b.py", (4, 4), why=WHY_ASKED)
        assert p is not None
        assert q is not None
        html = where_fragment([p, q])
        digest = where_line([p])
    assert "（标记的行）" in html
    assert "（问题所指的内容）" in html
    assert "(标记的行)" not in html
    assert digest is not None
    assert "（`/Users/me/e/a.py:3`）" in digest


def test_english_brackets_unchanged() -> None:
    p = place_for(f"git:/Users/me/e@{SHA}:a.py", (3, 3), why=WHY_MARKED)
    assert p is not None
    assert "(the marked lines)" in where_fragment([p])
    line = where_line([p])
    assert line is not None
    assert "(`/Users/me/e/a.py:3`)" in line


def _repo_with_minified_line(root: Path) -> tuple[Path, str]:
    repo = root / "engine"
    (repo / "src").mkdir(parents=True)
    text = "\n".join(
        [
            '"""均值回归策略：在财报前一天不开仓。"""',
            "def 信号(价格, 今天):",
            "    明天 = 今天 + 1",
            "MINIFIED = '" + "x" * 200_000 + "'",
        ]
    )
    (repo / "src" / "signal.py").write_text(text + "\n", encoding="utf-8")
    env = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", "HOME": str(root)}
    for args in (
        ["git", "init", "-q"],
        ["git", "add", "-A"],
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "x"],
    ):
        subprocess.run(args, cwd=repo, check=True, capture_output=True, env=env)
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, env=env
    ).stdout.decode()
    return repo, sha.strip()


def _pointed(repo: Path, sha: str, lines: tuple[int, int]) -> Question:
    loc = f"git:{repo}@{sha}:src/signal.py"
    with Store.open() as store:
        t = store.targets.add(
            Target.create(TargetKind.ENGINE, f"git:{repo}", "均值回归引擎", declared_intent="x")
        )
        e = store.evidence.add(evidence(t))
        h = store.hypotheses.add(hypothesis(t))
        rv = store.reviews.add(review(t))
        q = question(t, [e.id], h.id)
        update = {"points": [QuestionPoint(locator=loc, lines=lines)], "review_id": rv.id}
        return store.questions.add(
            Question.model_validate(q.model_copy(update=update).model_dump())
        )


def test_context_page_cuts_huge_lines_and_shows_chinese_code(tmp_path: Path) -> None:
    repo, sha = _repo_with_minified_line(tmp_path.resolve())
    (data_dir() / "settings.json").write_text(
        json.dumps({"connectors": {"git_repos": [str(repo)]}}), encoding="utf-8"
    )
    q = _pointed(repo, sha, (3, 3))
    with use_language(ZH_CN):
        page = WebApp().where_page(q.id, "0")
    assert page is not None
    assert "明天 = 今天 + 1" in page
    assert '<tr class="mark"><td class="ln">3</td>' in page
    assert "x" * CONTEXT_LINE_CHARS not in page
    assert len(page) < 50_000  # not the 200 KB line
    assert "第 3 行" in page


def test_cannot_show_says_every_reason(tmp_path: Path) -> None:
    repo, sha = _repo_with_minified_line(tmp_path.resolve())
    q = _pointed(repo, sha, (3, 3))  # not allowed in the settings
    page = WebApp().where_page(q.id, "0")
    assert page is not None
    assert "it has moved, or it is not text" in page


def test_digest_picture_link_survives_brackets_in_the_data_folder(tmp_path: Path) -> None:
    """Round 5: the picture link in the digest is in <> like the "Where to look" links, and a
    data folder such as "~/QuestionMe (work)" still gives one working link."""
    import re

    from present_fakes import requests, sources
    from questionme.present import PresentationOut, build_presentation
    from questionme.schedule.delivery import question_block

    base = tmp_path / "QuestionMe (work)"
    base.mkdir()
    data, refs = sources()
    chart = build_presentation(
        PresentationOut(format="chart", title="Closes", request=requests(refs)["chart"]), data
    )
    with Store.open() as store:
        t = store.targets.add(Target.create(TargetKind.ENGINE, "/tmp/e", "E", declared_intent="x"))
        e = store.evidence.add(evidence(t))
        h = store.hypotheses.add(hypothesis(t))
        q = question(t, [e.id], h.id)
        q = store.questions.add(
            Question.model_validate(q.model_copy(update={"presentation": chart}).model_dump())
        )
        block = question_block(store, q, 1, base=base)
    link = re.search(r"\[open the page\]\(<(file://[^>]+)>\)", block)
    assert link is not None, block
    assert "(work)" in link.group(1) or "%28work%29" in link.group(1)
