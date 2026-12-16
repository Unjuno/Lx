"""Prepare a fixed code/data project and certify authenticated LX replies."""
import argparse
import base64
from io import BytesIO
from pathlib import Path
import re
import struct
import zlib
from zipfile import ZipFile, ZipInfo

ROOT=Path(__file__).resolve().parent
ENTRY="lx_lightgbm_table"
SOURCE_PINS={
  "tabular.py":"4e9154fb65eb5cbe9880f0520a562790f76c99963e4ba064a5647b05135b2ccf",
  "lx_lightgbm_table.py":"207ed10b351e521f67d48d320b034ded9f131f0acae169544340534e4e64e975",
}
RUNTIME_MEM=100663296
EFFECTIVE_CAP={"fit":130000000,"predict":100000000}
REQUEST=re.compile(r"[A-Za-z0-9_-]{1,80}",re.ASCII)


def read(path,cap):
    if not path.is_file() or path.is_symlink():
        raise ValueError("unsafe or missing input file")
    with path.open("rb") as f:
        b=f.read(cap+1)
    if not 0<len(b)<=cap:
        raise ValueError("invalid input size")
    return b


def source():
    from hashlib import sha256
    got={k:read(ROOT/k,16384) for k in SOURCE_PINS}
    if any(sha256(v).hexdigest()!=SOURCE_PINS[k] for k,v in got.items()):
        raise ValueError("reviewed source pin mismatch")
    parser={}
    exec(compile(got["tabular.py"],"tabular.py","exec"),parser)
    return got,parser

FILES,API=source()
need=API["need"];sha=API["hash_of"];load=API["load"];enc=API["encode"];is_sha=API["is_sha"]
SCHEMA=API["SCHEMA"];MAX_DATA=API["MAX_DATA"];MAX_MODEL=API["MAX_MODEL"];MAX_OUTPUT=API["MAX_OUTPUT"]


def prepare(data,request,build,models=None):
    need(type(request) is str and REQUEST.fullmatch(request) and is_sha(build),"bad request ID or runtime build")
    action,jobs=API["read_request"](data)
    tracked={**FILES,"workload.json":data}
    actual={} if models is None else models
    need(set(actual)==({x["id"] for x in jobs} if action=="predict" else set()),"saved model inventory mismatch")
    for job in jobs:
        if action=="predict":
            raw=actual[job["id"]]
            API["check_model"](raw,job["objective"],len(job["features"]),job["source"]["model_sha256"])
            tracked["model_"+job["id"]+".txt"]=raw
    buf=BytesIO()
    with ZipFile(buf,"w") as z:
        for n,b in sorted(tracked.items()):
            info=ZipInfo(n);info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,b)
    blob=buf.getvalue()
    need(len(blob)<=256*1024,"project exceeds normal LX project transport")
    digest=sha(blob)
    profile=dict(schema=SCHEMA,runtime_build=build,request_id=request,project_id=digest,
                 project_bytes=len(blob),input_sha256=sha(data),action=action,entry_module=ENTRY,
                 sources=SOURCE_PINS,input_models={k:sha(v) for k,v in actual.items()})
    upload=dict(base64=base64.b64encode(blob).decode("ascii"),expected_sha256=digest)
    submit=dict(project_id=digest,request_id=request,entry_module=ENTRY,argv=[])
    return blob,profile,upload,submit


def envelope(job,profile):
    need(type(job) is dict and type(job.get("job_id")) is str and API["LXID"].fullmatch(job["job_id"]),
         "bad authenticated job ID")
    need(job.get("request_id") in (None,profile["request_id"]),"request ID mismatch")
    m=job["execution_manifest"]
    need(m.get("schema")=="l1.execution/v1" and m.get("runtime")=="site-wasi-python"
         and m.get("runtime_build")==profile["runtime_build"] and is_sha(m.get("request_fingerprint")),
         "wrong runtime build or request fingerprint")
    q=m["project"]
    need(q.get("project_id")==profile["project_id"] and q.get("entry_module")==ENTRY and q.get("argv")==[]
         and all(q.get(k) in (None,[]) for k in ("dependency_id","dependency_ids","dataset","datasets"))
         and all(m.get(k) in (None,[]) for k in ("dataset","datasets")),"different project or an extra data/dependency mount")
    lim=m["limits"]
    need(lim.get("guest_linear_memory_bytes")==RUNTIME_MEM and lim.get("fuel")==650000000
         and lim.get("stdout_bytes")==4000 and lim.get("stderr_bytes")==2000,"normal LX manifest bounds differ")
    return m


