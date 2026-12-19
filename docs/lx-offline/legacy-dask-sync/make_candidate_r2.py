"""Repack the pinned public Dask wheel for the fixed synchronous array case."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import struct
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

root = Path(__file__).resolve().parent
sha = lambda b: hashlib.sha256(b).hexdigest()
lock = json.loads((root / "public-wheel-pins.json").read_text())
packages = {}
metadata = {}
suffix = (".py", ".txt", ".json", ".csv", ".npy", ".npz", ".rst", ".md", ".toml", ".yaml", ".yml",
          ".ini", ".cfg", ".xml", ".html", ".css", ".svg", ".png", ".jpg", ".jpeg", ".pyi", ".typed", ".dat", ".tsv")
for spec in lock:
    w = root / spec["filename"]
    body = w.read_bytes()
    assert len(body)==spec["bytes"] and sha(body)==spec["sha256"], w.name
    dist = spec["name"].lower()
    src = "yaml" if dist=="pyyaml" else dist
    roots={src,"tlz"} if dist=="toolz" else {src}
    files={}
    with ZipFile(io.BytesIO(body)) as archive:
        for entry in archive.infolist():
            p = entry.filename
            pp = PurePosixPath(p)
            if entry.is_dir() or (pp.parts[0] not in roots and not (len(pp.parts)==2 and pp.parts[0].endswith(".dist-info")
                    and pp.parts[1] in ("WHEEL", "METADATA"))):
                continue
            assert not pp.is_absolute() and len(p)<=240 and not set(pp.parts)&{"..","."}
            assert stat.S_IFMT(entry.external_attr>>16) in (0,stat.S_IFREG) and not entry.flag_bits&1
            if not p.endswith(suffix) and not re.fullmatch(r"[A-Za-z0-9_.-]+[.]dist-info/(?:METADATA|WHEEL)",p):
                continue
            if dist=="dask" and (set(pp.parts[1:])&{"tests","dataframe","bag","_array_expr"}):
                continue
            files[p]=archive.read(entry)
        # Never keep a native wheel extension or load a shared library.
    assert files
    metadata[dist]={"version":spec["version"],"files":len(files),"expanded_bytes":sum(map(len,files.values()))}
    packages[dist]=files

def collect(names):
    all_files={}
    for n in names:
        for p,b in packages[n].items():
            assert p not in all_files
            all_files[p]=b
    return dict(sorted(all_files.items()))
def archive(files, method=ZIP_DEFLATED):
    out=io.BytesIO()
    with ZipFile(out,"w") as z:
        for p,b in files.items():
            i=ZipInfo(p); i.create_system=3; i.external_attr=0o100644<<16
            z.writestr(i,b,compress_type=method,compresslevel=9 if method==ZIP_DEFLATED else None)
    return out.getvalue()

target = root / "prepared-r2"
target.mkdir()
selected={"directory_dependency":collect(("dask","toolz","pyyaml")),
          "small_dependency_a":collect(("fsspec","partd","locket","cloudpickle")),
          "small_dependency_b":collect(("click","packaging"))}
d = selected["directory_dependency"]
m = json.dumps({"schema":"lx.directory/v1","files":[{"path":n,"bytes":len(b)} for n,b in d.items()]},separators=(",",":")).encode()
packed={"directory_dependency":b"LXDIR001"+struct.pack(">I",len(m))+m+b"".join(d.values()),
        "small_dependency_a":archive(selected["small_dependency_a"]),
        "small_dependency_b":archive(selected["small_dependency_b"]),
        "project":archive({"lx_original_dask_sync.py":(root/"lx_original_dask_sync.py").read_bytes()},ZIP_STORED)}
bounds={"directory_dependency":(2*1024**2,256),"small_dependency_a":(256*1024,128),"small_dependency_b":(256*1024,128)}
for k,(byte_limit,file_limit) in bounds.items():
    if len(packed[k])>byte_limit or len(selected[k])>file_limit:
        raise ValueError((k,len(packed[k]),len(selected[k]),byte_limit,file_limit))
    if k.startswith("small"):
        assert sum(map(len,selected[k].values()))<=2*1024**2
    assert max(map(len,selected[k].values()))<=1024**2
for k,b in packed.items():
    (target/(k+".bin")).write_bytes(b)
for path,b in d.items():
    p=target/"host_directory"/path
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(b)
manifest={"scope":"fixed original Dask synchronous array workload; no WASI or Site claim", "format":"one directory and two pure-source ZIPs",
          "omitted_not_claimed":"Dask test/bag/dataframe/experimental array-expression subtrees and PyYAML platform binary",
          "packages":metadata,"artifacts":{k:{"sha256":sha(b),"bytes":len(b),"paths":len(selected.get(k,{"lx_original_dask_sync.py":None}))}
                                            for k,b in packed.items()}}
(target/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
print(json.dumps(manifest,sort_keys=True))
