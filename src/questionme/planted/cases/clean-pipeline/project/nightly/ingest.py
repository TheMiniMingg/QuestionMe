"""Load one session's closing bars."""

import argparse
import datetime as dt
import logging
import sys
from pathlib import Path

from . import alert, sessions, store, vendor

UNIVERSE = Path(__file__).resolve().parent.parent / "universe.txt"
MIN_COVERAGE = 0.98
log = logging.getLogger("nightly")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--date", required=True, help="exchange (New York) date, YYYY-MM-DD")
    day = dt.date.fromisoformat(p.parse_args(argv).date)
    if not sessions.is_session(day):
        log.info("%s is not a session; nothing to load", day)
        return 0
    symbols = UNIVERSE.read_text().split()
    bars = vendor.fetch(day, symbols)
    good = [b for b in bars if b["date"] == day.isoformat() and b["close"] > 0]
    coverage = len({b["symbol"] for b in good}) / len(symbols)
    if coverage < MIN_COVERAGE:
        alert.send(f"nightly prices {day}: {coverage:.1%} of the universe, need {MIN_COVERAGE:.0%}; nothing written")
        return 1
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    store.write([{**b, "fetched_at": now} for b in good])
    log.info("%s: %d bars (%s close)", day, len(good), sessions.close_time_et(day))
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sys.exit(main())