def reservation(profile, submit):
    need(submit==dict(project_id=profile["project_id"],request_id=profile["request_id"],entry_module=ENTRY,argv=[]),
         "different local dispatch arguments")
    return {"schema":SCHEMA,"event":"reserved-single-dispatch","project_id":profile["project_id"],
            "request_id":profile["request_id"],"input_sha256":profile["input_sha256"],
            "runtime_build":profile["runtime_build"],"submit_arguments_sha256":sha(enc(submit))}


def binding(profile, reservation_record, accepted):
    submit=dict(project_id=profile["project_id"],request_id=profile["request_id"],entry_module=ENTRY,argv=[])
    need(reservation_record==reservation(profile,submit),"different or missing dispatch reservation")
    m=envelope(accepted,profile)
    need(accepted.get("state") in ("queued","running","succeeded","failed") and
         type(accepted.get("submitted_at")) is int and accepted["submitted_at"]>0,
         "no observed authenticated dispatch acknowledgment")
    return {"schema":SCHEMA,"event":"bound-to-acknowledged-job","project_id":profile["project_id"],
            "request_id":profile["request_id"],"input_sha256":profile["input_sha256"],
            "runtime_build":profile["runtime_build"],"job_id":accepted["job_id"],
            "submitted_at":accepted["submitted_at"],"request_fingerprint":m["request_fingerprint"],
            "reserved_sha256":sha(enc(reservation_record)),"accepted_reply_sha256":sha(enc(accepted))}


def extract_model(row,w):
    need(type(row.get("model_z85")) is str and 0<len(row["model_z85"])<MAX_OUTPUT
         and type(row.get("model_bytes")) is int and 0<row["model_bytes"]<=MAX_MODEL,"invalid transport bounds")
    z=zlib.decompressobj()
    raw=z.decompress(base64.b85decode(row["model_z85"].encode("ascii")),MAX_MODEL+1)
    need(len(raw)==row["model_bytes"] and z.eof and not z.unused_data and not z.unconsumed_tail,"invalid model transport")
    API["check_model"](raw,w["objective"],len(w["features"]),row["model_sha256"])
    return raw


def member(z,name,cap):
    i=z.getinfo(name)
    need(i.compress_type==0 and 0<i.file_size<=cap,"invalid stored project member")
    with z.open(i) as file:
        data=file.read(cap+1)
    need(len(data)==i.file_size,"stored project member readback differs")
    return data


