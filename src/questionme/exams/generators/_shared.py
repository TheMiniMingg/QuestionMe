"""Helpers shared by the wave 2 engineering and ML generators (not a generator module)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from questionme.exams import ExamGenerationError


def calibration_direction(rows: Sequence[Mapping[str, Any]], *, above: float | None = None) -> str:
    """'overconfident' or 'underconfident' from computed calibration rows.

    Uses the count-weighted mean of (mean forecast - observed rate) over the bins, or only
    the bins whose lower edge is at or above ``above``. Every input is a computed value
    from ``stats.calibration_table``; the result labels a choice, never a numeric key.
    """
    num = 0.0
    den = 0
    for r in rows:
        mf, obs, cnt = r["mean_forecast"], r["observed_rate"], r["count"]
        if mf is None or obs is None or not cnt:
            continue
        if above is not None and float(r["lower"]) < above:
            continue
        num += float(cnt) * (float(mf) - float(obs))
        den += int(cnt)
    if den == 0 or num == 0:
        raise ExamGenerationError("calibration direction is undefined for this draw")
    return "overconfident" if num > 0 else "underconfident"


def retry[T](draw: Callable[[], T], tries: int = 20) -> T:
    """Call ``draw`` until it stops raising ExamGenerationError, up to ``tries`` times.

    Generators whose random draw is sometimes unusable (a tie, a degenerate case) retry
    here on the same seeded RNG, so the framework's outer attempts are rarely needed and
    the item stays reproducible from its seed.
    """
    for _ in range(tries - 1):
        try:
            return draw()
        except ExamGenerationError:
            continue
    return draw()
