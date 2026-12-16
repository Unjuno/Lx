"""Rebuild the exact CAD cubic B-spline fixture ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("spline.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("spline.zip").read_bytes()).hexdigest()=="611ba3275615134afea51beaabf6427169ac6152da1a3b3fdbf75fab70d0c26c"
