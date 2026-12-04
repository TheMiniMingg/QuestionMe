# Linear algebra

Paraphrased notes. Each bullet cites its source.

- Linear systems should be solved by factorisation (LU, Cholesky, QR) rather than by forming the inverse explicitly; an explicit inverse costs more and is usually less accurate. [@golub-van-loan-2013] [@higham-2002-accuracy]
- The condition number, the ratio of the largest to the smallest singular value, bounds how much a relative error in the inputs can be amplified in the solution; a condition number near 10^k can cost about k digits of accuracy. [@trefethen-bau-1997] [@higham-2002-accuracy]
- Symmetric matrices have real eigenvalues and orthogonal eigenvectors; a covariance matrix is positive semi-definite, meaning every portfolio variance w'Σw is non-negative, which is the same as every eigenvalue being non-negative. [@golub-van-loan-2013] [@trefethen-bau-1997]
- Every matrix has a singular value decomposition A = UΣV'; truncating it gives the best low-rank approximation, and small singular values reveal columns that are nearly dependent. [@trefethen-bau-1997] [@golub-van-loan-2013]
- Cholesky factorisation Σ = LL' exists for symmetric positive-definite matrices and is the standard way to turn independent normal draws into correlated ones; it fails on a matrix that is not positive definite. [@golub-van-loan-2013] [@glasserman-2003]
- Correlation matrices assembled pairwise, from different windows, or with hand-edited entries can fail to be positive semi-definite; a nearby valid correlation matrix can be computed, for example the nearest one in a weighted Frobenius norm by alternating projections, or by an angle (hypersphere) parametrisation that keeps unit diagonals. [@higham-2002-nearest-correlation] [@rebonato-jaeckel-2000]
- A sample covariance matrix from T observations has rank at most T−1, so it is singular when there are at least as many assets as observations; even with somewhat more observations its smallest eigenvalues are biased low and its inverse is unreliable. [@golub-van-loan-2013] [@ledoit-wolf-2004]
- Shrinking the sample covariance towards a structured target (such as constant correlation) with an estimated optimal intensity reduces estimation error and improves conditioning. [@ledoit-wolf-2004] [@schafer-strimmer-2005]
