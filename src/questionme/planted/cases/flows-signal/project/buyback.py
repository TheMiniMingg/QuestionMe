"""Signal 3: overweight names with a large new repurchase authorisation."""

import csv

THRESHOLD = 0.10  # authorisation as a share of market value
OVERWEIGHT = 0.03  # added weight per name, for one quarter


def candidates(path="data/buybacks.csv"):
    out = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            share = float(r["authorised_usd_m"]) / float(r["market_cap_usd_m"])
            if share > THRESHOLD:
                # The company will be buying this much of its own stock: demand that
                # soaks up supply over the next quarter.
                out.append((r["symbol"], round(share, 3)))
    return out


if __name__ == "__main__":
    for symbol, share in candidates():
        print(symbol, f"{share:.1%}")
