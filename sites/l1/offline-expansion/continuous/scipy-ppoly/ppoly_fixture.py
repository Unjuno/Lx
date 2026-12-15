"""Genuine public PPoly, independent piecewise quadratic value/derivative/integral."""
import json
from scipy.interpolate import PPoly
p=PPoly([[1.,-.5],[2.,3.],[1.,4.]],[0.,1.,2.],extrapolate=False)
points=[0.,.25,.5,.75,1.,1.25,1.5,2.]
def exact(x,k):
    a,b,c,t=(1.,2.,1.,x) if x<1 else (-.5,3.,4.,x-1)
    return (a*t*t+b*t+c,2*a*t+b,2*a)[k]
err=max(abs(float(p(x,k))-exact(x,k)) for x in points for k in range(3))
total=float(p.integrate(0.,2.))
if type(p).__module__!='scipy.interpolate._interpolate' or err>1e-12 or abs(total-23/3)>1e-12:
    raise ValueError((err,total))
print(json.dumps({"oracle_checks":25,"max_pointwise_error":err,"integral":total}))
