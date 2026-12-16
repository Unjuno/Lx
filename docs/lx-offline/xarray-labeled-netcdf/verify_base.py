"""Verify the archived base member contents survived composition (no guest)."""
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import sys
import tarfile
from zipfile import ZipFile

def main():
    origin,rt = map(Path,sys.argv[1:])
    with tarfile.open(origin) as t:
        original=gzip.decompress(t.extractfile("dist/server/wasi/stdlib.bin").read())
    with ZipFile(BytesIO(original)) as base, ZipFile(rt/"python315.zip") as candidate:
        names=[n for n in base.namelist() if not n.endswith("/")]
        added=set(candidate.namelist())-set(names)
        if len(names)!=2653 or len(added)!=1715 or len(candidate.namelist())!=4368:
            raise ValueError("base or overlay inventory")
        for n in names:
            if candidate.read(n)!=base.read(n):
                raise ValueError("changed base member: "+n)
        manifest=json.loads((rt/"manifest.json").read_bytes())
        if {row[0] for row in manifest["added"]}!=added:
            raise ValueError("overlay manifest inventory")
        for n,size,digest in manifest["added"]:
            blob=candidate.read(n)
            if len(blob)!=size or sha256(blob).hexdigest()!=digest:
                raise ValueError("overlay bytes incorrect: "+n)
    print(json.dumps(dict(base_preserved=len(names),overlay_verified=len(added),no_runtime_started=True),
                     sort_keys=True))


if __name__=="__main__":
    main()
