"""Normal LX bundle: two data-only CSVs and a checked Python entry module."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo


def bounded(p,n):
    if p.is_symlink() or not p.is_file() or not 0<p.stat().st_size<=n:
        raise ValueError("file bounds")
    return p.read_bytes()


def pack(code,left,right,out):
    items={"job.py":bounded(code,8192),"input/left.csv":bounded(left,8192),"input/right.csv":bounded(right,8192)}
    with ZipFile(out,"x") as z:
        for name,data in sorted(items.items()):
            i=ZipInfo(name,(2020,1,1,0,0,0))
            i.create_system=3
            i.external_attr=0o100644<<16
            z.writestr(i,data,ZIP_DEFLATED,compresslevel=9)
    raw=out.read_bytes()
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),
                members={k:sha256(v).hexdigest() for k,v in items.items()})


if __name__=="__main__":
    p=ArgumentParser()
    for name in ("code","left","right","out"):
        p.add_argument(name,type=Path)
    print(json.dumps(pack(**vars(p.parse_args())),sort_keys=True,indent=2))
