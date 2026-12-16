"""Create a reproducible ordinary LX batch project with source pins and bounded data."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

ALIGNMENT="497b9cf16a14dd0c12fd607e9222c1321abc425d7c7de8921d14d3285de622f8"
WEIGHTED="9f96261e9a17ea5b04380e64f96fc987f5c6cacd5cd9ac37d28fc92dcd47e4b2"


def bounded(src,cap,pin=None):
    if not src.is_file() or src.is_symlink() or not 0<src.stat().st_size<=cap:
        raise ValueError("input file bounds")
    b=src.read_bytes()
    if pin and sha256(b).hexdigest()!=pin:
        raise ValueError("reviewed module hash")
    return b


def pack(batch,alignment,weighted,left,right,areq,data,wreq,out):
    source={"batch_job.py":bounded(batch,4096),"alignment.py":bounded(alignment,16384,ALIGNMENT),
            "weighted.py":bounded(weighted,16384,WEIGHTED)}
    inputs={"input/alignment/left.json":bounded(left,49152),"input/alignment/right.json":bounded(right,49152),
            "input/weighted/data.json":bounded(data,65536)}
    requests={"input/alignment/request.json":bounded(areq,1024),"input/weighted/request.json":bounded(wreq,2048)}
    if sum(map(len,inputs.values()))+sum(map(len,requests.values()))>180224:
        raise ValueError("combined raw input limit")
    for n,b in inputs.items():
        source[n]=json.dumps({"netcdf_base64":b64encode(b).decode("ascii")},separators=(",",":")).encode()
    source.update(requests)
    with ZipFile(out,"x") as z:
        for n,b in sorted(source.items()):
            zi=ZipInfo(n,(2020,1,1,0,0,0))
            zi.create_system=3
            zi.external_attr=0o100644<<16
            z.writestr(zi,b,ZIP_DEFLATED,compresslevel=9)
    result=bounded(out,256<<10)
    return dict(bytes=len(result),sha256=sha256(result).hexdigest(),
                members={n:sha256(b).hexdigest() for n,b in source.items()})


if __name__=="__main__":
    p=ArgumentParser()
    for k in ("batch","alignment","weighted","left","right","areq","data","wreq","out"):
        p.add_argument(k,type=Path)
    print(json.dumps(pack(**vars(p.parse_args())),sort_keys=True,indent=2))
