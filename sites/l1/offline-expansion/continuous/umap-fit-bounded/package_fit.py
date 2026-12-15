from zipfile import ZipFile, ZipInfo
from pathlib import Path
from hashlib import sha256
import sys

donor=Path(sys.argv[1])
assert sha256(donor.read_bytes()).hexdigest()=="9f48176cd38ca2a4dc253eb13ee35706da30571b7b1c4d1d6595c255af82db8b"
with ZipFile(donor) as archive:
    license=archive.read("NOTICES/umap/LICENSE.txt")
    assert sha256(license).hexdigest()=="46fc974145ef85e0992ac3173d03ffe6cdf2611292950e323c5a69b9ca35ff1e"
    items={"LICENSE.txt":license, "layout_port.py":Path("layout_port.py").read_bytes()}
    items["lx_kernels/umap.py"]=archive.read("lx_kernels/umap.py")
    items["lx_kernels/__init__.py"]=archive.read("lx_kernels/__init__.py")
with ZipFile(sys.argv[2],"x") as output:
    for name,data in sorted(items.items()):
        entry=ZipInfo(name); entry.create_system=3; entry.external_attr=0o100644 <<16
        output.writestr(entry,data)
        print(sha256(data).hexdigest(),name)
