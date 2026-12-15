"""Optional reference generation only; inference and replay never load native engines."""
import json
from importlib.metadata import version
from pathlib import Path
import numpy as np
import xgboost as xgb
import lightgbm as lgb

if (version("xgboost-cpu"), version("lightgbm")) != ("3.0.2", "4.6.0"):
    raise RuntimeError("use the pinned native oracle versions")

def reference(kind, X, y, Q, rounds):
    if kind == "xgb":
        opts = dict(objective="reg:squarederror", nthread=1, max_depth=2,
                    eta=1, min_child_weight=0)
        m = xgb.train(opts, xgb.DMatrix(X, label=y), rounds)
        q = xgb.DMatrix(Q)
        pred = m.predict(q)
        contrib = m.predict(q, pred_contribs=True)
        raw = json.loads(m.save_raw(raw_format="json"))
    else:
        opts = dict(objective="regression", verbosity=-1, num_threads=1,
                    min_data_in_leaf=1, min_data_in_bin=1)
        m = lgb.train(opts, lgb.Dataset(X, label=y), num_boost_round=rounds)
        pred = m.predict(Q, num_threads=1)
        contrib = m.predict(Q, num_threads=1, pred_contrib=True)
        raw = m.dump_model()
    return raw, {"score": pred.tolist(), "contributions": contrib.tolist()}


def build():
    # Training inputs, hyperparameters and round count from eb36f74e, verify_linux_cpu.py.
    base = np.arange(4, dtype=float).reshape(-1, 1)
    # Separate asymmetric interaction tree: unequal covers, repeated feature and missing routes.
    X = np.array([[i, j] for i in range(4) for j in (0, 1)] + [[np.nan, 0], [3, np.nan]], dtype=float)
    t = np.array([0, -2, 0, -1, 1, 3, 4, 5, -2, 5], dtype=float)
    Q = np.array([[0, 0], [2, 1], [3, 0], [1, 1], [np.nan, 0], [3, np.nan],
                  [np.nan, np.nan], [1.5, .5], [2, 0]], dtype=float)
    out = {}
    for kind in ("xgb", "lgb"):
        for suffix, x, y, q, rounds in (
            ("legacy", base, np.array([0., 0., 1., 1.]), base, 5),
            ("interaction", X, t, Q, 2),
        ):
            raw, expected = reference(kind, x, y, q, rounds)
            key = f"{kind}-{suffix}"
            out[key] = {"kind": kind, "model": raw,
                        "rows": [[None if np.isnan(z) else float(z) for z in row] for row in q],
                        "reference": expected}
    return out


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("target", type=Path)
    folder = parser.parse_args().target
    folder.mkdir(exist_ok=True)
    for key, item in build().items():
        blob = json.dumps(item, allow_nan=False, separators=(",", ":"), sort_keys=True) + "\n"
        (folder / f"{key}.json").write_bytes(blob.encode("utf-8"))
