"""Reconstruct narrow SciPy binomtest path from unchanged upstream sources."""
import gzip
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile,ZipInfo,ZIP_STORED

SOURCE_COMMIT="e4e854eaa8f18d807cd3496028e257e36caa93cc"
PINS={
 "stats/_binomtest.py":"66c0a2c6717e806e51fb6ab102ad841a00e36922eb9e801b6336756eb4c7b42b",
 "stats/_common.py":"e11a974f4e0a9e9d42a0e26e48157a532fd799c9ad56bd1b22601b4a4fd51e54",
 "optimize/elementwise.py":"f1e1105bf3de364af8f5805344eaf9c560cb81e25deebc6d750937b55b841024",
 "optimize/_elementwise.py":"8c5d257af8eb3693ef6e0d5aec92a58b9d279422ac33db4e704cd0fba25995f3",
 "optimize/_bracket.py":"d5c563f56b74a3313bb67c4a3711cb923a2b224619165741cf996b72b3c295fb",
 "optimize/_chandrupatla.py":"d43936b7803730d04e24378eeae16bd47b3d9ab1efd0b63cd2e6ba9b81d0e486",
}
INIT={
 "stats/__init__.py":b'"""LX narrow SciPy namespace; only binomtest is supplied."""\nfrom ._binomtest import binomtest\n__all__ = ["binomtest"]\n',
 "optimize/__init__.py":b'"""LX narrow SciPy namespace for the original elementwise solver."""\n',
}

def hash_bytes(b):return sha256(b).hexdigest()

def build(donor,source):
    if donor.startswith(b"\x1f\x8b"):
        if hash_bytes(donor)!="31fcbe2afc2f6297c52b00c71664528c99466ecded448b739b980f2175ffe559":
            raise ValueError("wrong base gzip")
        donor=gzip.decompress(donor)
    if hash_bytes(donor)!="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362":
        raise ValueError("wrong base ZIP")
    files=dict(INIT)
    for path,pin in PINS.items():
        data=(source/path).read_bytes()
        if hash_bytes(data)!=pin:raise ValueError("incorrect upstream source: "+path)
        files[path]=data
    result=BytesIO(donor)
    with ZipFile(result,"a") as z:
        names=set(z.namelist())
        for path,data in sorted(files.items()):
            name="scipy/"+path
            if name in names:raise ValueError("would replace prior module")
            info=ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=ZIP_STORED)
    return result.getvalue()

if __name__=="__main__":
    donor,source,output=map(Path,sys.argv[1:])
    data=build(donor.read_bytes(),source)
    with output.open("xb") as f:f.write(data)
    print(hash_bytes(data),len(data))
