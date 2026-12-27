# Validation experiments for fissionkit v0.2.0

These analyses accompany the simulation-based validation and Figure 4 of the SoftwareX manuscript. The software used for the simulations is the existing v0.2.0 tag (commit `a9724d24b59d4521d578ff63ed5dc9c3934326da`). This directory was added separately on main after the release.

![Sensitivity of the four workflows](figures/validation.png)

- `results/` contains replicate-level records and summary tables.
- `figures/` contains Figure 4 in PDF and PNG formats and the revised architecture diagram.
- `scripts/` contains simulations, checks, summaries and plotting code. See the repository LICENSE.

## Reproduce the figure and tables

Use a fresh checkout of this repository containing this directory. From the repository root in a POSIX shell, use Python 3.12.16 and a clean virtual environment. The commands create a new working directory to preserve the archived results.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r validation/requirements.txt
python -m pip install "git+https://github.com/xiaohan-213/fissionkit.git@a9724d24b59d4521d578ff63ed5dc9c3934326da"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
work=$(mktemp -d)
cp validation/scripts/*.py validation/results/*.csv "$work/"
cd "$work"
python summary.py
python plot.py
python verify.py
```

## Reproduce from independent simulations

Continue in the same temporary working directory. The following commands replace the copied CSV files. Run every step to avoid mixing old and new results.

```bash
python run.py reg 4
python run.py nb 4
python other.py rank 3
python other.py dep 3
python other.py den 3
python full.py original 3
python summary.py
python plot.py
python arch_rev.py
```

The original demo_rank_selection.py adds a constant background to four outer products. The new rank experiment uses a separate rank-four model without this background. The original demo_coverage.py compares against full-model coefficients. The new analysis reports both targets.

## File guide

The final integer in each simulation command sets the process count. Seeds depend on setting and replicate. Methods within a setting use paired data. Random number algorithms and numerical tie breaking may differ across environments. Rates are fractions except excess, which is a percentage. Files ending in _results contain summaries. The suffixes lo and hi denote approximate 95% Monte Carlo limits.

reg.csv contains 1,000 runs per setting. id 0 is the baseline and id 5 has predictor correlation 0.8. id 8 uses standardised t(3) errors. Columns proj and original count covered intervals within one replicate. size counts selected slopes. length sums interval lengths. In reg_results.csv proj and original are interval-weighted coverage and length is the mean interval length. run_avg is mean coverage across nonempty selections. Standard errors of pooled projection coverage account for dependence within replicate. diagnostic_gt4 conditions on nonempty selections. Warnings apply only to supplied variances. half, low, high and double use 0.5, 0.8, 1.2 and 2 times the true variance.

nb.csv contains 500 null count matrices per setting, with mean 5 and 150 features. The feature rejection fraction rate uses p < 0.05. The fallback field records the fraction with sample variance no greater than the mean. Only the estimated-size method uses this fallback. In nb_results.csv mean averages rates over matrices. id 3 and 4 use 500 cells and size 2 and 10, respectively.

den.csv contains candidate scores and oracle losses. den_choice.csv reports individual decisions and den_pool.csv averages over images, dose scales and replicate acquisitions. The all set includes eight Gaussian bandwidths, a 3 by 3 median filter and total variation with weight 0.3 times the square root of the dose scale and at most 15 iterations. match compares against full-dose MSE and reduced compares against mean MSE over the same ten reduced-dose inputs. excess is the relative increase in full-dose MSE over the best candidate. original.csv reports the separate original-resolution experiment with Gaussian filters only.

rank.csv records 200 replicates for each weight, with shared base factors across weights. The oracle minimises MSE of the rescaled training-fold reconstruction relative to the known intensity. true4 and max8 are losses at fixed ranks 4 and 8. dep.csv contains permutation p-values for absolute Pearson correlation and a random-feature kernel independence test using 12 frequencies per variable with median pairwise distance bandwidths. The summary gives rejection fractions at 0.05.
