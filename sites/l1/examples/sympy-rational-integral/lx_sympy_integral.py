"""Data-only LX project for exact univariate polynomial integrals."""
import hashlib
import json
import math
import os

INPUT_SCHEMA = "lx.sympy.rational-integral/v1"
RESULT_SCHEMA = "lx.sympy.rational-integral-result/v1"
INPUT_PATH = "/work/input-integral.bin"
OUTPUT_NAME = "integral-result"
MAX_INPUT_BYTES = 4096
MAX_OUTPUT_BYTES = 4096
MAX_DEGREE = 8
MAX_INTEGER = 1_000_000
_FIELDS = {"schema", "coefficients", "lower", "upper"}


class IntegralInputError(ValueError):
    """Invalid integral data; messages do not disclose input bytes."""


def _unique_object(pairs):
    value = {}
    for key, part in pairs:
        if key in value:
            raise IntegralInputError("duplicate JSON field")
        value[key] = part
    return value


def _bad_constant(_token):
    raise IntegralInputError("nonfinite JSON number")


def _require_pair(value):
    if (not isinstance(value, list) or len(value) != 2
            or any(type(item) is not int for item in value)
            or not -MAX_INTEGER <= value[0] <= MAX_INTEGER
            or not 1 <= value[1] <= MAX_INTEGER):
        raise IntegralInputError("rational pairs require bounded integers and a positive denominator")


def validate(raw: bytes) -> dict:
    """Read exact integer pairs from bounded UTF-8 JSON; do not import SymPy."""
    if not isinstance(raw, bytes):
        raise TypeError("integral input must be bytes")
    if not 1 <= len(raw) <= MAX_INPUT_BYTES:
        raise IntegralInputError("integral input must contain 1 to 4096 bytes")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                          parse_constant=_bad_constant)
    except IntegralInputError:
        raise
    except (ValueError, RecursionError):
        raise IntegralInputError("integral input must be valid UTF-8 JSON") from None
    if not isinstance(data, dict) or data.keys() != _FIELDS or data["schema"] != INPUT_SCHEMA:
        raise IntegralInputError("expected the rational integral schema and exact input fields")
    coefficients = data["coefficients"]
    if not isinstance(coefficients, list) or not 1 <= len(coefficients) <= MAX_DEGREE + 1:
        raise IntegralInputError("coefficients must contain 1 to 9 rational pairs in ascending order")
    for part in coefficients:
        _require_pair(part)
    _require_pair(data["lower"])
    _require_pair(data["upper"])
    return data


def compute(raw: bytes) -> dict:
    """Use the original SymPy definite-integral API on validated numeric data."""
    data = validate(raw)
    import sympy as s

    if s.__version__ != "1.14.0":
        raise RuntimeError("expected bundled SymPy 1.14.0")
    x = s.Symbol("x")
    expression = sum((s.Rational(n, d) * x**k
                      for k, (n, d) in enumerate(data["coefficients"])), s.S.Zero)
    value = s.integrate(expression, (x, s.Rational(*data["lower"]), s.Rational(*data["upper"])))
    if value.is_Rational is not True:
        raise RuntimeError("SymPy returned a value outside the exact rational result contract")
    p, q = map(int, value.as_numer_denom())
    if q <= 0 or math.gcd(p, q) != 1:
        raise RuntimeError("SymPy returned a noncanonical rational value")
    return {"schema": RESULT_SCHEMA, "result": [p, q],
            "input_sha256": hashlib.sha256(raw).hexdigest()}


def _named_output_fd() -> int:
    try:
        fds = json.loads(os.environ.get("L1_OUTPUT_FDS", ""), object_pairs_hook=_unique_object)
    except (ValueError, RecursionError):
        raise RuntimeError("configured integral-result output is required") from None
    if not isinstance(fds, dict) or fds.keys() != {OUTPUT_NAME}:
        raise RuntimeError("configured integral-result output is required")
    fd = fds[OUTPUT_NAME]
    if type(fd) is not int or not 3 <= fd < 2**31:
        raise RuntimeError("invalid integral-result output descriptor")
    return fd


def main() -> None:
    fd = _named_output_fd()
    with open(INPUT_PATH, "rb") as inp:
        data = inp.read(MAX_INPUT_BYTES + 1)
    result = compute(data)
    raw = (json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")
    if not 1 <= len(raw) <= MAX_OUTPUT_BYTES:
        raise RuntimeError("integral-result exceeds its output limit")
    pending = memoryview(raw)
    while pending:
        written = os.write(fd, pending)
        if not 0 < written <= len(pending):
            raise OSError("incomplete integral-result write")
        pending = pending[written:]


if __name__ == "__main__":
    main()

