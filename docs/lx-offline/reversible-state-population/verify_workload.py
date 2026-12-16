"""Independent high-precision uniformization and Markov invariants."""
from decimal import Decimal as D,localcontext

def matmul(a,b):
    return [[sum(x*y for x,y in zip(row,col,strict=True)) for col in zip(*b)] for row in a]

def from_generator(c):
    m=list(map(D,c["state_masses"])); g=[list(map(D,row)) for row in c["conductance"]]
    n=len(m); t=D(c["time_s"]); x=list(map(D,c["initial"])); pi=[v/sum(m) for v in m]
    I=[[D(j==i) for j in range(n)] for i in range(n)]
    diag=[sum(g[i])/m[i] for i in range(n)]
    mu=max(diag); lam=mu*t
    if not lam:return I,x,pi,D(0)
    kernel=[[I[i][j]+(g[i][j]/m[i] if i!=j else -diag[i])/mu for j in range(n)] for i in range(n)]
    term=I; w=(-lam).exp(); out=[[w*v for v in row] for row in I]
    for k in range(1,400):
        term=matmul(term,kernel); w=w*lam/k
        for i in range(n):
            for j in range(n):out[i][j]+=w*term[i][j]
        q=lam/(k+2)
        if q<1:
            tail=w*lam/(k+1)/(1-q)
            if tail<D("1e-60"):
                return out,matmul([x],out)[0],pi,tail
    raise ValueError("reference did not meet Poisson tail bound")

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("kernel")!="numpy.linalg.eigh":
        raise ValueError("wrong numerical backend")
    rows=[]
    with localcontext() as ctx:
        ctx.prec=85
        for c,g in zip(cases,out["cases"],strict=True):
            if g.get("id")!=c["id"] or g.get("status")!="ok":raise ValueError("fixture not solved")
            P,y,pi,tail=from_generator(c)
            actual=[list(map(D,row)) for row in g["transition"]]
            errs=[abs(v-e) for row,ref in zip(actual,P,strict=True) for v,e in zip(row,ref,strict=True)]
            errs.extend(abs(D(v)-e) for v,e in zip(g["population"],y,strict=True))
            errs.extend(abs(D(v)-e) for v,e in zip(g["stationary"],pi,strict=True))
            n=len(pi)
            if c["id"]=="unequal-two-state":
                # p(0->1) follows the exact two-state reversible relaxation law.
                law=D(3)/4*(1-(-D(2)).exp())
                if abs(P[0][1]-law)>D("2e-60"):raise ValueError("uniformization disagrees with closed form")
            if c["id"]=="disconnected" and (actual[0][2]!=0 or actual[1][2]!=0 or actual[2][2]!=1):
                raise ValueError("isolated state gained/lost mass")
            if c["id"]=="exact-time-zero" and (actual!=P or list(map(D,g["population"]))!=y):
                raise ValueError("time-zero output not exact")
            balance=max(abs(pi[i]*actual[i][j]-pi[j]*actual[j][i]) for i in range(n) for j in range(n))
            err=max(errs+[balance]+[abs(sum(r)-1) for r in actual]+
                    [abs(a-b) for a,b in zip(matmul([pi],actual)[0],pi)])
            if min(q for row in actual for q in row)<-D("2e-13") or err>D("2e-12"):
                raise ValueError("independent probabilities/flux fail")
            rows.append(dict(id=c["id"],max_error=float(err),max_balance_error=float(balance),
                             tail_bound=float(tail),population=[float(v) for v in y]))
    return dict(cases=rows,numpy=out["numpy"])
