"""Bind data-only continuation to specific saved LX predecessor receipts."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from workload import canonical,digest,read_workload,require,object_from_pairs,rejected_constant

def hash_bytes(b):
    return sha256(b).hexdigest()

def strict(b):
    return json.loads(b,object_pairs_hook=object_from_pairs,parse_constant=rejected_constant)

def bounded_file(p,n):
    require(p.is_file() and not p.is_symlink(),"expected a regular file")
    with p.open("rb") as f:b=f.read(n+1)
    require(0<len(b)<=n,"file size outside cap")
    return b

def recover(prepared, acceptance, terminal, accepted_sha, terminal_sha):
    # Verify exact receipt bytes before decoding; only the pinned project
    # compiler, workload and mathematical reference are loaded as code.
    ab=bounded_file(acceptance,32768);tb=bounded_file(terminal,32768)
    require(hash_bytes(ab)==accepted_sha and hash_bytes(tb)==terminal_sha,"predecessor receipt checksum mismatch")
    a,t=strict(ab),strict(tb)
    require(type(a) is dict and type(t) is dict,"invalid predecessor envelopes")
    bundle=bounded_file(prepared/"project.zip",256*1024)
    manifest=strict(bounded_file(prepared/"manifest.json",16384))
    helper=runpy.run_path(str(ROOT/"project_tool.py"))["scope"]
    certificate=helper["certify"](bundle,manifest,a,t)
    with ZipFile(BytesIO(bundle)) as z:data=z.read("workload.json")
    predecessor=read_workload(data)[0]
    decoded=strict(t["result"]["stdout"].encode())
    row=decoded["cases"][0]
    return predecessor,row,certificate,{
        "accepted_sha256":accepted_sha,"terminal_sha256":terminal_sha,"job_id":certificate["job_id"],
        "runtime_build":certificate["runtime_build"],"project_id":certificate["project_id"],
        "request_fingerprint":certificate["request_fingerprint"],
        "input_sha256":certificate["input_sha256"],"stdout_sha256":certificate["stdout_sha256"]}

def make_next(prepared,acceptance,terminal,accepted_sha,terminal_sha,times):
    p,row,cert,evidence=recover(prepared,acceptance,terminal,accepted_sha,terminal_sha)
    if p["mode"]=="start":
        checkpoint=row["checkpoint"]
        require(row["checkpoint_sha256"]==digest(checkpoint),"predecessor checkpoint changed")
    else:
        with ZipFile(BytesIO(bounded_file(prepared/"project.zip",256*1024))) as z:
            prior=strict(z.read("workload.json"))
        require(row["consumed_checkpoint_sha256"]==p["checkpoint_sha256"],"predecessor consumed another checkpoint")
        checkpoint=dict(schema="lx.bdf-state/v1",model_sha256=digest(p["model"]),time=p["times"][-1],
                        state=row["trajectory"][-1],origin_sha256=prior["checkpoint"]["origin_sha256"])
    checksum=digest(checkpoint)
    next_input=dict(schema=1,mode="continue",model=p["model"],checkpoint=checkpoint,
                    checkpoint_sha256=checksum,times=times)
    # Match the existing two-segment bridge's byte format.
    payload=(json.dumps(next_input,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    read_workload(payload)
    link=dict(schema="lx.continuation-link/v1",predecessor=evidence,checkpoint_sha256=checksum,
              continuation_input_sha256=hash_bytes(payload))
    return payload,link

def verify_link(prepared,a,t,accepted_sha,terminal_sha,proposed,link):
    require(type(link) is dict and link.get("schema")=="lx.continuation-link/v1","wrong lineage schema")
    next_case=read_workload(proposed)[0]
    require(next_case["mode"]=="continue","expected continuation")
    actual,expected=make_next(prepared,a,t,accepted_sha,terminal_sha,next_case["times"])
    # Python's equality treats some distinct JSON values as equal; compare bytes.
    require(proposed==actual and canonical(link)==canonical(expected),"lineage or continuation differs from predecessor")
    return expected

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("next","verify"))
    for k in ("prepared","accepted","terminal","output"):p.add_argument(k,type=Path)
    p.add_argument("--expected-accepted-sha256",required=True)
    p.add_argument("--expected-terminal-sha256",required=True)
    p.add_argument("--times",nargs="+",type=float)
    a=p.parse_args()
    args=(a.prepared,a.accepted,a.terminal,a.expected_accepted_sha256,a.expected_terminal_sha256)
    if a.mode=="next":
        require(a.times is not None,"missing next times")
        payload,link=make_next(*args,a.times)
        a.output.mkdir(mode=0o700)
        (a.output/"next.json").write_bytes(payload)
        (a.output/"link.json").write_bytes(canonical(link)+b"\n")
    else:
        require(a.times is None,"verify takes times from linked data")
        link=verify_link(*args,bounded_file(a.output/"next.json",8192),strict(bounded_file(a.output/"link.json",8192)))
    print(json.dumps(link,sort_keys=True))

if __name__=="__main__":main()
