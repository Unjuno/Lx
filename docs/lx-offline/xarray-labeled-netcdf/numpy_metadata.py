"""Attach genuine donor NumPy distribution metadata to the existing computation profile."""
import argparse
from hashlib import sha256
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

DONOR_WHEEL="56422778418171b1020d01e822ecba2393e9fcab704e90ecf6ae098469aa74fe"
DONOR_ZIP="fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4"
STDLIB="f70662709806968cf17f65d877165959ad9269e11d9bbd4f35ba38221d1880b5"
ORIG_DEPS="f767b1582c32fef874879947e952afbeb70a46f9e690604fb36d62599ab2c6b9"
METADATA="e2b909d6a37d76c2bc130f528d7fed0c517322bce16dc7846b6a6df30e200403"
NAME="numpy-2.5.4.dist-info/METADATA"


def checked(path,digest,cap):
    if not path.is_file() or path.is_symlink() or not 0<path.stat().st_size<=cap:
        raise ValueError("file outside expected bounds")
    data=path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError("unexpected source hash")
    return data


def assemble(stdlib,deps,donor,target):
    base=checked(stdlib,STDLIB,32<<20)
    with ZipFile(BytesIO(checked(donor,DONOR_WHEEL,132<<20))) as wheel:
        raw=wheel.read("wasi_python/artifacts/python-stdlib.zip")
    if sha256(raw).hexdigest()!=DONOR_ZIP:
        raise ValueError("unexpected embedded ZIP")
    with ZipFile(BytesIO(base)) as a, ZipFile(BytesIO(raw)) as b:
        names={n for n in a.namelist() if n.startswith("numpy/")}
        if len(names)!=181 or names!={n for n in b.namelist() if n.startswith("numpy/")}:
            raise ValueError("NumPy module inventory")
        for name in sorted(names):
            if a.read(name)!=b.read(name):
                raise ValueError("NumPy module differs: "+name)
        data=b.read(NAME)
        if NAME in a.namelist() or len(data)!=6635 or sha256(data).hexdigest()!=METADATA:
            raise ValueError("NumPy METADATA")
    with ZipFile(BytesIO(checked(deps,ORIG_DEPS,262144))) as source:
        content={n:source.read(n) for n in source.namelist()}
        if NAME in content or len(content)!=len(source.namelist()):
            raise ValueError("dependency collision")
    n=len(content)
    content[NAME]=data
    with ZipFile(target,"x") as z:
        for name,value in sorted(content.items()):
            info=ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100444<<16
            z.writestr(info,value,compress_type=ZIP_DEFLATED,compresslevel=9)
    payload=target.read_bytes()
    if len(payload)>262144:
        raise ValueError("dependency cap")
    return dict(bytes=len(payload),sha256=sha256(payload).hexdigest(),
                unchanged_numpy_modules=len(names),unchanged_dependency_members=n,
                added={"path":NAME,"sha256":METADATA,"bytes":len(data)})


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("stdlib","deps","donor","target"):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    print(json.dumps(assemble(a.stdlib,a.deps,a.donor,a.target),sort_keys=True,indent=2))
