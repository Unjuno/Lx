"""Prepare existing private LX Project requests for a bounded heat-field solve."""
import argparse
from base64 import b64encode
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ENTRY = "lx_poisson_heat"
DIR_BYTES = 622_740
DIR_ID = "32f2cb282e8bee724e52d3bb3eac206c9115cb4c4b2e14dbf89ec8febc7ad3a5"
REQ = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
BODY_CAP = 104 * 1024
INPUT_CAP = 4096

def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")

def digest(raw):
    return sha256(raw).hexdigest()

def project(entry_source):
    entry = ZipInfo(ENTRY + ".py")
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    out = io.BytesIO()
    with ZipFile(out, "w") as z:
        z.writestr(entry, entry_source, compress_type=ZIP_DEFLATED, compresslevel=9)
    return out.getvalue()

def prepare(raw, directory, request_id):
    if not isinstance(request_id, str) or not REQ.fullmatch(request_id):
        raise ValueError("invalid original request ID")
    if not isinstance(raw, bytes) or not 0 < len(raw) <= INPUT_CAP:
        raise ValueError("invalid heat input size")
    if not isinstance(directory, bytes) or len(directory)!=DIR_BYTES or digest(directory)!=DIR_ID:
        raise ValueError("unexpected pinned scikit-fem dependency directory")
    entry = HERE / (ENTRY + ".py")
    shipped = entry.read_bytes()
    # Import only the sibling application shipped with this tool, from the
    # same snapshot we package. Never evaluate user JSON as source code.
    namespace = {"__name__": ENTRY, "__file__": str(entry)}
    exec(compile(shipped, str(entry), "exec"), namespace)
    namespace["validate"](raw)
    prog = project(shipped)
    project_id, input_id = digest(prog), digest(raw)
    put=lambda data,h: {"base64":b64encode(data).decode("ascii"),"expected_sha256":h}
    request = {"project_id":project_id,"entry_module":ENTRY,"argv":[],"request_id":request_id,
               "inputs":{"fuel":650_000_000,"retain_result":True,"directory_dependency_id":DIR_ID,
                         "datasets":[{"name":"heat","dataset_id":input_id,"offset":0,"length":len(raw),"sha256":input_id}],
                         "outputs":[{"name":"heat-field","max_bytes":8192}]}}
    steps={"01-project-put.json":("runner_dataset_put",put(prog,project_id)),
           "02-heat-put.json":("runner_dataset_put",put(raw,input_id)),
           "03-project-run.json":("runner_project_run",request)}
    size={k:len(encode({"jsonrpc":"2.0","id":"0"*32,"method":"tools/call",
                        "params":{"name":n,"arguments":a}})) for k,(n,a) in steps.items()}
    if max(size.values())>BODY_CAP:
        raise ValueError("request exceeds the 104 KiB inline envelope")
    manifest={"project_id":project_id,"project_bytes":len(prog),"input_sha256":input_id,
              "input_bytes":len(raw),"request_id":request_id,"directory_dependency_id":DIR_ID,
              "directory_bytes":DIR_BYTES,"requires_verified_completed_transfer":True,
              "bound_envelope_id_chars":32,"mcp_wire_bytes":size,"output":"heat-field"}
    return {"project.zip":prog,"input-heat.json":raw,
            **{k:encode(a)+b"\n" for k,(_,a) in steps.items()},
            "manifest.json":encode(manifest)+b"\n"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("directory",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--request-id",required=True)
    opt=parser.parse_args()
    with opt.input.open("rb") as req,opt.directory.open("rb") as directory:
        files=prepare(req.read(INPUT_CAP+1),directory.read(DIR_BYTES+1),opt.request_id)
    opt.out.mkdir(mode=0o700)
    for k,data in files.items():
        fd=os.open(opt.out/k,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as out:
            out.write(data)
    print(files["manifest.json"].decode("ascii").strip())

if __name__=="__main__":
    main()
