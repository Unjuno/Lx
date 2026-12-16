"""Original SciPy scalar-denominator FIR through the unchanged upstream SciPy stats API."""
from decimal import Decimal
from math import isfinite
import json
import re

MAX_BYTES=8192

def require(ok,s):
    if not ok:raise ValueError(s)

def rejected_constant(_):
    raise ValueError("nonfinite input")

def object_from_pairs(items):
    d={}
    for k,v in items:
        require(k not in d,"duplicate key")
        d[k]=v
    return d

def number(x,lo,hi):
    require(type(x) in (Decimal,int),"expected JSON number")
    y=float(x)
    require(isfinite(y) and lo<=y<=hi,"out of bounds")
    return y

def read_workload(data):
    require(type(data) is bytes and 0<len(data)<=MAX_BYTES,"invalid input bytes")
    p=json.loads(data,parse_float=Decimal,parse_constant=rejected_constant,object_pairs_hook=object_from_pairs)
    require(type(p) is dict and set(p)=={"schema","cases"} and type(p["schema"]) is int
            and p["schema"]==1 and type(p["cases"]) is list and 1<=len(p["cases"])<=4,"invalid cases")
    rows=[];ids=set(); budget=0
    def vec(v,lo,hi):
        require(type(v) is list and lo<=len(v)<=hi,"invalid vector shape")
        return [number(x,-1e6,1e6) for x in v]
    for c in p["cases"]:
        require(type(c) is dict and set(c)=={"id","b","a","x","zi","chunks","frequency"},"invalid case")
        i=c["id"];require(type(i) is str and re.fullmatch("[A-Za-z0-9_-]{1,32}",i) and i not in ids,"invalid identifier")
        b=vec(c["b"],1,8);a=number(c["a"],-1e6,1e6)
        require(abs(a)>=2**-20,"nonzero, bounded scalar denominator required")
        x=vec(c["x"],1,24); zi=vec(c["zi"],len(b)-1,len(b)-1); ch=c["chunks"]
        require(type(ch) is list and 1<=len(ch)<=8 and all(type(k) is int and k>=1 for k in ch)
                and sum(ch)==len(x),"chunks must partition input samples")
        freq=c["frequency"]
        if freq is not None:
            require(type(freq) is dict and set(freq)=={"fs","hz"} and len(b)<=3,"frequency probe supports at most 3 taps")
            fs=number(freq["fs"],1.,1e7); hz=freq["hz"]
            require(type(hz) is list and 1<=len(hz)<=8,"explicit frequency grid required")
            freq=dict(fs=fs,hz=[number(v,0,fs/2) for v in hz])
        budget+=2*len(x)+(2+len(ch))*(len(b)-1)+(3*len(freq["hz"]) if freq else 0)
        rows.append(dict(id=i,b=b,a=a,x=x,zi=zi,chunks=ch,frequency=freq));ids.add(i)
    require(budget<=125,"combined output budget exceeded")
    return rows

def solve(cases):
    import scipy
    from scipy.signal import lfilter,freqz_sos
    out=[]
    for c in cases:
        b,a,x,z=(c[k] for k in ("b","a","x","zi"))
        y,tail=lfilter(b,[a],x,zi=z)
        blocks=[]; states=[]; k=0
        for n in c["chunks"]:
            v,z=lfilter(b,[a],x[k:k+n],zi=z)
            k+=n
            blocks.extend(v.tolist())
            states.append(z.tolist())
        row=dict(id=c["id"],output=y.tolist(),tail=tail.tolist(),chunked=blocks,states=states,frequency=None)
        if c["frequency"]:
            f=c["frequency"]; impulse=lfilter(b,[a],[1]+[0]*(len(b)-1))
            coeff=[v/a for v in b]+[0]*(3-len(b))
            hz,h=freqz_sos([coeff+[1,0,0]],f["hz"],fs=f["fs"])
            row["frequency"]=dict(hz=hz.tolist(),impulse=impulse.tolist(),
                                  response=[[float(v.real),float(v.imag)] for v in h])
        out.append(row)
    return dict(schema=1,outcome="passed",scipy=scipy.__version__,api_module=lfilter.__module__,cases=out)
