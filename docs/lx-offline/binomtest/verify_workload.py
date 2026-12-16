"""Independent finite-binomial sums and Wilson score inversion."""
from decimal import Decimal
from math import comb,isfinite

def check_results(cases,out):
    import mpmath as mp
    def require(ok,why):
        if not ok:raise ValueError(why)
    require(out.get("outcome")=="passed" and out.get("api_module")=="scipy.stats._binomtest"
            and len(out.get("cases",[]))==len(cases),"missing original SciPy inference")
    results=[]
    with mp.workdps(65):
        for c,row in zip(cases,out["cases"]):
            require(row.get("id")==c["id"] and row.get("state")=="ok","invalid result")
            k,n=c["k"],c["n"];alt=c["alternative"];p=mp.mpf(str(c["p"]))
            def masses(x):
                return [comb(n,i)*x**i*(1-x)**(n-i) for i in range(n+1)]
            w=masses(p)
            if alt=="less":prob=mp.fsum(w[:k+1])
            elif alt=="greater":prob=mp.fsum(w[k:])
            else:prob=mp.fsum(x for x in w if x<=w[k]+mp.mpf("1e-60"))
            a=(1-mp.mpf(str(c["confidence"])))/(2 if alt=="two-sided" else 1)
            def root(f):
                lo,hi=mp.mpf(0),mp.mpf(1)
                for _ in range(170):
                    z=(lo+hi)/2
                    if f(z)<0:lo=z
                    else:hi=z
                return (lo+hi)/2
            exact=[0 if k==0 or alt=="less" else root(lambda x:mp.fsum(masses(x)[k:])-a),
                   1 if k==n or alt=="greater" else root(lambda x:a-mp.fsum(masses(x)[:k+1]))]
            phat=mp.mpf(k)/n
            z=mp.sqrt(2)*mp.erfinv(1-2*a)
            def score_r(x):return z*mp.sqrt(x*(1-x)/n)
            wilson=[0 if k==0 or alt=="less" else root(lambda x:x+score_r(x)-phat),
                    1 if k==n or alt=="greater" else root(lambda x:x-score_r(x)-phat)]
            errs=[]
            for name,target in (("statistic",[phat]),("pvalue",[prob]),("exact",exact),("wilson",wilson)):
                values=row[name] if name in ("exact","wilson") else [row[name]]
                require(type(values) is list and len(values)==len(target),"bad interval shape")
                for x,y in zip(values,target):
                    require(type(x) in (int,float,Decimal) and isfinite(x),"invalid value")
                    err=abs(mp.mpf(str(x))-y);require(err<mp.mpf("3e-10"),name+" reference mismatch")
                    errs.append(err)
            results.append(dict(id=c["id"],reference_p=mp.nstr(prob,24),max_error=mp.nstr(max(errs),15)))
    return dict(scipy=out["scipy"],cases=results)
