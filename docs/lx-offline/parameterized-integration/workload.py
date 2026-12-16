"""Bounded JSON workloads for LX SciPy tanhsinh and nsum."""
import json
import math
from decimal import Decimal, localcontext
from pathlib import Path
import re
import sys

MAX_BYTES = 8192
MAX_CASES = 6


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def object_from_pairs(items):
    out = {}
    for key, value in items:
        require(key not in out, f"duplicate key: {key}")
        out[key] = value
    return out


def rejected_constant(name):
    raise ValueError(f"invalid JSON value: {name}")


def real(record, key, lo, hi):
    value = record[key]
    require(type(value) in (int, Decimal), f"{key}: expected a number")
    d = Decimal(value)
    require(d.is_finite() and lo <= d <= hi and len(d.as_tuple().digits) <= 20 and d.as_tuple().exponent >= -20,
            f"{key}: out of bounds")
    return d


def integer(record, key, lo, hi):
    value = record[key]
    require(type(value) is int and lo <= value <= hi, f"{key}: integer out of bounds")
    return value


def read_workload(blob):
    require(0 < len(blob) <= MAX_BYTES, "input size")
    doc = json.loads(blob.decode("utf-8"), parse_float=Decimal, parse_constant=rejected_constant,
                     object_pairs_hook=object_from_pairs)
    require(type(doc) is dict and set(doc) == {"schema", "cases"}
            and type(doc["schema"]) is int and doc["schema"] == 1, "unknown input schema")
    cases = doc["cases"]
    require(type(cases) is list and 1 <= len(cases) <= MAX_CASES, "expected 1–6 cases")
    ids = set()
    normalized = []
    for row in cases:
        require(type(row) is dict, "invalid case")
        name, kind = row.get("id"), row.get("kind")
        require(type(name) is str and re.fullmatch(r"[a-zA-Z0-9_-]{1,24}", name)
                and name not in ids, "invalid or duplicate case id")
        ids.add(name)
        if kind == "logistic_gaussian":
            require(set(row) == {"id", "kind", "center", "scale", "intercept", "slope", "log_weight"},
                    f"{name}: unexpected Gaussian fields")
            center = real(row, "center", -1000, 1000)
            scale = real(row, "scale", Decimal("1e-6"), 1000)
            intercept = real(row, "intercept", -10**9, 10**9)
            slope = real(row, "slope", -10**6, 10**6)
            log_weight = real(row, "log_weight", -1200, 1200)
            with localcontext() as ctx:
                ctx.prec = 60
                a, b = intercept + slope * center, slope * scale
            require(abs(a) <= 12 and abs(b) <= 12, f"{name}: |normalized intercept/slope| exceeds 12")
            normalized.append(dict(id=name, kind=kind, a=a, b=b, scale=scale, log_weight=log_weight))
        elif kind == "power_sum":
            require(set(row) == {"id", "kind", "start", "shift", "power", "weight"},
                    f"{name}: unexpected series fields")
            normalized.append(dict(
                id=name, kind=kind, start=integer(row, "start", 1, 64),
                shift=integer(row, "shift", 0, 64), power=integer(row, "power", 3, 12),
                weight=real(row, "weight", Decimal("1e-3"), 1000),
            ))
        else:
            raise ValueError(f"{name}: unsupported model")
    return normalized


def result_row(row, values, result):
    status, nfev = int(result.status), int(result.nfev)
    base = dict(id=row["id"], kind=row["kind"], status=status, nfev=nfev)
    if not 0 < nfev <= 16384:
        return dict(base, state="failed", reason="evaluation-budget")
    if status != 0 or not bool(result.success):
        return dict(base, state="failed", reason="nonconvergence")
    if not all(math.isfinite(v) for v in values.values()):
        return dict(base, state="failed", reason="nonfinite-result")
    return dict(base, state="ok", **values)


def solve(cases):
    import numpy as np
    import scipy
    from scipy.integrate import nsum, tanhsinh

    def solve_one(row):
        if row["kind"] == "logistic_gaussian":
            a, b = float(row["a"]), float(row["b"])

            def log_kernel(z):
                with np.errstate(over="ignore", invalid="ignore"):
                    return np.where(np.isfinite(z), -z*z/2 - np.logaddexp(0, -(a+b*z)), -np.inf)

            result = tanhsinh(log_kernel, -np.inf, np.inf, log=True,
                              rtol=math.log(1e-11), maxlevel=10)
            latent = float(result.integral)
            value = float(row["log_weight"]) + math.log(float(row["scale"])) + latent
            values = dict(value=value, log_kernel_mass=latent)
        else:
            weight, shift, power = float(row["weight"]), row["shift"], row["power"]

            # Subtract each midpoint term from its unit-cell integral.
            # The positive correction decays two powers faster. Cancel the
            # constant algebraically before evaluating at small v=1/(4*x*x).
            m = power - 1
            coeff = [math.comb(m, 2*j + 1) / m - (-1)**j * math.comb(m, j)
                     for j in range(1, m + 1)]

            def correction(k):
                x = np.asarray(k, dtype=float) + shift
                v = (0.5/x)**2
                return weight * x**(-power) * v * np.polynomial.polynomial.polyval(v, coeff) / (1-v)**m

            result = nsum(correction, float(row["start"]), np.inf, maxterms=4096,
                          tolerances={"rtol": 5e-9})
            baseline = weight * (row["start"]+shift-0.5)**(-m) / m
            values = dict(value=baseline-float(result.sum))
        return result_row(row, values, result)

    rows = []
    for row in cases:
        try:
            results = solve_one(row)
        except (ValueError, FloatingPointError, OverflowError, RuntimeError) as exc:
            results = dict(id=row["id"], kind=row["kind"], state="failed",
                           reason="solver-exception", detail=str(exc)[:120])
        rows.append(results)
    outcome = "passed" if all(r["state"] == "ok" for r in rows) else "failed"
    return dict(schema=1, scipy=scipy.__version__, outcome=outcome, cases=rows)


def main():
    path = Path("/work/workload.json") if sys.platform == "wasi" else Path(sys.argv[1])
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    result = solve(read_workload(data))
    if sys.platform == "wasi":
        require(result["scipy"] == "1.18.1", "unexpected guest SciPy")
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    if result["outcome"] != "passed":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
