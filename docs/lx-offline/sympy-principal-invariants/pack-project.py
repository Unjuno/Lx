"""Rebuild the exact exact principal-invariant fixture ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("principal.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("principal.zip").read_bytes()).hexdigest()=="87a07d8d38cd65a72ed8c7e0468286498eec1b72376ed462c3f94bd952a6ab1f"
