"""Quality screen: rank companies on adjusted margin, earnings growth and return on equity."""

import pandas as pd

TOP_N = 3


def adjusted_operating_income(row: pd.Series) -> float:
    """Operating income before stock-based compensation, which is a non-cash expense."""
    return row["op_income"] + row["sbc"]


def features(df: pd.DataFrame) -> pd.DataFrame:
    cur = df[df["fiscal_year"] == 2025].set_index("symbol")
    prev = df[df["fiscal_year"] == 2024].set_index("symbol")
    out = pd.DataFrame(index=cur.index)
    out["adj_margin"] = cur.apply(adjusted_operating_income, axis=1) / cur["revenue"]
    out["earnings_growth"] = cur["net_income"] / prev["net_income"] - 1
    out["roe"] = cur["net_income"] / ((cur["equity"] + prev["equity"]) / 2)
    return out


def score(feat: pd.DataFrame) -> pd.Series:
    z = (feat - feat.mean()) / feat.std()
    return z.mean(axis=1).sort_values(ascending=False)


if __name__ == "__main__":
    df = pd.read_csv("data/fundamentals.csv")
    feat = features(df)
    ranked = score(feat)
    print(feat.loc[ranked.index].round(3).assign(score=ranked.round(2)).to_string())
    print("buy list:", ", ".join(ranked.index[:TOP_N]))
