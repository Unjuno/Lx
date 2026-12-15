"""Build a local archive projection without altering any original member."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile, ZipInfo

BASE="6c5c01c14bfffc7cbc2a7031b0806f40bef814069a5d9dc2eca417ef6bd58276"
DONOR="fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4"
PACKAGES={
    "xarray":"xarray-2026.9.0","pandas":"pandas-3.1.0","packaging":"packaging-26.3",
    "dateutil":"python_dateutil-2.9.0.post0","tzdata":"tzdata-2026.6","six":"six-1.17.0",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def project(root,dest):
    base=root/"python315-l1.zip"
    donor=root/"host/wasi_python/artifacts/python-stdlib.zip"
    if sha(base.read_bytes())!=BASE or sha(donor.read_bytes())!=DONOR:
        raise ValueError("archive pin mismatch")
    with ZipFile(base) as z,ZipFile(donor) as src:
        old=z.namelist()
        donor_names=src.namelist()
        if len(old)!=len(set(old)) or len(donor_names)!=len(set(donor_names)):
            raise ValueError("duplicate member path")
        checks={}
        for package,dist in PACKAGES.items():
            version=dist.split("-",1)[1]
            meta=f"{dist}.dist-info/METADATA"
            if f"Version: {version}".encode() not in src.read(meta).splitlines():
                raise ValueError(f"package identity: {package}")
            members=[n for n in donor_names if not n.endswith("/") and (
                n.startswith(f"{package}/") or n in (f"{package}.py",f"{package}.pyc") or n.startswith(f"{dist}.dist-info/"))]
            if not any(not n.startswith(f"{dist}.dist-info/") for n in members):
                raise ValueError(f"package bytecode absent: {package}")
            checks[package]=members
        members=sorted(n for paths in checks.values() for n in paths)
        # Pandas sysconfig.get_config_var() requires the exact compiled WASI module.
        members.extend(("numpy-2.5.4.dist-info/METADATA","_sysconfigdata__wasi_wasm32-wasi.pyc","mmap.pyc"))
        if set(old)&set(members) or len(members)!=len(set(members)):
            raise ValueError("projection path collision")
        with dest.open("xb") as f,base.open("rb") as b:
            shutil.copyfileobj(b,f)
        with ZipFile(dest,"a") as out:
            for name in members:
                out.writestr(ZipInfo(name),src.read(name))
        with ZipFile(dest) as out:
            if any(out.read(n)!=z.read(n) for n in old) or any(out.read(n)!=src.read(n) for n in members):
                raise ValueError("projection member drift")
        inv=[[n,len(src.read(n)),sha(src.read(n))] for n in members]
    return {"base_sha256":BASE,"base_count":len(old),"donor_sha256":DONOR,
            "projected_sha256":sha(dest.read_bytes()),"member_count":len(members),
            "member_inventory_sha256":sha(json.dumps(inv,separators=(",",":")).encode()),
            "raw_bytes":sum(row[1] for row in inv),
            "mmap_import_only_sha256":next(row[2] for row in inv if row[0]=="mmap.pyc"),
            "package_counts":{key:len(x) for key,x in checks.items()}}


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: prepare_xarray_stdlib.py ARCHIVE_ROOT NEW_ZIP")
    print(json.dumps(project(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2))
