# Four-row boosted regression on archived LX WASI

This fixture reproduces the **finite, ordered predictions** check on the old
Linux workload's exact four training and prediction rows. It is not an
XGBoost backend or test of general XGBoost numerical or API compatibility.

- Legacy [fixture](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verify_linux_cpu.py#L24): X=`[[0],[1],[2],[3]]`,
  y=`[0,0,1,1]`, five XGBoost squared-error rounds (`eta=1`, `max_depth=2`,
  `nthread=1`, `min_child_weight=0`), requiring finite predictions and
  `p[0] < p[-1]`. The [historic Linux receipt](https://github.com/Unjuno/Lx/blob/eb36f74e482edd41fbb5911754a28160037a12a3/recovery/linux-cpu/verification.jsonl#L14)
  passed but only printed `ok`, not the prediction vector. The old lock
  records `xgboost-cpu 3.0.2`, a Linux x86_64 wheel. One ordinary fetch of
  its pinned public wheel timed out before any bytes. **Current XGBoost
  predictions and their differences are unmeasured; XGBoost did not run
  in WASI.**
- LX substitute: standard-library-only exact residual boosting with an
  adaptively chosen single-feature stump per round. It uses depth at most
  1, squared loss, learning rate 1, L2 leaf penalty 1 and the training mean
  intercept. The solver scores each distinct cut; equal-improvement cuts keep
  the smallest, and no strictly positive improvement keeps an unsplit leaf.
  This is limited to 1–64 rows, 1–128 predictions, 1–8 rounds and integer
  features and targets in `[-1000000,1000000]`. It does not handle missing
  values, multiple features, XGBoost model files, or arbitrary regressors.
- Analytic check: at initialization the predictions are 1/2. For this
  fixture, separating the two groups of size 2 is the best cut every
  round. Its leaf step is `sum(residuals)/(2+1)`, leaving one third
  of each previous error per round. After five rounds the exact prediction
  vector is `[1/486,1/486,485/486,485/486]`.
- The separately executed scikit-learn 1.8.0 host comparator used the
  same inputs with depth 1, squared loss and L2=1. It predicted
  `[0.0020576131840548207,0.0020576131840548207,0.9979423868159452,0.9979423868159452]`.
  The absolute difference from the LX values was at most
  `1.5330540656388614e-11` on these **four training rows**; not a
  held-out, arbitrary-data or XGBoost parity result. The row-by-row signed
  differences are in `host-sklearn-evidence.json`.

## Reproduce offline

```sh
python3 -B -m unittest -v test_wasi_boosted_regression
python3 -B wasi_boosted_regression.py
python3 -B compare_sklearn_host.py  # optional: existing host packages, not installed in LX
node --max-old-space-size=256 replay_boosted_regression_archived.mjs \
  /path/to/archived/fixtures/site-wasi wasi_boosted_regression.py
```

The runner verifies the exact archived compressed and plain assets, metered
runtime, eight shim files and Python fixture. It runs without external
dependencies or live calls; dummy plot entries are unused by the non-plotting
guest. The archived guest output matched the host substitute byte-for-byte:
245 bytes, SHA-256
`e3cbfe66c0283e6f94d84a98b851bebabb104bb9cb3ec293921681924fb94e87`,
exit 0, empty stderr, 40,953,743 / 100,000,000 metered fuel. No current
hosted build, deployment, or runtime compatibility was tested.
