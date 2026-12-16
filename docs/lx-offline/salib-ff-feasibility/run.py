"""Pending genuine public SALib serial API only; no runtime substitution."""
import importlib.metadata
import json
import math
import sys

def validated(m):
    if type(m) is not dict or set(m)!={"schema","factor_names","responses"} or m["schema"]!="lx-salib-ff-v1":
        raise ValueError("invalid fixed screening schema")
    if m["factor_names"]!=["A","B","C","D"]:
        raise ValueError("invalid fixed columns")
    y=m["responses"]
    if type(y) is not list or len(y)!=8 or not all(type(v) in (int,float) and math.isfinite(v) and abs(v)<=100 for v in y):
        raise ValueError("invalid ordered responses")
    return y

def main(path):
    with open(path,"rb") as fd:
        raw=fd.read(1025)
    if len(raw)>1024:
        raise ValueError("input size exceeds 1024 bytes")
    m=json.loads(raw); y=validated(m)
    import numpy as np
    from SALib.sample import ff as sample_ff
    from SALib.analyze import ff as analyze_ff
    if importlib.metadata.version("SALib")!="1.5.1":
        raise RuntimeError("expected original SALib 1.5.1")
    p=dict(num_vars=4,names=m["factor_names"],bounds=[[-1,1]]*4)
    x=sample_ff.sample(p)
    expected=[[(-1 if i>=4 else 1)*(-1 if ((i%4)&j).bit_count()%2 else 1) for j in range(4)] for i in range(8)]
    if x.tolist()!=expected:
        raise ValueError("unexpected design order; responses do not align")
    result=analyze_ff.analyze(p,x,np.asarray(y,dtype=float),second_order=True)
    print(json.dumps(dict(schema="lx-salib-ff-result-v1",salib="1.5.1",x=x.tolist(),main=result["ME"].tolist(),
                          pairs=result["interaction_names"],interactions=[float(v) for v in result["IE"]]),
                     separators=(",",":"),allow_nan=False))

if __name__=="__main__":
    main(sys.argv[1])
