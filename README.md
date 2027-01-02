# fissionkit

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22853159.svg)](https://doi.org/10.5281/zenodo.22853159)

**Data fission and data thinning for valid statistics after selection.**

`fissionkit` separates selection and evaluation within an observation.
The sampling model and supplied parameters determine when folds are
independent. Bernoulli fission supplies a conditional law for inference.
Estimating nuisance parameters from the same observations can induce
dependence between the copies.

The package implements, under one API, the splitting recipes of:

- J. Leiner, B. Duan, L. Wasserman, A. Ramdas, *Data fission: splitting a
  single data point*, *Journal of the American Statistical Association* 120 (2025) 135–146.
- A. Neufeld, A. Dharamshi, L. L. Gao, D. Witten, *Data thinning for
  convolution-closed distributions*, *JMLR* 25(57) (2024).
- A. Dharamshi, A. Neufeld, K. Motwani, L. L. Gao, D. Witten, J. Bien,
  *Generalized data thinning using sufficient statistics*, *JASA* (2025).

All methodological credit belongs to those authors; `fissionkit` contributes
an independent, tested, `pip`-installable Python implementation together with
four ready-to-run applied workflows.

## Install

The current development version requires **Python 3.10 or newer**.
CI covers Python 3.10–3.13 on Linux, macOS and Windows.
The [manuscript validation experiments](validation/) originally used the archived v0.2.0 release. See the [reproduction record](validation/REPRODUCTION.md) for the 0.3.0rc1 checks.

fissionkit is installed from this repository (pip needs `git` on the PATH):

```bash
pip install "fissionkit @ git+https://github.com/xiaohan-213/fissionkit"            # core: numpy + scipy only
pip install "fissionkit[recipes] @ git+https://github.com/xiaohan-213/fissionkit"   # + scikit-learn for the applied recipes
```

To pin a release, append its tag to the URL, e.g.
`git+https://github.com/xiaohan-213/fissionkit@v0.2.0`.

## Quickstart

```python
import numpy as np
from fissionkit import thin, gaussian_fission

rng = np.random.default_rng(1)                 # one stream for the data and the splits
X = rng.poisson(8.0, size=(500, 200))          # e.g. cells x genes
folds = thin(X, "poisson", epsilon=[0.5, 0.5], random_state=rng)
train, test = folds[..., 0], folds[..., 1]     # independent, sum back to X

y = rng.normal(1.0, 1.0, 300)
f, g = gaussian_fission(y, sigma2=1.0, tau=1.0, random_state=rng)
# select on f, infer on g - they are exactly independent
```

The split must never reuse the seed that generated the data: the "external"
noise of the split would then be the data's own noise (see
[section 6.10 of the manual](USER_MANUAL.md#610-reproducibility)).

Eight families are supported: `poisson`, `gaussian`, `mvgaussian`,
`negative_binomial`, `binomial`, `gamma`, `exponential`, `chi_squared`,
with arbitrary numbers of folds and unequal allocations `epsilon`. Nuisance
parameters (`sigma2`, `Sigma`, `size`, `n_trials`, `shape`) are validated for
presence and value at call time. `poisson_fission` is provided for symmetry
with the fission paper; for Poisson data fission and thinning coincide.

## Documentation

[USER_MANUAL.md](USER_MANUAL.md) covers installation, every function and its
parameters, worked examples for each workflow, validation results and
troubleshooting.

## The four applied workflows

| problem | function | one-line story |
| --- | --- | --- |
| Differential expression after clustering (double dipping) | `count_split_de` | cluster on one thinned fold, test on the other (2 or more groups; NB size estimated automatically); Type-I error restored. `naive_de(family=...)` is the same-data baseline with the *same* test, for honest comparisons |
| How many principal components? | `select_rank` | out-of-fold reconstruction error on thinned folds replaces the double-dipping scree plot |
| Which denoiser, with no clean reference? | `evaluate_denoisers` | thin one photon-count image into two independent noisy copies; score denoisers Noise2Noise-style |
| Confidence intervals after lasso selection | `fission_lasso_inference` | select on the fission copy, infer on the reserved copy (known-scale z or estimated-scale t mode); selected-model projection intervals with a diagnostic for misspecified noise scales |

Inputs must be dense NumPy arrays (sparse/AnnData adapters are on the roadmap). Each workflow has a runnable script under `examples/` using real data where
it ships with the scientific Python stack (the scikit-image cell microscopy
image, the scikit-learn diabetes study) and calibrated simulations
elsewhere; `examples/audit_fission_diagnostic.py` regenerates the audit
numbers quoted for the misspecified-scale diagnostic and the small-sample
coverage of the estimated-scale mode. The example scripts need the `dev`
extra (scikit-learn, scikit-image, matplotlib, pytest); from a clone of the
repository, run `pip install -e ".[dev]"`.

## Why not just sample-split?

Because often you cannot: a single-cell matrix has no second cell population
to hold out for *these* cells; an image is one observation; a regression with
n comparable to p cannot afford to discard half its rows. Thinning splits
*within* each observation, spending information instead of observations.

## Testing

Seeded tests check reconstruction, marginal laws, correlations and workflow
outputs in specified examples. The rank test recomputes held-out prediction
errors. The [simulation study](validation/) reports predictive agreement
and algebraic rank selection separately. Denoiser scores target the input
dose seen by the candidate. Full-dose agreement is measured empirically.

```bash
python -m pytest tests/
```

## License

MIT. Method papers should be cited alongside the software (see above).
