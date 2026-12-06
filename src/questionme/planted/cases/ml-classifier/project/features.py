"""Daily features from QQQ prices."""
import pandas as pd


def build_features(prices: pd.DataFrame) -> pd.DataFrame:
    close = prices["close"]
    ret = close.pct_change()
    out = pd.DataFrame(index=prices.index)
    out["ret_5d"] = close.pct_change(5)
    out["ret_20d"] = close.pct_change(20)
    out["vol_20d"] = ret.rolling(20).std()
    out["vol_ratio"] = ret.rolling(5).std() / ret.rolling(60).std()
    out["dist_ma50"] = close / close.rolling(50).mean() - 1
    out["volume_z"] = (prices["volume"] - prices["volume"].rolling(60).mean()) / prices[
        "volume"
    ].rolling(60).std()
    return out
