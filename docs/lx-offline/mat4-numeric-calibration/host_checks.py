from pathlib import Path
from fixture import make,TAG,GAIN,SIGNAL,record
from job import process
from oracle import verify
import json,random

r=random.Random(4761)
cases=0
for i in range(32):
    n=1+i%8;m=1+i%7
    tags=tuple(tuple(r.randint(-32768,32767) for _ in range(m)) for _ in range(n))
    gains=(tuple(r.randrange(1,33)/4 for _ in range(m)),)
    xs=tuple(tuple(complex(r.randrange(-2048,2049)/4,r.randrange(-2048,2049)/4) for _ in range(m)) for _ in range(n))
    for o in ("<",">"):
        raw=make(o,tags,gains,xs)
        verify(raw,process(raw))
        cases+=n*m
orig=Path("input.mat").read_bytes()
bad=[b'',orig[:-1],orig+b'X',orig.replace(b"tags\0",b"tagz\0"),orig.replace(b"gain\0",b"gains"),orig[1:],
     make(">",TAG,((1.5,-1,1),),SIGNAL),make(">",TAG,((1.5,1.1,1),),SIGNAL),
     make(">",TAG,GAIN,((complex(float('nan'),0),-3,.5-1j),SIGNAL[1])),
     make(">",TAG,((1.,2.),),SIGNAL),orig+record(">","tags",3,TAG),orig.replace(b'\0\0\x04\x06',b'\0\0\x04\x07',1)]
for p in bad:
    try:process(p)
    except ValueError:pass
    else:raise AssertionError("bad MAT input accepted")
print(json.dumps(dict(host_variants=64,signal_cells=cases,refused=len(bad),pinned=verify(orig,process(orig))),sort_keys=True,indent=2))
