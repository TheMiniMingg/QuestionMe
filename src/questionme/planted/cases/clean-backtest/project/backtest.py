"""Monthly rebalanced top-decile momentum against the equal-weight universe."""

from momentum import momentum

import universe
from prices import Prices

COST_PER_SIDE = 0.0010  # 10 bp, from data/fills_2025.csv
# When a name delists for performance reasons and no delisting return is recorded, use
# -30%, the average found for such delistings, rather than dropping the month.
MISSING_PERFORMANCE_DELIST_RETURN = -0.30


def month_return(px, symbol, start, end):
    r = px.total_return(symbol, start, end)
    if r is None and px.delisted_for_performance(symbol, start, end):
        return MISSING_PERFORMANCE_DELIST_RETURN
    return r


def run(start_year, end_month):
    px = Prices()
    records = universe.load()
    rows = []
    for t, (signal_day, trade_day, next_trade_day) in enumerate(px.rebalance_days(start_year, end_month)):
        names = universe.members(records, signal_day)
        scores = {s: momentum(px.month_end_series(s, signal_day), -1) for s in names}
        ranked = sorted((s for s, v in scores.items() if v is not None), key=scores.get, reverse=True)
        top = ranked[: max(1, len(ranked) // 10)]
        # Signal from the month-end close; trades at trade_day's open (the next session).
        port = [month_return(px, s, trade_day, next_trade_day) for s in top]
        bench = [month_return(px, s, trade_day, next_trade_day) for s in names]
        turnover = px.turnover(top, t)
        rows.append((trade_day, mean(port) - 2 * COST_PER_SIDE * turnover, mean(bench) - 2 * COST_PER_SIDE * px.bench_turnover(names, t)))
    return rows


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else 0.0
