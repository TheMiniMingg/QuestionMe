"""Price same-game parlays from single-leg probabilities."""

import math

from odds import american_to_decimal, implied


def parlay_prob(leg_probs: list[float]) -> float:
    return math.prod(leg_probs)


def flag_parlay(leg_probs: list[float], offered_american: int) -> dict | None:
    p = parlay_prob(leg_probs)
    book_p = implied(american_to_decimal(offered_american))
    if p - book_p >= 0.02:
        return {"model_p": round(p, 4), "book_p": round(book_p, 4), "edge": round(p - book_p, 4)}
    return None
