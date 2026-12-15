"""Stage an additive public spline-only SciPy profile; requires static native registrations."""
import gzip, hashlib, io, sys, zipfile
from copy import copy
from pathlib import Path
base, scipy, out = map(Path, sys.argv[1:])
SHA = {"_bsplines.py":"b099333d1dc57d0d4ad5300c04cd2767350048cac2b9dee464e40ab469510caa",
       "_fitpack_impl.py":"2deabef1ab47a8e6a2be8ae41c8d6009678b11d352fef5d37ca5d385f13662d8"}
payload = base.read_bytes()
if hashlib.sha256(payload).hexdigest() != "31fcbe2afc2f6297c52b00c71664528c99466ecded448b739b980f2175ffe559":
    raise ValueError("unexpected archived donor")
adds = {}
for name, expected in SHA.items():
    b = (scipy / "interpolate" / name).read_bytes()
    if hashlib.sha256(b).hexdigest() != expected:
        raise ValueError(name)
    adds[name] = b
adds["__init__.py"] = b"from ._bsplines import BSpline, make_interp_spline\n__all__ = ['BSpline', 'make_interp_spline']\n"
with zipfile.ZipFile(io.BytesIO(gzip.decompress(payload))) as old:
    if len(set(old.namelist())) != len(old.namelist()) or any(n.startswith("scipy/interpolate/") for n in old.namelist()):
        raise ValueError("archive overlap")
    with zipfile.ZipFile(out,"x", compression=zipfile.ZIP_DEFLATED) as z:
        for item in old.infolist():
            z.writestr(copy(item),old.read(item))
        for name, b in sorted(adds.items()):
            z.writestr(zipfile.ZipInfo("scipy/interpolate/"+name),b,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(out) as z:
        if any(z.read(n)!=old.read(n) for n in old.namelist()):
            raise ValueError("donor regression")
print(hashlib.sha256(out.read_bytes()).hexdigest())
