"""Normal LX compressed CF project bundler."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo


def read(p,n):
    if p.is_symlink() or not p.is_file() or not 0<p.stat().st_size<=n:
        raise ValueError("bundle input bound")
    return p.read_bytes()


def pack(job,source,request,schema,out):
    members={"job.py":read(job,16384),"input/source.txt":b64encode(read(source,32768)),
             "input/request.json":read(request,512),"input/schema.json":read(schema,4096)}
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
    for n in ("job","source","request","schema","out"):
        p.add_argument(n,type=Path)
    print(json.dumps(pack(**vars(p.parse_args())),sort_keys=True,indent=2))
