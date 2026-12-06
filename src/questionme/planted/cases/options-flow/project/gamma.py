"""Dealer gamma by strike."""
import numpy as np
import pandas as pd
from scipy.stats import norm


def bs_gamma(s, k, t, vol):
    d1 = (np.log(s / k) + 0.5 * vol**2 * t) / (vol * np.sqrt(t))
    return norm.pdf(d1) / (s * vol * np.sqrt(t))


def dealer_gamma(chain: pd.DataFrame, spot: float) -> pd.Series:
    """Dealers are long the calls customers sell them and short the puts customers
    buy from them, so dealer gamma = call OI gamma - put OI gamma."""
    g = bs_gamma(spot, chain["strike"], chain["t"], chain["iv"]) * chain["open_interest"] * 100
    sign = np.where(chain["type"] == "call", 1.0, -1.0)
    return (g * sign * spot).groupby(chain["strike"]).sum()