def certify(blob,profile,accepted,last,reserved=None,bound=None):
    need(sha(blob)==profile["project_id"],"project digest mismatch")
    need(bound is not None and bound==binding(profile,reserved,accepted),"dispatch binding differs from the original acknowledgment")
    with ZipFile(BytesIO(blob)) as bundle:
        data=member(bundle,"workload.json",MAX_DATA)
        action,jobs=API["read_request"](data)
        mfiles={"model_"+j["id"]+".txt":j["id"] for j in jobs} if action=="predict" else {}
        inventory={*FILES,"workload.json",*mfiles}
        need(set(bundle.namelist())==inventory and len(bundle.namelist())==len(inventory),"zip inventory changed")
        models={key:member(bundle,n,MAX_MODEL) for n,key in mfiles.items()}
    rebuilt,prof,_,_=prepare(data,profile["request_id"],profile["runtime_build"],models)
    need((rebuilt,prof)==(blob,profile),"source or data provenance differs")
    m=envelope(accepted,profile)
    need(m==envelope(last,profile) and accepted["job_id"]==last["job_id"],"not the original job")
    att=last.get("attempt_id")
    need(type(att) is str and API["LXID"].fullmatch(att) and accepted.get("attempt_id") in (None,att),
         "not the original execution attempt")
    need(last.get("state")=="succeeded" and last.get("stop_observed") is True,"failed/unresolved result; do not replay")
    ordered=[last.get(k) for k in ("submitted_at","start_committed_at","finished_at")]
    need(all(type(v) is int and v>0 for v in ordered) and ordered==sorted(ordered)
         and ordered[0]==bound["submitted_at"],"dispatch/stop timestamps do not describe the original job")
    result=last["result"]
    need(result.get("exit_code")==0 and result.get("termination") is None and result.get("stderr")==""
         and type(result.get("fuel_used")) is int and 0<result["fuel_used"]<=EFFECTIVE_CAP[action],"guest failure or fuel mismatch")
    raw=result["stdout"].encode()
    need(0<len(raw)<=MAX_OUTPUT,"response exceeded bounded output")
    proto=load(raw)
    need(proto.keys()=={"schema","action","input_sha256","jobs"} and proto["schema"]==SCHEMA
         and proto["action"]==action and proto["input_sha256"]==profile["input_sha256"],"unexpected guest result/input")
    rows=proto["jobs"]
    need(type(rows) is list and len(rows)==len(jobs),"missing prediction job")
    artifacts,proof={},[]
    allfields={"id","objective","predictions","score_sha256","leaf_sha256","model_sha256","trees"}
    for j,q in zip(jobs,rows,strict=True):
        need(type(q) is dict and q.keys()==allfields|({"model_z85","model_bytes"} if action=="fit" else {"source"})
             and q["id"]==j["id"] and q["objective"]==j["objective"],"mismatched result schema")
        scores=q["predictions"]
        need(type(scores) is list and len(scores)==len(j["predict"]) and all(type(p) in (int,float) and -1e12<=p<=1e12 for p in scores)
             and (j["objective"]!="binary" or all(0<=p<=1 for p in scores)),"invalid numerical result")
        need(type(q["trees"]) is int and 1<=q["trees"]<=8 and is_sha(q["leaf_sha256"]) and is_sha(q["model_sha256"])
             and sha(b"".join(struct.pack(">d",v) for v in scores))==q["score_sha256"],"invalid output provenance")
        src=dict(fit_job_id=last["job_id"],fit_project_id=profile["project_id"],
                 fit_request_fingerprint=m["request_fingerprint"],model_sha256=q["model_sha256"])
        if action=="fit":
            artifacts["model_"+j["id"]+".txt"]=extract_model(q,j)
        else:
            need(q["source"]==j["source"] and q["model_sha256"]==j["source"]["model_sha256"],"prediction is from a different model")
            src=q["source"]
        proof.append({k:q[k] for k in allfields}|{"features":j["features"],"source":src})
    cert=dict(schema=SCHEMA,action=action,runtime_build=profile["runtime_build"],input_sha256=profile["input_sha256"],
              project_id=profile["project_id"],request_id=profile["request_id"],job_id=last["job_id"],attempt_id=att,
              request_fingerprint=m["request_fingerprint"],stdout_sha256=sha(raw),fuel_used=result["fuel_used"],
              dispatch_binding_sha256=sha(enc(bound)),jobs=proof)
    return cert,artifacts


def write_once(path,data):
    from os import O_CREAT,O_EXCL,O_WRONLY,fdopen,fsync,open as open_fd
    with fdopen(open_fd(path,O_WRONLY|O_CREAT|O_EXCL,0o600),"wb") as f:
        f.write(data);f.flush();fsync(f.fileno())


def save(directory,items):
    directory.mkdir(mode=0o700)
    for n,data in items.items(): write_once(directory/n,data)


def load_fit(folder):
    raw=read(folder/"certificate.json",32768)
    seal=load(read(folder/"certificate-binding.json",16384))
    data=load(raw)
    need(data.get("action")=="fit" and data.get("schema")==SCHEMA and
         seal=={"schema":SCHEMA,"certificate_sha256":sha(raw),
                "dispatch_binding_sha256":data.get("dispatch_binding_sha256"),
                "saved_models":{j["id"]:j["model_sha256"] for j in data["jobs"]}},
         "fit certificate was not saved intact")
    return data


