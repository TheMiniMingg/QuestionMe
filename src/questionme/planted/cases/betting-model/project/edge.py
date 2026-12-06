"""Flag sides where the model beats the market's fair probability."""

from odds import american_to_decimal, implied

EDGE_MIN = 0.02


def fair_probs(odds_a: int, odds_b: int) -> tuple[float, float]:
    """Remove the margin proportionally so the two sides sum to 1."""
    pa = implied(american_to_decimal(odds_a))
    pb = implied(american_to_decimal(odds_b))
    total = pa + pb
    return pa / total, pb / total


def flag_side(model_p: float, odds_side: int, odds_other: int) -> dict | None:
    fair, _ = fair_probs(odds_side, odds_other)
    edge = model_p - fair
    if edge >= EDGE_MIN:
        return {"model_p": model_p, "fair_p": round(fair, 4), "edge": round(edge, 4), "odds": odds_side}
    return None
