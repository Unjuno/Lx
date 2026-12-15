"""Bounded exact arithmetic for the old sqrt, integer and rational fixtures."""
from fractions import Fraction
import json
from math import isqrt


def dyadic_sqrt(n: int, frac_bits: int) -> tuple[Fraction, Fraction, Fraction]:
    """Return exact outward lower/upper endpoints and nearest grid point."""
    if type(n) is not int or not 1 <= n <= 2**20:
        raise ValueError("expected an integer radicand in [1, 2**20]")
    if type(frac_bits) is not int or not 1 <= frac_bits <= 512:
        raise ValueError("expected fractional bits in [1, 512]")
    scale = 1 << frac_bits
    number = n << (2 * frac_bits)
    lower = isqrt(number)
    if lower * lower == number:
        p = Fraction(lower, scale)
        return p, p, p
    upper = lower + 1
    # Compare sqrt(number) to lower + 1/2 without floating point.
    nearest = upper if 4 * number > (2 * lower + 1)**2 else lower
    return Fraction(lower, scale), Fraction(upper, scale), Fraction(nearest, scale)


def legacy_cases() -> dict:
    mp_bits, ball_bits = 256, 200
    _, _, approx = dyadic_sqrt(2, mp_bits - 1)
    residual = abs(approx * approx - 2)
    lo, hi, _ = dyadic_sqrt(2, ball_bits - 1)
    assert residual < Fraction(1, 1 << 250)
    assert lo > 0 and lo * lo < 2 < hi * hi
    determinant = 2 * 2 - 1 * 1
    rational_sum = Fraction(1, 3) + Fraction(1, 6)
    assert determinant == 3 and rational_sum == Fraction(1, 2)
    n = 1 << 200
    return {
        "integer_bits": n.bit_length(),
        "integer_exact": n == 2**200,
        "nearest_residual_numerator": str(residual.numerator),
        "nearest_residual_denominator_bits": residual.denominator.bit_length(),
        "nearest_significand_bits": mp_bits,
        "interval_significand_bits": ball_bits,
        "interval_square_contains_two": lo * lo <= 2 <= hi * hi,
        "determinant": determinant, "rational_sum": str(rational_sum),
        "scope": "exact_dyadic_and_rational_substitute"
    }


if __name__ == "__main__":
    print(json.dumps(legacy_cases(), sort_keys=True, separators=(",", ":")))
