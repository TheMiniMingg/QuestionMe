"""``questionme web``: the optional local web page (see ``interfaces/web.py``)."""

from __future__ import annotations

from typing import Annotated

import typer


def register(app: typer.Typer) -> None:
    app.command("web")(web)


def web(
    port: Annotated[int, typer.Option(min=0, max=65535, help="Port (default: a free one).")] = 0,
    open_browser: Annotated[
        bool, typer.Option("--open/--no-open", help="Open the page in your browser.")
    ] = True,
) -> None:
    """Read your questions and respond in a browser, on this computer only."""
    import webbrowser

    from questionme.interfaces.web import make_server

    server, _, url = make_server("127.0.0.1", port)
    typer.echo("QuestionMe web page, on this computer only. Open this link (it holds your")
    typer.echo(f"session, so do not share it):\n\n  {url}\n\nPress Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        typer.echo("\nStopped.")
    finally:
        server.server_close()
