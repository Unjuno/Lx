"""Independent ladder-operator and exact Lamé tensor oracles."""
from fractions import Fraction as F
from itertools import product
import json
import math
import sys


def validate_spin(obj):
    if type(obj) is not dict or set(obj) != {"eigenvalues", "operator", "orthogonality"}:
        raise ValueError("wrong output schema")
    diffs = []

    def check(x, y):
        if type(x) not in (float, int) or not math.isfinite(x) or abs(x - y) > 1.e-12:
            raise ValueError((x, y))
        diffs.append(abs(x - y))

    def ten(v):
        if type(v) is not list or len(v) != 10:
            raise ValueError("wrong shell dimension")
        return v

    for v, target in zip(ten(obj["eigenvalues"]), [-1.5] * 4 + [1.] * 6):
        check(v, target)
    for i, row in enumerate(ten(obj["operator"])):
        m = i // 2 - 2
        spin = .5 if i % 2 == 0 else -.5
        for j, val in enumerate(ten(row)):
            target = 0.
            if i == j:
                target = m * spin
            elif spin > 0 and j == i + 3:
                target = math.sqrt(6 - m * (m + 1)) / 2
            elif spin < 0 and j == i - 3:
                target = math.sqrt(6 - m * (m - 1)) / 2
            check(val, target)
    check(obj["orthogonality"], 0.)
    if obj["orthogonality"] < 0.:
        raise ValueError("invalid norm")
    return {"checked_values": len(diffs), "max_abs_error": max(diffs)}


def validate_elastic(data):
    if type(data) is not dict or set(data) != {"stress_calls", "stiffness", "stress", "energy_density"}:
        raise ValueError("wrong output schema")
    expected = []
    for k, l, i, j in product(range(3), repeat=4):
        expected.append(2 * (i == j) * (k == l) + 3 * (
            (i == k) * (j == l) + (i == l) * (j == k)))
    for key, n in (("stiffness", 81), ("stress", 6)):
        if type(data[key]) is not list or len(data[key]) != n:
            raise ValueError("wrong shape")
    results = data["stiffness"] + data["stress"] + [data["energy_density"], data["stress_calls"]]
    expected += [F(x, 64) for x in (10, -8, 22, 12, -3, 6)] + [F(155, 8192), 18]
    for got, value in zip(results, expected):
        if type(got) not in (float, int) or got != value:
            raise ValueError((got, value))
    return {"exact_values": len(expected), "max_abs_error": 0}


def validate(data):
    if type(data) is not dict or set(data) != {"ase", "pyscf"}:
        raise ValueError("wrong combined output schema")
    return {"ase": validate_elastic(data["ase"]), "pyscf": validate_spin(data["pyscf"])}


if __name__ == "__main__":
    print(json.dumps(validate(json.load(sys.stdin)), sort_keys=True))
