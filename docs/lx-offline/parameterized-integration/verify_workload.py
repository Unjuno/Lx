"""Check bounded LX model workloads with independent directed Decimal bounds."""
import argparse
from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext
import json
from math import comb
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parent
D = Decimal
LOW = Context(prec=68, rounding=ROUND_FLOOR)
HIGH = Context(prec=68, rounding=ROUND_CEILING)
NEAR = Context(prec=68)
ONE = D(1)
GAUSS = (D(1), D(1), D(2), D(5), D(11))
LOGISTIC = (D(1), D(".25"), D(".25"), D(".375"), D(".75"))
PI_LO = D("3.141592653589793238462643383279502884197169399375105820974944")
PI_HI = D("3.141592653589793238462643383279502884197169399375105820974945")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def bracket(fn, value):
    mid = fn(value)
    return NEAR.next_minus(mid), NEAR.next_plus(mid)


def sigmoid_times_normal(z, a, b):
    # Grid/parameter arithmetic is exact at the working precision. Decimal
    # exp is correctly rounded; adjacent representables enclose each exp.
    f0, f1 = bracket(NEAR.exp, -z*z/2)
    e0, e1 = bracket(NEAR.exp, -(a + b*z))
    return LOW.divide(f0, HIGH.add(ONE, e1)), HIGH.divide(f1, LOW.add(ONE, e0))


def gaussian_interval(a, b):
    if b == 0:
        # Exact constant logistic factor times sqrt(2*pi), with pi bracketed.
        s0, s1 = sigmoid_times_normal(D(0), a, b)
        pi0 = bracket(NEAR.sqrt, 2*PI_LO)[0]
        pi1 = bracket(NEAR.sqrt, 2*PI_HI)[1]
        return LOW.multiply(s0, pi0), HIGH.multiply(s1, pi1), 0
    # Uniform global derivative bounds for e**(-z*z/2) and sigma(z)
    # sum_k choose(4,k) M_g[4-k] M_sigma[k] |b|**k bounds (g*sigma)''''.
    derivative = D(0)
    for k in range(5):
        term = HIGH.multiply(HIGH.power(abs(b), k), D(comb(4,k))*GAUSS[4-k]*LOGISTIC[k])
        derivative = HIGH.add(derivative, term)
    n = 8192
    while True:
        h = D(20) / n
        error = HIGH.divide(HIGH.multiply(HIGH.power(h, 4), 20*derivative), 180)
        if error <= D("3e-10"):
            break
        n *= 2
        check(n <= 65536, "Simpson oracle evaluation cap")
    low = high = D(0)
    for i in range(n+1):
        y0, y1 = sigmoid_times_normal(D(-10) + h*i, a, b)
        factor = 1 if i in (0,n) else (4 if i%2 else 2)
        low = LOW.add(low, LOW.multiply(y0, factor))
        high = HIGH.add(high, HIGH.multiply(y1, factor))
    low = LOW.multiply(low, LOW.divide(h, 3))
    high = HIGH.multiply(high, HIGH.divide(h, 3))
    # Outside ±10, 0 <= logistic <= 1 and the Gaussian tail is
    # <= 2*exp(-50)/10 (Mills' bound). Only the upper bound gets this mass.
    tail = HIGH.divide(bracket(NEAR.exp, D(-50))[1], 5)
    return LOW.subtract(low, error), HIGH.add(HIGH.add(high, error), tail), n+1


