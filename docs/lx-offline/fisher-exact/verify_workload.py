"""Independent integer enumeration of fixed-margin 2x2 tables."""
from fractions import Fraction
from decimal import Decimal
from math import comb,isfinite

def reference(table,alt):
    (a,b),(c,d)=table; m=a+b; n=c+d; k=a+c
    if min(m,n,k,b+d)==0:return Fraction(1),None,"undefined"
    weights={i:comb(m,i)*comb(n,k-i) for i in range(max(0,k-n),min(m,k)+1)}
    p=Fraction(sum(w for i,w in weights.items() if (i<=a if alt=="less" else i>=a if alt=="greater" else w<=weights[a])),
               sum(weights.values()))
    if b*c==0:return p,None,"infinite"
    return p,Fraction(a*d,b*c),"finite"

def check_results(cases,out):
    def require(ok,why):
        if not ok:raise ValueError(why)
    require(out.get("outcome")=="passed" and out.get("api_module")=="scipy.stats._stats_py"
            and len(out.get("cases",[]))==len(cases),"missing original SciPy fisher_exact")
    result=[]
    for c,row in zip(cases,out["cases"]):
        p,ratio,state=reference(c["table"],c["alternative"])
        require(row.get("id")==c["id"] and row.get("odds_state")==state,"incorrect odds-ratio state")
        def compare(x,ref):
            require(type(x) in (int,float,Decimal) and isfinite(x),"invalid result")
            delta=abs(Fraction(str(x))-ref)
            require(delta<=Fraction(3,10**13)*max(1,abs(ref)),"fixed-margin reference mismatch")
            return delta
        err=compare(row["pvalue"],p)
        if ratio is None:require(row["odds_ratio"] is None,"invented nonfinite odds ratio")
        else:err=max(err,compare(row["odds_ratio"],ratio))
        result.append(dict(id=c["id"],reference_p=str(p),max_error=float(err)))
    return dict(scipy=out["scipy"],cases=result)
