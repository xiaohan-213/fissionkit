"""Model-selection recipes built on thinning and fission.

The data arguments of every recipe are positional; every option is
keyword-only (since 0.1.16), so that adding an option can never change the
meaning of an existing call.

``select_rank``     - choose the number of SVD/PCA components of a count or
                      Gaussian matrix by out-of-fold reconstruction error,
                      avoiding the double dipping that biases scree plots.
``evaluate_denoisers`` - rank denoisers on a single photon-count image with no
                      clean reference, Noise2Noise-style, by thinning the image
                      into two independent noisy copies.
``fission_lasso_inference`` - lasso selection on the fission copy, Gaussian
                      inference on the reserved copy, with a built-in
                      diagnostic for a misspecified noise scale.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable, Mapping
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

from ..fission import gaussian_fission
from ..thinning import thin

Seed = int | np.random.Generator | np.random.SeedSequence | None

__all__ = ["evaluate_denoisers", "fission_lasso_inference", "select_rank"]

MIN_DOF_ESTIMATED = 20  # A5: refuse the estimated-scale mode when n - p is below this

def select_rank(
    X: ArrayLike,
    *,
    family: str = "poisson",
    max_rank: int = 20,
    epsilon: float = 0.5,
    center: bool = False,
    sigma2: ArrayLike | None = None,
    size: ArrayLike | None = None,
    random_state: Seed = None,
) -> dict[str, Any]:
    """Choose an SVD/PCA rank by out-of-fold sum-of-squares error.

    All options are keyword-only (since 0.1.16).

    The matrix is thinned into train/test folds; rank-r truncated SVDs of the
    train fold predict the test fold after rescaling by (1-eps)/eps.  With
    ``center=True`` the train fold is column-centred before the SVD (the PCA
    convention) and the centring is carried into the prediction; the default
    ``center=False`` fits the uncentred low-rank model that is standard for
    nonnegative count matrices.  ``errors[r-1]`` is the test error of rank r;
    ``best_rank`` minimises it.
    """
    X = np.asarray(X)
    if X.ndim != 2:
        raise ValueError("X must be a two-dimensional matrix")
    if not isinstance(max_rank, (int, np.integer)) or isinstance(max_rank, (bool, np.bool_)) or max_rank < 1:
        raise ValueError("max_rank must be a positive integer")
    if not (0.0 < float(epsilon) < 1.0):
        raise ValueError("epsilon must lie strictly between 0 and 1")
    folds = thin(
        X,
        family,
        epsilon=[epsilon, 1.0 - epsilon],
        sigma2=sigma2,
        size=size,
        random_state=random_state,
    )
    train, test = folds[..., 0].astype(float), folds[..., 1].astype(float)
    scale = (1.0 - epsilon) / epsilon
    # Declared up front: the two branches assign an array and a float, and
    # from NumPy 2.5 the array type is precise enough for mypy to reject the
    # second assignment when the type is inferred from the first.
    base: float | NDArray[np.float64]
    if center:
        m = train.mean(axis=0, keepdims=True)
        U, s, Vt = np.linalg.svd(train - m, full_matrices=False)
        base = m
    else:
        U, s, Vt = np.linalg.svd(train, full_matrices=False)
        base = 0.0
    max_rank = int(min(max_rank, s.size))
    errors = np.empty(max_rank)
    approx = np.zeros_like(train)
    for r in range(1, max_rank + 1):
        approx = approx + s[r - 1] * np.outer(U[:, r - 1], Vt[r - 1])
        errors[r - 1] = np.mean((test - scale * (base + approx)) ** 2)
    return {"errors": errors, "best_rank": int(np.argmin(errors) + 1)}

def evaluate_denoisers(
    image_counts: ArrayLike,
    denoisers: Mapping[Any, Callable[[NDArray], ArrayLike]],
    *,
    epsilon: float = 0.8,
    n_repeats: int = 1,
    random_state: Seed = None,
) -> dict[Any, float]:
    """Rank denoisers on one Poisson-noise image without a clean reference.

    All options are keyword-only (since 0.1.16).

    Thins the count image into independent folds A and B; applies each
    denoiser to A (rescaled to the original intensity level) and scores it by
    mean squared error against B (rescaled).  Under Poisson thinning the expected
    score is the risk at the reduced input dose plus a common noise term.
    At epsilon=0.8 the input receives 80% of the expected counts. A different
    candidate can minimise error at the full acquisition dose.

    Each denoiser must return a finite array with the shape of its input;
    violations raise immediately with the offending denoiser named.

    Returns dict name -> mean score (lower is better).
    """
    if not (0.0 < float(epsilon) < 1.0):
        raise ValueError("epsilon must lie strictly between 0 and 1")
    if (not isinstance(n_repeats, (int, np.integer))
            or isinstance(n_repeats, (bool, np.bool_)) or n_repeats < 1):
        raise ValueError("n_repeats must be a positive integer")
    rng = np.random.default_rng(random_state)
    img = np.asarray(image_counts)
    scores = {name: 0.0 for name in denoisers}
    for _ in range(n_repeats):
        folds = thin(img, "poisson", epsilon=[epsilon, 1.0 - epsilon], random_state=rng)
        A = folds[..., 0].astype(float) / epsilon
        B = folds[..., 1].astype(float) / (1.0 - epsilon)
        for name, fn in denoisers.items():
            out = np.asarray(fn(A))
            if out.shape != A.shape:
                raise ValueError(f"denoiser '{name}' returned shape {out.shape}, expected {A.shape}")
            if not np.isfinite(out).all():
                raise ValueError(f"denoiser '{name}' returned non-finite values")
            scores[name] += float(np.mean((out - B) ** 2)) / n_repeats
    return scores

def fission_lasso_inference(
    X: ArrayLike,
    y: ArrayLike,
    *,
    sigma2: float | None = None,
    tau: float = 1.0,
    alpha_lasso: float | None = None,
    level: float = 0.9,
    random_state: Seed = None,
) -> dict[str, Any]:
    """Post-selection confidence intervals for lasso-selected coefficients.

    All options are keyword-only (since 0.1.16).

    The selection copy f = y + tau z drives lasso selection. The inference
    copy g = y - z / tau estimates the least-squares projection of the
    conditional mean onto the selected design. Omitted predictors can
    shift the target away from the original coefficients.

    For fixed design, full-rank selected columns, independent Gaussian
    errors and known correct variance, the selection and inference
    contrasts are independent. Normal intervals use error variance
    (1 + tau^{-2}) sigma2. With centred data this reasoning applies to
    centred contrasts. The residual cross-product diagnostic can flag
    variance mismatch. Matching variance under heavy tails does not
    establish independence.

    With sigma2=None the pilot fit uses the full design and requires
    n - p >= 20. The inference fit uses a residual variance estimate
    and Student-t quantiles with n - |S| degrees of freedom. The pilot
    reuses the response, so coverage is assessed empirically.

    All internal randomness (fission noise and the lasso cross-validation
    folds) derives from the single ``random_state``.

    Returns dict with 'support', 'coef', 'ci' ((k, 2) array), 'level',
    'sigma2_mode', and 'diagnostic' (the standardized residual
    cross-covariance; large absolute values indicate a misspecified scale).
    """
    from scipy import stats as st
    from sklearn.linear_model import Lasso, LassoCV

    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    if X.ndim != 2 or y.shape != (X.shape[0],):
        raise ValueError("X must be (n, p) and y must be (n,)")
    n, p = X.shape
    if not (0.0 < level < 1.0):
        raise ValueError("level must lie strictly between 0 and 1")
    if tau <= 0:
        raise ValueError("tau must be positive")
    if sigma2 is not None and not (np.isfinite(sigma2) and sigma2 > 0):
        raise ValueError("sigma2 must be finite and strictly positive, or None to estimate it")
    rng = np.random.default_rng(random_state) if not isinstance(random_state, np.random.Generator) else random_state
    known_sigma = sigma2 is not None
    if not known_sigma:
        if n - p < MIN_DOF_ESTIMATED:
            raise ValueError(
                f"sigma2=None requires n - p >= {MIN_DOF_ESTIMATED} (got n - p = {n - p}): "
                "with p close to n the pilot least-squares fit interpolates, the estimated "
                "noise scale collapses toward zero, and the fission split silently degenerates "
                "into selecting and inferring on the same data. Supply sigma2 explicitly, or "
                "use a high-dimensional scale estimator (planned for a future release).")
        # pilot estimate for the fission noise scale
        beta_full = np.linalg.lstsq(X, y, rcond=None)[0]
        dof = n - p
        sigma2_gen = float(np.sum((y - X @ beta_full) ** 2) / dof)
    else:
        sigma2_gen = float(np.asarray(sigma2))
    f, g = gaussian_fission(y, sigma2=sigma2_gen, tau=tau, random_state=rng)
    cv_seed = int(rng.integers(2**31))
    if alpha_lasso is None:
        model = LassoCV(cv=5, random_state=cv_seed).fit(X, f)
    else:
        model = Lasso(alpha=alpha_lasso).fit(X, f)
    support = np.flatnonzero(model.coef_ != 0)
    if support.size == 0:
        return {"support": support, "coef": np.array([]), "ci": np.empty((0, 2)),
                "level": level, "sigma2_mode": "known" if known_sigma else "estimated",
                "diagnostic": np.nan}
    Xs = X[:, support]
    XtX_inv = np.linalg.pinv(Xs.T @ Xs)
    H = Xs @ XtX_inv @ Xs.T
    beta = XtX_inv @ Xs.T @ g
    df = max(n - support.size, 1)
    # residual cross-covariance diagnostic: E[e_f'e_g]/df = sigma2_true - sigma2_supplied
    e_f = f - H @ f
    e_g = g - H @ g
    cross = float(e_f @ e_g) / df
    # Decision statistic: a misspecified scale shifts the MEAN of the residual
    # cross-products w_i = e_f,i * e_g,i away from zero (by sigma2_true -
    # sigma2_supplied); the mean is studentized by the empirical sd of w.
    # The diagnostic measures residual association and can miss nonlinear dependence.
    w = e_f * e_g
    sd_w = float(np.std(w, ddof=1))
    zstat = float(np.mean(w)) / (sd_w / np.sqrt(w.size)) if sd_w > 0 else 0.0
    if known_sigma and abs(zstat) > 4.0:
        warnings.warn(
            "the fission copies show residual association (studentized z = "
            f"{zstat:.1f}; residual cross-covariance {cross:.3g}); the "
            "supplied sigma2 appears misspecified and the reported intervals "
            "may be invalid. Consider sigma2=None to estimate the scale from "
            "the data.",
            UserWarning,
        )
    if known_sigma:
        var = (1.0 + 1.0 / tau**2) * sigma2_gen
        se = np.sqrt(np.diag(XtX_inv) * var)
        q = st.norm.ppf(0.5 + level / 2.0)
    else:
        var_g = float(e_g @ e_g) / df  # estimates (1 + tau^-2) sigma2_true
        se = np.sqrt(np.diag(XtX_inv) * var_g)
        q = st.t.ppf(0.5 + level / 2.0, df)
    ci = np.column_stack([beta - q * se, beta + q * se])
    out = {"support": support, "coef": beta, "ci": ci, "level": level,
           "sigma2_mode": "known" if known_sigma else "estimated", "diagnostic": zstat}
    if not known_sigma and n - p < 40:
        out["note"] = ("small sample for the estimated-scale mode: intervals may "
                       "mildly undercover (see documentation)")
    return out
