"""Independent exact proof for a robust attenuation fit and held-out predictions."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
import sys
DATA=json.loads(Path(__file__).with_name("fixture.json").read_bytes(),parse_float=F)

def audit(out):
    f=DATA
    g,r=map(F,f["expected"])
    rows=f["train"]
    delta=F(f["huber_delta"])
    def loss(v,p):
        a=abs(v-p)
        return a*a/2 if a<=delta else delta*a-delta**2/2
    def derivative(v,p):
        return max(-delta,min(delta,p-v))
    def objective(a,b):
        return sum(loss(x,a*b**d)+loss(y,a*b**d) for d,x,y in rows)
    optimum=objective(g,r)
    assert optimum==F(939,32)
    # Convex per-distance Huber pairs all attain their lower bound at truth.
    # Strictly quadratic d=0 and d=1 pairs identify (g,r) uniquely in bounds.
    strict=set()
    for d,x,y in rows:
        at=g*r**d
        assert derivative(x,at)+derivative(y,at)==0
        if abs(x-at)<delta and abs(y-at)<delta:
            strict.add(d)
    assert {0,1}<=strict
    assert any(abs(g*r**d-x)!=abs(g*r**d-y) for d,x,y in rows)
    assert all(lo<x<hi for (lo,hi),x in zip(f["bounds"],(g,r),strict=True))
    perturb=[objective(g+F(1,64),r),objective(g-F(1,64),r),
             objective(g,r+F(1,4096)),objective(g,r-F(1,4096))]
    assert min(perturb)>optimum
    want=[g*r**d for d in f["heldout"]]
    assert set(f["heldout"]).isdisjoint([x[0] for x in rows])
    model_delta,pred_delta,loss_delta=[],[],[]
    for start,got in zip(f["starts"],out,strict=True):
        assert set(got)=={"start","start_loss","params","loss","iterations","calls","flag","heldout_prediction"}
        assert all(type(v) in (int,float) and math.isfinite(v) for v in got["params"]+got["heldout_prediction"]+[got["loss"],got["start_loss"]])
        assert got["start"]==list(map(float,start)) and got["flag"]==0
        assert abs(got["start_loss"]-float(objective(*start)))<1e-10
        assert 1<=got["iterations"]<400 and 1<=got["calls"]<750
        model_delta.extend(abs(a-float(b)) for a,b in zip(got["params"],(g,r),strict=True))
        pred_delta.extend(abs(a-float(b)) for a,b in zip(got["heldout_prediction"],want,strict=True))
        loss_delta.append(abs(got["loss"]-float(optimum)))
    assert max(model_delta)<1e-6 and max(pred_delta)<1e-6 and max(loss_delta)<1e-12
    return dict(independent="exact_convex_pair_lower_bound_with_unique_inlier_parameters",
                exact_optimum=str(optimum),expected_parameters=[str(g),str(r)],expected_heldout=list(map(str,want)),
                max_parameter_error=max(model_delta),max_prediction_error=max(pred_delta),
                max_objective_error=max(loss_delta),starts=len(out),min_perturbation_gap=str(min(perturb)-optimum))
if __name__=="__main__":
    print(json.dumps(audit(json.load(sys.stdin)),sort_keys=True))
