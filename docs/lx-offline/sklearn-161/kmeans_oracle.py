"""Exact fixed-initialization Lloyd oracle for two small dense sklearn workloads."""
from fractions import Fraction as F

LEGACY = (
    [[0, 0], [0, 1], [10, 10], [10, 11]],
    [[0, 0], [10, 10]],
    [1, 1, 1, 1],
    [[0, -2], [5, 5.25], [5, 5.5], [5, 5.75], [10, 2], [-2, 13],
     [13, -3], [10, 10.5], [0, 0.5], [-50, 61]],
)
WEIGHTED = (
    [[0, -1, 1], [9, 4, 1], [-5, 8, 8], [0, 0, 0], [10, 3, 1],
     [-4, 8, 7], [1, 1, -1], [11, 2, 2], [-3, 9, 6]],
    [[0, 0, 0], [10, 3, 1], [-4, 8, 7]],
    [1, 2, 3, 3, 1, 2, 2, 1, 1],
    [[0, 1, 0], [8, 3, 2], [-1, 7, 5], [5, 2, 0], [-2, 4, 3],
     [2, 6, 4], [-1, -2, 9], [6, 1, 3]],
)


def distance(x, y):
    return sum((F(a) - F(b))**2 for a, b in zip(x, y, strict=True))


def fit(rows, seeds, weights, queries):
    def nearest(x):
        return min(range(len(centers)), key=lambda i: distance(x, centers[i]))

    centers = seeds
    labels = []
    for step in range(1, 20):
        assignments = list(map(nearest, rows))
        if assignments == labels:
            break
        labels = assignments
        centers = []
        for i in range(len(seeds)):
            members = [(x, w) for x, w, label in zip(rows, weights, labels, strict=True)
                       if label == i]
            total = sum(w for _, w in members)
            if total == 0:
                raise ValueError("empty cluster outside oracle scope")
            centers.append([sum(F(x[j]) * w for x, w in members) / total
                            for j in range(len(seeds[0]))])
    else:
        raise ValueError("iteration limit")
    loss = sum(w * distance(x, centers[i]) for x, w, i in zip(rows, weights, labels, strict=True))
    return centers, labels, loss, step, list(map(nearest, queries))


if __name__ == "__main__":
    for case in (LEGACY, WEIGHTED):
        print(fit(*case))
