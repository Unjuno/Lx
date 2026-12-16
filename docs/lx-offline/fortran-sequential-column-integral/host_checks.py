import json,random
from fixture import make,IDS,THICK,FIELD,VALID
from job import process
from oracle import verify

rng=random.Random(7323); examined=0
for i in range(36):
    n=i%32+1;k=i%24+1
    ids=rng.sample(range(2**32,2**32+20000),n)
    thickness=[rng.randint(1,10000000) for _ in range(k)]
    valid=[[rng.choice([False,True,True]) for _ in range(k)] for _ in range(n)]
    field=[[rng.randint(0,4000000)/4 if flag else 0. for flag in station] for station in valid]
    raw=make(ids,thickness,field,valid)
    checked=verify(raw,process(raw))
    assert checked["stations"]==ids
    examined+=n*k
raw=make()
mis=[raw[:3],raw[:-1],raw+b'\x01',raw[:20]+b'\0'*4+raw[24:],
     raw[:4]+b'LXFR'+raw[8:],raw.replace(b'thickness=mm',b'thickness=cm'),
     make(IDS[:3]+[IDS[0]]),make(IDS,[0,*THICK[1:]]),
     make(IDS,THICK,[(1.1,*FIELD[0][1:]),*FIELD[1:]]),
     make(IDS,THICK,[(float('nan'),*FIELD[0][1:]),*FIELD[1:]]),
     make(IDS,THICK,FIELD,[(2,*VALID[0][1:]),*VALID[1:]]),
     make(IDS,THICK,[(1.25,1,3.75,8),*FIELD[1:]])]
for b in mis:
    try: process(b)
    except ValueError: pass
    else: raise AssertionError("accepted invalid files")
print(json.dumps(dict(host_cases=36,source_cells=examined,refusals=len(mis),pinned=verify(raw,process(raw))),sort_keys=True,indent=2))
