"""Missing sizes only, same legacy square P1 Poisson problem and quadrature."""
import json
from math import isfinite,sqrt

import numpy as np

# Same legacy mesh rule and positive degree-five triangle quadrature.
BARY = np.array([
    [1/3, 1/3, 1/3],
    [.059715871789770, .470142064105115, .470142064105115],
    [.470142064105115, .059715871789770, .470142064105115],
    [.470142064105115, .470142064105115, .059715871789770],
    [.797426985353087, .101286507323456, .101286507323456],
    [.101286507323456, .797426985353087, .101286507323456],
    [.101286507323456, .101286507323456, .797426985353087],
])
QUAD = np.array([.225]+[.132394152788506]*3+[.125939180544827]*3)
REF = {8:.02113367133382839,32:.0013504396716634975}


def assemble(n):
    """Return quadrature-assembled P1 interior load and geometry, not a solve."""
    if type(n) is not int or n not in (8,16,32):
        raise ValueError("fixed legacy grid sizes only")
    side=n+1
    x,y=np.mgrid[:side,:side]
    ll=(side*x[:-1,:-1]+y[:-1,:-1]).ravel()
    tri=np.concatenate((np.column_stack((ll,ll+side,ll+1)),
                        np.column_stack((ll+side+1,ll+1,ll+side))))
    vertices=np.column_stack((x.ravel(),y.ravel()))[tri]/n
    qcoords=BARY@vertices
    truth=np.sin(np.pi*qcoords[:,:,0])*np.sin(np.pi*qcoords[:,:,1])
    area=1/(2*n*n)
    load=((2*np.pi**2*truth*QUAD)@BARY)*area
    f=np.zeros(side*side)
    np.add.at(f,tri.ravel(),load.ravel())
    return f.reshape(side,side)[1:-1,1:-1],tri,truth


def sine_solve(n,f):
    """Solve the exact 5-point P1 interior stiffness using the sine basis."""
    frequency=np.arange(1,n)
    angles=(np.pi/n)*frequency
    s=sqrt(2/n)*np.sin(np.outer(angles,frequency))
    modes=4*np.sin(angles/2)**2
    eigen=modes[:,None]+modes[None,:]
    return s@((s.T@f@s)/eigen)@s.T


def solve_case(n):
    if type(n) is not int or n not in REF:
        raise ValueError("only the missing legacy refinements 8 and 32 may be solved")
    f,tri,truth=assemble(n)
    field=np.zeros((n+1,n+1))
    u=field[1:-1,1:-1]
    u[:]=sine_solve(n,f)
    applied=4*u-field[:-2,1:-1]-field[2:,1:-1]-field[1:-1,:-2]-field[1:-1,2:]
    residual=float(np.linalg.norm(applied-f)/np.linalg.norm(f))
    e=field.ravel()[tri]@BARY.T-truth
    l2=float(np.sqrt(np.sum((e*e)@QUAD)/(2*n*n)))
    edge=float(max(np.max(np.abs(field[0,:])),np.max(np.abs(field[-1,:])),
                   np.max(np.abs(field[:,0])),np.max(np.abs(field[:,-1]))))
    if (not np.isfinite(field).all() or not isfinite(l2) or not residual<1e-9
            or abs(l2-REF[n])>5e-13 or edge!=0 or (n==32 and not l2<.002)):
        raise ArithmeticError("legacy finite-element accuracy or residual gate failed")
    return {"n":n,"dofs":(n+1)**2,"interior":(n-1)**2,"triangles":len(tri),
            "l2_error":l2,"relative_residual_l2":residual,"boundary_max":edge}


if __name__=="__main__":
    print(json.dumps({"new_cases":[solve_case(8),solve_case(32)]},
                     sort_keys=True,separators=(",",":"),allow_nan=False))
