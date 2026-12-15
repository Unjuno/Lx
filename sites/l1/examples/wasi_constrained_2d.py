"""Small, exact two-dimensional LP and diagonal QP for CPython/WASI.

Coordinates are real. Input coefficients and finite box endpoints are bounded
integers; outputs are exact rational numbers. No third party imports, GPU,
files, network or service fallback. This is not a HiGHS/CVXPY/OSQP replacement.
"""
from fractions import Fraction
from itertools import combinations
import json

COEFF_MAX = 1_000_000
MAX_ROWS = 8


def _ints(values, size, label):
    if type(values) not in (tuple, list) or len(values) != size:
        raise ValueError(f"{label}: expected {size} integers")
    if any(type(value) is not int or abs(value) > COEFF_MAX for value in values):
        raise ValueError(f"{label}: integer bounds exceeded")
    return tuple(values)


def _region(box, inequalities):
    xlo, xhi, ylo, yhi = _ints(box, 4, "box")
    if xlo > xhi or ylo > yhi:
        raise ValueError("box: reversed endpoints")
    if type(inequalities) not in (tuple, list) or len(inequalities) > MAX_ROWS:
        raise ValueError("too many constraints")
    extra = [_ints(row, 3, "inequality") for row in inequalities]
    return [(1, 0, xhi), (-1, 0, -xlo), (0, 1, yhi), (0, -1, -ylo)] + extra


def _solve(rows, cost, candidates=()):
    points = set(candidates)
    for (a, b, c), (d, e, f) in combinations(rows, 2):
        det = a*e - b*d
        if det:
            points.add((Fraction(c*e - b*f, det), Fraction(a*f - c*d, det)))
    feasible = (p for p in points if all(a*p[0] + b*p[1] <= c for a, b, c in rows))
    best = min(((cost(p), p) for p in feasible), default=None)
    if best is None:
        return None
    value, point = best
    return point, value


def minimize_linear(box, inequalities, coefficients):
    """Minimize c_x*x + c_y*y over Ax <= b and a finite box.

    Returns ((x,y), value) using Fraction, or None only if infeasible.
    Valid constraints with a zero row and negative RHS make the set empty.
    When the optimum is not unique, returns its lexicographically first point.
    """
    rows = _region(box, inequalities)
    a, b = _ints(coefficients, 2, "linear coefficients")
    return _solve(rows, lambda p: a*p[0] + b*p[1])


def project_weighted(box, inequalities, target, weights):
    """Minimize w_x*(x-t_x)^2 + w_y*(y-t_y)^2, w_x,w_y > 0.

    Handles interior, one active boundary, and vertices over this small
    feasible region, including segments and points. No cross terms or
    general constrained nonlinear optimization.
    """
    rows = _region(box, inequalities)
    tx, ty = _ints(target, 2, "target")
    wx, wy = _ints(weights, 2, "weights")
    if min(wx, wy) <= 0:
        raise ValueError("weights must be positive")
    targets = [(Fraction(tx), Fraction(ty))]
    for a, b, c in rows:
        if a or b:
            dx, dy = Fraction(a, wx), Fraction(b, wy)
            multiplier = (a*tx + b*ty - c) / (a*dx + b*dy)
            targets.append((tx - dx*multiplier, ty - dy*multiplier))
    return _solve(rows, lambda p: wx*(p[0] - tx)**2 + wy*(p[1] - ty)**2, targets)


def _summary(solution):
    if solution is None:
        return {"state": "infeasible"}
    coords, value = solution
    return {"state": "optimal", "point": list(map(str, coords)), "value": str(value)}


def specimen():
    """Fixed transparent canary; when routed to WASI this is a single job."""
    box = (0, 4, 0, 4)
    impossible = [(1, 1, 1), (-1, -1, -2)]
    face = [(1, 1, 3)]
    results = {
        "linear": minimize_linear(box, [(1, 1, 4), (1, 0, 2)], (-3, -2)),
        "weighted_edge": project_weighted(box, face, (3, 2), (2, 1)),
        "weighted_inside": project_weighted(box, face, (1, 1), (2, 1)),
        "exact_segment": project_weighted((0, 3, 1, 1), [], (1, 3), (2, 1)),
        # Old Linux examples: lift the 1D problem exactly with y=0,
        # and add inactive upper bounds to the original two unbounded boxes.
        "legacy_highs_1d_lifted": minimize_linear((0, 10, 0, 0), [(-1, 0, -2)], (1, 0)),
        "legacy_linprog_box": minimize_linear(box, [(-1, -1, -3)], (1, 2)),
        "legacy_osqp_box": project_weighted(box, [], (1, 2), (1, 1)),
        "infeasible_linear": minimize_linear(box, impossible, (-3, -2)),
        "infeasible_quadratic": project_weighted(box, impossible, (3, 2), (2, 1)),
    }
    return {name: _summary(solution) for name, solution in results.items()}


if __name__ == "__main__":
    print(json.dumps(specimen(), sort_keys=True, separators=(",", ":"), allow_nan=False))
