"""Check an archived rational-integral result without SymPy or job submission."""
from fractions import Fraction
from hashlib import sha256
import json
from math import gcd
from pathlib import Path
import sys

INPUT_SCHEMA = "lx.sympy.rational-integral/v1"
RESULT_SCHEMA = "lx.sympy.rational-integral-result/v1"
LIMIT = 4096
MAX_TERMS = 9
MAX_ABS = 10**6


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        need(key not in obj, "duplicate JSON key")
        obj[key] = value
    return obj


def no_nonfinite(_):
    raise ValueError("nonfinite JSON value")


def decode(raw, keys):
    need(type(raw) is bytes and 0 < len(raw) <= LIMIT, "JSON byte limit")
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=no_nonfinite)
    except (UnicodeError, RecursionError) as e:
        raise ValueError("invalid bounded UTF-8 JSON") from e
    need(type(obj) is dict and obj.keys() == keys, "JSON shape mismatch")
    return obj


def rational(value, *, result=False):
    need(type(value) is list and len(value) == 2 and
         type(value[0]) is int and type(value[1]) is int and value[1] > 0,
         "invalid rational number")
    if result:
        need(gcd(value[0], value[1]) == 1, "result is not a reduced rational")
    else:
        need(abs(value[0]) <= MAX_ABS and value[1] <= MAX_ABS, "input rational limit")
    return Fraction(value[0], value[1])


def antiderivative(point, coefficients):
    tail = Fraction(0)
    for i in range(len(coefficients) - 1, -1, -1):
        tail = tail * point + coefficients[i] / (i + 1)
    return point * tail


def verify(input_raw, output_raw):
    original = decode(input_raw, {"schema", "coefficients", "lower", "upper"})
    need(original["schema"] == INPUT_SCHEMA, "input schema mismatch")
    terms = original["coefficients"]
    need(type(terms) is list and 1 <= len(terms) <= MAX_TERMS, "input polynomial limit")
    coefficients = [rational(x) for x in terms]
    lower, upper = rational(original["lower"]), rational(original["upper"])
    expected = antiderivative(upper, coefficients) - antiderivative(lower, coefficients)

    saved = decode(output_raw, {"schema", "result", "input_sha256"})
    need(saved["schema"] == RESULT_SCHEMA, "result schema mismatch")
    digest = sha256(input_raw).hexdigest()
    need(saved["input_sha256"] == digest, "result binds a different input")
    calculated = rational(saved["result"], result=True)
    need(calculated == expected, "wrong exact integral")
    canonical = json.dumps({"schema": RESULT_SCHEMA, "result": [expected.numerator, expected.denominator],
                            "input_sha256": digest}, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n"
    need(output_raw == canonical, "noncanonical result JSON bytes")
    return {"result": [expected.numerator, expected.denominator],
            "input_sha256": digest, "output_bytes": len(output_raw),
            "output_sha256": sha256(output_raw).hexdigest()}


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify_integral.py INPUT.json < integral-result.json")
    with Path(sys.argv[1]).open("rb") as f:
        raw = f.read(LIMIT + 1)
    print(json.dumps(verify(raw, sys.stdin.buffer.read(LIMIT + 1)), sort_keys=True))


if __name__ == "__main__":
    main()
