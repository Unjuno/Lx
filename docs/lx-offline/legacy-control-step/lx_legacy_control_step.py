"""Original fixed Linux control step response. No inputs or device control."""
import json
import numpy as np
import scipy
import control as c

if c.__version__ != "0.10.2":
    raise ValueError("unexpected control version")
t = np.linspace(0, 5, 101)
out = c.step_response(c.tf([1], [1, 1]), T=t)
print(json.dumps({
    "schema": 1, "case_id": "control-first-order", "kernel": "control.step_response",
    "control": c.__version__, "numpy": np.__version__, "scipy": scipy.__version__,
    "times": out.time.tolist(), "response": np.asarray(out.outputs).tolist(),
}, allow_nan=False, sort_keys=True, separators=(",", ":")))
