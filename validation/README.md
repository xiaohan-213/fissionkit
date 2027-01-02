# Simulation-based validation of fissionkit

The [0.3.0rc1 source snapshot](https://github.com/xiaohan-213/fissionkit/tree/a045600a7b5061f9fa6efc2bd718f7e784534ee1) is the public reproduction target.
The original simulations used [v0.2.0](https://doi.org/10.5281/zenodo.22853159).
The [reproduction record](REPRODUCTION.md) describes the full rerun and the checks performed directly with 0.3.0rc1.

![Sensitivity of the four workflows](figures/validation.png)

- `results/` contains replicate-level records and summary tables.
- `figures/` contains Figure 4 in PDF and PNG formats and the revised architecture diagram.
- `scripts/` contains simulations, checks, summaries and plotting code. See the repository LICENSE.

## Reproduce the figure and tables

Run the following in Bash on Linux with Python 3.12.16 and Git. The first step checks out the exact source snapshot in a temporary directory. The package supports Python 3.10 or later. The pinned dependencies here describe the specific simulation environment.

```bash
set -e
tmp=$(mktemp -d)
git clone https://github.com/xiaohan-213/fissionkit.git "$tmp/repo"
cd "$tmp/repo"
git checkout --detach a045600a7b5061f9fa6efc2bd718f7e784534ee1
root="$PWD"
python -m venv .venv
source .venv/bin/activate
python -m pip install -r validation/requirements.txt
python -m pip install --no-deps .
python -c "import fissionkit as fk; print(fk.__version__); assert fk.__version__ == '0.3.0rc1'"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
mkdir "$tmp/check"
cp validation/scripts/*.py validation/results/*.csv "$tmp/check/"
cd "$tmp/check"
python summary.py
python plot.py
python verify.py
```

This regenerates the summaries and Figure 4 from the stored data and checks selected examples.

## Reproduce from independent simulations

In the same shell, create an empty working directory and copy only the scripts. The last command compares the 14 newly generated CSV files with the stored results.

```bash
mkdir "$tmp/fresh"
cp "$root"/validation/scripts/*.py "$tmp/fresh/"
cd "$tmp/fresh"
python run.py reg 7
python run.py nb 7
python other.py rank 7
python other.py dep 7
python other.py den 7
python full.py original 7
python summary.py
python plot.py
python arch_rev.py
python - "$root/validation/results" <<'CHECK'
from pathlib import Path
import sys
reference = Path(sys.argv[1])
files = sorted(reference.glob("*.csv"))
assert len(files) == 14
for f in files:
    if f.read_bytes() != Path(f.name).read_bytes():
        raise SystemExit(f"Byte difference in {f.name}")
print("All 14 CSV files match.")
CHECK
```

Byte comparisons are sensitive to line endings, numerical library versions and platform-specific rounding. If a comparison fails, examine the numerical differences in the reported file.

The original demo_rank_selection.py adds a constant background to four outer products. The new rank experiment uses a separate rank-four model without this background. The original demo_coverage.py compares against full-model coefficients. The new analysis reports both targets.

## File guide

The final integer in each simulation command sets the process count. Seeds depend on setting and replicate. Methods within a setting use paired data. Random number algorithms and numerical tie breaking may differ across environments. Rates are fractions except excess, which is a percentage. Files ending in _results contain summaries. The suffixes lo and hi denote approximate 95% Monte Carlo limits.

reg.csv contains 1,000 runs per setting. id 0 is the baseline and id 5 has predictor correlation 0.8. id 8 uses standardised t(3) errors. Columns proj and original count covered intervals within one replicate. size counts selected slopes. length sums interval lengths. In reg_results.csv proj and original are interval-weighted coverage and length is the mean interval length. run_avg is mean coverage across nonempty selections. Standard errors of pooled projection coverage account for dependence within replicate. diagnostic_gt4 conditions on nonempty selections. Warnings apply only to supplied variances. half, low, high and double use 0.5, 0.8, 1.2 and 2 times the true variance.

nb.csv contains 500 null count matrices per setting, with mean 5 and 150 features. The feature rejection fraction rate uses p < 0.05. The fallback field records the fraction with sample variance no greater than the mean. Only the estimated-size method uses this fallback. In nb_results.csv mean averages rates over matrices. id 3 and 4 use 500 cells and size 2 and 10, respectively.

den.csv contains candidate scores and oracle losses. den_choice.csv reports individual decisions and den_pool.csv averages over images, dose scales and replicate acquisitions. The all set includes eight Gaussian bandwidths, a 3 by 3 median filter and total variation with weight 0.3 times the square root of the dose scale and at most 15 iterations. match compares against full-dose MSE and reduced compares against mean MSE over the same ten reduced-dose inputs. excess is the relative increase in full-dose MSE over the best candidate. original.csv reports the separate original-resolution experiment with Gaussian filters only.

rank.csv records 200 replicates for each weight, with shared base factors across weights. The oracle minimises MSE of the rescaled training-fold reconstruction relative to the known intensity. true4 and max8 are losses at fixed ranks 4 and 8. dep.csv contains permutation p-values for absolute Pearson correlation and a random-feature kernel independence test using 12 frequencies per variable with median pairwise distance bandwidths. The summary gives rejection fractions at 0.05.
