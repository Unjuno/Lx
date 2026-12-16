"""Independent closed-form symmetric thermal modes and multiprecision fit."""
from decimal import Decimal
from math import isfinite

def check_results(cases,out):
    import mpmath as m
    def require(ok,s):
        if not ok:raise ValueError(s)
    require(out.get("outcome")=="passed" and len(out.get("cases",[]))==1,"no accepted ODE fit")
    v=out["cases"][0];c=cases[0]
    require(v["id"]==c["id"] and v["state"]=="ok","wrong fit")
    with m.workdps(55):
        a,b=map(lambda x:m.mpf(str(x)),c["initial"]);k=m.mpf(str(c["coupling"]));p=m.mpf(str(c["power"]))
        data=[[m.mpf(str(x)) for x in row] for row in c["rows"]]
        lo,hi=map(lambda x:m.mpf(str(x)),c["bounds"])
        def pair(h,t):
            def mode(rate,z):
                return z*m.exp(-rate*t)-p*m.expm1(-rate*t)/(2*rate)
            x=mode(h,(a+b)/2);y=mode(h+2*k,(a-b)/2)
            return x+y,x-y
        def q(h):
            return m.fsum(((z-y)/s)**2 for t,x1,x2,s1,s2 in data for z,y,s in zip(pair(h,t),(x1,x2),(s1,s2)))
        grid=[lo+(hi-lo)*i/100 for i in range(101)]
        i=min(range(len(grid)),key=lambda i:q(grid[i]))
        require(0<i<100,"reference minimum at boundary")
        fit=m.findroot(lambda h:m.diff(q,h),(grid[i-1],grid[i+1]),tol=m.mpf("1e-40"))
        require(lo<fit<hi,"reference root not bracketed")
        def num(x):
            require(type(x) in (int,float,Decimal) and isfinite(x),"invalid number")
            return m.mpf(str(x))
        h=num(v["ambient_loss"])
        loss_error=abs(h-fit)
        require(loss_error<=m.mpf("3e-6"),"fit mismatch")
        require(abs(num(v["chi2"])-q(fit))<m.mpf("4e-5"),"chi-square mismatch")
        info=m.fsum((m.diff(lambda kk:pair(kk,t)[j],fit)/s)**2 for t,_,_,s1,s2 in data for j,s in enumerate((s1,s2)))
        se=1/m.sqrt(info)
        require(abs(num(v["local_se"])-se)<m.mpf("3e-6"),"uncertainty mismatch")
        err={}
        for name in ("predictions","refined_predictions","standardized_residuals"):
            matrix=v[name]
            require(type(matrix) is list and len(matrix)==len(data) and all(type(row) is list and len(row)==2 for row in matrix),"invalid prediction shape")
            errors=[]
            for row,(t,y1,y2,s1,s2) in zip(matrix,data):
                exact=pair(h,t)
                if name=="standardized_residuals":exact=((exact[0]-y1)/s1,(exact[1]-y2)/s2)
                errors.extend(abs(num(x)-y) for x,y in zip(row,exact))
            err[name]=max(errors)
        require(err["predictions"]<m.mpf("2e-5") and err["refined_predictions"]<m.mpf("2e-6") and err["standardized_residuals"]<m.mpf("2e-4"),"ODE trajectory mismatch")
        future=list(map(lambda x:m.mpf(str(x)),c["forecast"]))
        require(len(v["forecast_times"])==len(future) and len(v["forecast"])==len(future)
                and len(v["forecast_parameter_se"])==len(future),"forecast count mismatch")
        fe=ue=m.mpf(0)
        for t,reported,pred,unc in zip(future,v["forecast_times"],v["forecast"],v["forecast_parameter_se"]):
            require(num(reported)==t and len(pred)==len(unc)==2,"forecast shape/time")
            for j in range(2):
                fe=max(fe,abs(num(pred[j])-pair(h,t)[j]))
                ue=max(ue,abs(num(unc[j])-abs(m.diff(lambda z:pair(z,t)[j],fit))*se))
        require(fe<m.mpf("2e-6") and ue<m.mpf("3e-6"),"forecast or parameter-only uncertainty mismatch")
        require(abs(num(v["stiffness_ratio"])-(h+2*k)/h)<m.mpf("1e-8"),"wrong stiffness")
        err.update(held_out_forecasts=fe,held_out_parameter_se=ue)
        return {"scipy":out["scipy"],"cases":[{"id":c["id"],"analytic_reference_rate":m.nstr(fit,24),
                "rate_abs_error":m.nstr(loss_error,14),"analytic_se":m.nstr(se,24),"max_errors":{k:m.nstr(e,14) for k,e in err.items()}}]}
