"""CLI commands. Each module here exposes register(app); see app.py."""


def json_in_english(as_json: bool) -> None:
    """For a command printing ``--json``: JSON is for scripts, so its text stays in English
    whatever the display language."""
    if as_json:
        from questionme.i18n import EN, set_language

        set_language(EN)
