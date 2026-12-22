"""Stage fixed #178 inputs for one local test. No network or guest launch."""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import tarfile
import zipfile

CODE=(3735,"ba43d74a9cca6bb5ad6ad3f863ee47be0e6a79ce9e4c33589da21c5ec5f87d4e")
ORIGINAL=(124,"c3cb58b3f8db4cdd00280a6448ed94600283f376c11e4dbccc024e7654b120ed")
WASM_GZ=(12120017,"e8e3fab422755004d4a48581a0098e03686de5aeeb2a697d40f04ce53c9d9770")
WASM=(44926129,"03ad477d68e5f332614cd18dd4441df701066f8087022bb28724051ffbf6a652")
ZIP=(33388683,"7e70ecf12328a7f7026fee3695ececf596727f310254aef23573efcae9fb1ea3")
LOADER="2bf406022e920be4e1ff72c6e8ae0edfd14808e1cba5fd07499b344ff575c880"
SPEC=(170520,"305219367d0571dc66db6aa4c43e0c00d386f051813807bf8275d63701482a9b")
SHIM=(31373,"9c0281520d0e99f027ec7c1c79b4036c0f8168ed9bf98aba19db4737a1333782")
LEAF_AGGREGATE="699778ae49064945dae446582301c8b2b619b0dd1051fc2a3442506b70a8fea9"
LEAVES=("debug.js","fd.js","fs_mem.js","fs_opfs.js","index.js","strace.js","tsconfig.tsbuildinfo","wasi.js","wasi_defs.js")

def need(ok,why):
    if not ok: raise ValueError(why)

def sha(d): return hashlib.sha256(d).hexdigest()
def pin(d): return (len(d),sha(d))
def encoded(x): return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")
def identity(s): return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

def physical(p,cap,expected=None):
    need(p.is_absolute() and p.resolve(strict=True)==p,"canonical input: "+p.name)
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as f:
        s=os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and 0<s.st_size<=cap,"bounded regular input: "+p.name)
        d=f.read(s.st_size+1)
        need(len(d)==s.st_size and identity(s)==identity(os.fstat(f.fileno()))==identity(p.lstat()),
             "unstable input: "+p.name)
    if expected is not None: need(pin(d)==expected,"input pin: "+p.name)
    return d

def directory(p,private=False):
    need(p.is_absolute() and p.resolve(strict=True)==p and p.is_dir(),"canonical directory")
    s=p.lstat()
    need(not private or (s.st_uid==os.geteuid() and not s.st_mode&0o077),"private owner directory")


# Held stock CPython zipimport.py (fca4f4ac...) searches canonical package
# __init__.pyc then __init__.py; module entries use .pyc then .py.
# The unchanged stock loader mounts the ZIP directly, not a site-packages prefix.
CP315_MAGIC = bytes.fromhex("520e0d0a")
PANDAS_STEMS = ("pandas/__init__", "pandas/core/groupby/__init__",
                "pandas/core/groupby/generic", "pandas/core/groupby/groupby")


