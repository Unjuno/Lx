"""No solver dependency: verify sparse transport primal and dual independently."""
import json
import sys
from collections import defaultdict
from decimal import Decimal as D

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

u = [3,4,5,6,7,3,4,5,6,7,3,4]
v = [4,7,10,6,9,5,8,4,7,10,6,9,5,8,4,7]
TOL = D("1e-7")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def finite(x):
    require(type(x) in (int, D), "non-numeric field")
    result = D(x)
    require(result.is_finite(), "non-finite field")
    return result


def verify_case(p):
    s, d, lanes = (MODEL[k] for k in ("supply", "demand", "lanes"))
    require(p["success"] is True and type(p["status"]) is int and p["status"] == 0, "not optimal")
    require(len(p["x"]) == len(lanes), "wrong lane count")
    require(all("Unrecognized options detected" in x and "threads" in x for x in p["notices"]),
            "unexpected warnings")
    x = list(map(finite, p["x"]))
    integers = [round(f) for f in x]
    require(all(abs(f - z) <= TOL for f, z in zip(x, integers)), "not integer")
    sent, got = [0] * len(s), [0] * len(d)
    sent_raw, got_raw = [D(0)] * len(s), [D(0)] * len(d)
    primal = reported_primal = 0
    dual = sum(v * q for v, q in zip(u, s)) + sum(v * q for v, q in zip(v, d))
    positive = saturated = 0
    tight = defaultdict(list)
    for (i, j, cap, cost), delivered, raw in zip(lanes, integers, x):
        require(0 <= delivered <= cap and -TOL <= raw <= cap + TOL, "lane bounds")
        sent[i] += delivered
        got[j] += delivered
        sent_raw[i] += raw
        got_raw[j] += raw
        primal += cost * delivered
        reported_primal += cost * raw
        reduced_cost = cost - u[i] - v[j]
        dual += min(reduced_cost, 0) * cap  # exact lower bound on every feasible flow
        if reduced_cost > 0:
            require(delivered == 0, "positive reduced cost lane used")
            positive += 1
        elif reduced_cost < 0:
            require(delivered == cap, "negative reduced cost lane not saturated")
            saturated += 1
        else:
            tight[i].append(len(s) + j)
            tight[len(s) + j].append(i)
    require(sent == s and got == d, "exact supply/demand balance")
    require(all(abs(a-b) <= TOL for a, b in zip(sent_raw + got_raw, s + d)), "raw node balance")
    objective = finite(p["objective"])
    require(abs(objective - primal) <= TOL and abs(objective - reported_primal) <= TOL,
            "objective does not equal lane costs")
    require(primal == dual == 860, "integer primal and independent continuous dual bound differ")
    # Fixed positive/negative reduced-cost lanes leave a tree of tight lanes.
    visited, queue = set(), [0]
    while queue:
        node = queue.pop()
        if node not in visited:
            visited.add(node)
            queue.extend(tight[node])
    require(len(visited) == 28 and sum(map(len, tight.values())) == 54, "tight graph is not a spanning tree")
    return {"verified": True, "integer_cost": primal, "dual_lower_bound": dual, "lanes": len(lanes),
            "units": sum(s), "positive_reduced_cost_lanes": positive, "negative_lanes_at_capacity": saturated,
            "tight_tree_edges": 27}



def verify(p):
    require(p["scipy"] == "1.18.1" and p["native"] ==
            ["scipy.optimize._highspy._core", "scipy.optimize._highspy._highs_options"],
            "wrong runtime provider")
    require(p["format"] == "csc" and p["shape"] == [28, 57] and p["nnz"] == 114, "not the sparse fixture")
    require(set(p["cases"]) == {"continuous_lp", "integer_milp"}, "missing LP/MILP result")
    lp = verify_case(p["cases"]["continuous_lp"])
    milp = verify_case(p["cases"]["integer_milp"])
    require(lp == milp, "sparse LP and MILP certificates differ")
    return {**milp, "continuous_lp_cost": lp["integer_cost"], "integer_milp_cost": milp["integer_cost"]}


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin, parse_float=D)), sort_keys=True))