def project_models(jobs,cert,folder,build):
    need(cert.get("action")=="fit" and cert.get("runtime_build")==build,"saved fit runtime mismatch")
    items={k["id"]:k for k in cert["jobs"]}
    models={}
    for j in jobs:
        need(j["id"] in items,"saved model job ID not in fit certificate")
        old=items[j["id"]]
        need((old["objective"],old["features"],old["source"])==(j["objective"],j["features"],j["source"]),
             "saved model schema or provenance changed")
        raw=read(folder/("model_"+j["id"]+".txt"),MAX_MODEL)
        API["check_model"](raw,j["objective"],len(j["features"]),j["source"]["model_sha256"])
        models[j["id"]]=raw
    return models


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="operation",required=True)
    x=sub.add_parser("prepare");x.add_argument("workload",type=Path);x.add_argument("directory",type=Path)
    x.add_argument("--request-id",required=True);x.add_argument("--runtime-build",required=True);x.add_argument("--from-fit",type=Path)
    y=sub.add_parser("certify");y.add_argument("prepared",type=Path);y.add_argument("accepted",type=Path);y.add_argument("result",type=Path);y.add_argument("certificate",type=Path)
    q=sub.add_parser("reload-request");q.add_argument("fit_workload",metavar="FIT_WORKLOAD",type=Path);q.add_argument("fit_certificate",metavar="FIT_CERTIFICATE",type=Path)
    z=sub.add_parser("reserve");z.add_argument("prepared",type=Path)
    z=sub.add_parser("bind");z.add_argument("prepared",type=Path);z.add_argument("accepted",type=Path)
    a=p.parse_args()
    if a.operation in ("reserve","bind"):
        profile=load(read(a.prepared/"manifest.json",16384))
        if a.operation=="reserve":
            result=reservation(profile,load(read(a.prepared/"project-run.args.json",4096)))
            output=a.prepared/"dispatch-reserved.json"
        else:
            result=binding(profile,load(read(a.prepared/"dispatch-reserved.json",8192)),load(read(a.accepted,65536)))
            output=a.prepared/"dispatch-bound.json"
        write_once(output,enc(result)+b"\n")
        print(enc(result).decode("ascii"))
    elif a.operation=="reload-request":
        data=read(a.fit_workload,MAX_DATA)
        mode,jobs=API["read_request"](data)
        cert=load_fit(a.fit_certificate)
        need(mode==cert["action"]=="fit" and sha(data)==cert["input_sha256"],"fit certificate/workload mismatch")
        original=load(data)
        src={k["id"]:k["source"] for k in cert["jobs"]}
        out=[{k:j[k] for k in ("id","objective","features","predict")}|{"source":src[j["id"]]} for j in original["jobs"]]
        print(enc(dict(schema=SCHEMA,action="predict",jobs=out)).decode("ascii"))
    elif a.operation=="prepare":
        data=read(a.workload,MAX_DATA);mode,jobs=API["read_request"](data);models={}
        need((mode=="predict")==bool(a.from_fit),"predict must refer to certified local fit outputs")
        if a.from_fit:
            cert=load_fit(a.from_fit)
            models=project_models(jobs,cert,a.from_fit,a.runtime_build)
        b,k,u,r=prepare(data,a.request_id,a.runtime_build,models)
        save(a.directory,{"project.zip":b,"manifest.json":enc(k)+b"\n","dataset-put.args.json":enc(u)+b"\n",
                          "project-run.args.json":enc(r)+b"\n"})
        print(enc(k).decode("ascii"))
    else:
        cert,artifacts=certify(read(a.prepared/"project.zip",262144),load(read(a.prepared/"manifest.json",16384)),
                               load(read(a.accepted,65536)),load(read(a.result,65536)),
                               load(read(a.prepared/"dispatch-reserved.json",8192)),
                               load(read(a.prepared/"dispatch-bound.json",8192)))
        raw=enc(cert)+b"\n"
        seal={"schema":SCHEMA,"certificate_sha256":sha(raw),"dispatch_binding_sha256":cert["dispatch_binding_sha256"],
              "saved_models":{j["id"]:j["model_sha256"] for j in cert["jobs"]}}
        save(a.certificate,{"certificate.json":raw,"certificate-binding.json":enc(seal)+b"\n",**artifacts})
        print(enc(cert).decode("ascii"))


if __name__=="__main__": main()
