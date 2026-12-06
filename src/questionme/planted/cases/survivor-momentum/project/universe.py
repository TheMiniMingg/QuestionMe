"""Which stocks the strategy can hold."""
import pandas as pd

UNIVERSE_FILE = "data/universe.csv"


def load_universe() -> list[str]:
    """Symbols of the large-cap index, as listed on the index provider's site."""
    table = pd.read_csv(UNIVERSE_FILE)
    return sorted(table["symbol"].unique())
