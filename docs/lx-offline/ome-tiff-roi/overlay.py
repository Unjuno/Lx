"""Append unchanged known tifffile Git source to the exact scientific LX stdlib ZIP."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED,ZipFile,ZipInfo

D=Path(__file__).resolve().parent
BASE="f70662709806968cf17f65d877165959ad9269e11d9bbd4f35ba38221d1880b5"


def overlay(base,checkout,out):
    if sha256(base.read_bytes()).hexdigest()!=BASE:
        raise ValueError("prior pandas scientific stdlib pin")
    manifest=json.loads((D/"sources.json").read_bytes())["tifffile"]["files"]
    incoming={}
    root=checkout.resolve()
    for name,digest in manifest.items():
        p=checkout/name
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):
            raise ValueError("unsafe upstream member")
        body=p.read_bytes()
        if sha1(f"blob {len(body)}\0".encode()+body).hexdigest()!=digest:
            raise ValueError("upstream original git blob")
        incoming["licenses/tifffile/LICENSE.txt" if name=="LICENSE" else name]=body
    with ZipFile(base) as z:
        base_members={n:z.read(n) for n in z.namelist()}
        if len(base_members)!=len(z.namelist()) or incoming.keys()&base_members.keys():
            raise ValueError("stdlib/package collision")
    files=base_members|incoming
    with ZipFile(out,"x") as z:
        for n,b in sorted(files.items()):
            i=ZipInfo(n,(2020,1,1,0,0,0))
            i.create_system=3
            i.external_attr=0o100444<<16
            z.writestr(i,b,ZIP_DEFLATED,compresslevel=9)
    if not 0<out.stat().st_size<=32<<20:
        raise ValueError("stdlib transport bound")
    with ZipFile(out) as z:
        if set(z.namelist())!=set(files) or any(z.read(n)!=b for n,b in files.items()):
            raise ValueError("unchanged package overlay")
    return dict(unchanged=len(base_members),added={n:sha256(b).hexdigest() for n,b in sorted(incoming.items())},
                bytes=out.stat().st_size,sha256=sha256(out.read_bytes()).hexdigest())


if __name__=="__main__":
    print(json.dumps(overlay(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
