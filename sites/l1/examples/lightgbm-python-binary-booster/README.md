# LX Python: binary LightGBM with missing measurements

Source checkpoint. This adds an opt-in bounded `objective="binary"` mode to original LightGBM 4.6.0 through CPython's `lx_lightgbm` module. Binary mode consumes finite numeric features or `None`/NaN; zero is a value, not missing. Labels are exactly 0 and 1, both represented. `predict` returns original LightGBM positive-class probabilities (or native leaf IDs). Existing finite-only regression remains the default. There is no new host I/O, network transport, full `lightgbm` wheel, GPU, or distributed mode.

```python
import lx_lightgbm as lgb

booster = lgb.train(X_train, y_01, objective="binary",
                    num_boost_round=6, max_depth=3, learning_rate=0.3)
prob = lgb.predict(booster, X_test)
saved = lgb.model_to_string(booster)
```

The CC0 [Palmer Penguins](https://allisonhorst.github.io/palmerpenguins/) raw table is pinned and projected by `prepare_binary_penguins.py`. Split groups are nests, never individual rows shared between train and holdout. The 256 training and 77 holdout observations include 4 and 5 rows with original missing measurements respectively. No imputation or artificial missing values are used in those metrics. Sex-label prediction is a compute acceptance test, not a biological inference. A separate synthetic check isolates the native NaN route from ordinary zero and checks the analytic first Newton step.

The test suite includes a separate tree-text scorer (logistic transform, true missing flags, leaf traversal), held-out AUC/accuracy/log loss, six-tree saved-model reload, and the previous regression fit/model/prediction digests. Scope remains 4–1024 training rows, 1–128 prediction rows, 1–32 features, 1–8 rounds, depth 1–3, LR 0.05–1; one CPU thread/machine. Regression artifact remains at [the previous example](../lightgbm-python-booster).

## Prepare an authorized offline reproduction

Copy `penguins-train.csv`, `penguins-heldout.csv` and `penguins-learned-model.txt` from the previous example into the staged fixture directory, using `regression-model.txt` for the model. `build_python_binary.py ARCHIVE PRIOR_NATIVE_OBJECTS SOURCE FRESH_OUTPUT` verifies all source, toolchain, CPython and LightGBM inputs without starting a compiler; the bounded `--build-once` path links the two bridge/registration objects against the previous genuine native closure. `meter_python_booster.py` uses the unchanged prior meter. The archived loader, import list, and 96 MiB memory maximum are unchanged.

Host preflight passes the model grammar checks (legacy plus binary admission and four refusals); an alternative host scikit-learn fit confirms the fixture is meaningful. Neither is proof of a new LightGBM WASI result. New native and guest receipts must be added before this mode is marked verified.
