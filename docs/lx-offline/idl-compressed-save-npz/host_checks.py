from pathlib import Path
import json,random
from fixture import make
from job import process
from oracle import verify

r=random.Random(601); items=0
for i in range(26):
    p={j:r.randrange(-4096,4097) for j in r.sample(range(1440),i*64//25)}
    b=make(p)
    items+=verify(b,process(b))['tensors_checked']
a=Path("input.sav").read_bytes()
bad=[a[:-1],a+b'\0',a[:3]+b'\x04'+a[4:],a[:7]+b'\x09'+a[8:],a[:9]+b'\x01'+a[10:],
     make({0:5000}),make({0:1.5}),make({j:4 for j in range(65)}),
     a[:77]+b"\xde"+a[78:]]
for v in bad:
    try:process(v)
    except ValueError: pass
    except Exception as e:
        if type(e).__name__!="error":raise
    else:raise AssertionError("accepted invalid IDL compressed input")
print(json.dumps(dict(host_cases=26,exact_tensor_values=items,refused=len(bad),pinned=verify(a,process(a))),sort_keys=True,indent=2))
