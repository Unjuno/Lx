import json,random
from fixture import make,ROWS
from job import process
from oracle import verify

rng=random.Random(1179)
seen=0
for i in range(38):
    n=1+i*255//37
    rows=[(rng.choice(["probe","train"]),rng.choice(["fault","nominal","calibration","?"]),
           rng.choice([None,0,rng.randint(-1000000,1000000)])) for _ in range(n)]
    src=make(rows)
    assert verify(src,process(src))["input_rows"]==n
    seen+=n
raw=make()
invalid=[raw[:-1],raw.replace(b"numeric",b"string"),raw.replace(b"split ",b"different "),
         make([]),make(ROWS*22),make([("other","fault",0)]),make([("probe","other",0)]),
         make([("probe","fault","1e6")]),make([("probe","fault",1000001)]),
         make([("probe","fault","'0'")]),make([("probe","fault","nan")]),
         make([("probe","fault","0,1")]),raw+b"\n"]
for x in invalid:
    try: process(x)
    except ValueError: pass
    else: raise AssertionError("bad file accepted")
print(json.dumps(dict(accepted=38,source_rows=seen,refused=len(invalid),pinned=verify(raw,process(raw))),sort_keys=True,indent=2))
