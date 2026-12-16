"""Exact moments plus independent exact expected spectra/projectors for the fixture."""
from fractions import Fraction as F

V=((1,2,2),(2,1,-2),(-2,2,-1))
A=((F(9,2),F(3),F(3,2)),(F(18,5),F(18,5),F(9,5)),(F(9),F(0),F(0)),(F(0),F(0),F(0)))
N=("translated-distinct","tied-top","rank-one","zero-variance")
S=("unique-top","ambiguous-top","unique-top","zero-variance")

def check_results(cases,out):
    if out.get("kernel")!="numpy.linalg.eigh" or out.get("outcome")!="passed":
        raise ValueError("wrong scientific kernel")
    answer=[]
    for index,(c,g) in enumerate(zip(cases,out["cases"],strict=True)):
        if c["id"]!=g["id"] or c["id"]!=N[index] or g["status"]!=S[index]:
            raise ValueError("wrong fixture/status")
        x=[[F(a) for a in t] for t in c["samples"]]; w=list(map(F,c["weights"]))
        mu=[sum(v*row[j] for v,row in zip(w,x))/sum(w) for j in range(3)]
        C=[[sum(v*(t[i]-mu[i])*(t[j]-mu[j]) for v,t in zip(w,x))/sum(w) for j in range(3)] for i in range(3)]
        vals=A[index];P=[[F(a*b,9) for b in V[0]] for a in V[0]]
        # Validate the exact closed-form spectrum from the fixture itself.
        for v,lam in zip(V,vals):
            for i in range(3):
                if sum(C[i][j]*v[j] for j in range(3))!=lam*v[i]:
                    raise ValueError("inconsistent exact mode fixture")
        errors=[]
        def ck(a,b,atol=F(1,10**12)):
            if a is None: raise ValueError("missing numeric result")
            err=abs(F(a)-b)
            if err>atol:raise ValueError("independent exact reference mismatch")
            errors.append(float(err))
        for a,b in zip(g["mean"],mu,strict=True):ck(a,b,F(1,10**9))
        for rr,ee in zip(g["covariance"],C,strict=True):
            for a,b in zip(rr,ee,strict=True):ck(a,b)
        for a,b in zip(g["eigenvalues"],vals,strict=True):ck(a,b)
        if vals[0]:
            ck(g["top_fraction"],vals[0]/sum(vals))
        elif g["top_fraction"] is not None:
            raise ValueError("zero variance has no explained fraction")
        if S[index]=="unique-top":
            for rr,ee in zip(g["top_projector"],P,strict=True):
                for a,b in zip(rr,ee,strict=True):ck(a,b)
        elif g["top_projector"] is not None:
            raise ValueError("non-identifiable mode projected")
        answer.append(dict(id=c["id"],status=g["status"],eigenvalues=list(map(str,vals)),max_error=max(errors)))
    return dict(cases=answer,numpy=out["numpy"])
