"""Independent oracle for the fixed legacy LX scientific example.

Uses no guest code or numerical libraries. Runtime and receipt identity are
separate checks performed by the admission/certification tools.
"""
import json
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256

CASE_ID = "numpy-scipy-pandas"
# Original data from recovery/linux-cpu/verify_linux_cpu.py at eb36f74e.
PINNED_INPUT = (
    b'{"schema":1,"cases":[{"id":"numpy-scipy-pandas","matrix":[[3,1],[1,2]],'
    b'"rhs":[9,8],"keys":["a","a","b"],"values":[1,2,4]}]}\n'
)
INPUT_SHA256 = sha256(PINNED_INPUT).hexdigest()
KERNELS = {
    "solve": "scipy.linalg.solve",
    "groupby": "pandas.DataFrame.groupby.sum",
}

def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _exact(value):
    if type(value) is int:
        _require(abs(value) <= 100, "solution number out of bounds")
    else:
        _require(type(value) is Decimal and value.is_finite()
                 and abs(value) <= 100 and abs(value.as_tuple().exponent) <= 100,
                 "invalid JSON solution number")
    return Fraction(value)


def check_result(solution, groups):
    # Derived independently of SciPy by Cramer's rule, without loading guest code.
    a, b, c, d, e, f = map(Fraction, (3, 1, 1, 2, 9, 8))
    det = a*d - b*c
    expected = ((e*d-b*f)/det, (a*f-e*c)/det)
    _require(type(solution) is list and len(solution) == len(expected),
             "invalid solution shape")
    x, y = (_exact(v) for v in solution)
    error = max(abs(x-expected[0]), abs(y-expected[1]))
    residual = max(abs(a*x+b*y-e), abs(c*x+d*y-f))
    tol = Fraction(1, 10**12)
    _require(error <= tol and residual <= tol, "linear solve reference mismatch")
    expected_groups = {}
    for k, v in (("a", 1), ("a", 2), ("b", 4)):
        expected_groups[k] = expected_groups.get(k, 0) + v
    _require(type(groups) is dict and groups.keys() == expected_groups.keys()
             and all(type(v) is int for v in groups.values())
             and groups == expected_groups, "groupby reference mismatch")
    return {"absolute_error": str(error), "max_abs_residual": str(residual),
            "expected_solution": [str(v) for v in expected],
            "expected_group_sums": expected_groups}


def check_results(cases, out):
    reference = json.loads(PINNED_INPUT)["cases"]
    encoded = json.dumps(cases, sort_keys=True, separators=(",", ":"))
    _require(encoded == json.dumps(reference, sort_keys=True, separators=(",", ":")),
             "not the fixed original scientific fixture")
    keys = {"schema", "outcome", "numpy", "scipy", "pandas",
            "kernels", "cases", "input_sha256"}
    _require(type(out) is dict and out.keys() == keys
             and type(out["schema"]) is int and out["schema"] == 1
             and out["outcome"] == "passed" and out["kernels"] == KERNELS,
             "invalid legacy result schema")
    _require(out["input_sha256"] == INPUT_SHA256, "result input SHA-256 mismatch")
    versions = {k: out[k] for k in ("numpy", "scipy", "pandas")}
    _require(all(type(v) is str and 0 < len(v) <= 64 for v in versions.values()),
             "missing library version")
    results = out["cases"]
    _require(type(results) is list and len(results) == 1, "one result case required")
    row = results[0]
    _require(type(row) is dict and row.keys() == {"id", "solution", "groups"}
             and row["id"] == CASE_ID, "wrong result case")
    return {"case_id": CASE_ID, "input_sha256": INPUT_SHA256,
            "reported_versions": versions, **check_result(row["solution"], row["groups"])}
