# Genuine quadratic discriminant analysis in LX

**One verified offline LX WASI guest, with two genuine QDA fits.**

| Check | Measured |
|---|---:|
| Binary and multiclass held-out decisions | 9 + 9 exactly matched |
| Posterior probabilities | 45 values, max abs error 5.56e−16 |
| Regularized covariance entries | 20 values, max abs error 4.45e−16 |
| Scores and log probabilities | max abs error 8.89e−15 |
| Fuel | 540,069,217 / 650,000,000 |
| Runner-call time after WASM compilation | 3,861 ms |
| Result | 3,166 bytes, exit 0, empty stderr |

The [start](wasi-receipt/started.json) and [terminal](wasi-receipt/terminal.json)
are from one guest, not the earlier host control. To verify the saved
scientific result again without a guest:

```sh
python3 -IB -c 'import json,sys;sys.stdout.write(json.load(open("wasi-receipt/terminal.json"))["result"]["stdout"])' | python3 -IB qda_check.py
```

QDA adds class-dependent covariance and non-linear decision boundaries
to the scikit-learn 1.6.1 LX suite. It makes a useful contrast to the
diagonal, conditionally independent GaussianNB model. The output
probabilities are posteriors under the fitted Gaussian model, not a
claim of calibration on real data. Unlike SVC or solver-dependent
logistic regression, this profile needs no new native libraries.
It uses the existing NumPy SVD and sklearn input validation.

The [extractor](qda_extract.py) checks both SHA-256 and Git blob ID of
upstream `sklearn/discriminant_analysis.py` at tag 1.6.1. It preserves
the original QDA class and its prediction mixin byte for byte, without
the unrelated LDA solver or preprocessing imports.

The [fixture](qda-job.json) has unequal class sizes, off-diagonal
per-class covariance, nonuniform priors and regularization of 1/4.
It asks for both a three-class fit and a binary fit, each with nine
held-out queries. The binary decision function must have the original
one-dimensional log-odds convention; the multiclass function returns
one score for each class. The reported class order must be exact.
Every label, probability, log probability, score and covariance is
checked independently. The oracle computes rational unbiased 2×2
covariances, regularizes them and takes the determinant and inverse
directly; it does not use sklearn, NumPy or SVD.

The [host test](host-control.json) had maximum absolute numeric
discrepancy below 8.89e−15, measured sensitivity to alternate priors
and regularization, and rejected six corrupt witnesses. The 3,170-byte
host result fit below the 4,000-byte result cap.

The 166,797-byte project passed [strict admission](admission.json)
on the existing metered module (42 WASI imports and 96 MiB configured
maximum). Its fixed caps were preserved for the recorded guest above.
Use `pack_qda.py CLASSICAL_PROJECT DEPENDENCIES SKLEARN_SOURCE` to
reproduce the project. The launcher `run_qda.mjs` dry-runs by
default; it uses `LX_QDA_PROJECT_SHA` for `--admit`, and requires
the exact stored `LX_QDA_ADMISSION` before any separately approved run.
The unchanged guest fuel cap is 650,000,000. No Sites changes.
