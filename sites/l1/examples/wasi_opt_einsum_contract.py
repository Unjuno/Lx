import json, sys
from importlib.metadata import version
import numpy as np
import opt_einsum as oe
assert version('opt_einsum')=='3.4.0'
if sys.platform=='wasi':
    assert not oe.__file__.startswith('/work/dependency-')
a=np.arange(160,dtype=np.int64).reshape(4,40)%11-5
b=np.arange(120,dtype=np.int64).reshape(40,3)%7-3
c=np.arange(60,dtype=np.int64).reshape(3,20)%13-6
expr='ij,jk,kl->il'
best, plan=oe.contract_path(expr,a,b,c,optimize='optimal')
_, slow=oe.contract_path(expr,a,b,c,optimize=[(1,2),(0,1)])
actual=oe.contract(expr,a,b,c,optimize=best,backend='numpy')
expect=[[sum(int(a[i,j])*int(b[j,k])*int(c[k,l]) for j in range(40) for k in range(3))
         for l in range(20)] for i in range(4)]
assert actual.shape==(4,20) and actual.tolist()==expect
flops=[int(slow.opt_cost),int(plan.opt_cost)]
elements=[int(slow.largest_intermediate),int(plan.largest_intermediate)]
assert flops==[11200,1440] and elements==[800,80]
out={'first':int(actual[0,0]),'last':int(actual[-1,-1]),'largest_intermediate':elements,
     'planner_flops':flops,'shape':list(actual.shape),'sum':int(actual.sum())}
sys.stdout.write(json.dumps(out,sort_keys=True,separators=(',',':')))
