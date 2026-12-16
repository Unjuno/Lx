"""Standard-library certificate for fixed-charge sparse freight allocation."""
from decimal import Decimal
from fractions import Fraction as Q
from itertools import product
import json
import sys

MODEL = {
 'supply': [7,7,13,5,7,5,5,4,9,3,7,4],
 'demand': [2,5,5,4,4,7,3,8,5,6,4,7,2,6,4,4],
 'lanes': [
  [0,0,7,7],
  [0,1,6,10],
  [0,5,1,7],
  [0,7,5,11],
  [0,10,5,11],
  [0,12,7,8],
  [1,1,7,11],
  [1,2,6,14],
  [1,8,5,17],
  [1,11,5,17],
  [1,13,7,12],
  [2,2,7,15],
  [2,3,6,11],
  [2,7,3,6],
  [2,9,5,18],
  [2,12,5,16],
  [2,14,7,9],
  [3,3,7,12],
  [3,4,6,15],
  [3,10,5,17],
  [3,13,5,17],
  [3,15,7,13],
  [4,4,7,16],
  [4,5,6,12],
  [4,9,2,15],
  [4,11,5,18],
  [4,14,5,16],
  [5,5,7,8],
  [5,6,6,11],
  [5,12,5,12],
  [5,15,5,12],
  [6,0,5,11],
  [6,6,7,12],
  [6,7,6,8],
  [6,11,1,12],
  [6,13,5,18],
  [7,1,5,17],
  [7,7,7,9],
  [7,8,6,12],
  [7,14,5,12],
  [8,2,5,18],
  [8,8,7,13],
  [8,9,6,16],
  [8,13,3,11],
  [8,15,5,18],
  [9,0,5,17],
  [9,3,5,17],
  [9,9,7,17],
  [9,10,6,13],
  [10,1,5,13],
  [10,4,5,18],
  [10,10,7,9],
  [10,11,6,12],
  [10,15,2,8],
  [11,2,5,19],
  [11,5,5,12],
  [11,11,7,13],
 ],
}
ACTIVATION = ((6, 14), (10, 20), (12, 13))
LP_POTENTIALS = ["0","3","4","17/6","23/6","-1/6","5/6","11/6","17/6","23/6","-1/6","5/6","7","10","11","55/6","73/6","49/6","67/6","43/6","61/6","79/6","55/6","73/6","8","83/7","5","61/6"]
MASK_POTENTIALS = {
    "000": ["0","8","8","2","5","1","3","4","6","7","3","4","7","10","6","10","11","7","9","5","7","10","6","9","8","15","1","11"],
    "001": ["0","9","8","4","5","1","4","5","6","7","3","5","7","10","5","3","11","7","8","4","7","10","6","8","8","13","1","9"],
    "010": ["0","7","8","2","5","1","4","5","6","7","3","4","7","10","7","10","11","7","8","4","7","10","6","9","8","5","1","11"],
    "011": ["0","7","8","6","7","3","4","5","6","7","3","4","7","10","7","3","9","5","8","4","7","10","6","9","8","5","1","7"],
    "100": ["0","2","3","-3","0","-4","-2","-1","1","2","-2","-1","7","9","12","15","16","12","14","10","12","15","11","14","8","20","6","16"],
    "101": ["0","1","2","1","2","-2","-1","0","1","2","-2","-1","7","10","13","9","14","10","13","9","12","15","11","14","8","16","7","12"],
    "110": ["0","1","2","-4","-1","-5","-2","-1","0","1","-2","-1","7","10","13","16","17","13","14","10","13","16","11","14","8","11","7","17"],
    "111": ["0","1","2","3","4","0","1","2","3","4","0","1","7","10","13","9","12","8","11","7","10","13","9","12","8","11","7","10"],
}
EPS = Q(1, 10_000_000)


def require(ok, defect):
    if not ok:
        raise ValueError(defect)


def numeric(x):
    require(type(x) is int or (type(x) is Decimal and x.is_finite()), "not finite numeric")
    return Q(x)


def masks():
    return ("".join(map(str, bits)) for bits in product((0, 1), repeat=len(ACTIVATION)))


def lower_bound(unit_costs, capacities, potentials):
    supply, demand, lanes = (MODEL[k] for k in ("supply", "demand", "lanes"))
    p = list(map(Q, potentials))
    require(len(p) == len(supply) + len(demand), "wrong potential count")
    # For any feasible x, c⋅x = p⋅b + sum((c - Aᵀp)ᵢ xᵢ).
    # The minimum of each residual term over its box is min(0,r) * cap.
    return sum(b * v for b, v in zip(supply + demand, p)) + sum(
        u * min(0, c - p[i] - p[len(supply) + j])
        for (i, j, _, _), c, u in zip(lanes, unit_costs, capacities)
    )


