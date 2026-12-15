"""Fixed single-predictor OLS calculations without Statsmodels."""
import json
from math import fsum, isfinite

TOL = 1e-12


def fit_ols(x, y):
    if (not isinstance(x, (tuple, list)) or not isinstance(y, (tuple, list))
            or len(x) != len(y) or not 2 <= len(x) <= 128):
        raise ValueError("expected 2 to 128 paired samples")
    if any(type(v) not in (int, float) or abs(v) > 1e6 or not isfinite(v)
           for row in (x, y) for v in row):
        raise ValueError("nonfinite or out-of-bounds sample")
    n = len(x)
    mx, my = fsum(x) / n, fsum(y) / n
    dx, dy = [v - mx for v in x], [v - my for v in y]
    sxx = fsum(v*v for v in dx)
    sst = fsum(v*v for v in dy)
    if sxx <= 0 or sst <= 0:
        raise ValueError("degenerate predictor or response")
    slope = fsum(a*b for a,b in zip(dx, dy, strict=True)) / sxx
    intercept = my - slope*mx
    if not isfinite(slope) or not isfinite(intercept):
        raise ValueError("coefficient outside finite bounds")
    residual = [b - slope*a for a,b in zip(dx, dy, strict=True)]
    sse = fsum(v*v for v in residual)
    r2 = 1 - sse/sst
    if not -TOL <= r2 <= 1:
        raise ValueError("unstable fit")
    return {"coefficients": [intercept, slope], "sse": sse,
            "r_squared": max(0.0, r2)}


def main():
    x = list(range(6))
    legacy = fit_ols(x, [1+2*t for t in x])
    noisy = fit_ols([-2, 0, 1, 4], [-3, 2, 3, 8])
    for got, values in (
        (legacy, (1., 2., 1., 0.)),
        (noisy, (29/25, 134/75, 4489/4575, 86/75)),
    ):
        actual = [*got["coefficients"], got["r_squared"], got["sse"]]
        if any(abs(a-e) > TOL for a,e in zip(actual,values,strict=True)):
            raise RuntimeError("fixed OLS oracle mismatch")
    print(json.dumps({"legacy": legacy, "nonperfect": noisy,
                      "statsmodels_ran": False}, sort_keys=True,
                     separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
