"""Host-only closed-form oracle. No NumPy, sklearn, or guest required."""
from fractions import Fraction as F
from math import exp, log, pi

X = [[-2, 0], [2, 1], [0, 2], [4, 3], [-1, 1], [3, -1], [1, 0], [1, 4]]
y = [-2, 7, -2, 7, -2, 7, -2, 7]
weights = [1, 1, 2, 1, 2, 3, 1, 2]
queries = [[-2, 1], [3, 0], [1, 1], [1, 3], [0, -1], [1.5, 1.5], [2, 2], [0, 3]]


def reference(w):
    labels = sorted(set(y))
    counts, means, variances = [], [], []
    for label in labels:
        rows = [(x, a) for x, c, a in zip(X, y, w) if c == label]
        count = sum(a for _, a in rows)
        mean = [F(sum(x[j] * a for x, a in rows), count) for j in range(2)]
        var = [F(sum(x[j] ** 2 * a for x, a in rows), count) - mean[j] ** 2
               for j in range(2)]
        counts.append(count)
        means.append(mean)
        variances.append(var)
    predictions, probabilities = [], []
    for x in queries:
        densities = []
        for n, mu, var in zip(counts, means, variances):
            logp = log(n / sum(counts))
            for z, m, v in zip(x, mu, var):
                logp -= (log(2 * pi * v) + float((F(z) - m) ** 2 / v)) / 2
            densities.append(exp(logp))
        predictions.append(labels[densities.index(max(densities))])
        probabilities.append(densities[1] / sum(densities))
    return counts, means, variances, predictions, probabilities


if __name__ == "__main__":
    for item in reference(weights):
        print(item)
    print("unweighted", reference([1] * len(y))[3])
