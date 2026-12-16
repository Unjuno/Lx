"""Create a standard LX project with two CSV inputs and an explicit interval-grid request."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

SUPPORT="6c10a0eb2718299c479a0b6f620fc47f7a370c69e53fb69bcf88b2c3b2b058d1"


def read(path,cap):
    if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=cap:
        raise ValueError("input file bounds")
    return path.read_bytes()


def pack(code,support,left,right,request,out):
    core=read(support,8192)
    if sha256(core).hexdigest()!=SUPPORT:
        raise ValueError("prior join module must match")
    files={"job.py":read(code,8192),"support.py":core,"input/left.csv":read(left,8192),
           "input/right.csv":read(right,8192),"input/request.json":read(request,1024)}
    with ZipFile(out,"x") as z:
        for name,body in sorted(files.items()):
            zi=ZipInfo(name,(2020,1,1,0,0,0))
            zi.create_system=3
            zi.external_attr=0o100644<<16
            z.writestr(zi,body,ZIP_DEFLATED,compresslevel=9)
    raw=out.read_bytes()
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),
                members={n:sha256(b).hexdigest() for n,b in files.items()})


if __name__=="__main__":
    p=ArgumentParser()
    for n in ("code","support","left","right","request","out"):
        p.add_argument(n,type=Path)
    print(json.dumps(pack(**vars(p.parse_args())),sort_keys=True,indent=2))
