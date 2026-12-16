"""Rebuild the exact symbolic teaching-feedback fixture ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("feedback.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("feedback.zip").read_bytes()).hexdigest()=="2246fc578c1d84fa09461e7d08219aa67bf85e6b37f9f0c03e1d17ac4a5dbe13"
