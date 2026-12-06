"""Train and cross-validate the drawdown classifier."""
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import KFold

from features import build_features

HORIZON = 10
DROP = 0.05


def labels(close: pd.Series) -> pd.Series:
    """1 when the lowest close of the next HORIZON days is more than DROP below today."""
    future_min = close[::-1].rolling(HORIZON, min_periods=HORIZON).min()[::-1].shift(-1)
    return (future_min / close - 1 < -DROP).astype(int)


def main() -> None:
    prices = pd.read_csv("data/qqq.csv", index_col=0, parse_dates=True)
    X = build_features(prices)
    y = labels(prices["close"]).reindex(X.index)
    keep = y.notna() & X.notna().all(axis=1)
    X, y = X[keep], y[keep]

    scores = []
    for train_idx, test_idx in KFold(n_splits=5, shuffle=True, random_state=7).split(X):
        model = GradientBoostingClassifier(n_estimators=300, max_depth=3)
        model.fit(X.iloc[train_idx], y.iloc[train_idx])
        scores.append(accuracy_score(y.iloc[test_idx], model.predict(X.iloc[test_idx])))

    with open("results/cv.json", "w") as fh:
        json.dump({"accuracy": float(np.mean(scores)), "folds": scores,
                   "positive_rate": float(y.mean())}, fh, indent=2)


if __name__ == "__main__":
    main()
