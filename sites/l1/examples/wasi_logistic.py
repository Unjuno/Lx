"""One bounded binary learner; no scikit-learn/PyTorch/JAX API is provided."""
import math
import json
import numpy as np


def _design(features):
    x = np.asarray(features, dtype=np.float64)
    if (x.ndim != 2 or not 1 <= x.shape[0] <= 256
            or not 1 <= x.shape[1] <= 8 or not np.isfinite(x).all()
            or float(np.abs(x).max()) > 16):
        raise ValueError("feature shape/scale outside fixture limits")
    return np.column_stack((np.ones(x.shape[0]), x))


def _sigmoid(x):
    e = np.exp(-np.abs(x))
    return np.where(x >= 0, 1 / (1 + e), e / (1 + e))


def fit(features, labels, l2):
    """Return [intercept, weights] and loss; loss is mean BCE + l2/2 * ||weights||²."""
    x = _design(features)
    y = np.asarray(labels, dtype=np.float64)
    if (y.shape != (len(x),) or not ((y == 0) | (y == 1)).all()
            or not (np.any(y == 0) and np.any(y == 1))):
        raise ValueError("expected both binary labels")
    if not math.isfinite(l2) or not 1e-6 <= l2 <= 1e4:
        raise ValueError("regularization outside fixture limits")
    penalty = np.r_[0.0, np.full(x.shape[1] - 1, l2)]
    w = np.zeros(x.shape[1])

    def objective(coef):
        z = x @ coef
        return float(np.mean(np.logaddexp(0, z) - y * z)
                     + 0.5 * np.sum(penalty * coef * coef))

    loss = objective(w)
    for _ in range(40):
        p = _sigmoid(x @ w)
        g = x.T @ (p - y) / len(x) + penalty * w
        if np.max(np.abs(g)) <= 2e-9:
            return w, loss
        h = x.T @ (x * (p * (1 - p))[:, None]) / len(x) + np.diag(penalty)
        try:
            step = np.linalg.solve(h, g)
        except np.linalg.LinAlgError as exc:
            raise RuntimeError("Newton system unavailable") from exc
        reduction = float(g @ step)
        if not np.isfinite(reduction) or reduction <= 0:
            raise RuntimeError("no descent direction")
        scale = 1.0
        for _ in range(24):
            trial = w - scale * step
            candidate = objective(trial)
            if candidate <= loss - 1e-4 * scale * reduction:
                w, loss = trial, candidate
                break
            scale *= 0.5
        else:
            raise RuntimeError("line search did not converge")
    raise RuntimeError("fit did not converge within 40 steps")


def predict_probability(features, weights):
    x = _design(features)
    w = np.asarray(weights, dtype=np.float64)
    if w.shape != (x.shape[1],) or not np.isfinite(w).all() or np.abs(w).max() > 1e8:
        raise ValueError("invalid fitted parameters")
    return _sigmoid(x @ w)


def fixture():
    # Four training samples are centered around [2,-1], so the intercept
    # must be nonzero. All four holdout rows below are unseen.
    w, loss = fit([[3, -1], [1, -1], [2, 0], [2, -2]], [1, 0, 0, 1],
                  1 / (8 * math.log(3)))
    p = predict_probability([[3, -2], [3, 0], [1, 0], [2, -1]], w)
    expected = math.log(3) * np.array([-3, 1, -1])
    if (not np.allclose(w, expected, atol=2e-7, rtol=0)
            or not np.allclose(p, [.9, .5, .1, .5], atol=2e-8, rtol=0)
            or abs(loss - (math.log(4 / 3) + math.log(3) / 8)) > 2e-9):
        raise RuntimeError("known-optimum fixture mismatch")
    return {"coef": [round(float(i), 6) for i in w], "loss": round(loss, 6),
            "prob": [round(float(i), 6) for i in p]}


if __name__ == "__main__":
    print(json.dumps(fixture(), sort_keys=True, separators=(",", ":")))
