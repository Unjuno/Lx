"""Rebuild the exact independent Gaussian calibration fixture ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("gaussian.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("gaussian.zip").read_bytes()).hexdigest()=="94e2ccc264571ffa2f6aae9daf63575067763301303db01436dc36da793771c1"
