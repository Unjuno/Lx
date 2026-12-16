"""Independent rational-moment and stdlib observer for synthetic calibration."""
from bisect import bisect_left
from fractions import Fraction as F
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent


def distinct(items):
    row=dict(items)
    if len(row)!=len(items):
        raise ValueError("duplicate keys")
    return row


def reference(data):
    d=json.loads(data,parse_float=F,object_pairs_hook=distinct)
    train,cal,test=(d[k] for k in ("train","calibration","test"))
    ids=[r[0] for split in (train,cal,test) for r in split]
    if (len(ids)!=len(set(ids)) or [len(train),len(cal),len(test)]!=[8,40,32]
            or d["n_bins"]!=4):
        raise ValueError("wrong fixed synthetic split")
    def moments(s):
        m=sum(F(x) for _,x,_ in s)/len(s)
        v=sum((x-m)**2 for _,x,_ in s)/len(s)
        return m,v
    eps=F(d["var_smoothing"])*moments(train)[1]
    params=[]
    for y in (0,1):
        subset=[r for r in train if r[2]==y]
        m,v=moments(subset)
        params.append((F(len(subset),len(train)),m,v+eps))
    def raw(x):
        a,b=[math.log(float(p))-.5*(math.log(float(v))+float((x-m)**2/v)) for p,m,v in params]
        return 1/(1+math.exp(a-b))
    edges=[F(1,4),F(1,2),F(3,4)]
    def binid(x):
        return bisect_left(edges,x)
    mass=[0]*4
    hits=[0]*4
    for _,x,y in cal:
        j=binid(raw(x))
        mass[j]+=1
        hits[j]+=y
    rates=[F(y+1,n+2) for y,n in zip(hits,mass)]
    baseline=F(sum(y for _,_,y in cal),len(cal))
    base=[raw(x) for _,x,_ in test]
    re=[rates[binid(p)] for p in base]
    labels=[y for _,_,y in test]
    def rel(y,p):
        table=[[] for _ in range(4)]
        for z,v in zip(y,p):
            table[binid(v)].append((z,v))
        cells=[c for c in table if c]
        return [[float(sum(z for z,_ in c)/len(c)) for c in cells],
                [float(sum(v for _,v in c)/len(c)) for c in cells]]
    def stats(p):
        return dict(brier=float(sum((z-v)**2 for z,v in zip(labels,p))/len(labels)),
                    reliability=rel(labels,p))
    return dict(calibration_total=mass,calibration_positive=hits,bin_rate=list(map(float,rates)),
                test_raw=base,test_adjusted=list(map(float,re)),prevalence=float(baseline),
                raw=stats(base),adjusted=stats(re),baseline=stats([baseline]*len(test)),
                boundary=rel(d["boundary_y"],d["boundary_p"]))


def verify(data,raw):
    if not 0<len(raw)<4000:
        raise ValueError("bad result size")
    got=json.loads(raw,object_pairs_hook=distinct)
    want=reference(data)
    def err(a,b):
        if type(b) is dict:
            if type(a) is not dict or a.keys()!=b.keys():
                raise ValueError("wrong result fields")
            return max(err(a[n],v) for n,v in b.items())
        if type(b) is list:
            if type(a) is not list or len(a)!=len(b):
                raise ValueError("wrong result shape")
            return max(err(x,y) for x,y in zip(a,b))
        if type(b) is int:
            if type(a) is not int or a!=b:
                raise ValueError("wrong observation count")
            return 0.
        if type(a) not in (int,float) or not math.isfinite(a):
            raise ValueError("invalid result value")
        return abs(a-b)
    error=err(got,want)
    if error>2e-12 or not got["adjusted"]["brier"]<min(got["raw"]["brier"],got["baseline"]["brier"]):
        raise ValueError("probabilities, boundaries or Brier mismatch")
    return dict(train=8,calibration=40,held_out=32,
                raw_brier=got["raw"]["brier"],adjusted_brier=got["adjusted"]["brier"],
                prevalence_brier=got["baseline"]["brier"],max_abs_error=error)


if __name__=="__main__":
    print(json.dumps(verify((HERE/"cal-job.json").read_bytes(),sys.stdin.buffer.read()),
                     separators=(",",":"),allow_nan=False))
