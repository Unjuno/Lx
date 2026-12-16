"""Independent direct signed weighted sums and 70-digit normalized oracle."""
from decimal import Decimal as D,localcontext

def verify(a,v,normal,outgoing,sym,result):
    L,d,ap,d2=result;n=len(a);m=len(v[0])
    with localcontext() as ctx:
        ctx.prec=70
        a=[[D(float(w)) if i!=j else D(0) for j,w in enumerate(row)] for i,row in enumerate(a)]
        if sym:a=[[a[i][j]+a[j][i] for j in range(n)] for i in range(n)]
        weights=a
        v=[[D(float(x)) for x in row] for row in v]
        degree=[sum(a[i] if outgoing else [row[i] for row in a]) for i in range(n)]
        scale=[(w.sqrt() if w else D(1)) if normal else D(w) for w in degree]
        ref=[[(-a[i][j]/(scale[i]*scale[j]) if normal else -a[i][j]) if i!=j else
              (D(bool(degree[i])) if normal else degree[i]) for j in range(n)] for i in range(n)]
        expected=[[sum(ref[i][j]*v[j][k] for j in range(n)) for k in range(m)] for i in range(n)]
        errors=[]
        def chk(a,b):
            e=abs(D(float(a))-D(b))
            if e>D("3e-13")*max(1,abs(b)):raise ValueError("graph reference mismatch")
            errors.append(float(e))
        for rr,aa in zip(ref,L,strict=True):
            for ga,ex in zip(aa,rr,strict=True):chk(ga,ex)
        for rr,aa in zip(expected,ap,strict=True):
            for a,b in zip(aa,rr,strict=True):chk(a,b)
        for g1,g2,ex in zip(d,d2,scale,strict=True):chk(g1,ex);chk(g2,ex)
        energy_ref=[]
        if sym and not normal:
            for k in range(m):
                energy=sum(v[i][k]*D(float(ap[i][k])) for i in range(n))
                edge=sum(weights[i][j]*(v[i][k]-v[j][k])**2 for i in range(n) for j in range(i))
                chk(energy,edge);energy_ref.append(str(edge))
        return dict(degree=[str(w) for w in degree],
                    max_error=max(errors),normalized=normal,symmetrized=sym,energy=energy_ref)

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api_module")!="scipy.sparse.csgraph._laplacian":
        raise ValueError("missing original SciPy graph Laplacian")
    rows=[]
    for c,r in zip(cases,out["cases"],strict=True):
        if c["id"]!=r["id"]:raise ValueError("wrong fixture")
        args=[c[k] for k in ("graph","probe","normalize","out_degree","symmetrize")]
        result=[r[k] for k in ("laplacian","degree_scale","applied","function_scale")]
        rows.append(dict(id=c["id"],**verify(*args,result)))
    return dict(scipy=out["scipy"],cases=rows)
