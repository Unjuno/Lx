"""Rebuild the exact symbolic teaching-optics fixture ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("optics.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("optics.zip").read_bytes()).hexdigest()=="12d8b56335547e6296b4f441ce4609189a9866407da107af6bdc48c4dae8e727"
