"""Small numeric helpers shared by the calculation modules."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from questionme.calc._framework import CalcError

#: Below this many observations, estimates of a mean or rate are flagged as unreliable.
SMALL_SAMPLE = 30
#: Below this many, tail and higher-moment estimates are flagged as unreliable.
SMALL_SAMPLE_TAILS = 250

FloatArray = NDArray[np.float64]


def arr(values: Sequence[float], what: str = "values", min_n: int = 1) -> FloatArray:
    a = np.asarray(values, dtype=float)
    if a.ndim != 1:
        raise CalcError(f"{what} must be a flat list of numbers")
    if a.size < min_n:
        raise CalcError(f"{what} needs at least {min_n} observations, got {a.size}")
    return a


def matrix(rows: Sequence[Sequence[float]], what: str = "matrix") -> FloatArray:
    try:
        m = np.asarray(rows, dtype=float)
    except ValueError as exc:
        raise CalcError(f"{what} rows must all have the same length") from exc
    if m.ndim != 2 or m.shape[0] == 0 or m.shape[1] == 0:
        raise CalcError(f"{what} must be a non-empty list of rows")
    return m


def square(rows: Sequence[Sequence[float]], what: str = "matrix") -> FloatArray:
    m = matrix(rows, what)
    if m.shape[0] != m.shape[1]:
        raise CalcError(f"{what} must be square, got {m.shape[0]}x{m.shape[1]}")
    return m


def small_sample_warning(n: int, threshold: int = SMALL_SAMPLE, what: str = "observations"):
    if n < threshold:
        return [
            f"Only {n} {what}: estimates are unreliable below about {threshold}; "
            "treat intervals and p-values as rough."
        ]
    return []


def rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)
