"""Prepare one meshio VTU application for the existing owner-only LX project API."""
import argparse
from base64 import b64encode
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent
PROFILE="642ef78794107a42eaf94ea9f44ebd1000ac608c19988feedd35d695e6a6dcb7"
REQUEST=re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
MCP_BODY=104*1024

def encoded(v):
    return json.dumps(v,separators=(",",":"),allow_nan=False,ensure_ascii=True).encode("ascii")

def sha(v):
    return sha256(v).hexdigest()

def project(profile):
    if len(profile)!=71156 or sha(profile)!=PROFILE:
        raise ValueError("unexpected pinned meshio VTU package")
    buffer=io.BytesIO()
    with ZipFile(io.BytesIO(profile)) as z:
        files={n:z.read(n) for n in z.namelist()}
    if len(files)!=13 or "LICENSE.txt" not in files:
        raise ValueError("wrong package file inventory")
    for name in ("lx_meshio_project.py","lx_mesh_input.py"):
        files[name]=(HERE/name).read_bytes()
    with ZipFile(buffer,"w") as out:
        for n,data in sorted(files.items()):
            i=ZipInfo(n); i.create_system=3; i.external_attr=0o100644 << 16
            out.writestr(i,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    return buffer.getvalue()

def tool_wire(name, args):
    # Reserve a 32-character request-envelope ID for the documented inline route.
    return len(encoded({"jsonrpc":"2.0","id":"0"*32,"method":"tools/call",
                        "params":{"name":name,"arguments":args}}))

def prepare(raw, profile, request):
    if not REQUEST.fullmatch(request):
        raise ValueError("request_id must match the existing LX identifier")
    valid=runpy.run_path(str(HERE/"lx_mesh_input.py"))["validate"](raw)
    inp=encoded(valid)
    if len(inp)>65536:
        raise ValueError("canonical mesh exceeds the input cap")
    proj=project(profile)
    project_id,mesh_id=sha(proj),sha(inp)
    upload=lambda data,digest:{"base64":b64encode(data).decode("ascii"),"expected_sha256":digest}
    pa,ma=upload(proj,project_id),upload(inp,mesh_id)
    job={"request_id":request,"project_id":project_id,"entry_module":"lx_meshio_project","argv":[],
         "inputs":{"fuel":650000000,"retain_result":True,
                   "datasets":[{"name":"mesh","dataset_id":mesh_id,"offset":0,"length":len(inp),"sha256":mesh_id}],
                   "outputs":[{"name":"mesh-vtu","max_bytes":65536}]}}
    staged={"01-project-put.json":("runner_dataset_put",pa),"02-mesh-put.json":("runner_dataset_put",ma),
            "03-project-run.json":("runner_project_run",job)}
    wire={f:tool_wire(n,a) for f,(n,a) in staged.items()}
    if max(wire.values())>MCP_BODY:
        raise ValueError("prepared request exceeds existing 104 KiB inline MCP body")
    manifest={"project_id":project_id,"input_sha256":mesh_id,"request_id":request,
              "project_bytes":len(proj),"input_bytes":len(inp),"mcp_wire_bytes":wire,
              "bound_envelope_id_chars":32,"output":"mesh-vtu"}
    return {"project.zip":proj,"input-mesh.json":inp,
            **{f:encoded(a)+b"\n" for f,(n,a) in staged.items()},"manifest.json":encoded(manifest)+b"\n"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile",type=Path)
    p.add_argument("mesh",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--request-id",required=True)
    args=p.parse_args()
    with args.mesh.open("rb") as f:
        raw=f.read(65537)
    with args.profile.open("rb") as f:
        profile=f.read(71157)
    files=prepare(raw,profile,args.request_id)
    args.out.mkdir(mode=0o700)
    for name,contents in files.items():
        with (args.out/name).open("xb") as out:
            out.write(contents)
    print(files["manifest.json"].decode("ascii").strip())

if __name__=="__main__":
    main()
