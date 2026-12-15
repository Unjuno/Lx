"""Restore only independently verified local NetCDF4 fixture bytes."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import zlib

FIXTURES={
    "legacy-shape.nc": (8783,"f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2"),
    "signed-synthetic.nc": (8789,"4fdd844381ca736c30c4c13e158e2ed4e6e1ed7ebf708711cf12984c0262c538"),
    "uncompressed-control.nc": (6192,"64357b36b322c8abb21b32639a7fc085c1e14681180a2658bd156a4b1aa3a6d7"),
}


def restore(dest):
    archive=Path(__file__).with_name("fixtures.zlib-b64.json")
    with archive.open("rb") as f:
        manifest=json.loads(f.read(5001))
    if set(manifest)!=set(FIXTURES):
        raise ValueError("fixed fixture names only")
    candidates={}
    for name,(length,sha) in FIXTURES.items():
        wrapper=base64.b64decode(manifest[name],validate=True)
        d=zlib.decompressobj()
        raw=d.decompress(wrapper,length+1)
        if (not d.eof or d.unused_data or d.unconsumed_tail or len(raw)!=length
                or hashlib.sha256(raw).hexdigest()!=sha):
            raise ValueError(f"fixture verification failed: {name}")
        candidates[name]=raw
    for name,raw in candidates.items():
        file=dest/name
        if file.exists() and file.read_bytes()==raw:
            continue
        with file.open("xb") as f:
            f.write(raw)


if __name__=="__main__":
    restore(Path(sys.argv[1]) if len(sys.argv)>1 else Path("."))
