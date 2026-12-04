"""``python -m questionme.schedule tick``: what launchd and systemd run every 5 minutes."""

from __future__ import annotations

import logging
import sys


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args != ["tick"]:
        print("usage: python -m questionme.schedule tick", file=sys.stderr)
        return 64
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    from questionme.privacy import install_log_redaction

    # launchd and systemd write this log to a file: keys, tokens, emails and home folder
    # names are taken out of every line first (docs/privacy.md).
    install_log_redaction()
    from questionme.schedule.runner import tick
    from questionme.store import Store

    with Store.open() as store:
        report = tick(store)
    logging.getLogger("questionme.schedule").info("tick: %s", report.summary())
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
