"""Real-WASI acceptance of bounded data streams and checkpoint-only iteration.

All bytes are synthetic, in a fresh private local directory and database.
No hosted endpoint, production history or existing installation is modified.
"""
import argparse
import array
import hashlib
import json
import os
from pathlib import Path
import platform
import struct
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"dispatch"))
from native_engine import Engine, PROFILE
from native_jobs import Jobs, digest
from native_stream import CONFIG, prepare, compile_plan, verify_inputs, publish_plan, open_journal, run, status, export_checkpoint

CODE="""import json,numpy as np
with open('/work/input-state.bin') as f:
    state=json.load(f)
assert state['rows']==LX_RECORD_START and state['chunks']==LX_CHUNK_INDEX
with open('/work/input-x.bin','rb') as f:
    x=np.frombuffer(f.read(),dtype='<u4').astype(np.int64)
with open('/work/input-weight.bin','rb') as f:
    w=np.frombuffer(f.read(),dtype='<u4').astype(np.int64)
assert x.size==w.size==LX_RECORD_COUNT
state['rows']+=int(x.size)
state['sum']+=int(x.sum())
state['weighted']+=int((x*w).sum())
state['chunks']+=1
lx_emit('state',json.dumps(state,sort_keys=True,separators=(',',':')).encode())
lx_emit('metrics',json.dumps({'chunk':LX_CHUNK_INDEX,'rows':int(x.size),'last':LX_IS_LAST},sort_keys=True,separators=(',',':')).encode())
print('chunk',LX_CHUNK_INDEX)
"""
ITER="""import json
with open('/work/input-state.bin') as f: s=json.load(f)
assert s['steps']==LX_RECORD_START
v=s['value']
for _ in range(LX_RECORD_COUNT):
    v=(v*1664525+1013904223)&0xffffffff
s={'steps':s['steps']+LX_RECORD_COUNT,'value':v}
lx_emit('state',json.dumps(s,sort_keys=True,separators=(',',':')).encode())
print('iteration chunk',LX_CHUNK_INDEX)
"""
def log(x):print(json.dumps(x,sort_keys=True,ensure_ascii=False),flush=True)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def uint32(values):
    a=array.array("I",values)
    assert a.itemsize==4
    if sys.byteorder!="little":a.byteswap()
    return a.tobytes()

