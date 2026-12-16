from pathlib import Path
import json,random
from job import process
from oracle import verify

r=random.Random(1908); known=0; rows=0
for i in range(41):
    data=dict(unit="um",sample_interval_us=50,channels=["r","a","t"],segments=[])
    for j in range(1+i%5):
        samples=[[r.choice((None,0,r.randrange(-32768,32768))) for _ in range(3)] for _ in range((i*3+j*5)%9 if i else 0)]
        data["segments"].append(dict(id=f"B{j}",start_us=r.randrange(4294967000),samples=samples))
    src=json.dumps(data).encode()
    value=verify(src,process(src))
    known+=value["exact_data_mask_pairs"];rows+=sum(value["lengths"])
raw=Path("sensors.json").read_bytes()
bad=[b'',b'{"unit":"um","unit":"um"}',raw.replace(b'"axial"',b'"ref"'),raw.replace(b'"Z"',b'"B"'),
     raw.replace(b'32767',b'32768'),raw.replace(b'-32768',b'false'),raw.replace(b'0,-1,null',b'0,-1'),
     raw.replace(b'1000',b'4294967295',1),raw.replace(b'"um"',b'"mm"'),raw.replace(b'51',b'51')+b'x',
     raw.replace(b'":50',b'":true'),b'x'*4097]
for p in bad:
    try:process(p)
    except ValueError:pass
    else:raise AssertionError("accepted invalid input")
print(json.dumps(dict(host_cases=41,source_frames=rows,exact_pairs=known,refused=len(bad),
                      pinned=verify(raw,process(raw))),sort_keys=True,indent=2))