def certificates():
    lanes = MODEL["lanes"]
    caps, base = [v[2] for v in lanes], [v[3] for v in lanes]
    relaxed = list(map(Q, base))
    for index, fee in ACTIVATION:
        # A positive fee is minimized for fixed flow by y=x/cap.
        relaxed[index] += Q(fee, caps[index])
    lp = lower_bound(relaxed, caps, LP_POTENTIALS)
    results = {}
    require(set(MASK_POTENTIALS) == set(masks()), "activation mask omitted")
    for mask in masks():
        closed = list(caps)
        fixed_cost = 0
        for char, (index, fee) in zip(mask, ACTIVATION):
            if char == "0":
                closed[index] = 0
            else:
                fixed_cost += fee
        results[mask] = lower_bound(base, closed, MASK_POTENTIALS[mask]) + fixed_cost
    return lp, results


def check_case(case, discrete, bound):
    supply, demand, lanes = (MODEL[k] for k in ("supply", "demand", "lanes"))
    require(case["success"] is True and type(case["status"]) is int and case["status"] == 0, "not optimal")
    require(len(case["flow"]) == len(lanes) and len(case["activation"]) == len(ACTIVATION), "invalid output shape")
    require(all("Unrecognized options detected" in n and "threads" in n for n in case["notices"]),
            "unexpected solver warning")
    flow, act = [list(map(numeric, v)) for v in (case["flow"], case["activation"])]
    y_raw = list(act)
    require(all(-EPS <= z <= 1 + EPS for z in act), "activation outside [0,1]")
    if discrete:
        f, a = list(map(round, flow)), list(map(round, act))
        require(all(abs(x-y) <= EPS for x,y in zip(flow+act, f+a)), "non-integral MILP report")
    else:
        f, a = flow, act
    sent, got = [Q(0) for _ in supply], [Q(0) for _ in demand]
    raw_s, raw_d = sent.copy(), got.copy()
    exact_cost, raw_cost = Q(0), Q(0)
    slack = 0 if discrete else EPS
    for (i, j, cap, c), x, raw in zip(lanes, f, flow):
        require(-slack <= x <= cap + slack and -EPS <= raw <= cap + EPS, "flow outside lane bounds")
        sent[i] += x
        got[j] += x
        raw_s[i] += raw
        raw_d[j] += raw
        exact_cost += c*x
        raw_cost += c*raw
    require(all(abs(a-b) <= slack for a,b in zip(sent+got, supply+demand)), "supply/demand failure")
    require(all(abs(a-b) <= EPS for a,b in zip(raw_s+raw_d, supply+demand)), "raw supply/demand failure")
    for z, raw_z, (index, fee) in zip(a, y_raw, ACTIVATION):
        cap = lanes[index][2]
        require(f[index] <= cap*z + slack and flow[index] <= cap*raw_z + EPS, "closed/underactivated lane was used")
        exact_cost += fee*z
        raw_cost += fee*raw_z
    obj = numeric(case["objective"])
    require(abs(obj-raw_cost) <= EPS and abs(obj-exact_cost) <= EPS, "reported objective disagrees with allocation")
    require(abs(exact_cost-bound) <= slack, "primal cost does not meet independent global bound")
    return a


def verify(result, *, host_diagnostic=False):
    require(result["scipy"] == ("1.17.0" if host_diagnostic else "1.18.1"), "wrong SciPy version")
    require(result["native"] == ["scipy.optimize._highspy._core", "scipy.optimize._highspy._highs_options"],
            "missing native provider")
    require(result["format"] == "csc" and result["shape"] == [31, 60] and result["nnz"] == 120,
            "not the pinned sparse matrix")
    require(set(result["cases"]) == {"continuous_lp", "integer_milp"}, "required case absent")
    lower, all_masks = certificates()
    integer = min(all_masks.values())
    require(lower == Q(18457,21) and integer == 898 and integer > lower, "certificate differs")
    relaxed = check_case(result["cases"]["continuous_lp"], False, lower)
    discrete = check_case(result["cases"]["integer_milp"], True, integer)
    require(any(EPS < v < 1-EPS for v in relaxed), "LP did not demonstrate fractional activation")
    mask = "".join(map(str, discrete))
    require(all_masks[mask] == integer, "integer activation mask mismatch")
    return {"verified": True, "integer_cost": int(integer), "lp_cost": str(lower),
            "absolute_integrality_gap": str(integer-lower), "mask": mask,
            "mask_lower_bounds": {mask: int(c) for mask,c in all_masks.items()}}


def unique_record(items):
    record = {}
    for k, v in items:
        require(k not in record, "duplicate JSON key")
        record[k] = v
    return record


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin, parse_float=Decimal, object_pairs_hook=unique_record)), sort_keys=True))
