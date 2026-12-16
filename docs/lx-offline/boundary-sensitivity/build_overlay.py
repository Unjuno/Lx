"""Append precisely two immutable upstream files; no compilation."""
from hashlib import sha256
from pathlib import Path
import shutil,sys
from zipfile import ZipFile,ZipInfo,ZIP_STORED

PINS={"__init__.py":"9d9de29835ad7f543322613ec6cad81c4e24b8e6bcb44b9cf7d1e5d33005ab32",
      "_differentiate.py":"0ea78f4e88f000a330b5af615a401239b23fb63c7e027c414a665b7cdea58c97"}
BASE="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362"

def build(src,base,out):
    data={k:(src/k).read_bytes() for k in PINS}
    if any(sha256(data[k]).hexdigest()!=v for k,v in PINS.items()): raise ValueError("upstream pin mismatch")
    if sha256(base.read_bytes()).hexdigest()!=BASE:raise ValueError("base pin mismatch")
    with out.open("xb") as f,base.open("rb") as g:shutil.copyfileobj(g,f)
    with ZipFile(out,"a") as z:
        old=z.namelist()
        for k,v in sorted(data.items()):
            n="scipy/differentiate/"+k
            if n in old: raise ValueError("unexpected collision")
            i=ZipInfo(n);i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,v,compress_type=ZIP_STORED)
    with ZipFile(out) as z:
        if z.testzip() is not None or z.namelist()!=old+["scipy/differentiate/"+k for k in sorted(data)] or len(set(z.namelist()))!=len(z.namelist()):
            raise ValueError("archive integrity")
        if any(z.read("scipy/differentiate/"+k)!=v for k,v in data.items()):raise ValueError("source readback")
    return sha256(out.read_bytes()).hexdigest()

if __name__=="__main__":
    print(build(*map(Path,sys.argv[1:])))
