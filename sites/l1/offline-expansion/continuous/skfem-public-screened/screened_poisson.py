"""Official scikit-fem API: variable-coefficient screened Poisson P1."""
import hashlib
import json
import os
import sys

path = "/work/project.zip" if sys.platform == "wasi" else os.path.abspath(sys.argv[1])
with open(path, "rb") as f:
    archive = f.read(262145)
if len(archive) != 143459 or hashlib.sha256(archive).hexdigest() != "fe0850140026bcb149f7ae50c9460e053621d1a341feb72e8664c3e892ee2525":
    raise RuntimeError("unexpected exact scikit-fem archive")
sys.path.insert(0, path)

try:
    import numpy as np
    from skfem import (Basis, BilinearForm, ElementTriP1, LinearForm, MeshTri,
                       asm, condense, solve, solver_iter_pcg)
    from skfem.helpers import dot, grad
except ImportError as e:
    print(json.dumps({"phase": "import_failed", "dependency": e.name,
                      "error": str(e)[:300]}, sort_keys=True))
    raise SystemExit(3) from None

core = sys.modules["skfem"]
if core.__version__ != "unknown" or not core.__file__.startswith(path + "/skfem/"):
    raise RuntimeError("unexpected scikit-fem source")
if sys.platform == "wasi" and np.__version__ != "2.5.4":
    raise RuntimeError("unexpected archived NumPy version")

mesh = MeshTri.init_tensor(np.array([0, 1, 2, 4]), np.array([0, 1, 3, 4]))
basis = Basis(mesh, ElementTriP1(), intorder=4)


@BilinearForm
def screened(u, v, w):
    x, y = w.x
    return (1 + x + 2 * y) * dot(grad(u), grad(v)) + (2 + x / 8) * u * v


@LinearForm
def load(v, w):
    x, y = w.x
    return (2 + x + 3 * y) * v


matrix = asm(screened, basis)
rhs = asm(load, basis)
boundary = mesh.boundary_nodes()
values = basis.doflocs[0] / 2 - basis.doflocs[1] / 4
reduced, force, expansion, free = condense(matrix, rhs, x=values.copy(), D=boundary)
result = solve(reduced, force, expansion, free,
               solver=solver_iter_pcg(rtol=1.e-13, atol=1.e-13, maxiter=32))
residual = float(np.max(np.abs((matrix @ result - rhs)[free])))

print(json.dumps({
    "phase": "solved", "upstream_source_tag": "11.0.0", "distribution_metadata_version": core.__version__, "format": matrix.format,
    "elements": int(mesh.nelements), "dofs": int(basis.N), "free": free.tolist(),
    "matrix": matrix.toarray().round(12).tolist(), "rhs": rhs.tolist(),
    "solution": result.tolist(), "free_residual": residual,
}, sort_keys=True, separators=(",", ":"), allow_nan=False))
