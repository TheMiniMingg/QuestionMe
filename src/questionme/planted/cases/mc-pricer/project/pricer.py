"""Monte Carlo value of the note's knock-in put, and the coupon that pays for it."""
from multiprocessing import Pool

import numpy as np

SPOT = 84.20
VOL = 0.31          # one-year at-the-money implied volatility
RATE = 0.041
KNOCK_IN = 0.70
DAYS = 252
WORKERS = 8
PATHS_PER_WORKER = 2_000
SEED = 42


def worker(_: int) -> np.ndarray:
    """Discounted put payoff per path, checking the barrier at each daily close."""
    rng = np.random.default_rng(SEED)
    dt = 1 / DAYS
    z = rng.standard_normal((PATHS_PER_WORKER, DAYS))
    log_paths = np.cumsum((RATE - 0.5 * VOL**2) * dt + VOL * np.sqrt(dt) * z, axis=1)
    paths = SPOT * np.exp(log_paths)
    knocked = (paths <= KNOCK_IN * SPOT).any(axis=1)
    final = paths[:, -1]
    loss = np.where(knocked & (final < SPOT), 1 - final / SPOT, 0.0)
    return np.exp(-RATE) * loss


def main() -> None:
    with Pool(WORKERS) as pool:
        payoffs = np.concatenate(pool.map(worker, range(WORKERS)))
    value = payoffs.mean()
    stderr = payoffs.std() / np.sqrt(len(payoffs))
    # Coupon that pays for the put on top of the risk-free rate.
    fair = RATE + value
    print(f"paths {len(payoffs)}  put value {value:.4f}  fair coupon {fair:.3%} +/- {stderr:.2%}")


if __name__ == "__main__":
    main()