def pandas_zip_identity(raw):
    with zipfile.ZipFile(io.BytesIO(raw), "r") as z:
        names = z.namelist()
        members = set(names)
        p = sorted(n for n in names if n.startswith("pandas/"))
        groupby = [n for n in p if n.startswith("pandas/core/groupby/")]
        report = {"root_prefix_entries": len(p), "groupby_prefix_entries": len(groupby)}
        def no_layout(why):
            nearby = [n[:160] for n in names if
                      ("pandas" in n.lower() and ("__init__" in n or "/groupby/" in n))]
            raise ValueError("unverified pandas ZIP layout: " + json.dumps(
                {**report, "reason": why, "sample": nearby[:16]}, separators=(",", ":")))
        if len(members) != len(names):
            no_layout("duplicate archive pathname")
        leaves = []
        for base in PANDAS_STEMS:
            cand = [base + suffix for suffix in (".pyc", ".py") if base + suffix in members]
            if not cand:
                no_layout("missing canonical import leaf " + base)
            path = cand[0]
            entry = z.getinfo(path)
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if entry.is_dir() or entry.flag_bits & 1 or mode not in (0, stat.S_IFREG) or not 0 < entry.file_size <= 2*1024**2:
                no_layout("invalid canonical import leaf " + path)
            with z.open(entry, "r") as f:
                data = f.read(entry.file_size + 1)  # ZipExtFile checks actual CRC on full read.
            if len(data) != entry.file_size:
                no_layout("leaf size mismatch " + path)
            record = {"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                      "zip_crc32": f"{entry.CRC:08x}"}
            if path.endswith(".pyc"):
                flags = int.from_bytes(data[4:8], "little")
                if len(data) <= 16 or data[:4] != CP315_MAGIC or flags not in (0, 1, 3):
                    no_layout("wrong CPython 3.15 header " + path)
                record.update(format="cpython315-pyc", magic=data[:4].hex(), flags=flags)
            else:
                try:
                    if b"\0" in data:
                        no_layout("NUL in Python source " + path)
                    data.decode("utf-8")
                except UnicodeDecodeError:
                    no_layout("invalid UTF-8 Python source " + path)
                record.update(format="python-source")
            leaves.append(record)
        return {"pandas_zipimport_leaves": leaves, "pandas_inventory": report,
                "pandas_python_source_leaves": sum(n.endswith(".py") for n in p),
                "pandas_python_bytecode_leaves": sum(n.endswith(".pyc") for n in p)}


def fixed_case():
    root=Path(__file__).resolve().parent
    code=physical(root/"workload.py",CODE[0],CODE)
    physical(root/"example.json",ORIGINAL[0],ORIGINAL)
    compile(code,"workload.py","exec",dont_inherit=True)
    return code

def shim_assets(path):
    with gzip.GzipFile(fileobj=io.BytesIO(physical(path,SHIM[0],SHIM))) as stream:
        raw=stream.read(135169)
    need(len(raw)==135168,"shim expansion bound")
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as t:
        all_members=t.getmembers()
        members={m.name:m for m in all_members}
        need(len(all_members)==len(members)==26,"shim inventory")
        leaves={}
        for name in LEAVES:
            m=members["package/dist/"+name]
            need(m.isfile() and 0<m.size<=70086,"bounded shim file")
            with t.extractfile(m) as f: d=f.read(m.size+1)
            need(len(d)==m.size,"shim length")
            leaves[name]=d
    digest=sha(json.dumps([[n,sha(leaves[n])] for n in LEAVES],separators=(",",":")).encode())
    need(sum(map(len,leaves.values()))==70086 and digest==LEAF_AGGREGATE,"shim aggregate")
    return leaves

def store_exclusive(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

def sync_directory(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)

def main():
    p=argparse.ArgumentParser()
    for arg in ("source","full_zip","official_shim"):
        p.add_argument(arg,type=Path)
    p.add_argument("--stage",type=Path,help="optional new stage below a private owner directory; omit for read-only checks")
    args=p.parse_args()
    directory(args.source)
    directory(args.full_zip.parent,private=True)
    code=fixed_case()
    zip_bytes=physical(args.full_zip,ZIP[0],ZIP)
    pandas_identity=pandas_zip_identity(zip_bytes)
    del zip_bytes
    f=args.source/"fixtures/site-wasi"
    physical(f/"python315-metered.wasm.gz",WASM_GZ[0],WASM_GZ)
    loader=physical(f/"site-wasi-runtime.mjs",256*1024)
    need(sha(loader)==LOADER,"fixed stock loader")
    spec=physical(f/"runtime-archive.json",SPEC[0],SPEC)
    archive=json.loads(spec)
    need((archive["python"]["zip_bytes"],archive["python"]["zip_sha256"])==ZIP,"full v71 raw ZIP declaration")
    shim=shim_assets(args.official_shim)
    signed={"schema":"lx.local.legacy178.inline_preflight/v1","production":False,
            "source":{"bytes":CODE[0],"sha256":CODE[1]},"original_input":{"bytes":ORIGINAL[0],"sha256":ORIGINAL[1]},
            "wasm":list(WASM),"wasm_gzip":list(WASM_GZ),"python_zip":list(ZIP),
            "loader_sha256":LOADER,"shim_leaf_aggregate":LEAF_AGGREGATE,
            "runtime_spec_sha256":SPEC[1],"input_provenance":"verified pinned local ZIP",
            "pandas_source_leaves":pandas_identity["pandas_python_source_leaves"],
            "pandas_bytecode_leaves":pandas_identity["pandas_python_bytecode_leaves"],
            "pandas_zipimport_leaves":pandas_identity["pandas_zipimport_leaves"],
            "pandas_inventory":pandas_identity["pandas_inventory"],"named":{"name":"legacy-178-result","max_bytes":1024},
            "named_observed":None,"guests_started":0}
    body=encoded(signed)
    if args.stage is not None:
        dst=args.stage
        need(dst.is_absolute() and dst==dst.resolve() and not os.path.lexists(dst),"new stage only")
        directory(dst.parent,private=True)
        os.umask(0o077)
        dst.mkdir(mode=0o700)
        (dst/"shim").mkdir(mode=0o700)
        (dst/"shim/dist").mkdir(mode=0o700)
        for n,d in {"fixed_legacy_178.py":code,"site-wasi-runtime.mjs":loader,"runtime-archive.json":spec,
                    "shim/package.json":b'{"type":"module"}\n',
                    **{"shim/dist/"+n:d for n,d in shim.items()}}.items():
            store_exclusive(dst/n,d)
        sync_directory(dst/"shim/dist")
        sync_directory(dst/"shim")
        store_exclusive(dst/"stage.json",body)
        sync_directory(dst)
        sync_directory(dst.parent)
    print(encoded({"preflight_sha256":sha(body),"stage_created":args.stage is not None,
                   "full_archive_verified":True,"guests_started":0,"production":False}).decode(),end="")

if __name__=="__main__": main()
