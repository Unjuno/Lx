"""Normal LX project envelope for one native GeoTIFF."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo


def read(path,cap):
    if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=cap:
        raise ValueError("input bounds")
    return path.read_bytes()


def pack(entry,source,out):
    members={"job.py":read(entry,8192),"input/source.txt":b64encode(read(source,32768))}
    with ZipFile(out,"x") as z:
        for n,b in sorted(members.items()):
            i=ZipInfo(n,(2020,1,1,0,0,0))
            i.create_system=3
            i.external_attr=0o100444<<16
            z.writestr(i,b,ZIP_DEFLATED,compresslevel=9)
    return dict(bytes=out.stat().st_size,sha256=sha256(out.read_bytes()).hexdigest(),
                members={n:sha256(b).hexdigest() for n,b in members.items()})


if __name__=="__main__":
    p=ArgumentParser()
    for k in ("entry","source","out"):
        p.add_argument(k,type=Path)
    print(json.dumps(pack(**vars(p.parse_args())),sort_keys=True,indent=2))
