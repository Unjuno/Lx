from pathlib import Path
import random,json
from job import run_bound
from oracle import verify

raw=Path("metrology.json").read_bytes()
rng=random.Random(7723)
values=0
for c in range(25):
    n=c%5+2
    rec=[]
    for j in range(n):
        unit=rng.choice(["um","mm","cm","in"])
        rec.append(dict(id=chr(65+j),value=rng.randrange(0,10000),unit=unit,sigma=rng.randrange(4),group=rng.choice(["a","b",None])))
    item=json.dumps(dict(systematics_um=dict(a=rng.randrange(100000),b=rng.randrange(100000)),observations=rec)).encode()
    values+=verify(item,run_bound(item))["exact_covariance_entries"]
bad=[b'',b'null',b'{"systematics_um":{},"systematics_um":{},"observations":[]}',
     raw.replace(b'"mm"',b'"m"'),raw.replace(b'"board"}',b'"unknown"}'),
     raw.replace(b'"sigma":2',b'"sigma":200'),raw.replace(b'"value":100',b'"value":true',1),
     raw.replace(b'"id":"B"',b'"id":"A"'),raw.replace(b'"board":400', b'"board":-1'),raw+b'Z']
for y in bad:
    try: run_bound(y)
    except ValueError:pass
    else:raise AssertionError('invalid input admitted')
print(json.dumps(dict(host_cases=25,host_covariance_entries=values,refused=len(bad),
                      pinned=verify(raw,run_bound(raw))),sort_keys=True,indent=2))
