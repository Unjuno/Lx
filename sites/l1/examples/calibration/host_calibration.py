import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

LIMIT=262144
MAXSOURCE=16384
FIXTURE = Path(__file__).resolve().parent
TRAIN_BYTES=(FIXTURE/"measurements.csv").read_bytes()
BLIND_BYTES=(FIXTURE/"blind.csv").read_bytes()
SOURCE_CODE=(FIXTURE/"calibration.py").read_text(encoding="utf-8")
WORKER_BOOT="import base64, contextlib, io, json, os, sys\nfrom hashlib import sha256\ndef check(condition, detail):\n    if not condition:\n        raise ValueError(detail)\nenvelope=json.loads(sys.stdin.buffer.read())\nsource=envelope[\"source\"]\nreads=[]\ninputs=envelope[\"mounted\"]\noutputs=envelope[\"outputs\"]\nnames={3+i:name for i,name in enumerate(outputs)}\nused={name:bytearray() for name in outputs}\ndef open_mount(path,mode=\"rb\"):\n    check(mode==\"rb\" and path in inputs,\"unexpected host-mock mount access\")\n    reads.append(path)\n    return io.BytesIO(base64.b64decode(inputs[path],validate=True))\ndef sink(fd,data):\n    check(fd in names and type(data) is bytes,\"invalid host-mock output\")\n    name=names[fd]\n    check(len(used[name])+len(data)<=outputs[name],\"host-mock output bound\")\n    used[name].extend(data)\n    return len(data)\nos.environ[\"L1_OUTPUT_FDS\"]=json.dumps({name:fd for fd,name in names.items()})\nos.write=sink\nstream=io.StringIO()\nwith contextlib.redirect_stdout(stream):\n    exec(compile(source,\"<fixed-fixture>\",\"exec\"),{\"open\":open_mount,\"__name__\":\"__main__\"})\ncheck(all(used.values()),\"host-mock output incomplete\")\nprint(json.dumps({\"pid\":os.getpid(),\"reads\":reads,\"source_sha256\":sha256(source.encode()).hexdigest(),\n                  \"stdout\":stream.getvalue(),\n                  \"outputs\":{name:base64.b64encode(raw).decode() for name,raw in used.items()}},\n                 sort_keys=True,separators=(\",\",\":\")))\n"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def b64(value):
    return base64.b64encode(value).decode()


def registration(raw, store):
    oid = sha(raw)
    if oid in store:
        need(store[oid]==raw,"conflicting storage")
    else:
        store[oid]=raw
    return oid


def with_name(name,dataset_id,data):
    return {"name":name,"dataset_id":dataset_id,"offset":0,"length":len(data),"sha256":sha(data)}


def resolve_inputs(entries, store):
    need(0<len(entries)<=4,"invalid input count")
    mounted={}
    for item in entries:
        name, oid, off, length = (item[k] for k in ("name","dataset_id","offset","length"))
        need(name not in mounted and oid in store and type(off) is int and type(length) is int
             and 0<length<=LIMIT and 0<=off<=len(store[oid])-length, "missing or out-of-bounds input")
        key="/work/input-"+name+".bin"
        need(key not in mounted,"duplicate name")
        whole=store[oid]
        part=whole[off:off+length]
        need(sha(whole)==oid and sha(part)==item["sha256"], "input integrity mismatch")
        mounted[key]=b64(part)
    return mounted


def run_step(stage_name, src, refs, outputs, store, launch_log):
    need(len(src.encode())<=MAXSOURCE, "code too large")
    mounted=resolve_inputs(refs,store)
    envelope={"source":src,"mounted":mounted,"outputs":outputs}
    launch_log.append(stage_name)
    result=subprocess.run([sys.executable,"-IB","-c",WORKER_BOOT],
                          input=json.dumps(envelope).encode(),capture_output=True,check=True)
    need(result.stderr==b"","host-mock child stderr")
    result=json.loads(result.stdout)
    need(result["source_sha256"]==sha(src.encode())
         and result["reads"]==list(mounted) and set(result["outputs"])==set(outputs),
         "host-mock identity or mount mismatch")
    stored={}
    for name, content in result["outputs"].items():
        raw=base64.b64decode(content,validate=True)
        need(0<len(raw)<=outputs[name],"missing/oversize output")
        stored[name]=with_name(name,registration(raw,store),raw)
    return result, stored


def verify():
    # Shared content-addressed test snapshot; each source runs in a fresh subprocess.
    store, launched = {}, []
    t, b = registration(TRAIN_BYTES,store), registration(BLIND_BYTES,store)
    first_src=SOURCE_CODE+"\nfit()\n"
    second_src=SOURCE_CODE+"\npredict()\n"
    fit_outputs={"moments":88,"fit":512}
    need(syntax_ok(first_src) and syntax_ok(second_src),"syntax")
    first, saved=run_step("fit",first_src,[with_name("measurements",t,TRAIN_BYTES)],
                          fit_outputs,store,launched)
    first_stdout=json.loads(first["stdout"])
    need(first_stdout.get("samples")==12 and first_stdout.get("task")=="fit"
         and first_stdout.get("fit_sha256")==saved["fit"]["sha256"]
         and first_stdout.get("moments_sha256")==saved["moments"]["sha256"],
         "initial artifact/readback does not match")
    before=tuple(store.keys())
    good_refs=[saved["moments"],saved["fit"],with_name("blind",b,BLIND_BYTES)]
    negatives=[
      [{**saved["moments"],"sha256":"0"*64},*good_refs[1:]],
      [saved["moments"],{**saved["fit"],"offset":1},good_refs[-1]],
      [saved["moments"],saved["fit"],{**good_refs[-1],"dataset_id":"0"*64}],
      [saved["moments"],saved["moments"],good_refs[-1]],
    ]
    for draft in negatives:
        try: resolve_inputs(draft,store)
        except ValueError: continue
        raise ValueError("damaged reference unexpectedly accepted")
    need(launched==["fit"] and tuple(store.keys())==before,"read-only negative caused side effects")
    second, final=run_step("predict",second_src,good_refs,{"validation":2048},store,launched)
    second_stdout=json.loads(second["stdout"])
    need(second_stdout.get("task")=="predict" and second_stdout.get("outside_prediction95")==1
         and second_stdout.get("validation_sha256")==final["validation"]["sha256"],
         "final output missing")
    need(first["pid"]!=second["pid"] and launched==["fit","predict"]
         and all(sha(store[ref["dataset_id"]])==ref["sha256"] for ref in saved.values()),
         "wrong process or mutated first artifact")
    report=store[final["validation"]["dataset_id"]]
    fit_doc=store[saved["fit"]["dataset_id"]]
    evidence={
       "scope":"host_two_subprocesses_fake_named_io","hosted":False,
       "storage_model":"synthetic_content_addressed_memory","fit_starts":launched.count("fit"),
       "prediction_starts":launched.count("predict"),"bad_refs_refused_before_start":len(negatives),
       "fit_mounts":first["reads"],"prediction_mounts":second["reads"],"distinct_processes":True,
       "measurements_sha256":t,"blind_sha256":b,"fit_source_sha256":first["source_sha256"],
       "prediction_source_sha256":second["source_sha256"],"first_outputs":[saved[name] for name in ("moments","fit")],
       "final_output":final["validation"],"fit":json.loads(fit_doc),"report":json.loads(report),
    }
    return evidence


def syntax_ok(code):
    compile(code,"<source-check>","exec")
    return True


if __name__=="__main__":
    print(json.dumps(verify(),sort_keys=True,separators=(",",":")))
