"""Damped qubit with a prescribed phase history and original QuTiP components."""
import hashlib
import json
import math
import sys
import numpy as np

ZIP_SHA = "582ca11a08285f4966bbc64901854691f62b7305fb1c90b8bb5f492e099c81f8"
source_zip = "/work/project.zip" if sys.platform == "wasi" else sys.argv[1]
with open(source_zip, "rb") as f:
    raw = f.read(18433)
if len(raw) != 18432 or hashlib.sha256(raw).hexdigest() != ZIP_SHA:
    raise RuntimeError("wrong QuTiP source slice")
sys.path.insert(0, source_zip)
from lx_qt._noise import PreSetWiener
from lx_qt.verner7efficient import vern7_coeff

for name in ("lx_qt._noise", "lx_qt.verner7efficient"):
    if not sys.modules[name].__file__.startswith(source_zip + "/lx_qt/"):
        raise RuntimeError("unexpected source path")
if sys.platform == "wasi" and np.__version__ != "2.5.4":
    raise RuntimeError("wrong NumPy version")


def evolve():
    dt = .25
    prescribed = np.array([[.25, -.25, .5, 0.]])
    noise = PreSetWiener(prescribed, np.arange(5) * dt, 1, False, False)
    if vern7_coeff["order"] != 7:
        raise ArithmeticError("wrong table")
    a, b = vern7_coeff["a"], vern7_coeff["b"]
    rho = np.full((2, 2), .5, dtype=complex)
    jump = np.array([[0., 1.], [0., 0.]], dtype=complex)
    adj = jump.conjugate().T
    projector = adj @ jump
    gamma = math.log(4.)
    steps = 12
    h = dt / steps
    records = []
    for n in range(4):
        inc = float(noise.dW(n * dt, 1)[0, 0, 0])
        H = (math.pi * inc / dt) * projector
        for _ in range(steps):
            stages = []
            for s in range(len(b)):
                state = rho.copy()
                for j in range(s):
                    if a[s, j]:
                        state += (h * a[s, j]) * stages[j]
                commutator = H @ state - state @ H
                damp = jump @ state @ adj - .5 * (projector @ state + state @ projector)
                stages.append(-1j * commutator + gamma * damp)
            for coeff, slope in zip(b, stages):
                rho += (h * coeff) * slope
        if not np.allclose(rho.conj().T, rho, rtol=0., atol=1.e-12):
            raise ArithmeticError("non-Hermitian state")
        if abs(np.trace(rho) - 1.) > 1.e-12:
            raise ArithmeticError("trace changed")
        records.append({
            "rho_re": rho.real.tolist(),
            "rho_im": rho.imag.tolist(),
            "purity": float(np.trace(rho @ rho).real),
        })
    try:
        noise.dW(1., 1)
    except ValueError:
        pass
    else:
        raise ArithmeticError("out-of-range increment accepted")
    return records


if __name__ == "__main__":
    print(json.dumps(evolve(), separators=(",", ":"), sort_keys=True, allow_nan=False))
