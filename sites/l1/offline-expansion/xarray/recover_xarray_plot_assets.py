"""Recover exact archived plot assets for the paired v54/v56 runner."""
import hashlib
import json
from pathlib import Path
import sys
from tarfile import open as tar_open

ARCHIVE="cec596316640f2b394b8f0daa0ea61a8eae82d017b620b9f202befb972a59ea4"
MANIFEST="4564d0d078787e2a80160853585b7f78c8d6763ada820f70cde593a3c948b038"
OUTPUT="4e7ca73111eb681e91889c923f5d646ea33d91a7356d8c3564e24522eadb8776"


def recover(root,dest):
    a=root/"upstream-src/downloads/matplotlib-3.11.2.tar.gz"
    m=root/"kmeans-v56/runtime-archive.json"
    raw=m.read_bytes()
    if hashlib.sha256(a.read_bytes()).hexdigest()!=ARCHIVE or hashlib.sha256(raw).hexdigest()!=MANIFEST:
        raise ValueError("asset archive or descriptor pin mismatch")
    spec=json.loads(raw)
    collected=bytearray()
    with tar_open(a,"r:gz") as t:
        by_name={x.name.partition("/mpl-data/")[2]:x for x in t.getmembers()
                 if "/mpl-data/" in x.name and x.isfile()}
        for path,(offset,sz) in spec["paths"].items():
            if offset!=len(collected):
                raise ValueError("noncanonical asset order")
            with t.extractfile(by_name[path]) as handle:
                data=handle.read()
            if path=="matplotlibrc":
                if data.count(b"##backend: Agg")!=1:
                    raise ValueError("unexpected rc materialization")
                data=data.replace(b"##backend: Agg",b"#backend: Agg",1)
            if len(data)!=sz:
                raise ValueError("asset byte length")
            collected.extend(data)
    if (len(collected),hashlib.sha256(collected).hexdigest())!=(9647776,OUTPUT):
        raise ValueError("recovered exact asset hash mismatch")
    with dest.open("xb") as f:
        f.write(collected)


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: recover_xarray_plot_assets.py ARCHIVE_ROOT NEW_ASSET_BLOB")
    recover(*map(Path,sys.argv[1:]))
