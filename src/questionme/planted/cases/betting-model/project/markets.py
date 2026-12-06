"""Flag prediction-market contracts priced below the model's probability."""

EDGE_MIN = 0.02


def flag_contract(model_p: float, price: float, resolves: str) -> dict | None:
    edge = model_p - price
    if edge >= EDGE_MIN:
        return {"model_p": model_p, "price": price, "edge": round(edge, 4), "resolves": resolves}
    return None
