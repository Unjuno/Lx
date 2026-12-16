"""Rebuild the exact original symbolic mechanics fixture ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("mechanics.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("mechanics.zip").read_bytes()).hexdigest()=="40c15863ce9d30aaf0c1ce9bf83e669948277d1ca3e30a6045f148793fa27f0e"
