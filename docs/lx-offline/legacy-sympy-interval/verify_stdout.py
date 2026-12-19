"""Independent strict verification of the old SymPy fixed result."""
from fractions import Fraction
import json
import sys


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def _constant(value):
    raise ValueError("non-finite JSON value: " + value)


def verify(raw):
    if type(raw) is not bytes or not 0 < len(raw) <= 512:
        raise ValueError("invalid stdout length")
    payload = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                         parse_constant=_constant)
    if type(payload) is not dict or set(payload) != {"schema", "case", "sympy", "integral"}:
        raise ValueError("unexpected output shape")
    if type(payload["schema"]) is not int or payload["schema"] != 1:
        raise ValueError("unexpected schema")
    if payload["case"] != "sympy" or payload["sympy"] != "1.14.0":
        raise ValueError("case/version mismatch")
    pair = payload["integral"]
    if type(pair) is not dict or set(pair) != {"numerator", "denominator"}:
        raise ValueError("malformed pair")
    p, q = pair["numerator"], pair["denominator"]
    if type(p) is not int or type(q) is not int or q <= 0:
        raise ValueError("not an exact integer ratio")
    # Integrate the monomial independently; require its reduced encoding.
    expected = (Fraction(1)**3 - Fraction(0)**3) / 3
    if (p, q) != (expected.numerator, expected.denominator):
        raise ValueError("unexpected integral")
    return {"expected": str(expected), "sympy": payload["sympy"]}


if __name__ == "__main__":
    raw = sys.stdin.buffer.read(513)
    print(json.dumps(verify(raw), sort_keys=True))
