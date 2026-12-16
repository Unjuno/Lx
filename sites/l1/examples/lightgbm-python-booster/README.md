# LightGBM from ordinary Python in archived LX

**Verified fit, save, and independent reload.** CPython imports a true built-in `lx_lightgbm` module. The upstream LightGBM 4.6.0 Dataset and Booster C APIs train the model, predict normal scores and leaf IDs, report split/gain feature importance, and save and load numeric tree text. No ctypes emulation, Linux guest backend, subprocess, arbitrary native loading, or production change.

```python
import lx_lightgbm as lgb

booster = lgb.train(X_train, y_train, num_boost_round=8, max_depth=3, learning_rate=0.3)
scores = lgb.predict(booster, X_test)
leaves = lgb.predict(booster, X_test, pred_leaf=True)
gain = lgb.feature_importance(booster)

model = lgb.model_to_string(booster)  # Save this exact bounded text.
restored = lgb.model_from_string(model)
assert lgb.predict(restored, X_test) == scores
```

Use sized numeric sequences; 4–1024 training rows, 1–128 prediction rows, 1–32 features, finite values within ±1e9. Current support is one machine/thread, numeric CPU regression, up to eight rounds with depth 1–3. It is not the PyPI `lightgbm` Python package. All original thirteen native registrations and the archived standard-library ZIP were preserved. The archived ZIP used here does not contain the NumPy Python package, so verified inputs are ordinary lists.

Model loading admits only the emitted LightGBM v4 numeric serial prefix: exact header/body lengths, bounded arrays, rooted tree topology and valid numeric fields. Categorical/linear trees, foreign objectives, arbitrary postamble, unsafe indexes and oversized input are rejected before the upstream reader. Training-only parameters and parser metadata are excluded from the saved prefix; direct score, leaf, and importance APIs are not replaced.

## Evidence

Two previous public Booster C API cases matched in Python. On public Palmer Penguins data, an eight-tree depth-three model trained on 273 examples and was tested on 69 disjoint rows. Held-out body-mass RMSE was **431.309 g**, versus **780.446 g** for a constant equal to the training mean (44.7% lower). Split counts [15, 23, 18] are ordered by bill length, bill depth, flipper length; flipper length supplied 85.3% of fitted split gain. These are one split's predictive diagnostics, not a biological conclusion.

| Operation | Archived guest time | Fuel charges | Result |
| --- | ---: | ---: | --- |
| Python parity checks, fit and save | 689.138 ms | 43,323,861 | PASS |
| Fresh Python guest loads exact model, no retraining | 628.905 ms | 41,258,239 | PASS |

Reload matched all 69 binary64 predictions, all 552 leaf indices, RMSE, iteration count, split counts, and model bytes/digest. Raw gain numbers can round in upstream model text: maximum relative difference was about 1.65e-6, within the preregistered 1e-5 tolerance. Model text is 6,732 bytes; its exact compressed base85 transfer is 2,864 bytes. The old loader's readonly workspace carries the saved transfer between separate guests; no file-write capability was added.

The candidate used 640 initial and 1,536 maximum memory pages (96 MiB), unchanged original import/deny policy (42 dormant and live WASI import names, including four original denied socket names), and the original meter at all 44,457 function entries and 36,361 loop sites. SHA-256 of the admitted 21,066,092-byte Wasm: `42795589c1caa9086c47a059a31fb951a0bacdde31d6db4a99b8f9cc84e7489d`. The measured runs are isolated local LX acceptance, not a live Sites deployment or a claim about hosted CI.

Data: [Palmer Penguins](https://allisonhorst.github.io/palmerpenguins/), Allison Horst, Alison Hill and Kristen Gorman, CC0. `prepare_penguins.py` reproduces the exact projections from the pinned original CSV and verifies their hashes. Original row index modulo five determines the holdout after incomplete rows are excluded; see `penguins-source.json`.

## Reproduce with authorized archived inputs

1. Prepare the genuine native Booster object closure from the [serial Booster source example](https://github.com/Unjuno/Lx/pull/11) and the original archived LX CPython profile. This source directory does not include the toolchain or WASM binaries.
2. Run `python3 -B build_python_lx.py ARCHIVE NATIVE_OBJECTS . FRESH_OUTPUT` for pin-check-only mode. The archived LLVM SDK, CPython and 263 link inputs, and 31 prior LightGBM objects are verified. Add `--build-once` only to create a fresh command module; it compiles only the bridge and registration, then links. It does not start any guest.
3. Use `meter_python_booster.py ARCHIVE RAW_WASM NEW_METER_DIR RAW_SHA256` to apply the unchanged audited meter. Use `run_python_booster.mjs preflight ARCHIVE python-lgbm-v1-manifest.json STRIPPED_WASM METERED_WASM . /dev/null` to check exact artifacts, imported functions and memory without a guest call.
4. With fresh output directories and execution authorization, replace `preflight` with `fit` and record its terminal. For the distinct `reload` invocation add the exact fit output folder as the last argument. The manifest pins 130M charges for fit and 100M for reload; stop on failure or uncertain completion. The committed model text and receipts and receipts pin the already completed run.
