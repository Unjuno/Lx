"""Rebuild the byte-exact bounded elasticity project ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("elastic.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("elastic.zip").read_bytes()).hexdigest()=="d24c69896bb788093b926bde57ae0a4da809649c919cb938aa46bdb665b76633"
