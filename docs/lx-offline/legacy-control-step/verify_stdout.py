"""Independent response for the legacy textbook first-order example.
No NumPy, SciPy, or python-control is used to compute the reference.
"""
from decimal import Decimal, localcontext
from fractions import Fraction

POINTS = 101
TOL = Decimal("1e-10")
TIME_TOL = Decimal("1e-13")
CASE_ID = "control-first-order"


def demand(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(v):
    demand(type(v) in (int, Decimal), "expected a JSON number")
    n = Decimal(v)
    demand(n.is_finite() and abs(n) <= 10 and abs(n.as_tuple().exponent) <= 100,
           "nonfinite or out-of-domain response")
    return n


def check_result(j):
    expected_fields = {"schema", "case_id", "kernel", "control",
                       "numpy", "scipy", "times", "response"}
    demand(type(j) is dict and j.keys() == expected_fields, "unexpected result fields")
    demand(type(j["schema"]) is int and j["schema"] == 1 and j["case_id"] == CASE_ID,
           "wrong case")
    demand(j["kernel"] == "control.step_response" and j["control"] == "0.10.2"
           and all(type(j[k]) is str and 0 < len(j[k]) <= 64 for k in ("numpy", "scipy")),
           "wrong reference API or version")
    times, values = j["times"], j["response"]
    demand(type(times) is list and type(values) is list and len(times) == len(values) == POINTS,
           "expected all 101 points")
    errors, time_errors = [], []
    with localcontext() as context:
        context.prec=70
        for k, (t, value) in enumerate(zip(times, values, strict=True)):
            # The ODE y' + y = 1, y(0)=0 gives y(t) = 1-exp(-t).
            pin = Fraction(k, 20)
            t_exact = Decimal(pin.numerator) / Decimal(pin.denominator)
            expected = Decimal(1) - (-t_exact).exp()
            t_err = abs(number(t) - t_exact)
            value_err = abs(number(value) - expected)
            demand(t_err <= TIME_TOL and value_err < TOL, "old step response tolerance violated")
            time_errors.append(t_err)
            errors.append(value_err)
    return {"points":POINTS,"max_abs_time_error":str(max(time_errors)),
            "max_abs_response_error":str(max(errors)), "final_value":str(number(values[-1])),
            "asymptote":"1","origin":"Decimal analytical ODE reference"}

def strict_stdout(raw):
    import json
    demand(type(raw) is bytes and 0 < len(raw) <= 4000, "unexpected output size")
    def pairs(items):
        out = {}
        for key,value in items:
            demand(key not in out, "duplicate JSON key")
            out[key] = value
        return out
    def indefinite(_):
        raise ValueError("nonfinite JSON literal")
    return json.loads(raw.decode("utf-8"),parse_float=Decimal,
                      object_pairs_hook=pairs,parse_constant=indefinite)


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(check_result(strict_stdout(sys.stdin.buffer.read(4001))), sort_keys=True))
