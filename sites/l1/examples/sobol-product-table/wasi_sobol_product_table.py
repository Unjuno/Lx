"""Exact variance decomposition for two independent discrete uniform inputs."""
import json
from fractions import Fraction

MAX_AXIS = 32
MAX_ABS_RESPONSE = 1_000_000


def decompose_equal_product_table(table):
    """Rows and columns are independent, equiprobable levels; responses exact."""
    if (type(table) not in (list, tuple) or not 2 <= len(table) <= MAX_AXIS
        or type(table[0]) not in (list, tuple) or not 2 <= len(table[0]) <= MAX_AXIS):
        raise ValueError("expected a bounded rectangle, with 2 to 32 levels per axis")
    h, w = len(table), len(table[0])
    if any(type(row) not in (list, tuple) or len(row) != w for row in table):
        raise ValueError("response table must be rectangular")
    if any(type(x) is not int or abs(x) > MAX_ABS_RESPONSE for row in table for x in row):
        raise ValueError("responses must be small exact integers")

    n = h*w
    row_sums = [sum(row) for row in table]
    col_sums = [sum(col) for col in zip(*table)]
    mean = Fraction(sum(row_sums), n)
    mean_square = mean*mean
    variance = Fraction(sum(x*x for row in table for x in row), n) - mean_square
    if not variance:
        raise ValueError("indices are undefined for a constant response")

    row_var = Fraction(sum(x*x for x in row_sums), h*w*w) - mean_square
    col_var = Fraction(sum(x*x for x in col_sums), w*h*h) - mean_square
    first = (row_var/variance, col_var/variance)
    # For two independent inputs, a total-order effect is all variance not
    # explained solely by the other factor, including the interaction.
    return {"mean": mean, "variance": variance, "first_order": first,
            "total_order": (1-first[1], 1-first[0]),
            "interaction": 1-first[0]-first[1]}


def main():
    table = [[-1,-3],[-5,9]]  # 2*X + 3*Z + 4*X*Z at X,Z = -1,+1
    r = decompose_equal_product_table(table)
    encode = lambda x: [x.numerator, x.denominator]
    out = {k: [encode(x) for x in v] if type(v) is tuple else encode(v) for k,v in r.items()}
    out.update(shape=[2,2], scope="exact_two_axis_uniform_product_table")
    print(json.dumps(out, sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
