"""Regenerate LX's 24-tree interpretation input plus eight fresh test points."""
import json
import numpy as np


def fixture():
    rng = np.random.default_rng(7)
    x = rng.normal(size=(128, 3))
    y = 4 * x[:, 0] + .2 * x[:, 1]
    return dict(model="forest", train=x.tolist(), targets=y.tolist(),
                queries=x[:16].tolist() + rng.normal(size=(8, 3)).tolist(),
                trees=24, depth=5, seed=7)


if __name__ == "__main__":
    print(json.dumps(fixture(), sort_keys=True, separators=(",", ":"), allow_nan=False))
