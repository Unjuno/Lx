# Held-out probability calibration in LX

**Host tests and strict no-instance admission only. No scientific
WASI guest ran.**

Unlike the grouped cross-validation leakage test, this asks how well
the probabilities themselves agree with outcomes. On a fixed
synthetic fixture, train upstream scikit-learn 1.6.1 GaussianNB on eight
rows, estimate each probability bin’s rate on a separate 40 rows, then
evaluate on 32 never-used rows. The three sets have disjoint IDs.
The baselines are unadjusted predictions and a constant probability
equal to the calibration-set prevalence. Brier is mean squared
probability error; lower is better.

| Host fit, synthetic held-out test | Brier |
|---|---:|
| Calibration-set prevalence only | 0.241250 |
| Unadjusted GaussianNB | 0.211121 |
| Four-bin smoothed probabilities | 0.187500 |

The curve and Brier code bodies are original scikit-learn 1.6.1.
The transparent four-bin estimator is an LX recipe, not
`CalibratedClassifierCV`: it learns `(positive count + 1)/(bin count + 2)`
within each fixed-width bin. The standard-library oracle independently
computes all fitted moments, baseline, probabilities, bin memberships,
bin-edge cases and scores. Observed host error was below 2.78e−16.
Changing held-out labels cannot affect forecasts; the host controls
check that, reject cross-split IDs, and reject six corrupted outputs.
The synthetic improvement does not demonstrate a population or
real-data calibration gain.

The [strict no-instance receipt](admission.json) measured the
177,415-byte project and verified the exact existing 42-import module,
96 MiB limit and 650M fuel cap. Guest output, fuel and timing are
not measured here. Use `pack_cal.py CLASSICAL_PROJECT DEPENDENCIES SKLEARN_SOURCE`
or the `run_cal.mjs` launcher. The launcher defaults to project-only
dry checks. A later `--admit` requires `LX_CAL_PROJECT_SHA`, and any
separately approved `--run` requires the no-instance receipt in
`LX_CAL_ADMISSION`. Never repeat an unresolved start. No Sites changes.
