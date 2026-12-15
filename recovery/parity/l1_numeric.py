import json
import numpy as np
from scipy.linalg import solve
from scipy.optimize import brentq
import autograd.numpy as anp
from autograd import grad
x=np.array([1.,2.,3.])
a=np.array([[3.,1.],[1.,2.]])
t=np.arange(5,dtype=float)
print(json.dumps({"dot":int(np.dot([1,2,3],[4,5,6])),"solve":solve(a,[9.,8.]).round(8).tolist(),"ols":np.linalg.lstsq(np.column_stack((t,np.ones(5))),2*t+1,rcond=None)[0].round(8).tolist(),"root":round(brentq(lambda z:z*z-2.,1.,2.),8),"gradient":grad(lambda y:anp.sum(y*y))(x).round(8).tolist()},sort_keys=True,separators=(",",":")))
