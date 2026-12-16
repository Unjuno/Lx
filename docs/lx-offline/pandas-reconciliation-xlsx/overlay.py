"""Append exact official openpyxl/et_xmlfile member bytes to the pinned pandas profile."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
import sys
import excel_package

BASE="f70662709806968cf17f65d877165959ad9269e11d9bbd4f35ba38221d1880b5"

def build(base,ow,ew,out):
    if sha256(base.read_bytes()).hexdigest()!=BASE:
        raise ValueError("known pandas profile only")
    additions=excel_package.get("openpyxl",ow)|excel_package.get("et_xmlfile",ew)
    with ZipFile(base) as a:
        names=set(a.namelist())
        if names & additions.keys() or len(names)!=len(a.namelist()):
            raise ValueError("candidate package collision")
        contents={n:a.read(n) for n in names}
    write_profile(out,contents|additions)
    with ZipFile(out) as z:
        if set(z.namelist())!=set(contents)|set(additions) or any(z.read(n)!=v for n,v in (contents|additions).items()):
            raise ValueError("package byte drift")
    print(json.dumps(dict(before=BASE,after=sha256(out.read_bytes()).hexdigest(),bytes=out.stat().st_size,
          unchanged=len(contents),added=len(additions),members={n:sha256(v).hexdigest() for n,v in sorted(additions.items())}),sort_keys=True))


def write_profile(out,files):
    from zipfile import ZIP_DEFLATED,ZipInfo
    with ZipFile(out,"x") as z:
        for name,data in sorted(files.items()):
            info=ZipInfo(name,(2020,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100444<<16
            z.writestr(info,data,ZIP_DEFLATED,compresslevel=9)
    if not 0<out.stat().st_size<=32<<20:
        raise ValueError("runtime ZIP bound")


if __name__=="__main__":
    build(*map(Path,sys.argv[1:]))
