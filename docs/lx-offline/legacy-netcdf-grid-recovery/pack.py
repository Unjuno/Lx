"""Pack exactly the bounded writer and the payload-free metadata."""
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile,ZipInfo
out=io.BytesIO()
with ZipFile(out,"w") as z:
    for n in ("empty_metadata.b64.txt","lx_original_netcdf_grid.py"):
        info=ZipInfo(n); info.create_system=3; info.external_attr=0o100644<<16
        z.writestr(info,Path(n).read_bytes())
raw=out.getvalue()
with Path("project-r2.zip").open("xb") as p:p.write(raw)
print(len(raw),hashlib.sha256(raw).hexdigest())
