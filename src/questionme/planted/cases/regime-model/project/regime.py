"""Fit the two-state regime model and backtest the switch."""
import pandas as pd
from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression


def fit(weekly: pd.Series):
    model = MarkovRegression(weekly, k_regimes=2, trend="c", switching_variance=True)
    return model.fit(search_reps=20)


def turbulent_probability(result) -> pd.Series:
    """Probability of the high-variance regime for every week."""
    probs = result.smoothed_marginal_probabilities
    high = int(result.params.filter(like="sigma2").values.argmax())
    return probs[high]


def backtest(weekly: pd.Series, tbill_weekly: pd.Series, result) -> pd.Series:
    """In equities when the turbulent probability is below 0.5, else T-bills.
    The position for each week is set from the previous week's probability."""
    p = turbulent_probability(result).shift(1)
    in_equities = p < 0.5
    return weekly.where(in_equities, tbill_weekly)


def main() -> None:
    data = pd.read_csv("data/weekly.csv", index_col=0, parse_dates=True)
    weekly = data["spx_ret"].loc["2000-01":"2025-12"]
    result = fit(weekly)
    strategy = backtest(weekly, data["tbill_ret"], result)
    yearly = (1 + strategy).groupby(strategy.index.year).prod() - 1
    yearly.to_csv("results/yearly_strategy.csv")


if __name__ == "__main__":
    main()
