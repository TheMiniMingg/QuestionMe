"""Implied volatility surface and rich/cheap screen."""
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

RATE = 0.0
DIVIDEND = 0.0
GRID = np.linspace(0.5, 1.5, 41)  # strike / spot


def bs(kind, s, k, t, vol):
    d1 = (np.log(s / k) + (RATE - DIVIDEND + 0.5 * vol**2) * t) / (vol * np.sqrt(t))
    d2 = d1 - vol * np.sqrt(t)
    if kind == "call":
        return s * np.exp(-DIVIDEND * t) * norm.cdf(d1) - k * np.exp(-RATE * t) * norm.cdf(d2)
    return k * np.exp(-RATE * t) * norm.cdf(-d2) - s * np.exp(-DIVIDEND * t) * norm.cdf(-d1)


def implied_vol(kind, price, s, k, t):
    return brentq(lambda v: bs(kind, s, k, t, v) - price, 1e-4, 5.0)


def build(quotes: pd.DataFrame, spot: float, t: float) -> pd.DataFrame:
    quotes = quotes.copy()
    quotes["iv"] = [implied_vol(q.type, q["last"], spot, q.strike, t) for _, q in quotes.iterrows()]
    quotes["m"] = quotes["strike"] / spot
    coeffs = np.polyfit(quotes["m"], quotes["iv"], 2)
    surface = pd.DataFrame({"m": GRID, "iv": np.polyval(coeffs, GRID)})
    quotes["fitted"] = np.polyval(coeffs, quotes["m"])
    quotes["rich_cheap"] = quotes["iv"] - quotes["fitted"]
    return quotes, surface


if __name__ == "__main__":
    q = pd.read_csv("data/quotes_2026-11-13.csv")
    quotes, surface = build(q, spot=148.20, t=35 / 365)
    surface.to_csv("surface_ZZAP.csv", index=False)
    print(quotes.sort_values("rich_cheap")[["type", "strike", "iv", "rich_cheap"]])
