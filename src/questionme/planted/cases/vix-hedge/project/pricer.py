"""Fair value of VIX calls."""
import numpy as np
from scipy.stats import norm


def call_value(underlying: float, strike: float, t: float, vol: float, r: float = 0.041) -> float:
    d1 = (np.log(underlying / strike) + (r + 0.5 * vol**2) * t) / (vol * np.sqrt(t))
    d2 = d1 - vol * np.sqrt(t)
    return underlying * norm.cdf(d1) - strike * np.exp(-r * t) * norm.cdf(d2)


if __name__ == "__main__":
    vix_index = 16.2
    t = 27 / 365  # to Wednesday 2026-12-16
    print(round(call_value(vix_index, 25.0, t, vol=1.05), 2))
