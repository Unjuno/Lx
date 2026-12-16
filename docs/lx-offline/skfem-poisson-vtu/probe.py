"""LX port of engineering-v1's 81-DOF finite-element VTU workflow."""
from __future__ import annotations
from base64 import b64encode
from io import StringIO
import json
import sys
import zlib
if sys.platform == "wasi":
    sys.path[:0] = ["/work/project.zip", "/work/dependencies.zip"]
import meshio
import numpy as np
from scipy.sparse.linalg import spsolve
from skfem import MeshTri, Basis, ElementTriP1, asm, condense, LinearForm, Functional
from skfem.models.poisson import laplace

cfg = json.loads(b'{"refinement":3,"amplitude":2.0}')
mesh = MeshTri().refined(cfg["refinement"])
basis = Basis(mesh, ElementTriP1(), intorder=5)


@LinearForm
def load(v, w):
    return cfg["amplitude"] * 2 * np.pi**2 * np.sin(np.pi*w.x[0]) * np.sin(np.pi*w.x[1]) * v


@Functional
def error(w):
    return (w.uh - cfg["amplitude"] * np.sin(np.pi*w.x[0]) * np.sin(np.pi*w.x[1]))**2


A, f, x, I = condense(asm(laplace, basis), asm(load, basis), D=basis.get_dofs())
x[I] = spsolve(A, f)
l2 = float(np.sqrt(error.assemble(basis, uh=basis.interpolate(x))))
points = np.column_stack((mesh.p.T, np.zeros(mesh.p.shape[1])))
buf = StringIO()
meshio.write(buf, meshio.Mesh(points, [("triangle", mesh.t.T)], point_data={"u": x}), file_format="vtu")
vtu = buf.getvalue().encode("utf-8")
reread = meshio.read(StringIO(vtu.decode("utf-8")), file_format="vtu")
if not (np.array_equal(reread.points, points) and np.array_equal(reread.cells_dict["triangle"], mesh.t.T)
        and np.array_equal(reread.point_data["u"], x)):
    raise ValueError("VTU readback mismatch")
print(json.dumps({"dofs": int(basis.N), "triangles": int(mesh.t.shape[1]), "l2_error": l2,
                  "vtu_zlib_base64": b64encode(zlib.compress(vtu, 9)).decode("ascii")},
                 sort_keys=True, separators=(",", ":"), allow_nan=False))
