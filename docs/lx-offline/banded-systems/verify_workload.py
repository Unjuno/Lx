"""Independent Fraction system expansion, partial pivot elimination and leading minors."""
from fractions import Fraction as F

def expand(c):
    n=c["n"]; a=[[F(0)]*n for _ in range(n)]
    for d,v in enumerate(c["bands"],-c["lower"]):
        for h,value in enumerate(v):
            i=h+max(-d,0);j=h+max(d,0)
            a[i][j]=F(value)
            if c["kind"]!="general":a[j][i]=F(value)
    return a

def elimination(a,b):
    n=len(a); m=[[*row,*rhs] for row,rhs in zip(a,b,strict=True)]; det=F(1)
    for j in range(n):
        p=max(range(j,n),key=lambda k:abs(m[k][j]))
        if not m[p][j]:return F(0),None
        if p!=j:m[p],m[j]=m[j],m[p];det=-det
        r=m[j][j];det*=r; m[j]=[v/r for v in m[j]]
        for i in range(n):
            if i!=j:
                r=m[i][j]
                if r:m[i]=[v-r*w for v,w in zip(m[i],m[j],strict=True)]
    return det,[row[n:] for row in m]

EXPECTED=("gtsv","gbsv","ptsv","pbsv","gtsv","pbsv")

def check_results(cases,out):
    if out.get("outcome")!="passed" or out.get("api_modules")!=["scipy.linalg._basic"]*2:
        raise ValueError("did not run original SciPy banded APIs")
    report=[]
    for idx,(c,g) in enumerate(zip(cases,out["cases"],strict=True)):
        a=expand(c); n=len(a); b=[list(map(F,row)) for row in c["rhs"]]
        determinant,ref=elimination(a,b)
        minors=[elimination([r[:j] for r in a[:j]],[[] for _ in range(j)])[0] for j in range(1,n+1)] if c["kind"]!="general" else []
        status=("not-positive-definite" if any(x<=0 for x in minors) else
                "singular" if determinant==0 else "solved")
        if g["id"]!=c["id"] or g["kernel"]!=EXPECTED[idx] or g["status"]!=status:
            raise ValueError("fixture outcome/dispatch mismatch")
        row=dict(id=c["id"],state=status,kernel=g["kernel"],determinant=str(determinant),
                 leading_minors=list(map(str,minors)))
        if status!="solved":
            if g["solution"] is not None:raise ValueError("failure cannot include a solution")
            report.append(row);continue
        fitted=[[F(v) for v in rs] for rs in g["solution"]]
        errors=[abs(v-e) for rs,es in zip(fitted,ref,strict=True) for v,e in zip(rs,es,strict=True)]
        residual=max(abs(sum(a[i][k]*fitted[k][j] for k in range(n))-b[i][j])
                     for i in range(n) for j in range(len(b[0])))
        scale=max(sum(map(abs,r)) for r in a)*max(abs(v) for r in fitted for v in r)+max(abs(v) for r in b for v in r)
        scaled=residual/scale if scale else residual
        if max(errors)>F(1,10**10) or scaled>F(1,10**12):raise ValueError("independent solution/residual mismatch")
        row.update(max_error=float(max(errors)),scaled_residual=float(scaled),rhs_columns=len(b[0]))
        report.append(row)
    return dict(cases=report,scipy=out["scipy"])
