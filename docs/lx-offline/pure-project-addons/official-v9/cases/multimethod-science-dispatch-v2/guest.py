from dataclasses import dataclass
from importlib.metadata import version
import json
import multimethod as mm

assert version('multimethod')=='1.12'
assert mm.__file__.startswith('/work/project.zip/multimethod/')

@dataclass(frozen=True)
class Scalar:
    value:float

@dataclass(frozen=True)
class Vector:
    x:float
    y:float

class CalibratedScalar(Scalar):
    pass

@mm.multimethod
def product(a:Scalar,b:Scalar):
    return {"route":"scalar-scalar","values":[a.value*b.value]}

@product.register
def _(a:Scalar,b:Vector):
    return {"route":"scalar-vector","values":[a.value*b.x,a.value*b.y]}

@product.register
def _(a:Vector,b:Scalar):
    return {"route":"vector-scalar","values":[a.x*b.value,a.y*b.value]}

@product.register
def _(a:Vector,b:Vector):
    return {"route":"vector-vector","values":[a.x*b.x+a.y*b.y]}

registered_signatures=len(product)
pairs=[(Scalar(-3),Scalar(4)),(CalibratedScalar(2.5),Vector(4,-2)),(Vector(4,-2),Scalar(-2)),
       (Vector(2,5),Vector(-4,3))]
out=[product(a,b) for a,b in pairs]
try:product('not-a-scalar',Vector(1,1))
except mm.DispatchError: rejected=True
else:raise AssertionError('unregistered signature accepted')
print(json.dumps({"schema":"lx.scientific-dispatch/v1","version":"1.12","registered":registered_signatures,"resolved_table_entries":len(product),
                  "results":out,"unregistered_rejected":rejected},
                 sort_keys=True,separators=(',',':'),allow_nan=False))
