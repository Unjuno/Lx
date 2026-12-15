"""Two fixed CPU differentiation fixtures; no JAX/JIT/runtime changes."""
import json
from autograd import grad
import autograd.numpy as np


def squared_norm(x):
    return np.sum(x*x)


def coupled(x):
    transform = np.array([[2., -1.], [1., 3.]], dtype=np.float64)
    z = np.dot(transform, x)
    return np.sum(z*z) + x[0]*x[1]


def snapshot(fun, x, dtype):
    g = grad(fun)(x)
    if x.dtype.name != dtype or g.dtype.name != dtype or g.shape != (2,):
        raise ValueError("unexpected gradient dtype or shape")
    if not np.isfinite(g).all():
        raise ValueError("non-finite gradient")
    return {
        "input": x.tolist(), "input_dtype": x.dtype.name, "dtype": g.dtype.name,
        "shape": list(g.shape), "objective": float(fun(x)), "gradient": g.tolist(),
    }


legacy_x = np.array([1., 2.], dtype=np.float32)
x = np.array([2., -1.], dtype=np.float64)
result = {"legacy": snapshot(squared_norm, legacy_x, "float32"),
          "coupled": snapshot(coupled, x, "float64")}
direction = np.array([1.5, -0.25], dtype=np.float64)
step = 2.0**-12
result["coupled"]["direction"] = direction.tolist()
result["coupled"]["directional"] = float(
    (coupled(x+step*direction) - coupled(x-step*direction))/(2*step)
)
print(json.dumps(result, allow_nan=False, sort_keys=True, separators=(",", ":")))
