# Reproduction record for the SoftwareX validation study

## Source and provenance

- Original runs used [v0.2.0](https://github.com/xiaohan-213/fissionkit/tree/v0.2.0), archived on [Zenodo](https://doi.org/10.5281/zenodo.22853159).
- The public reproduction target is [fissionkit 0.3.0rc1](https://github.com/xiaohan-213/fissionkit/tree/a045600a7b5061f9fa6efc2bd718f7e784534ee1) at commit `a045600a7b5061f9fa6efc2bd718f7e784534ee1`.
- The full rerun used a local wheel labelled `0.3.0` built from that commit. This label identifies an unpublished local build. Comparing all seven files under `fissionkit/` in the two wheels showed a single difference, the value of `__version__` in `__init__.py`. The statistical implementations and simulation scripts were identical.
- A separate installation built directly from the unmodified 0.3.0rc1 snapshot ran `verify.py`, `summary.py` and `plot.py`. The example checks matched the rerun, and the regenerated summary tables and Figure 4 PNG matched the repository files byte for byte.

The validation environment used Linux and CPython 3.12.16 with [pinned dependencies](requirements.txt). OpenBLAS, OpenMP and MKL were each limited to one thread per worker.

## Original examples

After the installation steps in [README.md](README.md), use the same Bash session to run the examples in a temporary directory.

```bash
examples=$(mktemp -d)
cp "$root"/examples/*.py "$examples/"
for script in "$examples"/demo_*.py "$examples"/audit_fission_diagnostic.py "$examples"/benchmark.py
do
  python "$script"
done
```

The five demonstrations and diagnostic audit produced identical statistical output under v0.2.0 and the local build with the same seeds. Elapsed times are excluded.

| Script | Observations |
| --- | --- |
| demo_cluster_validation | Rejection fractions 0.37 and 0.03 in the displayed example, 0.374 and 0.055 over 20 seeds |
| demo_coverage | Known variance 0.897, estimated variance 0.913, naive reuse 0.851 against the original coefficients |
| demo_denoising | Selected and full-dose oracle bandwidths both 4 |
| demo_fission_inference | Nine selected predictors, identical printed estimates and interval endpoints |
| demo_rank_selection | Rank 3 at seed 3. Ranks 2, 3 and 4 occurred 3, 14 and 3 times over seeds 0–19 |
| audit_fission_diagnostic | Flag fractions 0.005, 0 and 1 for the three settings. Pooled small-sample coverage 0.896 |

Benchmark times vary with hardware and load. The benchmark is separate from
the statistical comparisons.

## Simulation study

The [simulation commands](README.md) were run with the local wheel in an empty results directory
using seven worker processes and unchanged seeds. The ranks, regression and
count settings, error distributions and denoiser grids are defined in the
scripts. All 14 regenerated CSV files matched the archived comparison files
byte for byte, including the replicate records. The older reference is
[commit a045600](https://github.com/xiaohan-213/fissionkit/tree/a045600a7b5061f9fa6efc2bd718f7e784534ee1/validation/results).

| Study | Design | Selected results |
| --- | --- | --- |
| Regression | 16 settings × 1,000 runs | Baseline projection coverage 84.84%, 89.87% and 89.69% for naive, known and estimated variance |
| Negative binomial | 11 settings × 500 matrices | At n = 500, size = 10 and allocation 0.5, mean rejection rates 37.25%, 4.89% and 5.01% for naive, known and estimated size |
| Rank selection | 5 weights × 200 replicates | At weight 1, rank 4 in 62.5% of runs and predictive agreement in 85.5% |
| Dependence | 4 error laws × 200 samples | Kernel rejection in 9 of 200 Gaussian and 200 of 200 standardised t(3) samples |
| Denoising | 3 images × 3 scales × 50 acquisitions | Full-dose agreement 113, 345, 446 and 450 of 450 at allocations 0.5, 0.7, 0.8 and 0.9 |
| Original resolution | 50 paired acquisitions | Selected bandwidth 6 at allocation 0.5 and 4 at 0.8. Oracle bandwidth 4 |
