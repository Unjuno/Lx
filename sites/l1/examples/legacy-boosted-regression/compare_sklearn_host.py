"""Optional Linux host comparator. This is scikit-learn, not XGBoost."""
import json
import math
from fractions import Fraction

import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from wasi_boosted_regression import train


def main():
    x, y = [0, 1, 2, 3], [0, 0, 1, 1]
    with threadpool_limits(limits=1):
        data = np.asarray(x, dtype=np.float64).reshape(-1, 1)
        model = HistGradientBoostingRegressor(
            loss="squared_error", max_depth=1, learning_rate=1.0, l2_regularization=1.0,
            min_samples_leaf=1, max_iter=5, early_stopping=False, random_state=0,
        ).fit(data, y)
        reference = [float(v) for v in model.predict(data)]
    exact = train(x, y).predict(x)
    oracle = (Fraction(1, 486),) * 2 + (Fraction(485, 486),) * 2
    if exact != oracle:
        raise RuntimeError("substitute differs from independent analytic oracle")
    diff = [float(p) - v for p, v in zip(exact, reference)]
    if not (all(map(math.isfinite, reference)) and reference[0] < reference[-1]
            and max(map(abs, diff)) < 1e-8):
        raise RuntimeError("host comparator mismatch beyond absolute 1e-8")
    print(json.dumps({
        "engine": "sklearn.ensemble.HistGradientBoostingRegressor",
        "sklearn_version": sklearn.__version__,
        "numpy_version": np.__version__,
        "configuration": {"max_depth": 1, "eta": 1, "lambda": 1, "rounds": 5,
                          "early_stopping": False, "min_samples_leaf": 1, "random_state": 0},
        "input_x": x, "input_y": y, "prediction": reference,
        "substitute_minus_host": diff, "max_abs_difference": max(map(abs, diff)),
        "native_xgboost_measured": False,
    }, sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
