import _imp
import json
print(json.dumps({"native": {name:_imp.is_builtin(name) for name in ("scipy.optimize._highspy._core","scipy.optimize._highspy._highs_options","scipy.linalg._fblas")}},sort_keys=True,separators=(",",":")),flush=True)
from scipy.optimize import linprog
r=linprog([1,2],A_ub=[[-1,-1]],b_ub=[-3],bounds=(0,None),method='highs')
x,y=map(float,r.x)
assert r.success and r.status==0 and abs(r.fun-3)<1e-9 and abs(x-3)<1e-9 and abs(y)<1e-9
assert x>=-1e-9 and y>=-1e-9 and x+y>=3-1e-9
print(json.dumps({"x":[x,y],"fun":float(r.fun),"status":int(r.status)},sort_keys=True,separators=(",",":")))
