"""Tomorrow's ES position from a GARCH(1,1) volatility forecast."""
import numpy as np
import pandas as pd
from arch import arch_model

TARGET_VOL = 0.15
MAX_LEVERAGE = 4.0
ES_MULTIPLIER = 50


def fit(returns: pd.Series):
    """GARCH(1,1) on daily returns (decimal, e.g. 0.004 for 0.4%)."""
    model = arch_model(returns.tail(2000), vol="GARCH", p=1, q=1, mean="Constant")
    return model.fit(disp="off")


def forecast_vol(result) -> float:
    """Annualised volatility for tomorrow."""
    next_day = result.forecast(horizon=1).variance.iloc[-1, 0]
    return float(next_day * np.sqrt(252))


def long_run_vol(result) -> float:
    """Annualised unconditional volatility the model reverts to."""
    p = result.params
    daily_var = p["omega"] / (1 - p["alpha[1]"] - p["beta[1]"])
    return float(np.sqrt(daily_var * 252))


def contracts(equity: float, es_price: float, vol: float) -> int:
    leverage = min(TARGET_VOL / vol, MAX_LEVERAGE)
    return int(equity * leverage / (es_price * ES_MULTIPLIER))


def main() -> None:
    returns = pd.read_csv("data/es_daily.csv", index_col=0, parse_dates=True)["ret"]
    result = fit(returns)
    vol = forecast_vol(result)
    print("forecast vol", round(vol, 4), "long-run vol", round(long_run_vol(result), 4))
    print("contracts", contracts(250_000, 6020.0, vol))


if __name__ == "__main__":
    main()
