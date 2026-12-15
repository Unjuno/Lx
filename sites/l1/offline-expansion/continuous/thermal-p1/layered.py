"""One nonuniform P1 thermal fixture. scikit-fem reference basis and SciPy sparse."""
import json
import sys
import hashlib
import numpy as np
import scipy
from scipy.sparse import coo_array

ZIP_SHA = "432ddf46a60c99fbb6f51a48654a69d90d302f48157b908cad5a0c4572c61d83"
if sys.platform == "wasi":
    source_zip = "/work/project.zip"
else:
    source_zip = sys.argv[1]
with open(source_zip, "rb") as f:
    raw = f.read(20102)
if len(raw) != 20101 or hashlib.sha256(raw).hexdigest() != ZIP_SHA:
    raise RuntimeError("expected the pinned scikit-fem reference basis slice")
sys.path.insert(0, source_zip)
from lx_tri.element.element_tri.element_tri_p1 import ElementTriP1
if not sys.modules[ElementTriP1.__module__].__file__.startswith(source_zip + "/lx_tri/"):
    raise RuntimeError("basis was not loaded from the read-only fixture ZIP")

X = (0., .125, .5, 1., 1.25, 1.75, 2.)
Y = (0., .25, .375, .875, 1.)
N = len(X) * len(Y)


def stiffness():
    # Assemble every triangular element independently, then sum shared entries.
    rows, cols, data = [], [], []
    pts = [(x, y) for x in X for y in Y]
    stride = len(Y)
    element = ElementTriP1()
    reference = np.array([[1. / 3.], [1. / 3.]])
    shape = [element.lbasis(reference, i) for i in range(3)]
    if not np.allclose([float(phi[0]) for phi, _ in shape], [1. / 3.] * 3, rtol=0., atol=1.e-14):
        raise ArithmeticError("not an affine nodal triangle")
    grad = [(float(g[0, 0]), float(g[1, 0])) for _, g in shape]
    for i, (x0, x1) in enumerate(zip(X, X[1:])):
        k = 1. if x1 <= 1. else 4.
        for j in range(stride - 1):
            a = stride * i + j
            b, c, d = a + stride, a + 1, a + stride + 1
            for tri in ((a, b, c), (c, b, d)):
                (u, v), (s, t), (w, z) = (pts[n] for n in tri)
                twice_area = (s - u) * (z - v) - (w - u) * (t - v)
                if not twice_area > 0.:
                    raise ArithmeticError("reversed or degenerate cell")
                # Map the actual element gradients by det(J) * J^(-T).
                g = [((z - v) * gx - (t - v) * gy, (u - w) * gx + (s - u) * gy)
                     for gx, gy in grad]
                for m, (gx, gy) in zip(tri, g):
                    for n, (hx, hy) in zip(tri, g):
                        rows.append(m)
                        cols.append(n)
                        data.append(k * (gx * hx + gy * hy) / (2. * twice_area))
    return coo_array((data, (rows, cols)), shape=(N, N)).tocsr()


def solve():
    # Conjugate gradients projected onto interior and insulated-edge DOFs.
    mat = stiffness()
    edge = len(Y)
    temp = np.zeros(N)
    temp[:edge], temp[-edge:] = 10., 30.
    r = -(mat @ temp)
    r[:edge] = r[-edge:] = 0.
    p = r.copy()
    rr = float(r @ r)
    for _ in range(4 * N):
        if rr <= 1.e-22:
            break
        ap = mat @ p
        ap[:edge] = ap[-edge:] = 0.
        curvature = float(p @ ap)
        if not curvature > 0.:
            raise ArithmeticError("non-positive free stiffness")
        step = rr / curvature
        temp += step * p
        r -= step * ap
        rr_next = float(r @ r)
        p = r + (rr_next / rr) * p
        rr = rr_next
    # Recompute reactions rather than trusting the iterated residual.
    reaction = mat @ temp
    if not float(np.abs(reaction[edge:-edge]).max()) < 1.e-9:
        raise ArithmeticError("interior residual too large")
    return temp, reaction


def report(temp, reaction):
    edge = len(Y)
    return {
        "dofs": N, "triangles": 2 * (len(X) - 1) * (len(Y) - 1),
        "outward_w": [-float(reaction[:edge].sum()), -float(reaction[-edge:].sum())],
        "dirichlet_w_k": float(temp @ reaction),
        "max_free_residual_w": float(np.abs(reaction[edge:-edge]).max()),
        "temperature_by_x_y_c": temp.reshape(len(X), len(Y)).tolist(),
    }


if __name__ == "__main__":
    if sys.platform == "wasi" and (scipy.__version__, np.__version__) != ("1.18.1", "2.5.4"):
        raise RuntimeError("wrong archive libraries")
    print(json.dumps(report(*solve()), sort_keys=True, separators=(",", ":"), allow_nan=False))
