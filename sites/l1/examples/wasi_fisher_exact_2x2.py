"""Exact fixed-margin tests for small integer 2x2 contingency tables."""
import json
from fractions import Fraction
from math import comb

MAX_TOTAL = 512


def fisher_exact_2x2(table):
    """Return exact lower, upper and probability-ordered two-sided p-values."""
    if (type(table) not in (list, tuple) or len(table) != 2
        or any(type(row) not in (list, tuple) or len(row) != 2 for row in table)):
        raise ValueError("expected an integer 2x2 table")
    (a, b), (c, d) = table
    if any(type(n) is not int or not 0 <= n <= MAX_TOTAL for n in (a,b,c,d)):
        raise ValueError("counts must be integers from 0 to 512")
    top, bottom, successes = a + b, c + d, a + c
    n = top + bottom
    if not 1 <= n <= MAX_TOTAL:
        raise ValueError("total count must be from 1 to 512")

    # The observed and alternate tables all have the same denominator.
    denominator = comb(n, successes)
    observed = comb(top, a) * comb(bottom, c)
    less = greater = two_sided = 0
    for x in range(max(0, successes - bottom), min(top, successes) + 1):
        weight = comb(top, x) * comb(bottom, successes - x)
        if x <= a:
            less += weight
        if x >= a:
            greater += weight
        if weight <= observed:
            two_sided += weight
    return {"less": Fraction(less, denominator),
            "greater": Fraction(greater, denominator),
            "two_sided": Fraction(two_sided, denominator)}


def main():
    table = [[1, 9], [11, 3]]
    exact = {key: [p.numerator, p.denominator]
             for key, p in fisher_exact_2x2(table).items()}
    print(json.dumps({"scope": "exact_fixed_margin_2x2",
                      "table": table, "p_exact": exact},
                     sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
