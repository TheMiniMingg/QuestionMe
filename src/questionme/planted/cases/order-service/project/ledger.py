"""Cash and positions as the gateway sees them."""


class MismatchError(Exception):
    pass


class Ledger:
    def __init__(self, cash: float) -> None:
        self.cash = cash
        self.positions: dict[str, int] = {}

    def apply_fill(self, symbol: str, qty: int, price: float, fee: float) -> None:
        """qty > 0 for buys, < 0 for sells."""
        self.cash -= qty * price + fee
        self.positions[symbol] = self.positions.get(symbol, 0) + qty

    def reconcile(self, broker_cash: float) -> None:
        if self.cash != broker_cash:
            raise MismatchError(f"ledger {self.cash} vs broker {broker_cash}")
