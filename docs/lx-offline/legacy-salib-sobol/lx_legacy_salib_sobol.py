"""Original fixed old Linux SALib pair, serial only."""
import importlib.metadata as md
import json
import numpy as np
import scipy
from SALib.sample import sobol as sample
from SALib.analyze import sobol as analyze

if md.version("SALib") != "1.5.1":
    raise ValueError("unexpected legacy SALib")
p = {"num_vars": 2, "names": ["x", "y"], "bounds": [[0, 1], [0, 1]]}
X = sample.sample(p, 512, calc_second_order=False, seed=8)
if X.shape != (2048, 2) or np.any(~np.isfinite(X)) or np.any(X < 0) or np.any(X > 1):
    raise ValueError("wrong sampling shape or support")
Y = X[:, 0] + 2 * X[:, 1]
S = analyze.analyze(p, Y, calc_second_order=False, parallel=False,
                    print_to_console=False, seed=8)
print(json.dumps({
    "schema": 1, "case": "salib", "SALib": md.version("SALib"),
    "SciPy": scipy.__version__, "NumPy": np.__version__, "evaluations": len(Y),
    "S1": S["S1"].tolist(), "ST": S["ST"].tolist(),
}, sort_keys=True, separators=(",", ":"), allow_nan=False))
