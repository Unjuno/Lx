"""Bounded zero-order hold of a benign two-zone thermal model."""
import json
from math import fsum,log

TERMS = 32
TOL = 2e-13


def small_matrix_product(a,b):
    return tuple(tuple(fsum(a[i][k]*b[k][j] for k in range(3))
                       for j in range(3)) for i in range(3))


def zoh2(a,b,dt):
    """2x2 A and one input B, with dt*||[A,B;0,0]||_inf at most 3."""
    def vector(x):
        return type(x) in (tuple,list) and len(x)==2
    def safe(x):
        return type(x) in (int,float) and abs(x)<=1e6
    if (not vector(a) or not all(map(vector,a)) or not vector(b)
            or not all(safe(x) for x in (*a[0],*a[1],*b))
            or not safe(dt) or not 1e-6<=dt<=1):
        raise ValueError("invalid bounded 2-state ZOH inputs")
    m=tuple(tuple(dt*x for x in (*row,bi)) for row,bi in zip(a,b))+((0.,0.,0.),)
    if max(fsum(abs(x) for x in row) for row in m)>3:
        raise ValueError("ZOH scaled augmented norm exceeds 3")
    ident=tuple(tuple(float(i==j) for j in range(3)) for i in range(3))
    term=total=ident
    for n in range(1,TERMS+1):
        term=tuple(tuple(x/n for x in row) for row in small_matrix_product(term,m))
        total=tuple(tuple(fsum((x,y)) for x,y in zip(row,step))
                    for row,step in zip(total,term))
    # [exp(A*dt), integral exp(A*s) B ds] is the upper block of exp(m).
    return (total[0][:2],total[1][:2]),(total[0][2],total[1][2])


def dot2(a,b):
    return fsum(x*y for x,y in zip(a,b))


def thermal_fixture():
    ad,bd=zoh2(((-1,1),(0,-2)),(1,1),log(2))
    state=(0.,0.)
    got=[]
    for _ in range(3):
        state=tuple(dot2(row,state)+z for row,z in zip(ad,bd))
        got.append(state)
    ad_b=tuple(dot2(row,bd) for row in ad)
    od=ad[0][1]
    rd=bd[0]*ad_b[1]-bd[1]*ad_b[0]
    expected=((.5,.25),(0.,.25),(.625,.375),(.625,.375),
              (1.03125,.46875),(1.2578125,.4921875),(.25,-.09375))
    actual=(*ad,bd,*got,(od,rd))
    if any(abs(x-y)>TOL for row,want in zip(actual,expected) for x,y in zip(row,want)):
        raise ArithmeticError("thermal ZOH differs from the exact two-mode oracle")
    return {"ad":[[round(x,12) for x in row] for row in ad],
            "bd":[round(x,12) for x in bd],
            "unit_hold_states":[[round(x,12) for x in row] for row in got],
            "observability_det":round(od,12),"reachability_det":round(rd,12),
            "terms":TERMS}


if __name__=="__main__":
    print(json.dumps(thermal_fixture(),sort_keys=True,separators=(",",":"),allow_nan=False))
