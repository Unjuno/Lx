"""Archived Autograd fallback: explicit backend, no PyTorch or JAX shim."""
import json
import math
import sys
from importlib.metadata import version
import autograd
import autograd.numpy as np
from autograd import value_and_grad, hessian


def derivatives(design, target, coefficients):
    """Return the residual loss, gradient and Hessian with interaction penalty."""
    def matrix(rows):
        if not isinstance(rows, (list, tuple)) or not 1 <= len(rows) <= 64:
            raise ValueError("need 1 to 64 observations")
        return [vector(row, 2) for row in rows]

    def vector(row, size):
        if not isinstance(row, (list, tuple)) or len(row) != size:
            raise ValueError("shape")
        if any(type(x) not in (int, float) or abs(x) > 1e6 or not math.isfinite(x) for x in row):
            raise ValueError("expected finite bounded real data")
        return [float(x) for x in row]

    a = np.array(matrix(design))
    b = np.array(vector(target, len(a)))
    w = np.array(vector(coefficients, 2))

    def loss(z):
        return np.sum((np.dot(a, z) - b) ** 2) + (z[0] * z[1]) ** 2

    value, derivative = value_and_grad(loss)(w)
    curvature = hessian(loss)(w)
    return [float(value), derivative.tolist(), curvature.tolist()]


if __name__ == "__main__":
    if sys.platform == "wasi" and autograd.__file__ != "/usr/local/lib/python315.zip/autograd/__init__.py":
        raise RuntimeError("expected bundled Autograd")
    if version("autograd") != "1.9.1":
        raise RuntimeError("requires Autograd 1.9.1")
    actual = derivatives([[1, -2], [2, 1], [3, 0]], [1, 0, 4], [1.5, -0.5])
    expected = [9.3125, [16.75, -3.25], [[28.5, -3.0], [-3.0, 14.5]]]
    if actual != expected:
        raise ArithmeticError("gradient or Hessian mismatch")
    print(json.dumps({"autograd": version("autograd"), "observed": actual},
                     allow_nan=False, separators=(",", ":")))
