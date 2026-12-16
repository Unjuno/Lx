"""Rebuild the exact symbolic irregular-grid stencil fixture ZIP."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile,ZipInfo
with ZipFile("stencils.zip","x") as z:
    for name in ("main.py","model.json"):
        i=ZipInfo(name,(1980,1,1,0,0,0))
        i.create_system=3
        i.external_attr=0o100444<<16
        z.writestr(i,Path(name).read_bytes())
assert sha256(Path("stencils.zip").read_bytes()).hexdigest()=="a9e4d3eb14c94c767c9fa9f8a988bcb105b42ff25f5bce581491d17ef89388ac"
