"""Target weights for the next rebalance."""

import buyback
import follow
import sentiment

NEXT_REBALANCE = "2026-12-31"


def target_weights():
    weights = {}
    adds = follow.load_adds()
    names = follow.top_adds(adds, follow.latest_period(adds))
    for symbol in names:
        weights[symbol] = 1.0 / len(names)
    for symbol, _share in buyback.candidates():
        weights[symbol] = weights.get(symbol, 0.0) + buyback.OVERWEIGHT
    total = sum(weights.values())
    weights = {s: w / total for s, w in weights.items()}
    if sentiment.active(sentiment.load_survey()):
        weights = {s: w * (1 - sentiment.EXPOSURE) for s, w in weights.items()}
        weights["BENCHMARK"] = sentiment.EXPOSURE
    return weights


if __name__ == "__main__":
    print("rebalance", NEXT_REBALANCE)
    for symbol, w in sorted(target_weights().items(), key=lambda kv: -kv[1]):
        print(f"{symbol:10s} {w:6.1%}")
