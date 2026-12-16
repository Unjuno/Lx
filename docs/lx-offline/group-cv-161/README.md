# Group-aware held-out validation in offline LX

**Host fit and strict no-instance admission only. No scientific WASI
guest has run.**

The fixture simulates three recordings per subject for nine subjects,
three of them positive. Most features encode an intentionally strong
subject signature. This deliberately tests how a model can score well
by seeing the same individual in both train and test. It is not a
benchmark of real sensor data or of GaussianNB calibration.

Both schemes fit a new genuine sklearn 1.6.1 GaussianNB in every fold.
The extractor keeps upstream `KFold`, `GroupKFold` and their shared
base code byte for byte from the pinned source. The six fits use
identical features and hyperparameters. There is no global fit or
preprocessing pass. A standard-library oracle reconstructs class
priors, population moments and smoothing with rational arithmetic for
each training split, scores all held-out rows and independently
checks subject overlap, confusion, balanced accuracy and Brier score.

| Host control | Repeated subject in train | Accuracy | Balanced accuracy | Brier |
|---|---:|---:|---:|---:|
| Row KFold | 27/27 | 1.0 | 1.0 | effectively 0 |
| GroupKFold | 0/27 | 1/3 | 0.5 | 0.547513 |

The group-held-out model predicted every row as positive; accuracy and
balanced accuracy are intentionally both shown because classes are
imbalanced. Brier is mean squared probability error (lower is better).
All 54 out-of-fold posterior values matched the host oracle to at
most 7.55e−15 and six corrupt answers were rejected. This is not a
confidence interval or a selection comparison of different models.

The [179,095-byte project](admission.json) passed strict no-instance
admission on the existing 42-import WASM module, with unchanged
96 MiB linear memory ceiling and 650M fuel cap. Actual guest fuel,
wall time and classification output remain unmeasured.

Use `pack_cv.py CLASSICAL_PROJECT DEPENDENCIES SKLEARN_SOURCE` and
the `lx_model` project entry, or `run_cv.mjs` with the existing
[exact module](../umap-057/NATIVE.md). The launcher defaults to dry
checking. For `--admit` set `LX_CV_PROJECT_SHA` to the dry receipt
project hash. A separately granted `--run` also requires the exact
`LX_CV_ADMISSION` receipt and a fresh result directory. Do not retry
an unresolved start. No binary or Sites change belongs to this profile.
