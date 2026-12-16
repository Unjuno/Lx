"""Independent exact dense normal equations and verified one-step failure."""
from fractions import Fraction as F
from math import sqrt,isclose

def solve_exact(rows,rhs):
    m=[list(r)+[b] for r,b in zip(rows,rhs,strict=True)];n=len(rhs)
    for k in range(n):
        j=next(j for j in range(k,n) if m[j][k])
        m[k],m[j]=m[j],m[k]
        p=m[k][k];m[k]=[a/p for a in m[k]]
        for j in range(n):
            if j!=k:
                q=m[j][k];m[j]=[a-q*b for a,b in zip(m[j],m[k],strict=True)]
    return [r[-1] for r in m]

def dot(p,q):return sum(a*b for a,b in zip(p,q,strict=True))

def certify(c,r):
    obs,w,g,s=([F(float(v)) for v in c[k]] for k in ("obs","w","gradient","edge_weight"))
    n=len(obs);d=F(float(c["damp"]))
    if d==0 and not any(w):
        if r!={"state":"unanchored"}:raise ValueError("singular unanchored model was represented as solved")
        return dict(state="unanchored")
    a=[[w[i] if i==j else F(0) for j in range(n)] for i in range(n)]
    a += [[-s[i] if j==i else s[i] if j==i+1 else F(0) for j in range(n)] for i in range(n-1)]
    b=[u*v for u,v in zip(w,obs)]+[u*v for u,v in zip(s,g)]
    at=list(zip(*a,strict=True))
    eq=[[dot(x,y)+(d*d if i==j else 0) for j,y in enumerate(at)] for i,x in enumerate(at)]
    v=[dot(z,b) for z in at]
    ref=solve_exact(eq,v)
    if r["state"]=="iteration-cap":
        if c["maxiter"]!=1 or r["iterations"]!=1 or r["stop"]!=7:
            raise ValueError("unexpected iteration refusal")
        # A one-step Krylov solution lies in span(A^T b). Show that even the
        # exact optimum along that span cannot solve the full normal equations.
        vv=dot(v,v)
        if not vv:raise ValueError("zero direction should already solve")
        a_v=[dot(t,v) for t in eq];gamma=vv/dot(v,a_v)
        rem=[gamma*z-y for z,y in zip(a_v,v,strict=True)]
        if not any(rem):raise ValueError("one iteration should have sufficed")
        return dict(state="iteration-cap",one_step_normal_residual=sqrt(float(dot(rem,rem))))
    if r["state"]!="solved":raise ValueError("unverified solver status")
    x=[F(float(v)) for v in r["x"]]
    err=max(abs(float(a-b)) for a,b in zip(ref,x,strict=True))
    residual=[dot(row,x)-y for row,y in zip(a,b,strict=True)]
    normal=[dot(row,x)-y for row,y in zip(eq,v,strict=True)]
    normr=sqrt(float(dot(residual,residual)+d*d*dot(x,x)))
    normar=sqrt(float(dot(normal,normal)))
    if err>2e-10 or normar>5e-10 or r["adjoint_error"]>1e-11 or not isclose(r["residual_norm"],normr,abs_tol=1e-10):
        raise ValueError("solution, residual or adjoint disagreement")
    if not isclose(r["normal_residual_norm"],normar,abs_tol=5e-10):raise ValueError("normal residual disagreement")
    px=list(range(1,n+1));py=list(range(1,2*n))
    points=[dot(row,px) for row in a]; adjoint=[dot(col,py) for col in at]
    adj_error=max(abs(float(v)-float(w)) for v,w in zip(points+adjoint,r["forward_probe"]+r["adjoint_probe"],strict=True))
    if adj_error>1e-11:raise ValueError("independent forward or adjoint probe mismatch")
    return dict(state="solved",adjoint_probe_error=adj_error,parameters=[str(v) for v in ref],max_error=err,
                residual_norm=normr,normal_residual_norm=normar)

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api_module")!="scipy.sparse.linalg._isolve.lsmr":
        raise ValueError("missing original SciPy LSMR")
    rows=[]
    for c,r in zip(cases,out["cases"],strict=True):
        r=dict(r)
        if r.pop("id")!=c["id"]:raise ValueError("wrong fixture")
        rows.append(dict(id=c["id"],**certify(c,r)))
    return dict(scipy=out["scipy"],cases=rows)
