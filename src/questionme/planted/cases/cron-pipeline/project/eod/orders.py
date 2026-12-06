"""Send market-on-close orders that move the account to the target weights."""

import argparse

import pandas as pd

from . import broker


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", required=True)
    args = ap.parse_args()

    targets = pd.read_csv(args.targets).set_index("symbol")["weight"]
    held = broker.positions()
    equity = broker.equity()

    for symbol in sorted(set(targets.index) | set(held)):
        want = int(targets.get(symbol, 0.0) * equity / broker.last_price(symbol))
        delta = want - int(held.get(symbol, 0))
        if delta != 0:
            broker.submit(symbol, delta, order_type="market", time_in_force="cls")
            print(f"{symbol}: {delta:+d}")


if __name__ == "__main__":
    main()
