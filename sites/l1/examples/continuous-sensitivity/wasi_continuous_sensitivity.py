"""A bounded continuous variance-based sensitivity fixture using Halton points."""
import json
from math import fsum, isfinite

N = 512
LIMIT = 0.04


def _radical_inverse(n, base):
    place = 1.0 / base
    point = 0.0
    while n:
        n, digit = divmod(n, base)
        point += digit * place
        place /= base
    return point


def _blocks():
    for i in range(1, N + 1):
        a = (_radical_inverse(i, 2), _radical_inverse(i, 3))
        b = (_radical_inverse(i, 5), _radical_inverse(i, 7))
        yield a, (b[0], a[1]), (a[0], b[1]), b


def estimate(model):
    rows = []
    for block in _blocks():
        values = tuple(model(*p) for p in block)
        if any(type(v) not in (int, float) or abs(v) > 1e9 or not isfinite(v)
               for v in values):
            raise ValueError("finite bounded model responses required")
        rows.append(values)
    a, ab0, ab1, b = zip(*rows, strict=True)
    mean_ab = fsum((*a, *b)) / (2*N)
    var_ab = fsum((t - mean_ab)**2 for t in (*a, *b)) / (2*N)
    if not var_ab > 0:
        raise ValueError("zero or unrepresentable response variance")
    center = fsum(v for row in rows for v in row) / (4*N)
    first, total = [], []
    for ab in (ab0, ab1):
        change = [c - x for x, c in zip(a, ab, strict=True)]
        first.append(fsum((y-center)*dy for y,dy in zip(b, change, strict=True))
                     / (N*var_ab))
        total.append(fsum(dy*dy for dy in change) / (2*N*var_ab))
    if not all(isfinite(v) for v in (*first, *total)):
        raise ValueError("unsupported numerical scale")
    return {"evaluations": 4*len(rows), "first_order": first, "total_order": total}


def main():
    result = estimate(lambda x, y: x + 2*y)
    for quantity in ("first_order", "total_order"):
        if any(abs(got-want) > LIMIT for got,want in
               zip(result[quantity], (.2,.8), strict=True)):
            raise RuntimeError("continuous sensitivity outside legacy tolerance")
    if result["evaluations"] != 2048:
        raise RuntimeError("evaluation count mismatch")
    result.update(sampler="halton_2_3_5_7", original_sampler_ran=False, salib_ran=False)
    print(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
