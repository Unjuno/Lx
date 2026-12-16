"""No-instance overlay for a separate archived LX pandas+xarray WASI profile."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import argparse
import gzip
import json
import tarfile

BASE_TAR="3af43a31e0794a172bb7548c8fc1765fc4777b0537baec5d338732e6b2617f6f"
BASE_ZIP="bd23e9c97d9afbffe3dfa079ce1019046f4f7a10bd95eb39df9729acdf9c8191"
NATIVE="b8a646b5fba1e48be1a91c1b3b3708f46ed53431e0f0a2fecb2e0a8750742806"
DONOR_WHEEL="56422778418171b1020d01e822ecba2393e9fcab704e90ecf6ae098469aa74fe"
DONOR_ZIP="fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4"
H5="3930e512c8a5371682e0f80e4fc415147dffda2022c3d67a3f3d304be3d2f17c"
DEP="125b1319178f2d6ea41b262fb2100875667212418353de7308be99b065353292"
FIXTURE="0f8d5ca8f0478f4eb2b78261f95d70b3fadadcb32114905678f072c69b423a85"
LOADER_TAR="ed91adfd37beb88864d5f6864959e85c33d423a8b3f1378bbbdddf2d86eada2f"
ORIG_LOADER="d000e0e974afead7125cbe76add16d98d147260ebcd7d2fd5c8b19a30ee4dbe9"
PACKAGE_PREFIX=("pandas/","pandas-3.1.0.dist-info/","xarray/","xarray-2026.9.0.dist-info/",
                "dateutil/","python_dateutil-2.9.0.post0.dist-info/",
                "pytz/","pytz-2026.6.dist-info/","tzdata/","tzdata-2026.6.dist-info/","six-")
NOTICES=("pandas","xarray","python-dateutil","pytz","tzdata","six")


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def checked(data,digest):
    require(sha256(data).hexdigest()==digest, "asset SHA-256")
    return data


def asset(path,digest,bound):
    require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=bound, "asset")
    return checked(path.read_bytes(),digest)


def write(to,data):
    with to.open("xb") as f:
        f.write(data)


def archive(to,items):
    with ZipFile(to,"x") as out:
        for name,body in sorted(items.items()):
            path=PurePosixPath(name)
            require(not path.is_absolute() and ".." not in path.parts and "\\" not in name, "ZIP path")
            info=ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100444<<16
            out.writestr(info,body,compress_type=ZIP_DEFLATED,compresslevel=9)


def build(v50,donor,v35,h5,dep,fixture,output,public=None):
    directory="dist/server/wasi/"
    if public is None:
        base=asset(v50,BASE_TAR,64<<20)
        with tarfile.open(fileobj=BytesIO(base)) as source:
            wasm=checked(source.extractfile(directory+"python315-metered.wasm").read(),NATIVE)
            original=checked(gzip.decompress(source.extractfile(directory+"stdlib.bin").read()),BASE_ZIP)
    else:
        wasm=asset(public/"python315-metered.wasm",NATIVE,48<<20)
        zipped=asset(public/"stdlib.bin","927e5b5cc75775fc55144a1fd3853744d65ab7d08a3323a06bb3bd4f843b988c",16797316)
        original=checked(gzip.decompress(zipped),BASE_ZIP)
    with ZipFile(BytesIO(original)) as archive0:
        items={entry:archive0.read(entry) for entry in archive0.namelist() if not entry.endswith("/")}
    header=items["numpy/version.pyc"][:4]
    require(header==bytes.fromhex("520e0d0a") and b"2.5.4" in items["numpy/version.pyc"], "base Python/NumPy")
    old_count=len(items)
    imported={}
    with ZipFile(BytesIO(asset(donor,DONOR_WHEEL,132<<20))) as package:
        payload=checked(package.read("wasi_python/artifacts/python-stdlib.zip"),DONOR_ZIP)
        with ZipFile(BytesIO(payload)) as upstream:
            require(upstream.read("numpy/version.pyc")[:4]==header, "donor Python magic")
            for n in upstream.namelist():
                if n.startswith(PACKAGE_PREFIX) or n=="six.pyc":
                    data=upstream.read(n)
                    require(not n.endswith(".pyc") or data[:4]==header, "package Python magic")
                    require(n not in items and n not in imported, "base name collision: "+n)
                    imported[n]=data
        for name in NOTICES:
            key="wasi_python/artifacts/LICENSES/"+name+".txt"
            require(key in package.namelist(),"notice missing "+name)
            imported["lx-licenses/"+name+".txt"]=package.read(key)
    require(all(n in imported for n in ("pandas/__init__.pyc","xarray/__init__.pyc","six.pyc")), "global imports")
    items.update(imported)
    names=("debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js","wasi.js","wasi_defs.js")
    if public is None:
        with tarfile.open(fileobj=BytesIO(asset(v35,LOADER_TAR,40<<20))) as old:
            src=checked(old.extractfile(directory+"site-wasi-runtime.mjs").read(),ORIG_LOADER)
            package_meta=old.extractfile(directory+"shim/package.json").read()
            shim={n:old.extractfile(directory+"shim/dist/"+n).read() for n in names}
    else:
        src=asset(public/"site-wasi-runtime.mjs",ORIG_LOADER,5033)
        package_meta=asset(public/"shim/package.json",
            "4025e157abfadd44037158899001a4ea0407651c2ee9c8a9f51d5c9d0ecf613c",1373)
        shim={n:(public/"shim/dist"/n).read_bytes() for n in names}
    require(src.count(b"fd_pwrite fd_sync")==1 and b"fd_renumber" not in src, "deny graft")
    loader=src.replace(b"fd_pwrite fd_sync",b"fd_pwrite fd_renumber fd_sync")
    h5_blob=asset(h5,H5,262144)
    with ZipFile(BytesIO(asset(dep,DEP,262144))) as z:
        dependencies={entry:z.read(entry) for entry in z.namelist()}
    dependencies["fixtures/labeled.nc"]=asset(fixture,FIXTURE,65536)
    output.mkdir()
    write(output/"python315-metered.wasm",wasm)
    archive(output/"python315.zip",items)
    write(output/"site-wasi-runtime.mjs",loader)
    write(output/"project.zip",h5_blob)
    archive(output/"dependencies.zip",dependencies)
    (output/"shim/dist").mkdir(parents=True)
    write(output/"shim/package.json",package_meta)
    for name,data in shim.items():
        write(output/"shim/dist"/name,data)
    report={str(p.relative_to(output)):[p.stat().st_size,sha256(p.read_bytes()).hexdigest()]
            for p in sorted(output.rglob("*")) if p.is_file()}
    manifest=dict(files=report,base_members=old_count,new_members=len(imported),
                  added=[[name,len(data),sha256(data).hexdigest()] for name,data in sorted(imported.items())])
    require(report["python315.zip"][0] <= 32<<20 and report["dependencies.zip"][0]<=262144, "ZIP caps")
    write(output/"manifest.json",(json.dumps(manifest,sort_keys=True,separators=(",",":"))+"\n").encode())
    return manifest


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("donor","h5","dep","fixture","output"):
        parser.add_argument(name,type=Path)
    modes=parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--archives",nargs=2,type=Path,metavar=("V50_ARCHIVE","V35_ARCHIVE"))
    modes.add_argument("--public-basis",type=Path)
    a=parser.parse_args()
    v50,v35=a.archives if a.archives else (None,None)
    result=build(v50,a.donor,v35,a.h5,a.dep,a.fixture,a.output,a.public_basis)
    print(json.dumps({k:v for k,v in result.items() if k!="added"},sort_keys=True))
