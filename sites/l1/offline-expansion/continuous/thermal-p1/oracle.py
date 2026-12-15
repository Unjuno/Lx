"""Independent two-resistors-in-series reference; no numeric libraries."""
import json
import math
import sys
from fractions import Fraction as F


def validate(doc):
    def check(value, expected, tolerance):
        if type(value) not in (int, float) or not math.isfinite(value) or abs(value - float(expected)) > tolerance:
            raise ValueError((value, float(expected), tolerance))
    def exact_length(obj, n):
        if type(obj) is not list or len(obj) != n:
            raise ValueError("wrong array dimensions")
    if type(doc) is not dict or set(doc) != {"dofs", "triangles", "temperature_by_x_y_c",
                                              "outward_w", "dirichlet_w_k", "max_free_residual_w"}:
        raise ValueError("wrong output schema")
    check(doc["dofs"], 35, 0)
    check(doc["triangles"], 48, 0)
    # Layers: one metre each, unit area, k = 1 and 4 W/(m K).
    flow = F(30 - 10) / (F(1) + F(1, 4))
    rows = doc["temperature_by_x_y_c"]
    exact_length(rows, 7)
    errs = []
    for ix, row in zip((0, 1, 4, 8, 10, 14, 16), rows):
        x = F(ix, 8)
        resistance = min(x, 1) + max(F(0), x - 1) / 4
        exact = 10 + resistance * flow
        exact_length(row, 5)
        for t in row:
            check(t, exact, 1.e-10)
            errs.append(abs(t - float(exact)))
    rates = doc["outward_w"]
    exact_length(rates, 2)
    check(rates[0], flow, 1.e-9)
    check(rates[1], -flow, 1.e-9)
    check(sum(rates), 0., 1.e-9)
    check(doc["dirichlet_w_k"], flow * 20, 1.e-8)
    check(doc["max_free_residual_w"], 0., 1.e-9)
    if doc["max_free_residual_w"] < 0.:
        raise ValueError("invalid norm")
    return {"max_temperature_error_k": max(errs), "balance_error_w": abs(sum(rates)),
            "dirichlet_error_w_k": abs(doc["dirichlet_w_k"] - 320.)}


if __name__ == "__main__":
    print(json.dumps(validate(json.load(sys.stdin)), sort_keys=True))
