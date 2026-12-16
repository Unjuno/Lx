"""Deterministic ordinary LX ZIP, scoped immutable MATLAB Level-4 source."""
from argparse import ArgumentParser
from hashlib import sha256
from base64 import b64encode
from pathlib import Path
import json
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

FILES=("job.py","scipy-license.txt","lxlevel4/__init__.py","lxlevel4/_mio4.py",
       "lxlevel4/_miobase.py","lxlevel4/_byteordercodes.py")
def pack(out):
    data={f:Path(f).read_bytes() for f in FILES}
    raw=Path("input.mat").read_bytes()
    if not 0<len(raw)<=8192:raise ValueError("input size")
    data["source.txt"]=b64encode(raw)
    if any(not 0<len(v)<=65000 for v in data.values()):raise ValueError("project size")
    with ZipFile(out,"x") as z:
        for n,b in sorted(data.items()):
            i=ZipInfo(n,(2020,1,1,0,0,0))
            i.create_system=3;i.external_attr=0o100444<<16
            z.writestr(i,b,ZIP_DEFLATED,compresslevel=9)
    sha=lambda b:sha256(b).hexdigest()
    return dict(bytes=out.stat().st_size,sha256=sha(out.read_bytes()),members={n:sha(b) for n,b in data.items()})

if __name__=="__main__":
    p=ArgumentParser();p.add_argument("out",type=Path)
    print(json.dumps(pack(p.parse_args().out),sort_keys=True,indent=2))
