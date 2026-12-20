"""Independently validate saved stdout from the one original PyWavelets db2 case.

This checks values and the expected report shape, not the claimed WASI origin
or archive identity. The execution/readback wrapper must establish those.
"""
from decimal import Decimal, DecimalException, localcontext
from hashlib import sha256
import json
import sys

MAX_STDOUT = 4000
ATOL = Decimal("1e-10")
MODULES = [
    "numpy._core._multiarray_umath", "pywt._extensions._pywt",
    "pywt._extensions._dwt", "pywt._extensions._cwt", "pywt._extensions._swt",
]


class Rejected(ValueError):
    """The observed bytes cannot certify the fixed old numerical case."""


def require(predicate, message):
    if not predicate:
        raise Rejected(message)


def distinct_pairs(items):
    result = {}
    for key, item in items:
        require(key not in result, "duplicate JSON member")
        result[key] = item
    return result


def reject_nonfinite(_):
    raise Rejected("non-finite JSON constant")


def vector_error(values, expected):
    require(type(values) is list and len(values) == len(expected), "unexpected vector shape")
    largest = Decimal(0)
    for actual, target in zip(values, expected):
        require(type(actual) in (int, Decimal), "expected a finite number, not a string or bool")
        number = Decimal(actual)
        require(number.is_finite() and -64 <= number <= 64, "number outside fixed ramp or coefficient bounds")
        largest = max(largest, abs(number - target))
    require(largest <= ATOL, "absolute error exceeded 1e-10")
    return largest


def check_saved_stdout(raw):
    require(type(raw) is bytes and 0 < len(raw) < MAX_STDOUT
            and raw.startswith(b"{") and raw.endswith(b"}\n")
            and raw.count(b"\n") == 1 and b"\r" not in raw, "expected one complete bounded LF-terminated JSON record")
    try:
        value = json.loads(raw.decode("utf-8"), parse_float=Decimal, parse_constant=reject_nonfinite,
                           object_pairs_hook=distinct_pairs)
    except (UnicodeError, json.JSONDecodeError, DecimalException, RecursionError) as exc:
        raise Rejected("malformed saved UTF-8 JSON") from exc
    require(type(value) is dict and set(value) == {"schema", "native_modules", "legacy_1d", "numpy", "pywavelets"}
            and value["schema"] == "lx.pywavelets-legacy-db2/v1", "not the original 1D report")
    require(value["numpy"] == "2.5.4" and value["pywavelets"] == "1.8.0"
            and value["native_modules"] == MODULES, "wrong version or native-module claim")
    case = value["legacy_1d"]
    require(type(case) is dict and set(case) == {"coefficients", "reconstructed"}, "wrong one-dimensional case")
    coeffs = case["coefficients"]
    require(type(coeffs) is list and len(coeffs) == 3, "expected cA2, cD2 and cD1")

    # With the db2 low/high taps h/g, each even circular level uses
    # sum_j h[j] * x[(2*k+2-j) mod n] (and g for details). Applying the two
    # levels to the integer ramp in Q(sqrt(2),sqrt(3)) gives these forms.
    # No guest library, saved coefficient table, or round trip defines them.
    with localcontext() as ctx:
        ctx.prec = 64
        r = Decimal(3).sqrt()
        s = 2 * Decimal(2).sqrt()
        expected = (
            (11 + 3*r, 11 - 3*r, 19 - 3*r, 19 + 3*r),
            (2 - 4*r, 0, 0, 2 + 4*r),
            (s*(1-r), 0, 0, 0, 0, 0, 0, s*(1+r)),
        )
        coefficient_error = max(vector_error(actual, target) for actual, target in zip(coeffs, expected))
        inverse_error = vector_error(case["reconstructed"], tuple(range(16)))
    return {
        "schema": "lx.pywavelets-legacy-db2-check/v1",
        "scope": "saved_stdout_numeric_and_claimed_module_shape_only",
        "stdout_bytes": len(raw),
        "stdout_sha256": sha256(raw).hexdigest(),
        "checked_coefficients": 16,
        "checked_reconstruction_samples": 16,
        "absolute_tolerance": str(ATOL),
        "relative_tolerance": 0,
        "max_coefficient_abs_error": str(coefficient_error),
        "max_reconstruction_abs_error": str(inverse_error),
    }


def main():
    if len(sys.argv) != 1:
        raise SystemExit("usage: verify_legacy_db2_stdout.py < saved-stdout.json")
    try:
        report = check_saved_stdout(sys.stdin.buffer.read(MAX_STDOUT))
    except Rejected as exc:
        raise SystemExit(f"legacy db2 readback rejected: {exc}") from None
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
