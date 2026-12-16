"""Recover the exact previously approved xarray profile from known public package components."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from ordinary_pack import checked,w

OUT="642e67f002609732c8008163233952c4494f4bcdec8144fe82d5f8ee167c8896"

if __name__=="__main__":
    base,h5,deps,donor,dest=map(Path,sys.argv[1:])
    source=checked(base,32<<20,"f70662709806968cf17f65d877165959ad9269e11d9bbd4f35ba38221d1880b5")
    hp=checked(h5,262144,"3930e512c8a5371682e0f80e4fc415147dffda2022c3d67a3f3d304be3d2f17c")
    dep=checked(deps,262144,"125b1319178f2d6ea41b262fb2100875667212418353de7308be99b065353292")
    wheel=checked(donor,132<<20,"56422778418171b1020d01e822ecba2393e9fcab704e90ecf6ae098469aa74fe")
    name="numpy-2.5.4.dist-info/METADATA"
    with ZipFile(BytesIO(wheel)) as with_wheel:
        upstream=with_wheel.read("wasi_python/artifacts/python-stdlib.zip")
    if sha256(upstream).hexdigest()!="fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4":
        raise ValueError("official donor archive")
    with ZipFile(BytesIO(source)) as orig, ZipFile(BytesIO(upstream)) as donor_z:
        existing={n:orig.read(n) for n in orig.namelist()}
        a={n for n in orig.namelist() if n.startswith("numpy/")}
        b={n for n in donor_z.namelist() if n.startswith("numpy/")}
        if a!=b or len(a)!=181 or any(orig.read(n)!=donor_z.read(n) for n in a):
            raise ValueError("exact donor NumPy modules")
        md=donor_z.read(name)
        if sha256(md).hexdigest()!="e2b909d6a37d76c2bc130f528d7fed0c517322bce16dc7846b6a6df30e200403":
            raise ValueError("exact metadata member")
    named={}
    for src in (dep,hp):
        with ZipFile(BytesIO(src)) as package:
            for n in package.namelist():
                if n in named or (n in existing and existing[n]!=package.read(n)):
                    raise ValueError("combined archive collision")
                named[n]=package.read(n)
    if name in named or name in existing:
        raise ValueError("metadata exists")
    lookup=existing|named|{name:md}
    with ZipFile(dest,"x") as z:
        for n,b in sorted(lookup.items()):
            w(z,n,b)
    checked(dest,32<<20,OUT)
    print(json.dumps(dict(exact_prior_profile=OUT,unchanged=len(existing),added=len(lookup)-len(existing)),sort_keys=True))
