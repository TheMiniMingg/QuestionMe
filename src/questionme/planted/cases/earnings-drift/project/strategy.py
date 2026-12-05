"""Earnings surprise strategy: signal, entries and backtest."""
import pandas as pd

HOLD_DAYS = 60
SUE_ENTRY = 2.0
COST_BPS = 2  # per side


def sue(fund: pd.DataFrame) -> pd.DataFrame:
    """Standardised unexpected earnings per symbol and quarter."""
    fund = fund.sort_values(["symbol", "period_end"]).copy()
    change = fund.groupby("symbol")["eps_diluted"].diff(4)
    scale = change.groupby(fund["symbol"]).transform(lambda s: s.shift(1).rolling(8).std())
    fund["sue"] = change / scale
    return fund


def entries(fund: pd.DataFrame, calendar: pd.DataFrame) -> pd.DataFrame:
    """One entry per strong surprise, at the close of the report date."""
    signals = sue(fund).merge(calendar, on=["symbol", "fiscal_quarter"])
    picks = signals[signals["sue"] >= SUE_ENTRY].copy()
    picks["entry_date"] = pd.to_datetime(picks["report_date"])
    picks["entry_at"] = "close"
    return picks[["symbol", "fiscal_quarter", "entry_date", "entry_at", "sue"]]


def backtest(picks: pd.DataFrame, closes: pd.DataFrame) -> pd.Series:
    """Return of each trade: enter at the entry date's close, exit HOLD_DAYS later."""
    out = {}
    for row in picks.itertuples():
        series = closes[row.symbol].loc[row.entry_date:]
        if len(series) <= HOLD_DAYS:
            continue
        gross = series.iloc[HOLD_DAYS] / series.iloc[0] - 1
        out[(row.symbol, row.fiscal_quarter)] = gross - 2 * COST_BPS / 10_000
    return pd.Series(out, name="trade_return")
