"""Rebuild the exact integer lattice supercell fixture ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("supercell.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("supercell.zip").read_bytes()).hexdigest()=="eaa60e4a94444ed21bda147a8ca8c71a8c5a7c451b41baf0c06e9f4ba7020c80"
