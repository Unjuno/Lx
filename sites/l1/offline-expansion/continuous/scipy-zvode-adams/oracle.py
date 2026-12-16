"""Independent analytic oracle for the two-state ZVODE probe; Python stdlib only."""
from decimal import Decimal as D, localcontext
import json
import sys

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

p = json.load(sys.stdin, parse_float=D)
need(p["scipy"] == "1.18.1" and p["solver"] == "zvode"
     and p["method"] == 1, "version or Adams identity")
need(len(p["rows"]) == 5, "row count")
with localcontext() as ctx:
    ctx.prec = 75
    pi = D("3.141592653589793238462643383279502884197169399375105820974944592307816406286")
    times = [0, pi/3, pi/2, 2*pi/3, pi]
    s2, s3 = D(2).sqrt()/2, D(3).sqrt()/2
    expected = [(1,0),(s3,-D("0.5")),(s2,-s2),(D("0.5"),-s3),(0,-1)]
    errors, norms = [], []
    for row, time, (a0,b0) in zip(p["rows"],times,expected):
        need(row["ok"] is True and abs(D(row["t"])-time) < D("2e-15"), "stop or grid")
        need(all(isinstance(v,(D,int)) and D(v).is_finite()
             for v in row["a"] + row["b"]), "nonfinite amplitude")
        ar, ai = map(D,row["a"])
        br, bi = map(D,row["b"])
        errors.extend((abs(ar-a0),abs(ai),abs(br),abs(bi-b0)))
        norms.append(abs(ar*ar+ai*ai+br*br+bi*bi-1))
    need(max(errors) <= D("2e-8"), "amplitude error")
    need(max(norms) <= D("3e-8"), "norm drift")
print(json.dumps({"component_checks":len(errors),"norm_checks":len(norms),
                  "max_component_error":str(max(errors)),"max_norm_error":str(max(norms))},
                 sort_keys=True))
