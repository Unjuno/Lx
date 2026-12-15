"""Smoke for a future genuine QuTiP 5.2.0 build; no replacement data layer."""
import hashlib
import json
import sys

ENTRIES = [[1 + 2j, 2 - 1j], [3j, -2 + 1j]]
EXPECTED = [[14 + 0j, 3 + 1j], [3 - 1j, 10 + 0j]]


def complex_pairs(matrix):
    return [[[int(v.real), int(v.imag)] for v in row] for row in matrix]


def reference():
    matrix = [[sum(ENTRIES[k][i].conjugate() * ENTRIES[k][j] for k in range(2))
               for j in range(2)] for i in range(2)]
    if matrix != EXPECTED or sum(matrix[i][i] for i in range(2)) != 24:
        raise ValueError("independent complex arithmetic reference")
    return matrix


def genuine():
    import qutip
    from qutip import Qobj

    if qutip.__version__ != "5.2.0" or Qobj.__module__ != "qutip.core.qobj":
        raise RuntimeError("not the intended public QuTiP Qobj")
    source = sys.modules[Qobj.__module__]
    raw = source.__spec__.loader.get_data(source.__file__)
    git_blob = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
    if git_blob != "a9f1e6cd40f0ccf696c4b1bfce31940f928ca4f5":
        raise RuntimeError("Qobj implementation does not match the pinned source")
    a = Qobj(ENTRIES, dims=[[2], [2]], dtype="dense")
    if type(a.data).__module__ != "qutip.core.data.dense" or type(a.data).__name__ != "Dense":
        raise RuntimeError("not the genuine QuTiP Dense implementation")
    gram = a.dag() @ a
    matrix = gram.full().tolist()
    if matrix != reference() or not gram.isherm or gram.dims != [[2], [2]] or gram.tr() != 24:
        raise ValueError("public Qobj result mismatch")
    return {"variant": "real_qobj", "qutip": qutip.__version__, "qobj_git_blob": git_blob,
            "matrix": complex_pairs(matrix), "trace": 24, "dtype": type(a.data).__name__}


if __name__ == "__main__":
    if sys.argv[1:] == ["--oracle-only"]:
        result = {"variant": "oracle_only", "qutip_executed": False,
                  "matrix": complex_pairs(reference()), "trace": 24}
    elif len(sys.argv) == 1:
        result = genuine()
    else:
        raise ValueError("usage: qobj_next.py [--oracle-only]")
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
