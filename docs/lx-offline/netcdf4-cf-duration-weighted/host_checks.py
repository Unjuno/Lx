"""Host randomized estimates, strict thresholds, and rehashed native output mutations."""
from copy import deepcopy
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import random
import struct
import tempfile
import zlib
from job import run
from native_nc import make,INPUT,FILL_RAW
from oracle import audit,recover

D=Path(__file__).resolve().parent
BASE=tuple((D/n).read_bytes() for n in ("input.nc","request.json","schema.json"))


def qbytes(stations,windows,ppm):
    return json.dumps(dict(stations=stations,windows=windows,minimum_coverage_ppm=ppm)).encode()


if __name__=="__main__":
    out=run(*BASE)
    check=audit(out,*BASE)
    assert out==json.loads((D/"host-report.json").read_bytes())
    tests=missing=refusals=0
    rng=random.Random(1873)
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        for i in range(16):
            nt,ns=rng.randint(3,9),rng.randint(3,6)
            stations=rng.sample(range(10,90),ns)
            times,bounds=[],[]
            pos=rng.randrange(5)
            for j in range(nt):
                span=rng.randint(2,13)
                times.append(pos+rng.randrange(span))
                bounds.append((pos,pos+span))
                pos+=span+rng.randrange(8)
            perm=rng.sample(list(range(nt)),nt)
            dataset={"time":[times[k] for k in perm],"station":stations,
                     "time_bounds":[p for k in perm for p in bounds[k]],
                     "temperature":[rng.choice([FILL_RAW,-1,0,400,800,32767,rng.randrange(-500,1100)])
                                    for _ in range(nt*ns)]}
            inp=root/f'test{i}.nc'
            make(inp,"source",dataset)
            window=[[0,max(1,pos//2)],[max(1,pos//2),pos+3]]
            req=qbytes(rng.sample(stations,3),window,[0,300000,500000,800000,1000000][i%5])
            actual=audit(run(inp.read_bytes(),req,BASE[2]),inp.read_bytes(),req,BASE[2])
            tests+=1; missing+=actual["missing_output"]
        invalid={"overlap":[35,55,0,22,20,35,55,80,95,115],
                 "outside":[35,44,0,20,20,35,55,80,95,115]}
        for name,bounds in invalid.items():
            path=root/(name+".nc")
            make(path,"source",dict(INPUT,time_bounds=bounds))
            try: run(path.read_bytes(),BASE[1],BASE[2])
            except ValueError: refusals+=1
            else: raise AssertionError(name)
    extra=qbytes([77,12,41],[[5,50],[50,100]],600000)
    tie=run(BASE[0],extra,BASE[2]);audit(tie,BASE[0],extra,BASE[2])
    assert tie["coverage_seconds"][1][0]==30 and tie["mean"][1][0] is not None
    zero=qbytes([77,12,41],[[80,95],[120,150]],0)
    null=run(BASE[0],zero,BASE[2]);audit(null,BASE[0],zero,BASE[2])
    assert null["mean"]==[[None]*3]*2 and null["coverage_seconds"]==[[0]*3]*2
    for alteration in (qbytes([77,77,41],[[5,50],[50,110]],500000),
                       qbytes([77,999,41],[[5,50],[50,110]],500000),
                       qbytes([77,12,41],[[5,60],[50,110]],500000),
                       qbytes([77,12,41],[[5,50],[50,110]],True)):
        try: run(BASE[0],alteration,BASE[2])
        except (ValueError,KeyError): refusals+=1
        else: raise AssertionError("bad request")
    forged=bytearray(recover(out))
    manifest=json.loads(BASE[2])
    struct.pack_into("<i",forged,manifest["slots"]["coverage_seconds"][0],1)
    forged=bytes(forged)
    tampered=[dict(out,file_sha256=sha256(forged).hexdigest(),file=b64encode(zlib.compress(forged,9)).decode()),
              dict(out,coverage_seconds=[[False,45,45],[40,45,20]]),
              dict(out,mean=[[0.0,93.33333333333333,101.66666666666667],out["mean"][1]]),
              dict(out,calendar="noleap")]
    for v in tampered:
        try: audit(v,*BASE)
        except ValueError: refusals+=1
        else: raise AssertionError("edited result accepted")
    print(json.dumps(dict(baseline=check,host_variants=tests,variant_cells=tests*6,
                          variant_missing=missing,threshold_equality=True,fully_uncovered=True,refusals=refusals),
                     sort_keys=True))
