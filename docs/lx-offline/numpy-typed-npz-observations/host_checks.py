import json,random
from fixture import make,OBS,ST
from job import transform
from oracle import stats

rng=random.Random(3521)
tested=0
for i in range(30):
    n=(i*256)//29
    keys=[(k+9,'μ'+str(k)) for k in range(i%24+1)]
    rows=[]
    for t in rng.sample(range(30000),n):
        valid=rng.choice([True,False,True])
        rows.append((rng.choice(keys)[0],1700000000+t,rng.randint(-32768,32767) if valid else 0,valid))
    raw=make(rows,keys)
    got=stats(raw,transform(raw))
    assert got['source_rows']==n
    tested+=n
bad=[make(OBS+[OBS[0]]),make(OBS,ST+ST[:1]),make([(41,0,7,True)]),
     make([(42,-1,7,True)]),make([(42,4102444801,7,True)]),make([(42,10,1,False)]),
     make(OBS,[(77,''),*ST[1:]]),make([],[]),make([(42,i,1,True) for i in range(257)])]
for b in bad:
    try: transform(b)
    except ValueError: pass
    else: raise AssertionError('accepted invalid input')
raw=make()
print(json.dumps(dict(valid_generated=30,source_rows_checked=tested,rejected=len(bad),pinned=stats(raw,transform(raw))),sort_keys=True,indent=2))
