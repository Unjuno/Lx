"""Wrap two native NetCDF files in a normal bounded LX project ZIP."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


def read(path,cap):
    if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=cap:
        raise ValueError("file bounds")
    return path.read_bytes()


def pack(code,left,right,request,out):
    files={"job.py":read(code,16384),"input/request.json":read(request,1024)}
    for name,path in (("left",left),("right",right)):
        files["input/"+name+".json"]=json.dumps(
            {"netcdf_base64":b64encode(read(path,49152)).decode("ascii")},separators=(",",":")).encode()
    with ZipFile(out,"x") as z:
        for n,b in sorted(files.items()):
            zi=ZipInfo(n,(2020,1,1,0,0,0))
            zi.create_system=3
            zi.external_attr=0o100644<<16
            z.writestr(zi,b,ZIP_DEFLATED,compresslevel=9)
    result=read(out,256<<10)
    return dict(bytes=len(result),sha256=sha256(result).hexdigest(),
                members={n:sha256(b).hexdigest() for n,b in files.items()})


if __name__=="__main__":
    p=ArgumentParser()
    for n in ("code","left","right","request","out"):
        p.add_argument(n,type=Path)
    print(json.dumps(pack(**vars(p.parse_args())),sort_keys=True,indent=2))
