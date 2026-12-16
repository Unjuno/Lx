# Held-out probability calibration in LX

**One verified offline LX WASI guest.** The synthetic comparison
used 542,962,765 / 650,000,000 fuel, 3,726 ms runner-call time after
module compilation, and 1,740 bytes output. It exited 0 with empty
stderr. See [start](wasi-receipt/started.json) and [terminal](wasi-receipt/terminal.json).

Unlike the grouped cross-validation leakage test, this asks how well
the probabilities themselves agree with outcomes. On a fixed
synthetic fixture, train upstream scikit-learn 1.6.1 GaussianNB on eight
rows, estimate each probability bin’s rate on a separate 40 rows, then
evaluate on 32 never-used rows. The three sets have disjoint IDs.
The baselines are unadjusted predictions and a constant probability
equal to the calibration-set prevalence. Brier is mean squared
probability error; lower is better.

| Offline WASI, synthetic held-out test | Brier |
|---|---:|
| Calibration-set prevalence only | 0.241250 |
| Unadjusted GaussianNB | 0.211121 |
| Four-bin smoothed probabilities | 0.187500 |

The curve and Brier code bodies are original scikit-learn 1.6.1.
The transparent four-bin estimator is an LX recipe, not
`CalibratedClassifierCV`: it learns `(positive count + 1)/(bin count + 2)`
within each fixed-width bin. The standard-library oracle independently
computes all fitted moments, baseline, probabilities, bin memberships,
bin-edge cases and scores. Observed WASI error was below 2.78e−16.
Changing held-out labels cannot affect forecasts; the host controls
check that, reject cross-split IDs, and reject six corrupted outputs.
The synthetic improvement does not demonstrate a population or
real-data calibration gain.

The [strict no-instance receipt](admission.json) measured the
177,415-byte project and verified the exact existing 42-import module,
96 MiB limit and 650M fuel cap. Fuel, time and output from the one guest are reported above. Use `pack_cal.py CLASSICAL_PROJECT DEPENDENCIES SKLEARN_SOURCE`
or the `run_cal.mjs` launcher. The launcher defaults to project-only
dry checks. A later `--admit` requires `LX_CAL_PROJECT_SHA`, and any
separately approved `--run` requires the no-instance receipt in
`LX_CAL_ADMISSION`. Never repeat an unresolved start. No Sites changes.

To recheck the saved result without another guest, from this directory:

```sh
python3 -IB -c 'import json,sys;sys.stdout.write(json.load(open("wasi-receipt/terminal.json"))["result"]["stdout"])' | python3 -IB cal_oracle.py
```

The [read-only observer](wasi-receipt/read-only-observer.json) also
flipped the held-out labels in the reference calculation. Forecasts
stayed unchanged and adjusted Brier changed to 0.3958333. This was
observer-only rescoring, not a second WASI experiment.
