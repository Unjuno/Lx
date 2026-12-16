"""Rebuild the byte-exact bounded mixed traction project ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("mixed.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("mixed.zip").read_bytes()).hexdigest()=="ddc08efb9389de151354d9f70f7fdbd26e1b7e4f9a5d2bc4e74af65111c7df47"
