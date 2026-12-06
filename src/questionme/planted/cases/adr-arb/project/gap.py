"""ADR gap: compare each ADR with the value of the home shares it represents."""

import tomllib

import pandas as pd

ENTRY_GAP = 0.02   # trade when the ADR is more than 2% away from fair value


def fair_value(home_close: float, ratio: float, usd_rate: float) -> float:
    return home_close * ratio / usd_rate


def gaps(closes: pd.DataFrame, adrs: list[dict]) -> pd.DataFrame:
    rows = []
    for a in adrs:
        c = closes.loc[a["symbol"]]
        fv = fair_value(c["home_close_local"], a["ratio"], c["usd_rate"])
        gap = c["adr_close_usd"] / fv - 1
        action = "buy ADR" if gap < -ENTRY_GAP else "sell ADR" if gap > ENTRY_GAP else "-"
        rows.append({"symbol": a["symbol"], "fair_usd": round(fv, 2), "adr_usd": c["adr_close_usd"], "gap": round(gap, 4), "action": action})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    with open("config/adrs.toml", "rb") as f:
        adrs = tomllib.load(f)["adr"]
    closes = pd.read_csv("data/closes_2026-11-27.csv", index_col="symbol")
    print(gaps(closes, adrs).to_string(index=False))
