"""Pick the lookback and number of holdings with the best Sharpe ratio, and save them.

    python tune.py
"""

from __future__ import annotations

import itertools
import json
from pathlib import Path

from backtest import run

GRID = {"lookback": [3, 6, 9, 12], "top_n": [2, 3, 4]}


def tune(root: Path) -> dict[str, int]:
    best: tuple[float, dict[str, int]] | None = None
    for lookback, top_n in itertools.product(GRID["lookback"], GRID["top_n"]):
        params = {"lookback": lookback, "top_n": top_n}
        sharpe = run(root, params)["sharpe"]
        print(f"{params}: sharpe {sharpe:.2f}")
        if best is None or sharpe > best[0]:
            best = (sharpe, params)
    assert best is not None
    return best[1]


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    chosen = tune(here)
    (here / "params.json").write_text(json.dumps(chosen, indent=2) + "\n")
    print(f"saved {chosen}")
