"""Recover the existing mmap-optional pandas profile without NetCDF dependencies."""
import gzip
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
import tarfile
from zipfile import ZipFile

import build as basis

RAW="c8c7b0e0a134134044a02ae3f211f2e65535d795650b73eaa26bcb80544e5b17"
FIXED="f70662709806968cf17f65d877165959ad9269e11d9bbd4f35ba38221d1880b5"


def from_archives(v50,v35,donor,dst):
    prefix="dist/server/wasi/"
    with tarfile.open(fileobj=BytesIO(basis.asset(v50,basis.BASE_TAR,64<<20))) as tar:
        native=basis.checked(tar.extractfile(prefix+"python315-metered.wasm").read(),basis.NATIVE)
        raw=basis.checked(gzip.decompress(tar.extractfile(prefix+"stdlib.bin").read()),basis.BASE_ZIP)
    with ZipFile(BytesIO(raw)) as z:
        base={name:z.read(name) for name in z.namelist() if not name.endswith("/")}
    with ZipFile(BytesIO(basis.asset(donor,basis.DONOR_WHEEL,132<<20))) as z:
        packages=basis.checked(z.read("wasi_python/artifacts/python-stdlib.zip"),basis.DONOR_ZIP)
        with ZipFile(BytesIO(packages)) as p:
            for n in p.namelist():
                if n.startswith(basis.PACKAGE_PREFIX) or n=="six.pyc":
                    if n in base:
                        raise ValueError("overlay collision")
                    base[n]=p.read(n)
        for n in basis.NOTICES:
            base["lx-licenses/"+n+".txt"]=z.read("wasi_python/artifacts/LICENSES/"+n+".txt")
    dst.mkdir()
    (dst/"python315-metered.wasm").write_bytes(native)
    intermediate=dst.parent/"source-python315.zip"
    basis.archive(intermediate,base)
    basis.asset(intermediate,RAW,32<<20)
    with tarfile.open(fileobj=BytesIO(basis.asset(v35,basis.LOADER_TAR,40<<20))) as tar:
        loader=basis.checked(tar.extractfile(prefix+"site-wasi-runtime.mjs").read(),basis.ORIG_LOADER)
        (dst/"site-wasi-runtime.mjs").write_bytes(loader.replace(b"fd_pwrite fd_sync",b"fd_pwrite fd_renumber fd_sync"))
        names=("debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js","wasi.js","wasi_defs.js")
        (dst/"shim/dist").mkdir(parents=True)
        for f in ["shim/package.json",*("shim/dist/"+n for n in names)]:
            (dst/f).write_bytes(tar.extractfile(prefix+f).read())
    # The published bridge verifies all three source hashes and all unchanged members.
    return intermediate


if __name__=="__main__":
    print(from_archives(*map(Path,sys.argv[1:])))
