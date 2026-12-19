"""Prepare the official dependency objects in memory; no network or filesystem writes."""
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

BASE=Path(__file__).resolve().parent
ALLOWED=re.compile(r"(?:\.(?:py|txt|json|csv|npy|npz|safetensors|lark|rst|md|toml|yaml|yml|ini|cfg|xml|html|css|svg|png|jpg|jpeg|pyi|typed)$|^[A-Za-z0-9_.-]+[.]dist-info/(?:METADATA|WHEEL)$)")
LOADER="lx_legacy_optuna_grid"
OMITTED=[]

def sha(x): return hashlib.sha256(x).hexdigest()

def files(r):
    name=r["filename"]
    if "/" in name or "\\" in name: raise ValueError(name)
    raw=(BASE/"wheel-cache"/name).read_bytes()
    if len(raw)!=r["size"] or sha(raw)!=r["sha256"]: raise ValueError("wheel identity")
    out={}
    with ZipFile(BytesIO(raw)) as z:
        for i in z.infolist():
            p=i.filename
            if i.is_dir(): continue
            parts=p.split("/")
            if len(p)>240 or len(parts)>12 or any(x in ("",".","..") or not re.fullmatch(r"[A-Za-z0-9_.-]+",x) for x in parts):
                raise ValueError("unexpected wheel path")
            if ".dist-info/licenses/" in p and not ALLOWED.search(p):
                p+=".txt" # Retain the original license bytes under an allowed name.
            if not ALLOWED.search(p):
                OMITTED.append([r["name"],i.filename])
                continue
            if p in out or i.file_size>1048576: raise ValueError("unexpected wheel entry")
            out[p]=z.read(i)
    return out

def digest(label,b):
    return {"label":label,"bytes":len(b),"sha256":sha(b),"base64":base64.b64encode(b).decode()}

def combine(*groups):
    d={}
    for g in groups:
        if set(g)&set(d): raise ValueError("dependency path collision")
        d.update(g)
    return d

def zip_pack(d):
    if not 1<=len(d)<=128 or sum(map(len,d.values()))>2**21: raise ValueError("ZIP bounds")
    out=BytesIO()
    with ZipFile(out,"w",compression=ZIP_DEFLATED,compresslevel=9) as z:
        for path,buf in sorted(d.items()):
            i=ZipInfo(path)
            i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,buf,compress_type=ZIP_DEFLATED,compresslevel=9)
    if out.tell()>2**18: raise ValueError("ZIP transport bound")
    return out.getvalue()

def directory(d):
    if not 1<=len(d)<=256: raise ValueError("directory count")
    raw=json.dumps({"schema":"lx.directory/v1","files":[{"path":k,"bytes":len(data)} for k,data in sorted(d.items())]},
                   separators=(",",":"),ensure_ascii=True).encode()
    if len(raw)>65536: raise ValueError("directory metadata")
    packed=b"LXDIR001"+len(raw).to_bytes(4,"big")+raw+b"".join(data for _,data in sorted(d.items()))
    if not 13<=len(packed)<=2**21: raise ValueError("directory size")
    return packed

def prepare():
    d={r["name"]:files(r) for r in json.loads((BASE/"upstream-lock.json").read_bytes())}
    deps=[digest("colorlog+tqdm",zip_pack(combine(d["colorlog"],d["tqdm"]))),
          digest("packaging+typing-extensions",zip_pack(combine(d["packaging"],d["typing-extensions"])))]
    project=digest("project",zip_pack({LOADER+".py":(BASE/(LOADER+".py")).read_bytes()}))
    return {"entry_module":LOADER,"project":project,"directory":digest("optuna",directory(d["optuna"])),
            "dependency_zips":deps,"omitted_out_of_scope":OMITTED,"optuna_directory_files":len(d["optuna"])}
if __name__=="__main__":
    print(json.dumps(prepare(),sort_keys=True))
