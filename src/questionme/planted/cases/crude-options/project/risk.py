"""Black-76 values and stress scenarios for crude options."""
import numpy as np
from scipy.stats import norm

SHOCKS = [-0.5, -0.3, -0.1, 0.1, 0.3]  # moves in the futures price


def black76(kind: str, f: float, k: float, t: float, vol: float, r: float = 0.041) -> float:
    if f <= 0 or k <= 0:
        raise ValueError("forward and strike must be positive")
    d1 = (np.log(f / k) + 0.5 * vol**2 * t) / (vol * np.sqrt(t))
    d2 = d1 - vol * np.sqrt(t)
    df = np.exp(-r * t)
    if kind == "call":
        return df * (f * norm.cdf(d1) - k * norm.cdf(d2))
    return df * (k * norm.cdf(-d2) - f * norm.cdf(-d1))


def stress(position, f: float, t: float, vol: float) -> dict:
    """Value of the position under each shock, futures price moving by a percentage."""
    out = {}
    for shock in SHOCKS:
        shocked = f * (1 + shock)
        out[shock] = sum(q * black76(kind, shocked, k, t, vol) * 1000 for kind, k, q in position)
    return out


if __name__ == "__main__":
    # Short 10 puts at 50, long 10 puts at 40, on CLF27.
    book = [("put", 50.0, -10), ("put", 40.0, 10)]
    print(stress(book, f=62.10, t=0.08, vol=0.38))
