"""Independent, finite, exact-rational verifier; never imports or reruns a guest."""
import json,math
from fractions import Fraction as Q
def expected(xs,ys):
    x=[Q(v) for v in xs]
    y=[Q(v) for v in ys]
    mx=sum(x)/len(x)
    my=sum(y)/len(y)
    ssx=sum((v-mx)**2 for v in x)
    b=sum((a-mx)*(z-my) for a,z in zip(x,y,strict=True))/ssx
    a=my-b*mx
    rss=sum((z-a-b*v)**2 for v,z in zip(x,y,strict=True))
    tss=sum((v-my)**2 for v in y)
    return a,b,1-rss/tss,rss
def decode(s):
    def bad(x): raise ValueError("nonfinite JSON token: "+x)
    def unique(rows):
        d={}
        for k,v in rows:
            if k in d: raise ValueError("duplicate JSON key: "+k)
            d[k]=v
        return d
    return json.loads(s,parse_constant=bad,object_pairs_hook=unique)
def verify(obs,fixture,platform,version):
    if obs["platform"]!=platform or obs["libraries"]["statsmodels"]!=version:
        raise ValueError("wrong runtime or statsmodels version")
    if not obs["native_lowess"]["loaded"] or platform=="wasi" and not obs["native_lowess"]["builtin"]:
        raise ValueError("expected original API's native dependency not loaded")
    if len(obs["output"])!=len(fixture["rows"]):
        raise ValueError("wrong number of outputs")
    max_error=0
    count=0
    for row,out in zip(fixture["rows"],obs["output"],strict=True):
        if row["label"]!=out["label"] or len(out["params"])!=2: raise ValueError("wrong row identity/shape")
        target=expected(fixture["x"],row["y"])
        got=out["params"]+[out["r_squared"],out["rss"]]
        for r,v in zip(target,got,strict=True):
            if type(v) not in (int,float) or not math.isfinite(v) or abs(v-float(r))>=1e-12:
                raise ValueError("independent numerical disagreement: "+row["label"])
            max_error=max(max_error,abs(v-float(r))); count+=1
    return {"numeric_checks":count,"max_abs_error":max_error}
