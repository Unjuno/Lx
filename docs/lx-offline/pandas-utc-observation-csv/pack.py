"""Package an ordinary LX project with one CSV and one code module."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo


def bounded(p,n):
    if p.is_symlink() or not p.is_file() or not 0<p.stat().st_size<=n:
        raise ValueError("input bounds")
    return p.read_bytes()


def make(code,csv,out):
    a=bounded(code,8192)
    b=bounded(csv,8192)
    with ZipFile(out,"x") as z:
        for name,data in (("input/observations.csv",b),("job.py",a)):
            zi=ZipInfo(name,(2020,1,1,0,0,0))
            zi.create_system=3
            zi.external_attr=0o100644<<16
            z.writestr(zi,data,ZIP_DEFLATED,compresslevel=9)
    raw=out.read_bytes()
    return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),csv_sha256=sha256(b).hexdigest())


if __name__=="__main__":
    p=ArgumentParser()
    for name in ("code","csv","out"):
        p.add_argument(name,type=Path)
    print(json.dumps(make(**vars(p.parse_args())),sort_keys=True,indent=2))
