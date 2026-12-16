"""Independent mpmath Gauss–Legendre evaluation of Plackett's relation."""
from decimal import Decimal
from math import isfinite


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def references(case, dps):
    import mpmath as mp
    with mp.workdps(dps):
        a,b,rho=(mp.mpf(str(case[k])) for k in ("a","b","rho"))
        pa=mp.erfc(a/mp.sqrt(2))/2
        pb=mp.erfc(b/mp.sqrt(2))/2
        if a+b<=mp.mpf("0.1"):
            # The joint probability here exceeds 0.0318 by the lowest-rho
            # orthant bound minus the mass of the two threshold strips.
            # Starting at independence is therefore well-conditioned and
            # avoids the thin boundary layer next to correlation -1.
            def density(r):
                scale=1-r*r
                return mp.exp(-(a*a-2*r*a*b+b*b)/(2*scale))/(2*mp.pi*mp.sqrt(scale))
            change=mp.quad(density,[0,rho/2,rho],method="gauss-legendre",maxdegree=9) if rho else 0
            joint=pa*pb+change
            return joint,pa+pb-joint,pa,pb
        left=(a+b)**2/8
        right=(a-b)**2/8
        end=mp.sqrt((1+rho)/(1-rho))

        def log_kernel(t):
            # r=(t²-1)/(t²+1) with zero joint risk at r=-1 (a,b>=0).
            if not t:
                return -mp.inf if left else -right
            q=1+t*t
            return -left*q/(t*t)-right*q-mp.log(q)

        knots={end*i/16 for i in range(17)}
        if left:
            width=mp.sqrt(left)
            knots.update(width*i for i in (mp.mpf("0.1"),mp.mpf("0.5"),1,2,5)
                         if width*i<end)

        # Normalize before quadrature, since mpmath uses an absolute
        # stopping criterion and a raw tiny integral may stop too early.
        pivot=max(log_kernel(t) for t in knots)
        integral=mp.quad(lambda t: mp.exp(log_kernel(t)-pivot),sorted(knots),
                         method="gauss-legendre",maxdegree=9)
        joint=mp.exp(pivot)*integral/mp.pi
        return joint,pa+pb-joint,pa,pb


def check_results(cases, output):
    import mpmath as mp
    require(type(output) is dict and output.get("schema")==1 and output.get("outcome")=="passed"
            and type(output.get("scipy")) is str and type(output.get("cases")) is list
            and len(output["cases"])==len(cases),"incomplete output")
    verified=[]
    with mp.workdps(85):
        for case, observed in zip(cases, output["cases"]):
            name=case["id"]
            require(type(observed) is dict and observed.get("id")==name and observed.get("state")=="ok"
                    and type(observed.get("nfev")) is int and 0<observed["nfev"]<=8192
                    and type(observed.get("status")) is int and observed["status"]==0,"failed or invalid case: "+name)
            lo,hi=references(case,55),references(case,85)
            ref,either,pa,pb=hi
            floor=mp.mpf("1e-24")
            agreement=abs(lo[0]/ref-1)
            require(ref>0 and agreement<=floor,"independent reference did not stabilize: "+name)
            if not case["rho"]:
                require(abs(ref/(pa*pb)-1)<=floor,"independent-margin checkpoint: "+name)
            if not case["a"] and not case["b"]:
                exact=mp.mpf(1)/4+mp.asin(mp.mpf(str(case["rho"])))/(2*mp.pi)
                require(abs(ref/exact-1)<=floor,"orthant checkpoint: "+name)

            def number(key):
                x=observed.get(key)
                require(type(x) in (int,float,Decimal) and isfinite(x),"invalid "+key+": "+name)
                return mp.mpf(str(x))

            relative=abs(number("joint_probability")/ref-1)
            log_error=abs(number("log_joint_probability")-mp.log(ref))
            either_error=abs(number("either_probability")-either)
            marg_a=abs(number("marginal_a")-pa)
            marg_b=abs(number("marginal_b")-pb)
            require(relative<=mp.mpf("2e-9") and log_error<=mp.mpf("2e-9")
                    and max(either_error,marg_a,marg_b)<=mp.mpf("2e-11"),"reference mismatch: "+name)
            verified.append({"id":name,"nfev":observed["nfev"],"reference_joint":mp.nstr(ref,26),
                             "relative_joint_error":mp.nstr(relative,15),"absolute_log_joint_error":mp.nstr(log_error,15),
                             "absolute_either_error":mp.nstr(either_error,15),
                             "worst_marginal_error":mp.nstr(max(marg_a,marg_b),15),
                             "reference_relative_55_85dps":mp.nstr(agreement,12)})
    return {"cases":verified,"scipy":output["scipy"],"reference":"mpmath Gauss-Legendre / Plackett identity"}
