"""Significance of the forward return after an entry signal."""
import numpy as np
import pandas as pd


def forward_tstat(close: pd.Series, pos: pd.Series, horizon: int = 10) -> float:
    """t-statistic of the mean `horizon`-day forward return on every day in a position."""
    fwd = close.shift(-horizon) / close - 1
    sample = fwd[pos > 0].dropna()
    return float(sample.mean() / (sample.std() / np.sqrt(len(sample))))
