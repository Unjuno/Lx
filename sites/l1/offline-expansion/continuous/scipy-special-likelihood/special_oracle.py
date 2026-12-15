import json, math, sys
value=json.load(sys.stdin)
assert set(value)=={"scipy","poisson","score","hessian","probit"} and value["scipy"]=="1.18.1"
poisson=8*math.log(2)-math.log(12)-7.5
probit=math.fsum(math.log(math.erfc(-x/math.sqrt(2))/2) for x in (-8,-12,1,0))
assert len(value["score"])==2 and len(value["hessian"])==2 and all(len(row)==2 for row in value["hessian"])
actual=[value["poisson"],*value["score"],*value["hessian"][0],*value["hessian"][1],value["probit"]]
expected=[poisson,-1.5,-1.5,-7.5,-9.5,-9.5,-18.5,probit]
errors=[abs(x-y) for x,y in zip(actual,expected)]
assert all(math.isfinite(e) and e<=1e-12 for e in errors),errors
print(json.dumps(dict(checks=len(errors),max_abs_error=max(errors))))
