"""Independent beta-integral t and integer-binomial coverage reference."""
from decimal import Decimal
from math import comb,isfinite

def check_results(cases,out):
    import mpmath as m
    def require(ok,s):
        if not ok:raise ValueError(s)
    c=cases[0]
    require(out.get("outcome")=="passed" and len(out.get("cases",[]))==1,"incomplete")
    v=out["cases"][0]
    require(v["id"]==c["id"] and v["state"]=="ok","wrong case")
    require(v["methods"]==["student_t","known_sigma_z","plug_in_z"] and len(v["rows"])==len(c["groups"]),"wrong shape")
    with m.workdps(55):
        def n(x):
            require(type(x) in (int,float,Decimal) and isfinite(x),"invalid value")
            return m.mpf(str(x))
        a=(1-n(c["confidence"]))/2; z=m.sqrt(2)*m.erfinv(1-2*a)
        def invert(f,target,lo,hi):
            for _ in range(125):
                mid=(lo+hi)/2
                if f(mid)<target:lo=mid
                else:hi=mid
            return (lo+hi)/2
        def t_upper(df,t):
            return m.betainc(m.mpf(df)/2,m.mpf(".5"),0,df/(df+t*t),regularized=True)/2
        worst=m.mpf(0)
        def close(x,y):
            nonlocal worst
            e=abs(n(x)-y);require(e<=m.mpf("3e-9"),"reference mismatch");worst=max(worst,e)
        counts=[0,0,0]; mu=n(c["true_mean"]); sigma=n(c["known_sigma"])
        for sample,row in zip(c["groups"],v["rows"]):
            xs=list(map(n,sample)); k=len(xs); df=k-1
            mean=m.fsum(xs)/k; se=m.sqrt(m.fsum((x-mean)**2 for x in xs)/(k*df))
            q=invert(lambda t:1-t_upper(df,t),1-a,m.mpf(0),m.mpf(20))
            radii=[q*se,z*sigma/m.sqrt(k),z*se]
            hits=[abs(mean-mu)<=r for r in radii]
            require(row["n"]==k and row["covered"]==hits and len(row["radii"])==3,"coverage classification mismatch")
            counts=[i+int(j) for i,j in zip(counts,hits)]
            close(row["mean"],mean)
            close(row["t_p_value"],2*t_upper(df,abs(mean-mu)/se))
            for x,y in zip(row["radii"],radii):close(x,y)
        k=len(v["rows"])
        require(v["hits"]==counts and len(v["coverage"])==len(v["coverage_exact_intervals"])==3,"coverage total mismatch")
        def tail(j,p):
            return m.fsum(comb(k,i)*p**i*(1-p)**(k-i) for i in range(j,k+1))
        for j,(f,endpoints) in enumerate(zip(v["coverage"],v["coverage_exact_intervals"])):
            h=counts[j];close(f,m.mpf(h)/k)
            low=m.mpf(0) if h==0 else invert(lambda p:tail(h,p),a,m.mpf(0),m.mpf(1))
            high=m.mpf(1) if h==k else invert(lambda p:tail(h+1,p),1-a,m.mpf(0),m.mpf(1))
            require(len(endpoints)==2,"bad interval shape")
            close(endpoints[0],low);close(endpoints[1],high)
        return {"scipy":out["scipy"],"cases":[{"id":c["id"],"independent_hits":counts,
                                                   "max_abs_error":m.nstr(worst,15)}]}
