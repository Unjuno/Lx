"""Prepare immutable source-only ASE 3.25.0 canaries for the LX directory loader."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from prepare_directory import encode_directory

WHEEL_SHA = 'f9a5295e1154da355af04726d001fa76a311c076616d98e49cd9f34fc3afe188'
PREFIX = "ase-3.25.0.dist-info"
LICENSES = ("COPYING", "COPYING.LESSER", "LICENSE")

def digest(b):
    return hashlib.sha256(b).hexdigest()

def build(wheel, closure, target):
    if digest(wheel.read_bytes()) != WHEEL_SHA:
        raise ValueError("official ASE wheel SHA mismatch")
    manifest = json.loads(closure.read_text())
    files = {}
    source = {}
    with zipfile.ZipFile(wheel) as package:
        if len(set(package.namelist())) != len(package.namelist()):
            raise ValueError("duplicate package entries")
        for path, spec in manifest["files"].items():
            if not path.startswith("ase/") or not path.endswith(".py"):
                raise ValueError("non Python source input")
            raw = package.read(path)
            if len(raw) != spec["bytes"] or digest(raw) != spec["sha256"]:
                raise ValueError("source closure hash mismatch")
            source[path] = path
            files[path] = raw
        for name in ('METADATA', 'WHEEL'):
            path=f'{PREFIX}/{name}'
            source[path]=path
            files[path]=package.read(path)
        for name in LICENSES:
            src=f'{PREFIX}/licenses/{name}'
            dst=src+'.txt'
            source[dst]=src
            files[dst]=package.read(src)
    payload=encode_directory(files)
    with target.open('xb') as out:
        out.write(payload)
    return {"schema":"lx.ase_fixture_closure/v1","wheel_sha256":WHEEL_SHA,
            "use":"one verified Cu fcc fixture; not the complete ASE distribution",
            "target_base":"requires separately proven NumPy, SciPy sparse+csgraph+cKDTree; legacy bulk also requires scipy.integrate.trapezoid",
            "directory_dependency_id":digest(payload),"bytes":len(payload),
            "entries":[{"path":p,"source":source[p],"bytes":len(b),"sha256":digest(b)} for p,b in sorted(files.items())]}

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('wheel',type=Path)
    p.add_argument('closure',type=Path)
    p.add_argument('directory',type=Path)
    cfg=p.parse_args()
    print(json.dumps(build(cfg.wheel,cfg.closure,cfg.directory),sort_keys=True,separators=(',',':')))
