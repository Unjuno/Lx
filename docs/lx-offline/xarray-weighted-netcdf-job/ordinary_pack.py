"""Build a normal LX project; preserve original runtime and library entries byte for byte."""
import argparse
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

PINS={
    "python315.zip":"f70662709806968cf17f65d877165959ad9269e11d9bbd4f35ba38221d1880b5",
    "dependencies.zip":"4cec37c80a550d93f33ae42e1253ec8d62fc5b48d76f8f4a1459747c723e79b0",
    "project.zip":"3930e512c8a5371682e0f80e4fc415147dffda2022c3d67a3f3d304be3d2f17c",
}


def checked(path, cap, pin=None):
    if not path.is_file() or path.is_symlink() or not 1<=path.stat().st_size<=cap:
        raise ValueError("input bounds")
    b=path.read_bytes()
    if pin is not None and sha256(b).hexdigest()!=pin:
        raise ValueError("input pin")
    return b


def w(z,name,body):
    i=ZipInfo(name,(2020,1,1,0,0,0))
    i.create_system=3
    i.external_attr=0o100644<<16
    z.writestr(i,body,ZIP_DEFLATED,compresslevel=9)


def profile(base,path):
    added={}
    copies=0
    with ZipFile(BytesIO(checked(base/"python315.zip",32<<20,PINS["python315.zip"]))) as a:
        names=set(a.namelist())
        if len(names)!=len(a.namelist()):
            raise ValueError("duplicate stdlib member")
        for filename in ("dependencies.zip","project.zip"):
            with ZipFile(BytesIO(checked(base/filename,256<<10,PINS[filename]))) as z:
                if len(set(z.namelist()))!=len(z.namelist()):
                    raise ValueError("duplicate source ZIP member")
                for n in z.namelist():
                    if n=="fixtures/labeled.nc":
                        continue
                    b=z.read(n)
                    if n in added:
                        raise ValueError("dependency collision")
                    if n in names:
                        if b!=a.read(n):
                            raise ValueError("stdlib collision: "+n)
                        copies+=1
                    else:
                        added[n]=b
        with ZipFile(path,"x") as z:
            for n in sorted(names|set(added)):
                w(z,n,added[n] if n in added else a.read(n))
        with ZipFile(path) as z:
            if any(z.read(n)!=a.read(n) for n in names) or any(z.read(n)!=b for n,b in added.items()):
                raise ValueError("byte preservation")
    p=checked(path,32<<20)
    return dict(unchanged=len(names),added=len(added),identical_overlaps=copies,size=len(p),
                sha256=sha256(p).hexdigest(),files={n:sha256(b).hexdigest() for n,b in sorted(added.items())})


def job(code,data,request,path):
    b=checked(data,65536)
    blob=json.dumps({"netcdf_base64":b64encode(b).decode("ascii")},separators=(",",":")).encode()
    with ZipFile(path,"x") as z:
        for name,body in (("input/data.json",blob),("input/request.json",checked(request,2048)),
                          ("job.py",checked(code,16384))):
            w(z,name,body)
    p=checked(path,256<<10)
    return dict(size=len(p),sha256=sha256(p).hexdigest(),netcdf_sha256=sha256(b).hexdigest())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("profile","job"))
    p.add_argument("paths",type=Path,nargs="+")
    a=p.parse_args()
    print(json.dumps(globals()[a.mode](*a.paths),sort_keys=True,indent=2))
