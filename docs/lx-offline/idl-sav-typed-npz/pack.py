"""Exact local-sdist ordinary zip, includes only reproducible bounded project inputs."""
import argparse,hashlib,json
from pathlib import Path
from base64 import b64encode
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from adapt import source

def pack(out):
    raw=Path("input.sav").read_bytes()
    if hashlib.sha256(raw).hexdigest()!="4f31fe19fd0981b3ff3a078a61b57c65b257bd6b7555eb5d52be82ff38949738":
        raise ValueError("expected original upstream fixture")
    members={"job.py":Path("job.py").read_bytes(),"source.txt":b64encode(raw),
             "stream_idl.py":source(),"scipy-license.txt":Path("scipy-license.txt").read_bytes()}
    if any(not 0<len(v)<=65000 for v in members.values()):raise ValueError("project size")
    with ZipFile(out,"x") as z:
        for name,data in sorted(members.items()):
            zi=ZipInfo(name,(2020,1,1,0,0,0));zi.create_system=3;zi.external_attr=0o100444<<16
            z.writestr(zi,data,ZIP_DEFLATED,compresslevel=9)
    sha=lambda b:hashlib.sha256(b).hexdigest()
    return dict(sha256=sha(out.read_bytes()),bytes=out.stat().st_size,members={k:sha(b) for k,b in members.items()})

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path)
    print(json.dumps(pack(p.parse_args().out),sort_keys=True,indent=2))
