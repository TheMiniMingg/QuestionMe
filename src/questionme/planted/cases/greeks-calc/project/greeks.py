"""Black-Scholes prices and Greeks for the book."""
from datetime import date

import numpy as np
import pandas as pd
from scipy.stats import norm

RATE = 0.041
TODAY = date(2026, 11, 18)


def year_fraction(expiry: str) -> float:
    """Time to expiry in years."""
    days = (date.fromisoformat(expiry) - TODAY).days
    return days / 252


def bs_price(kind: str, s: float, k: float, t: float, vol: float, q: float) -> float:
    d1 = (np.log(s / k) + (RATE - q + 0.5 * vol**2) * t) / (vol * np.sqrt(t))
    d2 = d1 - vol * np.sqrt(t)
    if kind == "call":
        return s * np.exp(-q * t) * norm.cdf(d1) - k * np.exp(-RATE * t) * norm.cdf(d2)
    return k * np.exp(-RATE * t) * norm.cdf(-d2) - s * np.exp(-q * t) * norm.cdf(-d1)


def greeks(row: pd.Series) -> dict:
    t = year_fraction(row.expiry)
    price = bs_price(row.type, row.spot, row.strike, t, row.implied_vol, row.dividend_yield)
    bump = 0.05 * row.spot
    up = bs_price(row.type, row.spot + bump, row.strike, t, row.implied_vol, row.dividend_yield)
    down = bs_price(row.type, row.spot - bump, row.strike, t, row.implied_vol, row.dividend_yield)
    delta = (up - down) / (2 * bump)
    gamma = (up - 2 * price + down) / bump**2
    later = bs_price(row.type, row.spot, row.strike, t - 1 / 252, row.implied_vol,
                     row.dividend_yield)
    theta_per_day = later - price
    mult = 100 * row.quantity
    return {"price": price, "delta": delta * mult, "gamma": gamma * mult,
            "theta_per_day": theta_per_day * mult}


if __name__ == "__main__":
    book = pd.read_csv("book.csv")
    out = pd.DataFrame([greeks(r) for _, r in book.iterrows()])
    pd.concat([book, out], axis=1).to_csv("greeks.csv", index=False)
