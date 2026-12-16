"""Independent multiprecision joint-fit reference."""
from decimal import Decimal
from math import isfinite

def check_results(cases,out):
    import mpmath as m
    def demand(ok,message):
        if not ok: raise ValueError(message)
    demand(out.get("schema")==1 and out.get("outcome")=="passed" and len(out.get("cases",[]))==1,"incomplete")
    actual=out["cases"][0]; case=cases[0]
    demand(actual.get("id")==case["id"] and actual.get("state")=="ok","wrong case")
    with m.workdps(65):
        data=[[[m.mpf(str(x)) for x in row] for row in s["observations"]] for s in case["series"]]
        span=max(s[-1][0]-s[0][0] for s in data)
        groups=[([(t-s[0][0])/span for t,_,_ in s],[y for _,y,_ in s],[1/d**2 for _,_,d in s]) for s in data]
        lo,hi=map(lambda x:m.mpf(str(x)),case["decay_span_bounds"])
        def profile(k):
            q=0; rows=[]
            for u,y,w in groups:
                x=[m.exp(-k*t) for t in u]; sw=m.fsum(w)
                xm=m.fsum(wi*xi for wi,xi in zip(w,x))/sw
                ym=m.fsum(wi*yi for wi,yi in zip(w,y))/sw
                amp=m.fsum(wi*(xi-xm)*(yi-ym) for wi,xi,yi in zip(w,x,y))/m.fsum(wi*(xi-xm)**2 for wi,xi in zip(w,x))
                c=ym-amp*xm
                residual=[c+amp*xi-yi for xi,yi in zip(x,y)]
                q+=m.fsum(wi*e**2 for wi,e in zip(w,residual))
                rows.append((c,amp,residual,x))
            return q,rows
        g=(m.sqrt(5)-1)/2
        grid=[lo*(hi/lo)**(m.mpf(i)/160) for i in range(161)]
        i=min(range(len(grid)),key=lambda j:profile(grid[j])[0])
        demand(0<i<160,"reference minimum at boundary")
        a,b=grid[i-1],grid[i+1]
        c,d=b-g*(b-a),a+g*(b-a)
        fc,fd=profile(c)[0],profile(d)[0]
        for _ in range(110):
            if fc<fd:
                b,d,fd=d,c,fc; c=b-g*(b-a); fc=profile(c)[0]
            else:
                a,c,fc=c,d,fd; d=a+g*(b-a); fd=profile(d)[0]
        k=(a+b)/2; q,rows=profile(k); cutoff=q+m.mpf("3.841458820694124")
        def bound(edge):
            if profile(edge)[0]<cutoff: return None
            a,b=edge,k
            for _ in range(100):
                mid=(a+b)/2
                if profile(mid)[0]>cutoff: a=mid
                else: b=mid
            return (a+b)/(2*span)
        dim=2*len(groups)+1
        info=m.matrix(dim)
        for j,((u,_,w),(_,amp,_,x)) in enumerate(zip(groups,rows)):
            for ui,wi,xi in zip(u,w,x):
                z=m.matrix(dim,1); z[2*j]=1; z[2*j+1]=xi; z[dim-1,0]=-amp*ui*span*xi
                info+=wi*z*z.T
        cov=info**-1
        worst={}
        def check(name,v,r):
            if r is None:
                demand(v is None,name)
                return
            demand(type(v) in (int,float,Decimal) and isfinite(v),name)
            e=abs(m.mpf(str(v))-r)
            demand(e<=m.mpf("2e-8")*(1+abs(r)),name+" disagrees")
            worst[name]=max(worst.get(name,0),e)
        check("rate",actual.get("shared_decay_rate"),k/span)
        check("rate_se",actual.get("shared_decay_rate_se"),m.sqrt(cov[dim-1,dim-1]))
        check("chi2",actual.get("chi2"),q)
        demand(actual.get("dof")==sum(len(x) for x in data)-dim,"wrong degrees of freedom")
        interval=actual.get("profile95_rate")
        demand(type(interval) is list and len(interval)==2,"bad interval")
        for v,r in zip(interval,(bound(lo),bound(hi))): check("profile",v,r)
        series=actual.get("series")
        demand(type(series) is list and len(series)==len(rows),"wrong sensors")
        for j,(sensor,(offset,amp,errors,_)) in enumerate(zip(series,rows)):
            demand(sensor.get("id")==case["series"][j]["id"],"wrong sensor ID")
            for key,value in (("offset",offset),("amplitude",amp),("offset_se",m.sqrt(cov[2*j,2*j])),
                              ("amplitude_se",m.sqrt(cov[2*j+1,2*j+1]))): check(key,sensor.get(key),value)
            demand(len(sensor["residuals"])==len(errors),"wrong residual count")
            for v,r in zip(sensor["residuals"],errors): check("residual",v,r)
        return {"scipy":out["scipy"],"cases":[{"id":case["id"],"reference_rate":m.nstr(k/span,23),
                                               "errors":{name:m.nstr(e,12) for name,e in worst.items()}}]}
