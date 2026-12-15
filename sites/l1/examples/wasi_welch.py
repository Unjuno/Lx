"""A fixed unequal-variance analysis using the existing lxscience ZIP, not a new test implementation."""

import json
import math
import sys
import lxscience as lx

A = (5.75, 6.75, 7.75, 8.75)
B = (0, 1, 1, 2, 4, 10)
EXPECTED = (2.5944877065862793, 0.0374328326254381, 6.633596642383089)
MIN_EXPECTED = (0.0, 1.0, 25/17)


def near(actual, expected):
    if len(actual) != len(expected) or not all(
        math.isclose(a, e, rel_tol=3e-11, abs_tol=1e-13)
        for a, e in zip(actual, expected)
    ):
        raise ValueError("Welch result differs from the independent reference")


def run_case():
    if lx.__version__ != "0.1.0" or (
        sys.platform == "wasi" and not lx.__file__.startswith("/work/dependency-")
    ):
        raise RuntimeError("wrong lxscience ZIP")
    result = lx.welch_ttest(A, B)
    near(result, EXPECTED)
    near(lx.welch_ttest(B, A), (-EXPECTED[0], *EXPECTED[1:]))
    scale = math.ldexp(1.0, 300)
    near(lx.welch_ttest([scale*x for x in A], [scale*x for x in B]), EXPECTED)
    # At minimum valid n, equal means give t=0 and p=1 even with unequal variance.
    near(lx.welch_ttest((-1, 1), (-2, 2)), MIN_EXPECTED)
    invalid = (
        ((1,), B),                   # below the sample-count minimum
        ((0,) * 16385, B),           # above the vector-size cap
        (((1, 2), (3, 4)), B),       # rank two is not a sample vector
        ((1+1j, 2), B),              # non-real values
        ((float("inf"), 2), B),      # non-finite numbers
        ((False, True), B),          # booleans are not numeric observations
    )
    for x, y in invalid:
        try:
            lx.welch_ttest(x, y)
        except ValueError:
            pass
        else:
            raise ValueError("invalid sample accepted")
    out = {k: round(v, 12) for k, v in result._asdict().items()}
    return {"welch": out, "invariance_checks": 2,
            "minimum_n_checks": 1, "invalid_rejections": len(invalid)}


if __name__ == "__main__":
    print(json.dumps(run_case(), sort_keys=True, separators=(",", ":")))