def series_interval(row):
    start, shift, p, weight = (row[k] for k in ("start", "shift", "power", "weight"))
    first = LOW.divide(weight, (start+shift)**p)
    integral = LOW.divide(weight, (p-1)*(start+shift)**(p-1))
    whole_lower = max(first, integral)
    n = start+511
    while True:
        # Integral-test bracketing for the positive decreasing original terms.
        tail0 = LOW.divide(weight, (p-1)*(n+1+shift)**(p-1))
        tail1 = HIGH.divide(weight, (p-1)*(n+shift)**(p-1))
        if HIGH.subtract(tail1, tail0) <= LOW.multiply(D("1e-9"), whole_lower):
            break
        n = start+2*(n-start+1)-1
        check(n-start+1 <= 65536, "series oracle evaluation cap")
    low = high = D(0)
    for k in range(start,n+1):
        den = (k+shift)**p
        low = LOW.add(low, LOW.divide(weight, den))
        high = HIGH.add(high, HIGH.divide(weight, den))
    return LOW.add(low, tail0), HIGH.add(high, tail1), n-start+1


def check_results(cases, report, expected_scipy="1.18.1"):
    check(report["schema"] == 1 and report["scipy"] == expected_scipy, "wrong schema/SciPy")
    rows = report["cases"]
    check(len(rows) == len(cases), "result count")
    failed = [f"{row.get('id', '?')}:{row.get('reason', 'unknown')}" for row in rows if row.get("state") != "ok"]
    check(report.get("outcome") == "passed" and not failed,
          "solver failed; no certification: " + ", ".join(failed))
    checked = []
    with localcontext() as ctx:
        ctx.prec = 80
        for case, row in zip(cases, rows):
            name, kind = case["id"], case["kind"]
            check(row["id"] == name and row["kind"] == kind, "result identity or order")
            check(row["status"] == 0 and type(row["nfev"]) is int and 0 < row["nfev"] <= 16384,
                  f"unsuccessful result: {name}")
            value = D(row["value"])
            check(value.is_finite(), f"nonfinite result: {name}")
            if kind == "logistic_gaussian":
                lower, upper, terms = gaussian_interval(case["a"], case["b"])
                check(lower > 0, f"{name}: nonpositive reference interval")
                latent = D(row["log_kernel_mass"])
                check(latent.is_finite(), f"nonfinite kernel: {name}")
                c0, c1 = bracket(NEAR.exp, latent)
                error = max(abs(c0-upper), abs(c1-lower))
                check(error <= D("2e-9"), f"{name}: normalized kernel exceeds absolute budget")
                scale0, scale1 = bracket(NEAR.ln, case["scale"])
                lo = LOW.add(LOW.add(case["log_weight"], scale0), bracket(NEAR.ln, lower)[0])
                hi = HIGH.add(HIGH.add(case["log_weight"], scale1), bracket(NEAR.ln, upper)[1])
                log_error = max(abs(value-lo), abs(value-hi))
                check(log_error <= D("1e-4"), f"{name}: log mass exceeds absolute budget")
                result = dict(kernel_abs_error_bound=str(error), log_mass_abs_error_bound=str(log_error))
            else:
                lower, upper, terms = series_interval(case)
                check(lower > 0 and value > 0, f"{name}: nonpositive series")
                bound = HIGH.divide(max(abs(value-lower), abs(value-upper)), lower)
                check(bound <= D("1e-7"), f"{name}: series exceeds relative budget")
                result = dict(relative_error_bound=str(bound))
            checked.append(dict(id=name, oracle_evaluations=terms, nfev=row["nfev"], **result))
    return dict(scipy=expected_scipy, cases=checked)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workload", type=Path)
    parser.add_argument("--host-scipy", help="check host-only diagnostics at a named version")
    parser.add_argument("--input-only", action="store_true")
    args = parser.parse_args()
    parse = runpy.run_path(str(ROOT / "workload.py"))["read_workload"]
    with args.workload.open("rb") as stream:
        cases = parse(stream.read(8193))
    if args.input_only:
        print(json.dumps({"case_ids": [case["id"] for case in cases]}))
        return
    reader = sys.stdin.buffer
    report = reader.read(4001)
    check(len(report) <= 4000, "report exceeds stdout limit")
    output = json.loads(report, parse_float=D)
    print(json.dumps(check_results(cases, output, args.host_scipy or "1.18.1"), sort_keys=True))


if __name__ == "__main__":
    main()
