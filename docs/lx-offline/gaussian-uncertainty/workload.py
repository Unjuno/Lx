"""Joint and either exceedance risk for two correlated Gaussian margins."""
from decimal import Decimal
from math import exp, isfinite, log, pi, sqrt
import json
import re

MAX_BYTES = 8192
MAX_CASES = 6
MAX_EVALUATIONS = 8192
LOG_TOLERANCE = log(2e-11)
LOG_ROOT_2PI = 0.5 * log(2 * pi)


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def rejected_constant(_):
    raise ValueError("nonfinite number")


def object_from_pairs(items):
    out = {}
    for k, v in items:
        require(k not in out, "duplicate JSON key")
        out[k] = v
    return out


def bounded(value, lo, hi, name):
    require(type(value) in (int, Decimal), name + " must be a JSON number")
    d = Decimal(value)
    digits = d.as_tuple()
    require(d.is_finite() and Decimal(lo) <= d <= Decimal(hi)
            and len(digits.digits) <= 18 and -16 <= digits.exponent <= 2,
            name + " outside supported value or precision")
    return d


def read_workload(data):
    require(type(data) is bytes and 0 < len(data) <= MAX_BYTES, "invalid workload size")
    try:
        p = json.loads(data.decode("utf-8"), parse_float=Decimal, parse_constant=rejected_constant,
                       object_pairs_hook=object_from_pairs)
    except (UnicodeError, RecursionError) as e:
        raise ValueError("invalid workload JSON") from e
    require(type(p) is dict and set(p) == {"schema", "cases"} and type(p["schema"]) is int
            and p["schema"] == 1 and type(p["cases"]) is list and 1 <= len(p["cases"]) <= MAX_CASES,
            "invalid workload schema or case count")
    cases, ids = [], set()
    for row in p["cases"]:
        require(type(row) is dict and set(row) == {"id", "a", "b", "rho"}, "invalid case keys")
        name = row["id"]
        require(type(name) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,48}", name)
                and name not in ids, "invalid or repeated case ID")
        ids.add(name)
        cases.append({"id": name, "a": bounded(row["a"], 0, 5, "a"),
                      "b": bounded(row["b"], 0, 5, "b"),
                      "rho": bounded(row["rho"], "-0.9", "0.9", "rho")})
    return cases


def solve(cases):
    import numpy as np
    import scipy
    from scipy.integrate import tanhsinh
    from scipy.special import log_ndtr

    rows = []
    for case in cases:
        a, b, rho = (float(case[k]) for k in ("a", "b", "rho"))
        sigma = sqrt((1 - rho) * (1 + rho))

        def kernel(x):
            # Conditional survival of Y given X=x; SciPy's log CDF stays finite
            # where subtracting a CDF from one would lose the entire tail.
            with np.errstate(over="ignore", under="ignore"):
                z = (rho*x-b)/sigma if rho else -b
                return -0.5*x*x - LOG_ROOT_2PI + log_ndtr(z)

        row = {"id": case["id"]}
        try:
            r = tanhsinh(kernel, a, np.inf, log=True, rtol=LOG_TOLERANCE, maxlevel=8)
            status, nfev = int(r.status), int(r.nfev)
            row.update(status=status, nfev=nfev)
            log_joint = float(r.integral)
            if status or not r.success:
                row.update(state="failed", reason="nonconvergence")
            elif not 0 < nfev <= MAX_EVALUATIONS:
                row.update(state="failed", reason="evaluation-budget")
            elif not isfinite(log_joint) or log_joint >= 0:
                row.update(state="failed", reason="invalid-integral")
            else:
                joint = exp(log_joint)
                ra, rb = exp(float(log_ndtr(-a))), exp(float(log_ndtr(-b)))
                either = ra + rb - joint
                if not (0 < joint <= min(ra, rb) * (1+1e-12)
                        and max(ra, rb) <= either * (1+1e-12) <= 1+1e-12):
                    row.update(state="failed", reason="probability-bounds")
                else:
                    row.update(state="ok", joint_probability=joint, log_joint_probability=log_joint,
                               either_probability=either, marginal_a=ra, marginal_b=rb)
        except (ArithmeticError, ValueError):
            row.update(state="failed", reason="solver-exception")
        rows.append(row)
    return {"schema":1, "outcome":"passed" if all(q["state"]=="ok" for q in rows) else "failed",
            "scipy":scipy.__version__, "cases":rows}
