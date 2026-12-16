import hashlib,json,sys
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
names=("cube_stream.py","job.py","source.txt")
out=Path(sys.argv[1]); members={}
with ZipFile(out,"x") as z:
    for n in sorted(names):
        b=Path(n).read_bytes(); members[n]=hashlib.sha256(b).hexdigest()
        i=ZipInfo(n,(2020,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
        z.writestr(i,b,ZIP_DEFLATED,compresslevel=9)
print(json.dumps(dict(bytes=out.stat().st_size,members=members,sha256=hashlib.sha256(out.read_bytes()).hexdigest()),sort_keys=True))
