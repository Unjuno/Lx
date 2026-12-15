"""Compose into a distinct interpolation Python ZIP. Does not execute SciPy."""
from copy import copy
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from build_bounded_scalar import generate

base, source, dest = map(Path, sys.argv[1:])
member = "scipy/optimize/__init__.py"
if not base.is_file() or dest.exists():
    raise ValueError("expected input ZIP and fresh output")
added = generate(source).encode()
compile(added, member, "exec")
with ZipFile(base) as original:
    names = original.namelist()
    if not {"scipy/__init__.py", "scipy/_lib/_util.py"} <= set(names):
        raise ValueError("incompatible SciPy ZIP")
    if len(set(names)) != len(names) or any(n.startswith("scipy/optimize/") for n in names):
        raise ValueError("already has optimize or duplicate entries")
    with ZipFile(dest, "x") as output:
        for info in original.infolist():
            output.writestr(copy(info), original.read(info))
        output.writestr(ZipInfo(member), added, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(dest) as final:
        assert final.read(member) == added and final.testzip() is None
        assert all(original.read(n) == final.read(n) for n in names)
assert dest.stat().st_size < 32 << 20
for p in (base, dest):
    print(p.name, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
