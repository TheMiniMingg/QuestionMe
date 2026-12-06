"""December: dividend capture on ZZDV in the swing account."""

from .settings import CONFIG

C = CONFIG["capture"]


def expected_after_tax():
    dividend = C["dividend"] * C["shares"]
    # Price assumed flat from buy to sell; the dividend is the return.
    return dividend * (1 - CONFIG["tax"]["qualified"])


if __name__ == "__main__":
    print(f"{C['symbol']}: buy {C['buy_date']}, ex {C['ex_date']}, sell {C['sell_date']}:"
          f" ${expected_after_tax():,.2f} after tax")
