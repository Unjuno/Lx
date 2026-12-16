import hashlib,json,sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
members=["job.py","scipy-license.txt","hbup/__init__.py","hbup/hb.py","hbup/_fortran_format_parser.py","source.txt"]
out=Path(sys.argv[1]); data={}
sha=lambda b:hashlib.sha256(b).hexdigest()
with ZipFile(out,"x") as z:
    for n in sorted(members):
        b=Path("input.hb" if n=="source.txt" else n).read_bytes()
        i=ZipInfo(n,(2020,1,1,0,0,0));i.create_system=3;i.external_attr=0o100444<<16
        z.writestr(i,b,ZIP_DEFLATED,compresslevel=9);data[n]=sha(b)
b=out.read_bytes()
print(json.dumps(dict(bytes=len(b),sha256=sha(b),members=data),sort_keys=True,indent=2))
