"""Closed-form, dimensionless density matrices at four prescribed endpoints."""
import json
import math
import sys


def validate(rows):
    if type(rows) is not list or len(rows) != 4:
        raise ValueError("expected four endpoints")
    errors = []

    def close(x, y):
        if type(x) not in (int, float) or not math.isfinite(x) or abs(x - y) > 1.e-10:
            raise ValueError((x, y))
        errors.append(abs(x - y))

    half_root = math.sqrt(.5)
    phases = (complex(half_root, half_root), 1., 1j, 1j)
    for i, (phase, row) in enumerate(zip(phases, rows), 1):
        if type(row) is not dict or set(row) != {"rho_re", "rho_im", "purity"}:
            raise ValueError("wrong keys")
        # One independent amplitude-damping channel followed by phase rotation.
        survival = 2. ** (-i / 2)
        excited = .5 * survival
        c = .5 * math.sqrt(survival) * phase
        expected = [[1. - excited, c], [c.conjugate(), excited]]
        for key, part in (("rho_re", "real"), ("rho_im", "imag")):
            mat = row[key]
            if type(mat) is not list or len(mat) != 2 or any(
                    type(v) is not list or len(v) != 2 for v in mat):
                raise ValueError("wrong matrix dimensions")
            for r in range(2):
                for col in range(2):
                    close(mat[r][col], getattr(expected[r][col], part))
        close(row["purity"], 1. - .5 * survival * (1. - survival))
    return {"max_abs_error": max(errors), "checked_components": len(errors)}


if __name__ == "__main__":
    print(json.dumps(validate(json.load(sys.stdin)), sort_keys=True))
