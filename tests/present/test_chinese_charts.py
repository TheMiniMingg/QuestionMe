"""Charts with Chinese labels draw real characters, not empty boxes, when the computer has a
Chinese font."""

from __future__ import annotations

import warnings

import pytest

from present_fakes import requests, sources
from questionme.present import PresentationOut, build_presentation, render, style


def test_chinese_fonts_are_fallbacks_after_the_usual_font() -> None:
    families = style.font_families()
    assert families[0] == style.FONT
    assert set(families[1:]) <= set(style.CJK_FONTS)


def test_a_chart_with_a_chinese_title_draws_every_character() -> None:
    if len(style.font_families()) == 1:
        pytest.skip("no Chinese font installed on this computer")
    data, refs = sources()
    p = build_presentation(
        PresentationOut(
            format="chart",
            title="收盘价与最大回撤",
            mark_note="回撤最深的一天",
            request=requests(refs)["chart"],
        ),
        data,
    )
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        png = render.png(p)
    assert png is not None
    missing = [w for w in caught if "missing from" in str(w.message) or "Glyph" in str(w.message)]
    assert not missing, [str(w.message) for w in missing]
