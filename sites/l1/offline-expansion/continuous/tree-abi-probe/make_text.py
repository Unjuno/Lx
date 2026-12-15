"""Optional native oracle, not used by the WASI build."""
from pathlib import Path
import json
import lightgbm as lgb
import numpy as np


def make():
    if lgb.__version__ != "4.6.0":
        raise RuntimeError("LightGBM 4.6.0 required")
    X = np.arange(4, dtype=float).reshape(-1, 1)
    y = np.array([0., 0., 1., 1.])
    opts = dict(objective="regression", verbosity=-1, num_threads=1,
                min_data_in_leaf=1, min_data_in_bin=1)
    model = lgb.train(opts, lgb.Dataset(X, label=y), num_boost_round=5)
    return model.model_to_string(), model.predict(X, num_threads=1).tolist()


if __name__ == "__main__":
    text, pred = make()
    print(json.dumps({"text": text, "score": pred}))
