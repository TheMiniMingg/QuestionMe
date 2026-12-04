"""The web page's Settings and header controls: language, theme, text size, all saved,
all without scripts, and every page in the chosen language."""

from __future__ import annotations

import re
import threading
from collections.abc import Iterator

import pytest

from interfaces.test_web import Client, stored
from questionme.config.display import load_display
from questionme.i18n.zh_cn import MESSAGES
from questionme.interfaces.web import WebApp, make_server


@pytest.fixture
def server() -> Iterator[tuple[Client, WebApp, str]]:
    srv, app, url = make_server("127.0.0.1", 0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield Client(port, f"127.0.0.1:{port}"), app, url
    finally:
        srv.shutdown()
        srv.server_close()


def _login(server: tuple[Client, WebApp, str]) -> tuple[Client, WebApp]:
    client, app, url = server
    client.login(url)
    return client, app


def test_every_page_has_the_settings_gear_and_one_click_controls(server) -> None:
    client, _ = _login(server)
    _, rv = stored()
    for path in ("/", "/reviews", f"/reviews/{rv.id}", "/settings"):
        status, _, page = client.request("GET", path)
        assert status == 200, path
        assert 'href="/settings"' in page
        assert 'action="/prefs"' in page
        assert 'name="language" value="zh-CN"' in page
        assert 'name="theme" value="dark"' in page
        assert 'name="size" value="up"' in page
        assert "<script" not in page.lower()


def test_one_click_language_switch_turns_every_page_chinese(server) -> None:
    client, app = _login(server)
    _, rv = stored()
    form = {"csrf": app.csrf, "language": "zh-CN", "back": f"/reviews/{rv.id}"}
    status, headers, _ = client.request("POST", "/prefs", form)
    assert status == 303
    assert headers["location"] == f"/reviews/{rv.id}"
    assert load_display().language == "zh-CN"
    for path in ("/", "/reviews", f"/reviews/{rv.id}", "/settings"):
        _, _, page = client.request("GET", path)
        assert '<html lang="zh-CN"' in page, path
        assert MESSAGES["Settings"] in page
    _, _, page = client.request("GET", "/")
    assert "Questions" not in re.sub(r"<[^>]+>", " ", page).split()  # the nav is Chinese
    client.request("POST", "/prefs", {"csrf": app.csrf, "language": "en", "back": "/"})
    _, _, page = client.request("GET", "/")
    assert '<html lang="en"' in page


def test_theme_and_text_size_buttons_save_at_once(server) -> None:
    client, app = _login(server)
    client.request("POST", "/prefs", {"csrf": app.csrf, "theme": "dark", "back": "/"})
    _, _, page = client.request("GET", "/")
    assert 'data-theme="dark"' in page
    start = load_display().font_size
    client.request("POST", "/prefs", {"csrf": app.csrf, "size": "up", "back": "/"})
    assert load_display().font_size > start
    _, _, page = client.request("GET", "/")
    assert f"--fs:{load_display().font_size}px" in page
    for _ in range(12):  # past the largest size: stays there, never an error
        status, _, _ = client.request("POST", "/prefs", {"csrf": app.csrf, "size": "up"})
        assert status == 303
    assert load_display().font_size == 22
    for _ in range(12):
        client.request("POST", "/prefs", {"csrf": app.csrf, "size": "down"})
    assert load_display().font_size == 13


def test_prefs_need_the_form_token_and_refuse_bad_values(server) -> None:
    client, app = _login(server)
    assert client.request("POST", "/prefs", {"language": "zh-CN"})[0] == 403
    assert load_display().language == "en"
    client.request("POST", "/prefs", {"csrf": app.csrf, "theme": "neon", "back": "/"})
    assert load_display().theme.value == "system"
    _, _, page = client.request("GET", "/")
    assert "Not saved" in page


def test_settings_page_previews_live_without_scripts(server) -> None:
    client, _ = _login(server)
    status, headers, page = client.request("GET", "/settings")
    assert status == 200
    assert "<script" not in page.lower()
    assert (
        "script-src" not in headers["content-security-policy"]
        or "'none'" in headers["content-security-policy"]
    )
    assert ":root:has(#th-dark:checked)" in page  # the live preview
    assert 'id="fs-15" checked' in page or 'id="fs-15"' in page
    assert "questionme settings set language zh-CN" in page  # the same from the command line


def test_settings_form_saves_everything_and_returns_to_settings(server) -> None:
    client, app = _login(server)
    form = {
        "csrf": app.csrf,
        "back": "/settings",
        "action": "save",
        "language": "zh-CN",
        "question_language": "en",
        "theme": "light",
        "font": "serif",
        "font_size": "18",
        "line_height": "1.9",
        "density": "compact",
        "width": "wide",
        "high_contrast": "on",
    }
    status, headers, _ = client.request("POST", "/settings", form)
    assert status == 303
    assert headers["location"] == "/settings"
    d = load_display()
    assert (d.language, d.question_language, d.theme.value, d.font.value) == (
        "zh-CN",
        "en",
        "light",
        "serif",
    )
    assert (d.font_size, d.line_height, d.density.value, d.width.value) == (
        18,
        1.9,
        "compact",
        "wide",
    )
    assert d.high_contrast is True
    assert d.expand_details is False
    _, _, page = client.request("GET", "/settings")
    assert MESSAGES["Settings saved."] in page
    assert 'data-contrast="high"' in page
    # Reset keeps the language.
    client.request("POST", "/settings", {"csrf": app.csrf, "action": "reset", "back": "/settings"})
    d = load_display()
    assert d.language == "zh-CN"
    assert d.font_size == 15
    assert d.high_contrast is False


def test_settings_form_refuses_an_unsafe_font_name(server) -> None:
    client, app = _login(server)
    form = {
        "csrf": app.csrf,
        "back": "/settings",
        "action": "save",
        "font": "custom",
        "custom_font": "x</style><b>",
    }
    client.request("POST", "/settings", form)
    assert load_display().font.value == "system"
    _, _, page = client.request("GET", "/settings")
    assert "Not saved" in page
    assert "x</style><b>" not in page
    form["custom_font"] = ""
    client.request("POST", "/settings", form)
    _, _, page = client.request("GET", "/settings")
    assert "Type a font name" in page


def test_a_missing_page_keeps_the_way_back_in_the_saved_language(server) -> None:
    client, app = _login(server)
    client.request("POST", "/prefs", {"csrf": app.csrf, "language": "zh-CN", "back": "/"})
    for path in ("/questions/qst_x", "/reviews/rev_nope", "/where/qst_nope/0"):
        status, _, page = client.request("GET", path)
        assert status == 404
        assert '<html lang="zh-CN"' in page
        assert 'href="/reviews"' in page  # the usual links lead back
        assert "<h1>页面不存在</h1>" in page


def test_a_refusal_is_a_page_in_the_saved_look_without_links(server) -> None:
    client, app = _login(server)
    client.request("POST", "/prefs", {"csrf": app.csrf, "theme": "dark", "back": "/"})
    client.cookie = None
    status, _, page = client.request("GET", "/")
    assert status == 403
    assert 'data-theme="dark"' in page
    assert "<code>questionme web</code>" in page
    assert "<a " not in page
