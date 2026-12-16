"""Rebuild the byte-exact bounded batch calibration project ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("batch.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("batch.zip").read_bytes()).hexdigest()=="2b8db3e2f10f4134afe6c7c1f0033b1661550c819606f9dad530c2ee8dc307a5"
