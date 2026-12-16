import json, random
from fixture import encoded, ROWS
from job import process
from oracle import verify
rng=random.Random(2432)
good=[]
for i in range(30):
    rows=[tuple(rng.choice([rng.randint(-8388608,8388607),8388607,-8388608,-1,0,1]) for _ in range(2))
          for _ in range((1+i*127//29)*2)]
    sample=encoded(rows,(16000,24000,32000,48000,96000)[i%5])
    good.append(verify(sample,process(sample)))
raw=encoded()
rejections=[b'',raw[:40],raw[:-1],raw+b'x',encoded(ROWS[:-1]),encoded(ROWS,44100),
            raw[:4]+b'\0'*4+raw[8:],raw[:20]+b'\3'+raw[21:],raw[:32]+b'\0'+raw[33:],
            raw[:34]+b'\x20'+raw[35:],raw[:36]+b'JUNK'+raw[40:],encoded(ROWS*12)]
for case in rejections:
    try: process(case)
    except ValueError: pass
    else: raise AssertionError("accepted invalid WAV")
print(json.dumps(dict(host_cases=len(good),verified_cells=sum(c["exact_cells"] for c in good),
                      expected_refusals=len(rejections),pinned=verify(raw,process(raw))),sort_keys=True,indent=2))
