"""Recover untouched upstream Simpson functions on the exact public v38 base."""
import ast
from hashlib import sha256
from pathlib import Path
import shutil,sys
from zipfile import ZipFile,ZipInfo,ZIP_STORED

SRC="350828fd4e972e0d291ae252ce9fcb6c77dd70dae6989e9a80247be4e03091a0"
BASE="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362"
NAMES=("tupleset","_basic_simpson","simpson")
PREFIX="""from scipy._lib._array_api import array_namespace, xp_capabilities, xp_promote, xp_size
import scipy._external.array_api_extra as xpx

"""
def build(source,base,out):
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=SRC:raise ValueError("wrong upstream")
    if sha256(base.read_bytes()).hexdigest()!=BASE:raise ValueError("wrong public base")
    nodes={x.name:x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef)}
    rows=raw.splitlines(keepends=True)
    code=PREFIX.encode()+b"\n\n".join(b"".join(rows[min([nodes[n].lineno]+[d.lineno for d in nodes[n].decorator_list])-1:nodes[n].end_lineno]) for n in NAMES)
    payload={"scipy/integrate/__init__.py":b"from ._quadrature import simpson\n",
             "scipy/integrate/_quadrature.py":code}
    with base.open("rb") as src,out.open("xb") as dst:shutil.copyfileobj(src,dst)
    with ZipFile(out,"a") as z:
        old=z.namelist()
        for n,v in sorted(payload.items()):
            if n in old:raise ValueError("existing record")
            i=ZipInfo(n);i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,v,compress_type=ZIP_STORED)
    with ZipFile(out) as z:
        if z.testzip() is not None or len(set(z.namelist()))!=len(z.namelist()) or z.namelist()!=old+sorted(payload):
            raise ValueError("unreproducible overlay")
        if any(z.read(n)!=v for n,v in payload.items()):raise ValueError("unexpected extracted bytes")
    return sha256(out.read_bytes()).hexdigest(),out.stat().st_size

if __name__=="__main__":print(*build(*map(Path,sys.argv[1:])))
