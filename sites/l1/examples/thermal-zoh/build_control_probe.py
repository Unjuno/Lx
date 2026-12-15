"""Build the fixed source-only probe from a reviewed local control checkout."""
import argparse
from hashlib import sha1,sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZIP_STORED,ZipFile,ZipInfo

PIN=json.loads(Path(__file__).with_name("control-probe-lock.json").read_text(encoding="utf-8"))


def build(source):
    out=BytesIO()
    with ZipFile(out,"w",compression=ZIP_STORED) as z:
        for src,dst in (("LICENSE","control/LICENSE.txt"),("control/statesp.py","control/statesp.py")):
            ref=PIN["files"][src]
            with (source/src).open("rb") as f:
                raw=f.read(ref["bytes"]+1)
            blob=f"blob {len(raw)}\0".encode()+raw
            if (len(raw)!=ref["bytes"] or sha256(raw).hexdigest()!=ref["sha256"]
                or sha1(blob,usedforsecurity=False).hexdigest()!=ref["blob_sha1"]):
                raise ValueError(f"unexpected upstream bytes: {src}")
            info=ZipInfo(dst,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,raw)
    data=out.getvalue()
    if len(data)!=PIN["zip"]["bytes"] or sha256(data).hexdigest()!=PIN["zip"]["sha256"]:
        raise ValueError("probe ZIP differs from pinned bytes")
    return data


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("new_zip",type=Path)
    args=cli.parse_args()
    data=build(args.source)
    with args.new_zip.open("xb") as f:
        f.write(data)
    print(f"{len(data)} {sha256(data).hexdigest()}")
