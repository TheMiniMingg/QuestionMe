"""Currency carry basket: long the three highest-yielding currencies, short the three lowest."""

import pandas as pd

N_LEGS = 3
COST_BP = {"AUD": 3, "NZD": 3, "JPY": 3, "CHF": 3, "MXN": 10, "CNH": 10}
PAIR = {"AUD": "AUDUSD", "NZD": "NZDUSD", "MXN": "USDMXN", "JPY": "USDJPY", "CHF": "USDCHF", "CNH": "USDCNY"}


def weights(rates: pd.Series) -> pd.Series:
    foreign = rates.drop("USD").sort_values()
    w = pd.Series(0.0, index=foreign.index)
    w[foreign.index[-N_LEGS:]] = 1.0 / N_LEGS
    w[foreign.index[:N_LEGS]] = -1.0 / N_LEGS
    return w


def expected_carry(rates: pd.Series) -> float:
    """Expected annual return: the interest earned on the longs minus that paid on the shorts."""
    w = weights(rates)
    return float((w * rates.drop("USD")).sum())


def monthly_returns(spot: pd.DataFrame, rates: pd.Series) -> pd.Series:
    w = weights(rates)
    fx = spot.pct_change().dropna()                     # currency moves against the dollar
    legs = pd.DataFrame({ccy: fx[PAIR[ccy]] for ccy in w.index})
    carry = (w * rates.drop("USD")).sum() / 12
    cost = sum(abs(w[c]) * COST_BP[c] for c in w.index) / 10_000
    return (legs * w).sum(axis=1) + carry - cost


if __name__ == "__main__":
    rates = pd.read_csv("data/rates_3m.csv", index_col="currency")["rate_3m"]
    spot = pd.read_csv("data/spot_month_end.csv", index_col="date", parse_dates=True)
    print(weights(rates))
    print(f"expected carry {expected_carry(rates):.1%} a year")
    r = monthly_returns(spot, rates)
    print(f"last 12 months {(1 + r).prod() - 1:+.1%}, worst month {r.min():+.1%}")
