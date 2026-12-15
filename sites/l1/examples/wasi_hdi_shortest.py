"""Bounded one-dimensional shortest sample interval matching the historical HDI case."""

import json
from itertools import islice
from math import floor, isfinite

MAX_SAMPLES = 4096


def finite(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected a finite real number")
    try:
        value = float(value)
    except OverflowError:
        raise ValueError("expected a finite real number") from None
    if not isfinite(value):
        raise ValueError("expected a finite real number")
    return value


def shortest_sample_interval(samples, mass):
    """Use the pinned 0.21.0 finite, scalar, noncircular, one-interval convention."""
    mass = finite(mass)
    if not 0 < mass < 1:
        raise ValueError("mass must be strictly between zero and one")
    points = [finite(x) for x in islice(samples, MAX_SAMPLES + 1)]
    n = len(points)
    if not 1 <= n <= MAX_SAMPLES:
        raise ValueError("expected 1 to 4096 observations")
    points.sort()
    span = floor(mass * n)
    # A span counts steps between indices: the closed interval contains
    # span+1 endpoints/observations. min retains the first equal-width window.
    def width(start):
        return points[start+span] - points[start]
    start = min(range(n-span), key=width)
    if not isfinite(width(start)):
        raise ValueError("interval width is not representable")
    return points[start], points[start+span]


def run_case():
    historic = shortest_sample_interval(map(float, range(10)), .8)
    irregular = shortest_sample_interval((9., 0., .25, 1., .5, 10.), .5)
    single = shortest_sample_interval((7.,), .8)
    if (historic, irregular, single) != ((0.,8.), (0.,1.), (7.,7.)):
        raise ValueError("sample interval disagrees with the independent reference")
    return {"arviz_0_21_0_historical": historic, "irregular": irregular, "single": single}


if __name__ == "__main__":
    print(json.dumps(run_case(), sort_keys=True, separators=(",", ":")))
