import json,random
from fixture import make,ROWS
from job import process
from oracle import verify

rng=random.Random(817)
cases=[]
for case in range(40):
    n=1+case%48
    r=[]
    for i in range(case*6):
        if n==1: break
        a,b=sorted(rng.sample(range(1,n+1),2),reverse=True)
        r.append((a,b,rng.randint(1,1000000)))
    p=make(n,r)
    cases.append(verify(p,process(p)))
src=make()
bad=[src[:-1],src.replace(b"integer",b"real"),src.replace(b"symmetric",b"general"),make(49,[]),
     make(7,ROWS+[(8,2,1)]),make(8,ROWS+[(3,3,1)]),make(8,ROWS+[(3,4,5)]),make(8,ROWS+[(3,2,0)]),
     make(8,ROWS+[(3,2,1000001)]),make(8,ROWS+[(3,2,-1)]),make(8,ROWS*40),
     src.replace(b" 8 9",b" 8 8",1)]
for b in bad:
    try: process(b)
    except ValueError: pass
    else: raise AssertionError("accepted invalid form")
print(json.dumps(dict(host_cases=len(cases),raw_edges_checked=sum(v["raw_edges"] for v in cases),
                      sparse_entries_checked=sum(v["output_entries"] for v in cases),
                      refused=len(bad),pinned=verify(src,process(src))),indent=2,sort_keys=True))
