from pathlib import Path
import json,random
from job import plot
from oracle import verify
h=Path("fixture.csv").read_bytes(); head=h.splitlines(keepends=True)[0]
rng=random.Random(950)
checked=0
for j in range(32):
    rows=[[f"A{i}",str(rng.randint(0,100)),str(rng.randint(-40,40)) if rng.random()>.3 else "",
           str(rng.randint(0,8)) if rng.random()>.3 else ""] for i in range(1+j%6)]
    raw=head+("\n".join(",".join(x) for x in rows)+"\n").encode()
    checked+=verify(raw,plot(raw))["metadata_rows"]
bad=[h[:-1],b"",h.replace(b"setting_pct",b"setting"),
     head+b"Z,101,2,2\n",head+b"Z,100,41,2\n",head+b"Z,0,1,-1\n",head+b"Z,0,1,9\n",
     head+b"Z,0,1,0\nZ,30,0,0\n",head+b"z,0,1,0\n",
     head+b"Z,\"2\",1,0\n",head+b"Z,+0,1,0\n",head+b"Z,0,1,0,2\n"]
for value in bad:
    try:plot(value)
    except ValueError:pass
    else:raise AssertionError("malformed input accepted")
print(json.dumps(dict(host_cases=32,checked=checked,refused=len(bad),pinned=verify(h,plot(h))),sort_keys=True,indent=2))
