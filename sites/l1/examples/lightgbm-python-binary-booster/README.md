# Genuine LightGBM classification with missing values in LX Python

An archived LX WASIp1 build now trains, predicts, saves, and independently reloads a binary classifier using the original LightGBM 4.6.0 Dataset/Booster C API. It does not use Linux at guest runtime, emulate ctypes, load an arbitrary native library, or require NumPy.

```python
import lx_lightgbm as lgb

booster = lgb.train(X_train, labels_01, objective="binary",
                    num_boost_round=6, max_depth=3, learning_rate=0.3)
probability_of_one = lgb.predict(booster, X_test)
leaf_ids = lgb.predict(booster, X_test, pred_leaf=True)
gains = lgb.feature_importance(booster)
saved = lgb.model_to_string(booster)  # Preserve the returned ASCII text unchanged.
restored = lgb.model_from_string(saved)
assert lgb.predict(restored, X_test) == probability_of_one
```

## What actually ran

In the pinned CC0 [Palmer Penguins](https://allisonhorst.github.io/palmerpenguins/) raw feature data, the classification example predicts the recorded female/male label from flipper length, mass, and two isotope measurements. Holdout and training have disjoint sampled nests; all observed feature gaps were retained, unknown labels excluded. This is a workflow check, not a biological claim. See `binary-penguins-source.json` and the fixture preparation script.

- On **256 training and 77 holdout rows**, the six-tree model achieved **AUC 0.895748987854251**, **66/77 correct**, and **log loss 0.409313** versus **0.693076** for the training-prior predictor. The five originally incomplete holdout rows produced 29 explicit missing-branch visits across trees.
- A test that separates missing inputs from all finite inputs observed the analytically expected first logistic Newton step. The native zero was not treated as missing, and all 13 API/model refusal cases passed. A separate tree-text scorer matched scores within 5.551e-17 and all leaf IDs.
- An independent new guest reloaded the exact **5,900-byte** model with zero retraining: all **77 binary64 probabilities and 462 leaf assignments** matched the fit byte-for-byte. Gain importance differences from upstream text rounding were within the registered tolerance; split counts matched.
- The previous real-data regression refit reproduced its serialized model, 69 scores, and 552 leaf IDs exactly. The fresh guest also loaded the original v1 regression model and independently reproduced those prediction and leaf digests. No production behavior was inferred.

| Archived run | Time | Used/allowed fuel |
| --- | ---: | ---: |
| Binary fit, missing checks, regression refit | 1264.589 ms | 46,326,791 / 130,000,000 |
| Fresh binary and prior-regression model reload | 665.154 ms | 42,577,407 / 100,000,000 |

Both successful receipts used the same exact metered module `e4be25d4a10a0271aa9c5fb6a3aebc29f26438fcec459ae436e5f2a8d726f3f5` with 42 unchanged imports and max 1,536 memory pages (96 MiB). The module is not in this repository. The original candidate stopped at a strict serialization gate for LightGBM's legitimate missing-only split. The replacement admits just the exact numeric `inf` threshold for a binary, NaN-missing, default-right tree split; other infinity forms, unsupported objectives, and categorical/linear models remain out of scope. The failed start/terminal and fix evidence are retained, not recast as successes.

## Scope and reproducibility

Regression is still the default and rejects missing values. Binary mode accepts `None` or floating NaN features with finite ordinary values in ±1e9; zero is a genuine value. Binary labels must contain both 0 and 1. Supported numeric sizes: 4–1,024 training rows, 1–128 prediction rows, 1–32 features, 1–8 rounds, depth 1–3, learning rate 0.05–1. This is single-machine, single-thread CPU GBDT, not the upstream PyPI package, a GPU feature, or a live LX Sites update.

1. Prepare the archived CPython and 31 original serial Booster provider objects as in the [previous example](../lightgbm-python-booster). Stage its `penguins-train.csv` and `penguins-heldout.csv` with these fixtures, plus `penguins-learned-model.txt` under the name `regression-model.txt`.
2. `python3 -B build_python_binary.py ARCHIVE PRIOR_NATIVE_OBJECTS SOURCE FRESH_OUTPUT` verifies all inputs without starting a compiler. Only with build authorization, use `--build-once`. Meter the raw output using the unchanged `meter_python_booster.py` recipe and the raw SHA-256 in the new link terminal.
3. For the exact passing module use `binary-fixed-manifest.json` and run `node run_python_binary.mjs preflight ARCHIVE MANIFEST STRIPPED_WASM METERED_WASM FIXTURES /dev/null`. This checks exact artifacts without invoking a guest. Use fresh durable starts, allowed fuel and a fresh result directory before fit, and pass the exact prior fit outcome directory as the final argument of reload. The model file and both original receipts prove the completed run without requiring another execution.
