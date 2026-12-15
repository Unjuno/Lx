"""The pinned v11.0.0 API on read-only L1 directory dependencies."""
import sys
import skfem
if skfem.__version__ != '11.0.0' or not skfem.__file__.startswith('/lx-deps/skfem/'):
    raise RuntimeError('expected the pinned scikit-fem directory dependency')
def lx_emit(name, data):
    if name != 'answer' or type(data) is not bytes:
        raise ValueError('unexpected fixture output')
    sys.stdout.buffer.write(data)

import json,numpy as np
from skfem import MeshTri,Basis,ElementTriP1,asm,condense,solve,LinearForm,Functional
from skfem.models.poisson import laplace
@LinearForm
def f(v,w): return 2*np.pi**2*np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1])*v
@Functional
def error(w): return (w.uh-np.sin(np.pi*w.x[0])*np.sin(np.pi*w.x[1]))**2
b=Basis(MeshTri().refined(4),ElementTriP1(),intorder=5)
u=solve(*condense(asm(laplace,b),asm(f,b),D=b.get_dofs()))
e=float(np.sqrt(error.assemble(b,uh=b.interpolate(u))))
assert e<.006 and b.N==289
lx_emit('answer',json.dumps({'dofs':int(b.N),'l2_error':round(e,8)},separators=(',',':')).encode())
