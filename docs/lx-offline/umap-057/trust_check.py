"""Independent trustworthiness and neighborhood quality for dense fixtures."""
import math


def ranks(rows):
    return [
        sorted((j for j in range(len(rows)) if j != i),
               key=lambda j: (math.dist(r, rows[j]), j))
        for i, r in enumerate(rows)
    ]


def trustworthiness(rows, embedding, k=5):
    n = len(rows)
    if not 0 < 2 * k < n or len(embedding) != n:
        raise ValueError("invalid neighbor count or mismatched rows")
    if (not all(len(e) == 2 and all(math.isfinite(x) for x in e) for e in embedding)
            or not all(r and len(r) == len(rows[0]) and
                       all(math.isfinite(x) for x in r) for r in rows)):
        raise ValueError("invalid coordinate data")
    before, after = ranks(rows), ranks(embedding)
    loss = 0
    for a, b in zip(before, after):
        rank = {point: j for j, point in enumerate(a, 1)}
        loss += sum(max(rank[target] - k, 0) for target in b[:k])
    return 1 - 2 * loss / (n * k * (2 * n - 3 * k - 1))


if __name__ == "__main__":
    a = [(0, 0), (1, 0), (3, 0), (7, 0), (15, 0), (31, 0)]
    b = [a[j] for j in [0, 3, 2, 1, 5, 4]]
    assert trustworthiness(a, a, k=1) == 1
    assert abs(trustworthiness(a, b, k=1) - 10 / 24) < 1e-15
