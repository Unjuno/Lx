"""Offline guest fixture: only after genuine QuTiP and SciPy BLAS admission."""
import json
import numpy as np
import qutip as qt
from qutip.core.data import Dense


def record(q):
    if type(q) is not qt.Qobj:
        raise TypeError("public Qobj required")
    rows = [[[z.real, z.imag] for z in row] for row in q.full().tolist()]
    return [q.type, q.shape, q.dims, rows]


a = np.array([[1+2j, 3-4j], [5+6j, 7-8j]], dtype=np.complex128, order="C")
d = Dense(a, copy=False)
if not a.flags.c_contiguous or d.fortran:
    raise ValueError("C-order Dense required")
op = qt.Qobj(d, copy=False)
if type(op.data) is not Dense or op.data.fortran:
    raise ValueError("Qobj did not preserve C-order Dense")
source = record(op)
v = qt.operator_to_vector(op)
vector = record(v)
out = qt.vector_to_operator(v)
print(json.dumps([qt.__version__, source, vector, record(out)],
                 allow_nan=False, separators=(",", ":")))