class Counted(Engine):
    def __init__(self):super().__init__();self.starts=0
    def run(self,*a,**kw):self.starts+=1;return super().run(*a,**kw)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--state-dir",type=Path,required=True);a=p.parse_args()
    root=a.state_dir.resolve();root.mkdir(mode=0o700)
    engine=Counted();db=root/"jobs.db";jobs=Jobs(db,engine,create=True)
    try:
        log({"kind":"environment","scope":"local_native_stream_acceptance","host_platform":platform.platform(),
             "host_python":platform.python_version(),"logical_cpus":os.cpu_count(),**jobs.capabilities()})
        n=262144
        x=uint32(range(1,n+1));w=uint32((i%7+1 for i in range(n)))
        initial=canon({"rows":0,"sum":0,"weighted":0,"chunks":0})
        (root/"x.bin").write_bytes(x);(root/"weight.bin").write_bytes(w);(root/"seed.json").write_bytes(initial)
        config={"schema":CONFIG,"workflow_id":"aligned-array-reduction","total_records":n,"records_per_chunk":65536,
                "sources":[{"name":"x","path":"x.bin","record_bytes":4,"sha256":digest(x)},
                           {"name":"weight","path":"weight.bin","record_bytes":4,"sha256":digest(w)}],
                "initial_state":{"path":"seed.json","sha256":digest(initial)},"step_code":CODE,
                "state_max_bytes":1024,"extra_outputs":[{"name":"metrics","max_bytes":256}],
                "dependencies":[],"scratch_bytes":0,"fuel":30_000_000_000}
        stream=prepare(jobs,config,root);publish_plan(stream,root/"plan.json")
        assert prepare(jobs,config,root)==stream
        audit=verify_inputs(jobs,stream);assert audit["input_bytes"]==2*1024*1024 and audit["chunk_count"]==4
        log({"kind":"prepared","audit":audit,"source_sha256":[s["sha256"] for s in stream["sources"]],
             "chunk_bytes":[[c["bytes"] for c in s["chunks"]] for s in stream["sources"]],
             "plan_sha256":stream["plan_sha256"],"guest_starts":engine.starts})
        # Local synthetic input paths need not remain present after the
        # immutable snapshot has been registered; no user input is touched.
        (root/"x.bin").rename(root/"original-x.bin");(root/"weight.bin").rename(root/"original-weight.bin")
        journal_path=root/"stream.db"
        j=open_journal(journal_path,stream,create=True)
        try:
            paused=run(jobs,j,stream,2)
            assert paused["workflow"]["state"]=="paused" and paused["stream"]["completed_records"]==65536
            partial=export_checkpoint(jobs,j,stream,root/"partial.json")
            expected_partial={"rows":65536,"sum":sum(range(1,65537)),"weighted":sum((i+1)*(i%7+1) for i in range(65536)),"chunks":1}
            assert (root/"partial.json").read_bytes()==canon(expected_partial)
            assert engine.starts==1
            log({"kind":"paused","stream":paused["stream"],"checkpoint":partial,"expected":expected_partial,"guest_starts":engine.starts})
        finally:j.close()
    finally:jobs.close()
    jobs=Jobs(db,engine)
    try:
        j=open_journal(journal_path,stream)
        try:
            assert status(j,stream)["completed_chunks"]==1
            finished=run(jobs,j,stream,6)
            assert finished["stream"]["state"]=="completed" and engine.starts==4
            expected={"rows":n,"sum":sum(range(1,n+1)),"weighted":sum((i+1)*(i%7+1) for i in range(n)),"chunks":4}
            export_checkpoint(jobs,j,stream,root/"final.json")
            assert (root/"final.json").read_bytes()==canon(expected)
            export_checkpoint(jobs,j,stream,root/"last-metrics.json","metrics")
            assert json.loads((root/"last-metrics.json").read_text())=={"chunk":3,"rows":65536,"last":True}
            before=engine.starts
            assert run(jobs,j,stream,8)["workflow"]["action_count"]==0 and engine.starts==before
            results=[]
            for r in j.inspect()["stages"]:
                receipt=jobs.receipt(r["request_id"]);result=jobs.result(receipt["job_id"])
                assert result["state"]=="succeeded" and result["stop_observed"] is True
                results.append({"job_id":result["job_id"],"attempt_id":result["attempt_id"],
                                "manifest":result["execution_manifest"],"result":result["result"]})
            log({"kind":"stream_completed","stream":finished["stream"],"expected":expected,
                 "output_sha256":digest(canon(expected)),"guest_starts":engine.starts,"repeat_extra_starts":0,"results":results})
        finally:j.close()

        seed=canon({"steps":0,"value":1});(root/"iter-seed.json").write_bytes(seed)
        it={**config,"workflow_id":"checkpoint-only-iteration","total_records":200000,"records_per_chunk":100000,
            "sources":[],"initial_state":{"path":"iter-seed.json","sha256":digest(seed)},
            "step_code":ITER,"extra_outputs":[]}
        p=prepare(jobs,it,root);publish_plan(p,root/"iteration-plan.json")
        j=open_journal(root/"iteration.db",p,create=True)
        try:
            before=engine.starts
            r=run(jobs,j,p,4)
            assert r["stream"]["state"]=="completed" and engine.starts-before==2
            v=1
            for _ in range(200000):v=(v*1664525+1013904223)&0xffffffff
            expect={"steps":200000,"value":v}
            export_checkpoint(jobs,j,p,root/"iteration-final.json")
            assert (root/"iteration-final.json").read_bytes()==canon(expect)
            log({"kind":"iteration_completed","stream":r["stream"],"expected":expect,
                 "output_sha256":digest(canon(expect)),"guest_starts":engine.starts-before})
        finally:j.close()

        # Host-only proof that one input exceeding the original 16 MiB
        # per-object limit can be registered as distinct bounded chunks.
        # This 68-stage plan is not executed as a 17 MiB guest benchmark.
        large=root/"large.bin";h=hashlib.sha256()
        with large.open("xb") as f:
            for i in range(68):
                block=struct.pack("<I",i)*65536
                f.write(block);h.update(block)
        large_config={**config,"workflow_id":"large-input-preparation","total_records":68*65536,
                      "sources":[{"name":"x","path":"large.bin","record_bytes":4,"sha256":h.hexdigest()}],
                      "step_code":"import json,numpy as np\nwith open('/work/input-state.bin') as f: s=json.load(f)\nwith open('/work/input-x.bin','rb') as f: x=np.frombuffer(f.read(),dtype='<u4')\nassert s['rows']==LX_RECORD_START and len(x)==LX_RECORD_COUNT\ns['rows']+=len(x);s['sum']+=int(x.sum());s['chunks']+=1\nlx_emit('state',json.dumps(s,sort_keys=True).encode())",
                      "extra_outputs":[]}
        before=engine.starts
        large_plan=prepare(jobs,large_config,root);publish_plan(large_plan,root/"large-plan.json")
        large_audit=verify_inputs(jobs,large_plan)
        assert large_audit["input_bytes"]==17*1024*1024 and large_audit["chunk_count"]==68
        assert len({c["dataset_id"] for c in large_plan["sources"][0]["chunks"]})==68
        assert engine.starts==before
        log({"kind":"large_input_prepared_only","audit":large_audit,"sha256":h.hexdigest(),
             "distinct_chunks":68,"guest_starts":0,"executed":False})
        assert engine.starts==6
        assert jobs.db.execute("SELECT count(*) FROM jobs").fetchone()[0]==6
        log({"kind":"summary","executed_input_bytes":2*1024*1024,"executed_chunks":4,
             "iterative_steps":200000,"iterative_chunks":2,"prepared_only_bytes":17*1024*1024,
             "prepared_only_chunks":68,"real_guest_starts":6,"repeat_extra_starts":0,
             "cross_reopen_checkpoint_verified":True,"hosted_calls":0})
    finally:jobs.close()

if __name__=="__main__":main()
