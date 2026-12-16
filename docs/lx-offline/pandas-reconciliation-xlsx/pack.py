"""Normal LX project with original join module, fixed dictionary, and two CSVs."""
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

SUPPORT="6c10a0eb2718299c479a0b6f620fc47f7a370c69e53fb69bcf88b2c3b2b058d1"
DICT="d4033d455f5007059c9b783f060a8946ffcece5f2d4713809e886090ca02787d"


def read(path,cap):
    if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=cap:
        raise ValueError("file bounds")
    return path.read_bytes()


def pack(code,support,left,right,dictionary,out):
    a=read(support,8192)
    d=read(dictionary,45000)
    if sha256(a).hexdigest()!=SUPPORT or sha256(b64decode(d,validate=True)).hexdigest()!=DICT:
        raise ValueError("published support/dictionary hashes")
    files={"job.py":read(code,8192),"support.py":a,"input/left.csv":read(left,8192),
           "input/right.csv":read(right,8192),"input/dictionary.txt":d}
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
    for n in ("code","support","left","right","dictionary","out"):
        p.add_argument(n,type=Path)
    print(json.dumps(pack(**vars(p.parse_args())),sort_keys=True,indent=2))
