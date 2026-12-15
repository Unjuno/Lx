"""Add scoped public PPoly to exact verified spline profile; no native execution."""
from pathlib import Path
import sys, hashlib, zipfile
from copy import copy
base, source, out = map(Path, sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
if sha(base.read_bytes())!="0ec994eb2c0e35819c0558d6368dffedd4283dcaa8d8dd3d82e907072df1e153": raise ValueError("original profile")
prefix="scipy/interpolate/"
pins={"_interpolate.py":"92c50167ae74ed52af3cca3f714f8c80a827c7ae016da357208d4c32faad52eb",
      "_polyint.py":"5219d30d9bac0c9bfd99d23b878fcf4859105ef7ebb893458564c2d517995cbe",
      "_fitpack_py.py":"9de9741228c4ae7e7b39b73e3dcf739644a2f367f9af0dcf23c3ecf746af54d7"}
files={}
for f,h in pins.items():
    files[f]=(source/f).read_bytes()
    if sha(files[f])!=h: raise ValueError(f)
line=b"from ._interpnd import _ndim_coords_from_arrays"
need=b"        x = _ndim_coords_from_arrays(x)"
a=files["_interpolate.py"]
if a.count(line)!=1 or a.count(need)!=1: raise ValueError("unexpected optional import closure")
files["_interpolate.py"]=a.replace(line+b"\n",b"").replace(need,b"        "+line+b"\n"+need)
files["__init__.py"]=b"from ._bsplines import BSpline, make_interp_spline\nfrom ._interpolate import PPoly\n__all__ = ['BSpline', 'make_interp_spline', 'PPoly']\n"
with zipfile.ZipFile(base) as old:
    if any(prefix+x in old.namelist() for x in pins): raise ValueError("overlap")
    with zipfile.ZipFile(out,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for e in old.infolist():
            if e.filename!=prefix+"__init__.py": z.writestr(copy(e),old.read(e))
        for name,data in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(prefix+name),data,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as z:
        if any(z.read(n)!=old.read(n) for n in old.namelist() if n!=prefix+"__init__.py"): raise ValueError("nonadditive change")
print(sha(out.read_bytes()))
