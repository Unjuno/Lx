"""Independent Decimal oracle for the pinned BDF fixture, reading JSON on stdin."""
from decimal import Decimal as D, localcontext
import json
import sys

def need(condition, message):
    if not condition:
        raise ValueError(message)

p = json.load(sys.stdin, parse_float=D)
need(set(p) == {"scipy","method","success","status","nfev","njev","nlu","times","state"}, "fields")
need(p["scipy"] == "1.18.1" and p["method"] == "BDF", "API and version")
need(p["success"] is True and type(p["status"]) is int and p["status"] == 0, "final time")
need(all(type(p[k]) is int for k in ("nfev","njev","nlu"))
     and p["nfev"] > 0 and p["nlu"] > 0 and p["njev"] == 0, "constant dense Jacobian/LU")
times = list(map(D, ("0","0.02","0.1","0.5","1")))
need(p["times"] == times, "time grid")
state = p["state"]
need(len(state) == 2 and all(len(row) == len(times) for row in state), "shape")
need(all(type(v) in (D,int) and D(v).is_finite() for row in state for v in row), "nonfinite state")
xe, ye, se = [], [], []
with localcontext() as ctx:
    ctx.prec = 80
    for i,t in enumerate(times):
        x, y = D(state[0][i]), D(state[1][i])
        slow, fast = 3*(-t).exp(), (-50*t).exp()
        xe.append(abs(x-(slow-fast))); ye.append(abs(y-fast)); se.append(abs(x+y-slow))
        need(xe[-1] <= D("1e-5"), f"x error at {t}")
        need(ye[-1] <= (D("3e-7") if t <= D("0.1") else D("1e-8")), f"y error at {t}")
        need(se[-1] <= D("1e-5"), f"slow-mode invariant at {t}")
print(json.dumps(dict(checks=15, max_x_error=str(max(xe)), max_y_error=str(max(ye)),
                      max_invariant_error=str(max(se))), sort_keys=True))
