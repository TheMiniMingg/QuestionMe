"""Monthly sizing for the four-asset risk-parity mix."""

import numpy as np
import pandas as pd

TARGET_VOL = 0.12
LOOKBACK = 60
LEGS = ["stocks", "treasuries", "gold", "commodities"]


def inverse_vol_weights(vols: pd.Series) -> pd.Series:
    inv = 1.0 / vols
    return inv / inv.sum()


def portfolio_vol(weights: pd.Series, vols: pd.Series, corr: pd.DataFrame) -> float:
    cov = np.outer(vols, vols) * corr.loc[LEGS, LEGS].to_numpy()
    w = weights[LEGS].to_numpy()
    return float(np.sqrt(w @ cov @ w))


def size(returns: pd.DataFrame, corr: pd.DataFrame, capital: float) -> pd.Series:
    vols = returns[LEGS].tail(LOOKBACK).std() * np.sqrt(252)
    weights = inverse_vol_weights(vols)
    scale = TARGET_VOL / portfolio_vol(weights, vols, corr)
    return weights * scale * capital


if __name__ == "__main__":
    rets = pd.read_csv("daily_returns.csv", index_col=0, parse_dates=True)
    corr = pd.read_csv("correlations.csv", index_col=0)
    print(size(rets, corr, capital=1_200_000).round(0))
