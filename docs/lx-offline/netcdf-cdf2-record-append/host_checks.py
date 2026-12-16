from pathlib import Path
import json,random,struct
from job import process
from oracle import verify

orig=Path('input.nc').read_bytes(); app=Path('append.json').read_bytes()
rng=random.Random(2142)
cnt=0
def encoded(rows):
    size=struct.pack('>I',len(rows))
    return orig[:4]+size+orig[8:452]+b''.join(
        struct.pack('>ihhhHBBBB',time,*[(-32768 if v is None else v) for v in xs],32768,
                    *[int(v is not None) for v in xs],129) for time,xs in rows)
for i in range(32):
    n=1+i%8;k=1+i%min(8,12-n)
    rows=[[100+j*30,[rng.choice([None,0,rng.randint(-1000,2000)]) for _ in range(3)]] for j in range(n+k)]
    first=encoded(rows[:n]); more=json.dumps(dict(rows=rows[n:]),separators=(',',':')).encode()
    got=verify(first,more,process(first,more))
    assert got["output_records"]==n+k
    cnt+=n+k
bad=[(orig[:-1],app),(orig.replace(b'CDF\x02',b'CDF\x01'),app),(orig[:4]+bytes(4)+orig[8:],app),
     (orig[:100]+bytes([orig[100]^1])+orig[101:],app),(orig[:-1]+bytes(1),app),(orig,b'{"rows":[]}'),
     (orig,b'{"rows":[[130,[1,2,3]]]}'),(orig,b'{"rows":[[145,[2,3,4]],[144,[1,2,3]]]}'),
     (orig,b'{"rows":[[160,[true,0,3]]]}'),(orig,b'{"rows":[[160,[-32768,0,3]]]}'),
     (orig,b'{"rows":[[160,[null,0,3]]],"rows":[]}')]
for a,b in bad:
    try:process(a,b)
    except ValueError:pass
    else:raise AssertionError("incorrect record accepted")
print(json.dumps(dict(host_cases=32,host_records=cnt,host_data_cells=cnt*3,refused=len(bad),
                      pinned=verify(orig,app,process(orig,app))),sort_keys=True,indent=2))
