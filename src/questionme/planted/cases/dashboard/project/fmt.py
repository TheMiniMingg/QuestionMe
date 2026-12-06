"""Formatting helpers shared by every panel."""


def pct_change(last: float, prev_close: float) -> float:
    return (last / prev_close - 1.0) * 100.0


def change_cell(last: float, prev_close: float) -> dict:
    chg = pct_change(last, prev_close)
    return {"text": f"{abs(chg):.2f}%", "cls": "up" if chg >= 0 else "down"}


def money(x: float) -> str:
    return f"{x:,.2f}"
