"""Tree-path-dependent explanations with the original SHAP 0.47.2 CPU kernel.

A second LX job consumes fitted tree witnesses, not a second model fit.
Only finite scalar regression is in scope. No pickle, JIT or model code.
"""
import json
import sys
import zipfile

import numpy as np
from verify_forest import forest


def arrays(job, fitted):
    trees, _ = forest(job, fitted)
    width = (1 << (job["depth"] + 1)) - 1
    shape = (len(trees), width)
    left, right, feature = (np.full(shape, -1, np.int32) for _ in range(3))
    threshold, weight = (np.zeros(shape, np.float64) for _ in range(2))
    value = np.zeros(shape + (1,), np.float64)
    for i, root in enumerate(trees):
        def write(tree, n, j):
            if j >= width or n <= 0:
                raise ValueError("tree exceeds bounds")
            weight[i, j] = n
            if type(tree) is float:
                value[i, j, 0] = tree / len(trees)
                return j + 1
            col, split, ratio, low, high = tree
            nlow = round(n * ratio)
            feature[i, j], threshold[i, j] = col, split
            left[i, j] = j + 1
            successor = write(low, nlow, j + 1)
            right[i, j] = successor
            return write(high, n - nlow, successor)
        write(root, len(job["train"]), 0)
    return left, right, feature, threshold, weight, value


def explain(job, fitted):
    from shap import _cext
    if _cext.__spec__.origin != "built-in":
        raise RuntimeError("expected static CPU extension")
    left, right, feature, threshold, weight, value = arrays(job, fitted)
    depth = max(_cext.compute_expectations(left[i], right[i], weight[i], value[i])
                for i in range(len(left)))
    width = len(job["train"][0])
    n = min(len(job["queries"]), 16, 96 // width)
    x = np.array(job["queries"][:n], dtype=np.float32).astype(np.float64)
    phi = np.zeros((n, width + 1, 1), dtype=np.float64)
    # sklearn thresholds use binary32 inputs. These jobs never contain NaNs,
    # so the default child is unused. Perturbation 1, identity 0, raw output.
    _cext.dense_tree_shap(
        left, right, left, feature, threshold, value, weight, depth,
        x, np.isnan(x), None, None, None, len(left), np.zeros(1), phi, 1, 0, False)
    if not np.isfinite(phi).all() or not np.all(phi[:, width, 0] == phi[0, width, 0]):
        raise ValueError("inconsistent expected values")
    predictions = np.asarray(fitted["predictions"][:n])
    error = float(np.max(np.abs(phi[:, :, 0].sum(axis=1) - predictions)))
    if error >= 1e-8:
        raise ValueError("additivity failure")
    return dict(model="tree_shap", kernel="shap._cext.dense_tree_shap",
                contributions=phi[:, :width, 0].tolist(), baseline=float(phi[0, width, 0]),
                max_additivity_error=error)


if __name__ == "__main__":
    if sys.platform != "wasi" or sys.path[:2] != ["/work/project.zip", "/work/dependencies.zip"]:
        raise RuntimeError("LX WASI project entry required")
    with zipfile.ZipFile("/work/project.zip") as z:
        answer = explain(json.loads(z.read("job.json")), json.loads(z.read("forest.json")))
    print(json.dumps(answer, separators=(",", ":"), allow_nan=False))
