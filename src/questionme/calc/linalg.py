# pyright: reportArgumentType=false, reportAttributeAccessIssue=false
"""Linear algebra for covariance matrices, factor models and portfolio math.

References: Higham (2002), "Computing the nearest correlation matrix"; Golub and Van Loan,
*Matrix Computations*.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from pydantic import Field

from questionme.calc._framework import CalcError, CalcInput, CalcOutput, calc
from questionme.calc._util import FloatArray, matrix, square

Matrix = list[list[float]]


def _sym_check(m: FloatArray, tol: float) -> float:
    return float(np.max(np.abs(m - m.T))) if m.size else 0.0


class MatrixInput(CalcInput):
    matrix: Matrix = Field(min_length=1, max_length=2000)
    tolerance: float = Field(default=1e-10, gt=0, le=1e-2)


class PSDOutput(CalcOutput):
    size: int
    symmetric: bool
    max_asymmetry: float
    eigenvalues: list[float]
    """Ascending."""
    min_eigenvalue: float
    positive_semidefinite: bool
    positive_definite: bool
    condition_number: float | None
    """Largest over smallest eigenvalue magnitude; None if singular."""
    rank: int
    is_correlation_matrix: bool
    """Unit diagonal and entries in [-1, 1]."""


@calc("linalg.psd_check")
def psd_check(inputs: MatrixInput) -> PSDOutput:
    """Is a covariance or correlation matrix symmetric and positive semi-definite?

    A matrix that is not PSD allows negative portfolio variance, and Cholesky and many
    optimisers fail or return nonsense on it.
    """
    m = square(inputs.matrix)
    tol = inputs.tolerance
    asym = _sym_check(m, tol)
    sym = asym <= tol * max(1.0, float(np.max(np.abs(m))))
    ev = np.linalg.eigvalsh((m + m.T) / 2)
    scale = max(1.0, float(np.max(np.abs(ev))))
    psd = bool(ev[0] >= -tol * scale)
    pd = bool(ev[0] > tol * scale)
    abs_ev = np.abs(ev)
    cond = float(abs_ev.max() / abs_ev.min()) if abs_ev.min() > 0 else None
    rank = int((abs_ev > tol * scale).sum())
    is_corr = bool(np.allclose(np.diag(m), 1.0, atol=1e-8) and np.all(np.abs(m) <= 1 + 1e-12))
    warnings = []
    if not sym:
        warnings.append("Matrix is not symmetric; eigenvalues were taken of its symmetric part.")
    if not psd:
        warnings.append(
            "Negative eigenvalue: some portfolio would have negative variance. "
            "Typical causes: correlations estimated on different date ranges, or "
            "hand-edited entries."
        )
    if cond is not None and cond > 1e8:
        warnings.append("Condition number above 1e8: inverses and optimiser weights are unstable.")
    return PSDOutput(
        size=m.shape[0],
        symmetric=sym,
        max_asymmetry=asym,
        eigenvalues=[float(v) for v in ev],
        min_eigenvalue=float(ev[0]),
        positive_semidefinite=psd,
        positive_definite=pd,
        condition_number=cond,
        rank=rank,
        is_correlation_matrix=is_corr,
        warnings=warnings,
    )


class NearestCorrInput(CalcInput):
    matrix: Matrix = Field(min_length=2, max_length=2000)
    max_iterations: int = Field(default=500, ge=10, le=10_000)
    tolerance: float = Field(default=1e-9, gt=0, le=1e-3)


class NearestCorrOutput(CalcOutput):
    matrix: Matrix
    frobenius_change: float
    max_entry_change: float
    iterations: int
    converged: bool
    min_eigenvalue_after: float


@calc("linalg.nearest_correlation")
def nearest_correlation(inputs: NearestCorrInput) -> NearestCorrOutput:
    """The nearest valid correlation matrix (Higham's alternating projections)."""
    a = square(inputs.matrix)
    a = (a + a.T) / 2
    y = a.copy()
    ds = np.zeros_like(a)
    converged = False
    it = 0
    for it in range(1, inputs.max_iterations + 1):  # noqa: B007
        r = y - ds
        w, v = np.linalg.eigh(r)
        x = (v * np.maximum(w, 0)) @ v.T
        ds = x - r
        y_new = x.copy()
        np.fill_diagonal(y_new, 1.0)
        if np.linalg.norm(y_new - y, "fro") / max(np.linalg.norm(y, "fro"), 1.0) < inputs.tolerance:
            y = y_new
            converged = True
            break
        y = y_new
    y = (y + y.T) / 2
    return NearestCorrOutput(
        matrix=y.tolist(),
        frobenius_change=float(np.linalg.norm(y - a, "fro")),
        max_entry_change=float(np.max(np.abs(y - a))),
        iterations=it,
        converged=converged,
        min_eigenvalue_after=float(np.linalg.eigvalsh(y)[0]),
        warnings=[] if converged else ["Did not converge; the result may be slightly off."],
    )


class CholeskyOutput(CalcOutput):
    succeeded: bool
    lower: Matrix | None
    """L with matrix = L L^T."""
    failed_at_pivot: int | None
    reconstruction_error: float | None


@calc("linalg.cholesky")
def cholesky(inputs: MatrixInput) -> CholeskyOutput:
    """Cholesky factor of a covariance matrix (used to simulate correlated returns)."""
    m = square(inputs.matrix)
    if _sym_check(m, inputs.tolerance) > inputs.tolerance * max(1.0, float(np.abs(m).max())):
        raise CalcError("Cholesky needs a symmetric matrix")
    try:
        lower = np.linalg.cholesky(m)
    except np.linalg.LinAlgError:
        # find the first failing leading minor for a useful message
        pivot = next(
            (k for k in range(1, m.shape[0] + 1) if np.linalg.eigvalsh(m[:k, :k])[0] <= 0),
            m.shape[0],
        )
        return CholeskyOutput(
            succeeded=False,
            lower=None,
            failed_at_pivot=pivot - 1,
            reconstruction_error=None,
            warnings=[
                "Not positive definite: see linalg.psd_check and linalg.nearest_correlation."
            ],
        )
    err = float(np.max(np.abs(lower @ lower.T - m)))
    return CholeskyOutput(
        succeeded=True, lower=lower.tolist(), failed_at_pivot=None, reconstruction_error=err
    )


class SVDInput(CalcInput):
    matrix: Matrix = Field(min_length=1, max_length=5000)
    tolerance: float = Field(default=1e-10, gt=0, le=1e-2)


class SVDOutput(CalcOutput):
    singular_values: list[float]
    rank: int
    condition_number: float | None
    explained_share: list[float]
    """Share of total squared singular values per component (variance explained)."""
    left_vectors: Matrix
    right_vectors: Matrix
    """Rows are the right singular vectors (V^T)."""


@calc("linalg.svd")
def svd(inputs: SVDInput) -> SVDOutput:
    """Singular value decomposition: rank, conditioning and how many components matter."""
    m = matrix(inputs.matrix)
    u, s, vt = np.linalg.svd(m, full_matrices=False)
    tol = inputs.tolerance * (s[0] if s.size else 1.0)
    rank = int((s > tol).sum())
    sq = s**2
    warnings = []
    cond = float(s[0] / s[-1]) if s[-1] > 0 else None
    if rank < min(m.shape):
        warnings.append(f"Rank {rank} below full rank {min(m.shape)}: columns are collinear.")
    return SVDOutput(
        singular_values=s.tolist(),
        rank=rank,
        condition_number=cond,
        explained_share=(sq / sq.sum()).tolist() if sq.sum() > 0 else [0.0] * s.size,
        left_vectors=u.tolist(),
        right_vectors=vt.tolist(),
        warnings=warnings,
    )


class EigenOutput(CalcOutput):
    eigenvalues: list[float]
    """Descending."""
    eigenvectors: Matrix
    """Columns match eigenvalues."""
    explained_share: list[float]
    min_eigenvalue: float
    """Smallest eigenvalue on the correlation scale (the matrix rescaled to unit diagonal);
    the raw value when a diagonal entry is not positive."""
    min_eigenvalue_raw: float
    condition_number: float | None
    """Largest over smallest eigenvalue; None when the smallest is zero or negative."""


@calc("linalg.eigen")
def eigen(inputs: MatrixInput) -> EigenOutput:
    """Eigenvalues and eigenvectors of a symmetric matrix (principal components of a covariance)."""
    m = square(inputs.matrix)
    if _sym_check(m, inputs.tolerance) > inputs.tolerance * max(1.0, float(np.abs(m).max())):
        raise CalcError("eigen expects a symmetric matrix")
    w, v = np.linalg.eigh(m)
    order = np.argsort(w)[::-1]
    w, v = w[order], v[:, order]
    total = float(np.abs(w).sum())
    diag = np.diag(m)
    corr_min = None
    if np.all(diag > 0):
        sd = np.sqrt(diag)
        corr_min = float(np.linalg.eigvalsh(m / np.outer(sd, sd))[0])
    lo = float(w[-1])
    warnings = []
    if lo < -inputs.tolerance:
        warnings.append(
            "A negative eigenvalue: the matrix is not a valid covariance or correlation; "
            "see linalg.nearest_correlation."
        )
    return EigenOutput(
        eigenvalues=w.tolist(),
        eigenvectors=v.tolist(),
        explained_share=(w / total).tolist() if total > 0 else [0.0] * w.size,
        min_eigenvalue=corr_min if corr_min is not None else lo,
        min_eigenvalue_raw=lo,
        condition_number=float(w[0] / lo) if lo > 0 else None,
        warnings=warnings,
    )


class SolveInput(CalcInput):
    matrix: Matrix = Field(min_length=1, max_length=2000)
    rhs: list[float] = Field(min_length=1, max_length=2000)
    method: Literal["exact", "least_squares"] = "exact"


class SolveOutput(CalcOutput):
    solution: list[float]
    residual_norm: float
    condition_number: float | None
    rank: int


@calc("linalg.solve")
def solve(inputs: SolveInput) -> SolveOutput:
    """Solve A x = b exactly, or in the least-squares sense, and report how stable the answer is."""
    a = matrix(inputs.matrix)
    b = np.asarray(inputs.rhs, float)
    if a.shape[0] != b.size:
        raise CalcError("rhs length must equal the number of rows")
    s = np.linalg.svd(a, compute_uv=False)
    cond = float(s[0] / s[-1]) if s[-1] > 0 else None
    rank = int((s > 1e-12 * s[0]).sum()) if s.size else 0
    if inputs.method == "exact":
        if a.shape[0] != a.shape[1]:
            raise CalcError("exact solve needs a square matrix; use least_squares")
        if rank < a.shape[0]:
            raise CalcError("matrix is singular; use least_squares")
        x = np.linalg.solve(a, b)
    else:
        x = np.linalg.lstsq(a, b, rcond=None)[0]
    warnings = []
    if cond is not None and cond > 1e10:
        warnings.append("Ill-conditioned: small input errors change the solution a lot.")
    return SolveOutput(
        solution=x.tolist(),
        residual_norm=float(np.linalg.norm(a @ x - b)),
        condition_number=cond,
        rank=rank,
        warnings=warnings,
    )


class CovarianceInput(CalcInput):
    returns: Matrix = Field(min_length=3, description="Rows are periods, columns are assets")
    shrinkage: Literal["none", "ledoit_wolf"] = "none"


class CovarianceOutput(CalcOutput):
    covariance: Matrix
    correlation: Matrix
    volatilities: list[float]
    shrinkage_intensity: float | None
    observations: int
    assets: int


def _ledoit_wolf(xc: FloatArray) -> tuple[FloatArray, float]:
    """Ledoit and Wolf (2004) shrinkage of demeaned returns towards a scaled identity."""
    t, n = xc.shape
    s_mle = xc.T @ xc / t
    mu = np.trace(s_mle) / n
    d2 = float(np.sum((s_mle - mu * np.eye(n)) ** 2))
    # sum_t ||x_t x_t' - S||^2 = sum_t (x_t . x_t)^2 - t ||S||^2
    b2 = (float(np.sum(np.einsum("ti,ti->t", xc, xc) ** 2)) - t * float(np.sum(s_mle**2))) / t**2
    b2 = min(b2, d2)
    delta = b2 / d2 if d2 > 0 else 0.0
    return delta * mu * np.eye(n) + (1 - delta) * s_mle, delta


@calc("linalg.covariance")
def covariance(inputs: CovarianceInput) -> CovarianceOutput:
    """Sample covariance and correlation of asset returns, optionally Ledoit-Wolf shrunk.

    With fewer periods than assets the sample covariance is singular; shrinkage fixes that.
    """
    x = matrix(inputs.returns, "returns")
    t, n = x.shape
    xc = x - x.mean(axis=0)
    s = xc.T @ xc / (t - 1)
    delta = None
    if inputs.shrinkage == "ledoit_wolf":
        # Ledoit and Wolf (2004) towards a scaled identity
        s, delta = _ledoit_wolf(xc)
    vol = np.sqrt(np.clip(np.diag(s), 0, None))
    with np.errstate(divide="ignore", invalid="ignore"):
        corr = s / np.outer(vol, vol)
    corr = np.where(np.isfinite(corr), corr, 0.0)
    warnings = []
    if t <= n and inputs.shrinkage == "none":
        warnings.append("Fewer periods than assets: the sample covariance is singular.")
    if t < 3 * n:
        warnings.append("Fewer than 3 periods per asset: estimates are noisy; consider shrinkage.")
    return CovarianceOutput(
        covariance=s.tolist(),
        correlation=corr.tolist(),
        volatilities=vol.tolist(),
        shrinkage_intensity=delta,
        observations=t,
        assets=n,
        warnings=warnings,
    )


class ShrinkageInput(CalcInput):
    returns: Matrix = Field(min_length=3, description="Rows are periods, columns are assets")


class ShrinkageOutput(CalcOutput):
    n_assets: int
    n_observations: int
    observations_per_asset: float
    condition_number: float | None
    """Of the sample covariance (None if singular)."""
    shrunk_condition_number: float
    shrinkage_intensity: float
    """Ledoit-Wolf weight on the scaled identity target (0 = sample, 1 = target)."""
    min_variance_weights_sample: list[float] | None
    min_variance_weights_shrunk: list[float]
    weight_change: float | None
    """Total absolute change in fully invested minimum-variance weights after shrinkage."""


def _minvar(cov: FloatArray) -> FloatArray:
    ones = np.ones(cov.shape[0])
    x = np.linalg.solve(cov, ones)
    return x / x.sum()


@calc("linalg.covariance_shrinkage")
def covariance_shrinkage(inputs: ShrinkageInput) -> ShrinkageOutput:
    """Whether a sample covariance can safely be inverted: condition number, Ledoit-Wolf
    shrinkage intensity, and how much minimum-variance weights move after shrinkage."""
    x = matrix(inputs.returns, "returns")
    t, n = x.shape
    if n < 2:
        raise CalcError("need at least two assets")
    xc = x - x.mean(axis=0)
    s = xc.T @ xc / (t - 1)
    shrunk, delta = _ledoit_wolf(xc)
    ev = np.linalg.eigvalsh(s)
    cond = float(ev[-1] / ev[0]) if ev[0] > 1e-14 * max(ev[-1], 1e-300) else None
    evs = np.linalg.eigvalsh(shrunk)
    w_s = None
    change = None
    if cond is not None:
        w_s = _minvar(s)
    w_h = _minvar(shrunk)
    if w_s is not None:
        change = float(np.abs(w_s - w_h).sum())
    warnings = []
    if t <= n:
        warnings.append("Fewer observations than assets: the sample covariance is singular.")
    elif cond is not None and cond > 1000:
        warnings.append(
            f"Condition number {cond:.3g}: inverting this matrix amplifies estimation noise."
        )
    return ShrinkageOutput(
        n_assets=n,
        n_observations=t,
        observations_per_asset=t / n,
        condition_number=cond,
        shrunk_condition_number=float(evs[-1] / evs[0]),
        shrinkage_intensity=delta,
        min_variance_weights_sample=w_s.tolist() if w_s is not None else None,
        min_variance_weights_shrunk=w_h.tolist(),
        weight_change=change,
        warnings=warnings,
    )
