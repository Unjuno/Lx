"""Construct the pinned old three-level case. No upload or network."""
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile,ZipInfo
from struct import pack
from pathlib import Path
import argparse,json

def build(wheel):
    b=wheel.read_bytes()
    if len(b)!=165109 or sha256(b).hexdigest()!="cc9f2f2ab0f608f228a72f1eb53e0efb93c900991aad0ca355d9355b5034fe5f":
        raise ValueError("unexpected exact scikit-fem wheel")
    files={}
    with ZipFile(BytesIO(b)) as z:
        names=z.namelist()
        if len(names)!=len(set(names)):raise ValueError("duplicate members")
        for n in names:
            if n.startswith("skfem/") and n.endswith(".py") or n in (
                "scikit_fem-11.0.0.dist-info/METADATA","scikit_fem-11.0.0.dist-info/WHEEL"):
                files[n]=z.read(n)
        original="scikit_fem-11.0.0.dist-info/licenses/LICENSE"
        files[original+".txt"]=z.read(original)
    rows=sorted(files.items())
    if len(rows)!=140 or any(len(d)>1048576 for n,d in rows):
        raise ValueError("unexpected directory dependency")
    manifest=json.dumps({"schema":"lx.directory/v1","files":[{"path":n,"bytes":len(v)} for n,v in rows]},
                        sort_keys=True,separators=(",",":")).encode()
    dep=b"LXDIR001"+pack(">I",len(manifest))+manifest+b"".join(data for n,data in rows)
    if len(dep)>2097152:raise ValueError("directory dependency too large")
    out=BytesIO()
    entry=ZipInfo("lx_legacy_poisson_fem.py")
    entry.create_system=3;entry.external_attr=0o100644<<16
    with ZipFile(out,"w") as z:
        z.writestr(entry,Path(__file__).with_name(entry.filename).read_bytes())
    project=out.getvalue()
    return project,dep,{"schema":"lx.legacy-poisson-fem-prep/v1","entry_module":"lx_legacy_poisson_fem",
                        "project_id":sha256(project).hexdigest(),"project_bytes":len(project),
                        "directory_dependency_id":sha256(dep).hexdigest(),"directory_bytes":len(dep),"directory_files":len(rows),
                        "scope":"prepare only; no hosted registration or execution"}

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("wheel",type=Path)
    ap.add_argument("--write",type=Path)
    a=ap.parse_args()
    p,b,m=build(a.wheel)
    raw=json.dumps(m,sort_keys=True)
    if a.write:
        a.write.mkdir(mode=0o700)
        (a.write/"project.zip").write_bytes(p)
        (a.write/"directory.lxd").write_bytes(b)
        (a.write/"manifest.json").write_text(raw+"\n",encoding="utf-8")
    print(raw)
