"""Recover the exact archived native/ZIP/loader basis from public Git parts, without instantiation."""
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

V38="968f4739eed8cdf5f955bd2057b48458cc12772b8c7e5649afc292ee2af53719"
V41="466d43cbb833a79c4b5f6d73cd1b20cd64b03184c6b0113a56ebf9ab66a37249"
V41_NATIVE_GZ="c8bc099c7ab1203bf0fbb3f06267621fc26f2abcbf9774103cd7d69fab90b989"
V43_PATCH="bee3d3a7f51913bde9d8cd7720e5868845af15418e77fdfc06ade37ef8f8e46d"
V47_PATCH="ce3eccbbe8247bd8804ade2f5c1fc0dca68d544d8d6a9ef7ac49b83793fce391"
V49_PATCH="b1f6c09893aadceb0158ea2bd033bfc25b44e2934465b91e11f6179a6cffff48"
V43_NATIVE="47d26a89066060ced0a4cc17a46d3f50a77c62772f012784fe9ebaee9888efee"
V47_NATIVE="4b0b86b72d03df16204868700345f97c2c77f04c095cc53ad71a30fcfa2386e2"
V49_NATIVE="b8a646b5fba1e48be1a91c1b3b3708f46ed53431e0f0a2fecb2e0a8750742806"
ZIP_GZ="927e5b5cc75775fc55144a1fd3853744d65ab7d08a3323a06bb3bd4f843b988c"
LOADER="d000e0e974afead7125cbe76add16d98d147260ebcd7d2fd5c8b19a30ee4dbe9"
# All returned bytes, including the shim, are independently pinned by the final runtime gate.
SHIM=("debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js","wasi.js","wasi_defs.js")


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def file(path,cap):
    need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=cap,str(path))
    return path.read_bytes()


def verify(data,digest,expected,name):
    need(len(data)==expected and sha256(data).hexdigest()==digest,name)
    return data


def reconstruct(path,pattern,parts,groupsize,groupdigest,count):
    need(len(parts)==count,pattern+" part count")
    output=BytesIO()
    for slot,part in enumerate(parts):
        name=f"{pattern}{slot:03}"
        need(part["name"]==name and 0<part["bytes"]<=720000,"misordered part")
        content=verify(file(path/name,720000),part["sha256"],part["bytes"],name)
        output.write(content)
    return verify(output.getvalue(),groupdigest,groupsize,pattern)


def ta(source,name,cap):
    entries=[x for x in source.getmembers() if x.name==name]
    need(len(entries)==1 and entries[0].isfile() and 0<entries[0].size<=cap,"tar member")
    return source.extractfile(entries[0]).read()


def parts(root,release,kind,size,hashval,count):
    where=root/release
    m=json.loads(file(where/"parts.json",32768))[kind]
    return reconstruct(where/"parts",kind+".part-",m["parts"],size,hashval,count)


def from_git(checkout,output):
    root=checkout/"recovery"
    v38_info=json.loads(file(root/"manifest.json",32768))
    archive=reconstruct(root/"parts","v38.tar.gz.part-",v38_info["parts"],35615669,V38,50)
    p="dist/server/wasi/"
    with tarfile.open(fileobj=BytesIO(archive),mode="r:gz") as w:
        old={"stdlib.bin":verify(ta(w,p+"stdlib.bin",16797316),ZIP_GZ,16797316,"v38 ZIP gzip"),
             "site-wasi-runtime.mjs":verify(ta(w,p+"site-wasi-runtime.mjs",5033),LOADER,5033,"old loader"),
             "shim/package.json":ta(w,p+"shim/package.json",1373)}
        old.update({"shim/dist/"+f:ta(w,p+"shim/dist/"+f,65536) for f in SHIM})
    del archive
    info=json.loads(file(root/"v41-delta.json",32768))
    patch=reconstruct(root/"v41-parts","v41.delta.part-",info["parts"],15278080,V41,22)
    with tarfile.open(fileobj=BytesIO(patch),mode="r:") as source:
        gz=ta(source,"python315-metered.wasm.gz",15278080)
        need(sha256(gz).hexdigest()==V41_NATIVE_GZ,"v41 native gzip")
    native=gzip.decompress(gz)
    del patch
    chain=(
        ("v43","wasm",6504081,V43_PATCH,10,V43_NATIVE),
        ("v47","wasm.patch",5438974,V47_PATCH,8,V47_NATIVE),
        ("v49","wasm.patch",5548048,V49_PATCH,8,V49_NATIVE),
    )
    for release,kind,size,digest,count,expected in chain:
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)
            (d/"basis.wasm").write_bytes(native)
            (d/"patch.zst").write_bytes(parts(root,release,kind,size,digest,count))
            subprocess.run(["zstd","-q","-d","--patch-from="+str(d/"basis.wasm"),
                            str(d/"patch.zst"),"-o",str(d/"target.wasm")],check=True,timeout=45)
            native=file(d/"target.wasm",48<<20)
        need(sha256(native).hexdigest()==expected,"native "+release)
    old["python315-metered.wasm"]=verify(native,V49_NATIVE,44174541,"v49 = archived v50 native")
    output.mkdir()
    for path,data in old.items():
        target=output/path
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as f:f.write(data)
    summary={n:[len(data),sha256(data).hexdigest()] for n,data in sorted(old.items())}
    print(json.dumps(dict(basis=summary,instances=0),sort_keys=True))


if __name__=="__main__":
    src,dst=map(Path,sys.argv[1:])
    from_git(src,dst)
