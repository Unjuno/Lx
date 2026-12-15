"""Single-feature, bounded squared-loss boosting; not the XGBoost package."""
from collections import namedtuple
from fractions import Fraction
import json
import math

MAX_ROWS, MAX_PREDICTIONS, MAX_ROUNDS, MAX_MAGNITUDE = 64, 128, 8, 1_000_000


def _integers(values, limit, label):
    if type(values) not in (list, tuple) or not 1 <= len(values) <= limit:
        raise ValueError(f"{label} needs 1..{limit} bounded integers")
    if any(type(v) is not int or abs(v) > MAX_MAGNITUDE for v in values):
        raise ValueError(f"{label} needs 1..{limit} bounded integers")
    return tuple(values)


def _choose_stump(x, residual):
    """Maximize regularized gain with unit Hessians and lambda=1."""
    n = len(x)
    total = sum(residual)
    best_score = total * total / (n + 1)
    best = (None, total / (n + 1), total / (n + 1))
    prefix = Fraction(0)
    for i in range(1, n):
        prefix += residual[i - 1]
        if x[i - 1] == x[i]:
            continue
        right = total - prefix
        score = prefix * prefix / (i + 1) + right * right / (n - i + 1)
        if score > best_score:  # Sorted cuts: a tie keeps the smallest cut.
            best_score = score
            best = (x[i], prefix / (i + 1), right / (n - i + 1))
    return best


def _leaf(stump, x):
    cut, left, right = stump
    return left if cut is None or x < cut else right


class Ensemble(namedtuple("Ensemble", ("base", "stumps"))):
    __slots__ = ()

    def predict(self, x):
        x = _integers(x, MAX_PREDICTIONS, "prediction x")
        return tuple(self.base + sum(_leaf(stump, v) for stump in self.stumps) for v in x)


def train(x, y, *, rounds=5):
    x = _integers(x, MAX_ROWS, "training x")
    y = _integers(y, MAX_ROWS, "training y")
    if len(x) != len(y) or type(rounds) is not int or not 1 <= rounds <= MAX_ROUNDS:
        raise ValueError("training needs matched rows and 1..8 rounds")
    x, y = zip(*sorted(zip(x, y)))
    base = Fraction(sum(y), len(y))
    residual = [Fraction(v) - base for v in y]
    stumps = []
    for _ in range(rounds):
        stump = _choose_stump(x, residual)
        stumps.append(stump)
        residual = [r - _leaf(stump, v) for v, r in zip(x, residual)]
    return Ensemble(base, tuple(stumps))


def main():
    x, y = [0, 1, 2, 3], [0, 0, 1, 1]
    prediction = train(x, y).predict(x)
    as_float = list(map(float, prediction))
    finite_ordered = all(math.isfinite(v) for v in as_float) and as_float[0] < as_float[-1]
    if not finite_ordered:
        raise RuntimeError("legacy finite and ordered prediction check failed")
    print(json.dumps({
        "schema": "lx.boosted-stumps/v1",
        "method": "regularized-residual-stumps",
        "rounds": 5,
        "exact": list(map(str, prediction)),
        "prediction": as_float,
        "finite_ordered": finite_ordered,
    }, sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
