"""Fixed spin-orbit and elasticity workloads in one local, isolated WASI guest."""
import hashlib
import json
import sys

import numpy as np


def verified_zip(path, length, digest):
    with open(path, "rb") as f:
        raw = f.read(length + 1)
    if len(raw) != length or hashlib.sha256(raw).hexdigest() != digest:
        raise RuntimeError("wrong component source archive")
    return path


if sys.platform == "wasi":
    if np.__version__ != "2.5.4":
        raise RuntimeError("wrong NumPy version")
    spin_zip, stress_zip = "/work/project.zip", "/work/dependencies.zip"
else:
    spin_zip, stress_zip = sys.argv[1:]

sys.path[:0] = [
    verified_zip(spin_zip, 16889, "1f174fe23c3f6a285cf577e910db099a21db9943d3103c0bcacae28827911b48"),
    verified_zip(stress_zip, 49021, "9ec4a84ec43a9156e867f61e69d2f1e0ee0f3902833ef7a9037211b885c9ebf3"),
]
from lx_cg.cg import cg_spin
from lx_ase import stress

if not sys.modules["lx_cg.cg"].__file__.startswith(spin_zip + "/lx_cg/"):
    raise RuntimeError("unexpected PySCF source path")
if not stress.__file__.startswith(stress_zip + "/lx_ase/"):
    raise RuntimeError("unexpected ASE source path")


def spin_orbit():
    ell = 2
    product = [(m, s2) for m in range(-ell, ell + 1) for s2 in (1, -1)]
    coupled = [(j2, mj2) for j2 in (3, 5) for mj2 in range(-j2, j2 + 1, 2)]
    C = np.zeros((len(product), len(coupled)))
    values = []
    for j, (j2, mj2) in enumerate(coupled):
        for i, (m, s2) in enumerate(product):
            if 2 * m + s2 == mj2:
                C[i, j] = cg_spin(ell, j2, mj2, s2)
        J = j2 * .5
        values.append(.5 * (J * (J + 1) - ell * (ell + 1) - .75))
    orth = float(np.max(np.abs(C.T @ C - np.eye(len(product)))))
    H = (C * np.array(values)) @ C.T
    return {"eigenvalues": values, "operator": H.tolist(), "orthogonality": orth}


class TestCell:
    """An explicit constitutive relation, not ASE Atoms or an interatomic calculator."""

    def __init__(self):
        self.cell = np.eye(3)
        self.calls = 0

    def set_cell(self, cell, scale_atoms):
        if scale_atoms is not True:
            raise ValueError("expected homogeneous deformation")
        self.cell = np.array(cell, dtype=float, copy=True)

    def get_stress(self):
        self.calls += 1
        strain = (self.cell + self.cell.T) / 2. - np.eye(3)
        stress_tensor = 2. * np.trace(strain) * np.eye(3) + 6. * strain
        return stress.full_3x3_to_voigt_6_stress(stress_tensor)


def elastic_response():
    specimen = TestCell()
    tensor = stress.get_elasticity_tensor(specimen, h=1. / 1024.)
    strain = np.array([1., -2., 3., 4., -1., 2.]) / 64.
    F = stress.voigt_6_to_full_3x3_strain(strain)
    if not np.array_equal(stress.full_3x3_to_voigt_6_strain(F), strain):
        raise ArithmeticError("engineering shear mismatch")
    E = F - np.eye(3)
    response = np.einsum("klij,kl->ij", tensor, E)
    return {
        "stress_calls": specimen.calls,
        "stiffness": tensor.ravel().tolist(),
        "stress": stress.full_3x3_to_voigt_6_stress(response).tolist(),
        "energy_density": float(.5 * np.sum(E * response)),
    }


if __name__ == "__main__":
    print(json.dumps({"ase": elastic_response(), "pyscf": spin_orbit()},
                     sort_keys=True, separators=(",", ":"), allow_nan=False))
