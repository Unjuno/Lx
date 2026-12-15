"""Fixed synthetic acceptance of local native job/workflow integration.

No Site credentials, HTTP, remote execution, arbitrary user data or deployment.
Creates a new local directory and two SQLite ledgers.
"""
import argparse
import base64
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"dispatch"))
from native_engine import Engine,PROFILE
from native_jobs import Jobs,digest
from native_workflow_step import advance
from workflow_journal import Journal

class Counted(Engine):
    def __init__(self):super().__init__();self.starts=0
    def run(self,*args,**kwargs):self.starts+=1;return super().run(*args,**kwargs)

def log(x):print(json.dumps(x,ensure_ascii=False,sort_keys=True),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--state-dir",type=Path,required=True);a=p.parse_args()
    root=a.state_dir;root.mkdir()
    e=Counted();db=root/"jobs.db";j=Jobs(db,e,create=True)
    cap=j.capabilities();log({"kind":"environment",**cap})
    def ref(name,raw):
        m=j.put(raw);return {"name":name,"dataset_id":m["dataset_id"],"offset":0,"length":len(raw),"sha256":digest(raw)}
    x=ref("x",b"[1,2,3,4,5,6]");y=ref("y",b"[3,5,7,9,11,13]")
    spec={"workflow_id":"native-science-acceptance","origin":j.origin,"runtime_build":j.pinned_build,"execution_profile":PROFILE,
          "steps":[
            {"id":"fit","code":"import json,io,numpy as np,statsmodels.api as sm\nwith open('/work/input-x.bin') as f: x=np.array(json.load(f),dtype=float)\nwith open('/work/input-y.bin') as f: y=np.array(json.load(f),dtype=float)\nr=sm.OLS(y,sm.add_constant(x)).fit()\nassert np.allclose(r.params,[1,2]) and abs(r.rsquared-1)<1e-12\nb=io.BytesIO();np.save(b,r.params,allow_pickle=False)\nlx_emit('coeffs',b.getvalue());lx_emit('metrics',json.dumps({'nobs':int(r.nobs),'r2':r.rsquared}).encode())\nprint('OLS ok')",
             "datasets":[x,y],"outputs":[{"name":"coeffs","max_bytes":8192},{"name":"metrics","max_bytes":8192}]},
            {"id":"predict","needs":["fit"],"datasets":[{"name":"coeffs","from_step":"fit","output":"coeffs"},{"name":"metrics","from_step":"fit","output":"metrics"}],
             "code":"import json,io,numpy as np\nfrom scipy import stats\nfrom scipy.interpolate import CubicSpline\nwith open('/work/input-coeffs.bin','rb') as f: coef=np.load(io.BytesIO(f.read()),allow_pickle=False)\nwith open('/work/input-metrics.bin') as f: m=json.load(f)\nassert np.allclose(coef,[1,2]) and m['nobs']==6 and abs(stats.norm.cdf(0)-.5)<1e-14\nz=CubicSpline([0,1,2,3],[0,1,4,9])([.5,2.5]);assert np.allclose(z,[.25,6.25])\nb=io.BytesIO();np.save(b,np.array([[0.,0.],[0.,1.],[10.,10.],[10.,11.]])+coef[0],allow_pickle=False)\nlx_emit('points',b.getvalue())\nprint('SciPy ok')",
             "outputs":[{"name":"points","max_bytes":8192}]},
            {"id":"cluster","needs":["predict"],"datasets":[{"name":"points","from_step":"predict","output":"points"}],
             "code":"import io,numpy as np\nfrom sklearn.cluster import KMeans\nwith open('/work/input-points.bin','rb') as f: x=np.load(io.BytesIO(f.read()),allow_pickle=False)\nm=KMeans(n_clusters=2,init=np.array([[1.,1.],[11.,11.]]),n_init=1,random_state=4).fit(x)\nassert np.allclose(m.cluster_centers_,[[1,1.5],[11,11.5]])\nprint('KMeans ok')"}]}
    (root/"workflow.json").write_text(json.dumps(spec,indent=2)+"\n")
    journal_db=root/"workflow.db"
    receipts=[]
    for i in range(6):
        w=Journal(journal_db,spec)
        before=e.starts
        out=advance(j,w);w.close()
        expected="submitted" if i%2==0 else "completed"
        log({"kind":"workflow_step","step":i+1,"guest_starts":e.starts-before,**out})
        assert out["state"]==expected,out
        assert e.starts-before==(i%2)
        if "result" in out:receipts.append(out["receipt"])
        # Reopen the actual database between each action, while retaining the
        # same trusted engine process (warm compiler; no guest is reused).
        j.close();j=Jobs(db,e)
    w=Journal(journal_db,spec)
    assert all(r["state"]=="completed" for r in w.inspect()["stages"])
    assert advance(j,w)["state"]=="idle_or_blocked";w.close()
    assert e.starts==3

    n=0
    def execute(name,code,inputs=None,expected="succeeded",legacy=None):
        nonlocal n
        n+=1;before=e.starts
        args={"execution_profile":PROFILE,"origin":j.origin,"runtime_build":j.pinned_build,
              "request_id":"native-case-"+str(n),"code":code,"inputs":inputs or {},**(legacy or {})}
        q=j.submit(args);assert q["state"]=="queued";assert j.submit(args)==q
        r=j.continue_job(q["job_id"])
        log({"kind":"case","name":name,"guest_starts":e.starts-before,**r})
        assert r["state"]==expected and r["stop_observed"] is True,r
        assert e.starts-before==1
        assert j.result(q["job_id"])==r
        assert j.continue_job(q["job_id"])==r
        assert e.starts-before==1
        return r

    names=["a","b","c","d"];specs=[{"name":name,"max_bytes":262144} for name in names]
    big=execute("four-outputs","for i,n in enumerate(['a','b','c','d']): lx_emit(n,bytes([i+1])*262144)\nprint('1 MiB')",{"outputs":specs})
    before=e.starts
    for i,m in enumerate(big["result"]["binary_outputs"]):
        chunks=[]
        for offset in range(0,m["bytes"],8192):
            q=j.read_output(big["job_id"],offset,min(8192,m["bytes"]-offset),m["name"])
            data=base64.b64decode(q["base64"],validate=True);assert digest(data)==q["chunk_sha256"];chunks.append(data)
        data=b"".join(chunks);assert data==bytes([i+1])*262144 and digest(data)==m["sha256"]
    assert e.starts==before
    log({"kind":"full_readback","bytes":1048576,"chunks":128,"pass":True,"guest_starts":0})
    refs=[{"name":m["name"],"dataset_id":m["dataset_id"],"offset":0,"length":m["bytes"],"sha256":m["sha256"]} for m in big["result"]["binary_outputs"]]
    use=execute("four-inputs","import numpy as np\ns=0\nfor i,n in enumerate(['a','b','c','d']):\n with open('/work/input-'+n+'.bin','rb') as f: v=np.frombuffer(f.read(),dtype=np.uint8)\n assert len(v)==262144 and np.all(v==i+1);s+=int(v.sum())\nassert s==2621440\nprint(s)",{"datasets":refs})
    assert use["result"]["stdout"]=="2621440\n"
    read=execute("read-only-input-and-root","from pathlib import Path\np=Path('/work/input-x.bin')\nassert p.read_bytes()==b'[1,2,3,4,5,6]'\nfor path in (p,Path('/lx-output-test')):\n try: path.write_text('no')\n except OSError: pass\n else: raise AssertionError('unexpected write')\nassert p.read_bytes()==b'[1,2,3,4,5,6]'\nprint('read only')",{"datasets":[x]})
    assert read["result"]["stdout"]=="read only\n"
    isolate=execute("no-next-job-input","from pathlib import Path\nassert not Path('/work/input-x.bin').exists()\nprint('isolated')")
    assert isolate["result"]["stdout"]=="isolated\n"
    legacy=execute("legacy-binary-data","with open('/work/dataset.bin','rb') as f: data=f.read()\nlx_emit('artifact',data)\nprint('legacy')",{"artifact":"binary"},legacy={"dataset_id":x["dataset_id"],"offset":0,"length":x["length"]})
    assert base64.b64decode(j.read_output(legacy["job_id"],0,x["length"])["base64"])==b"[1,2,3,4,5,6]"
    missing=execute("missing-output","print('missing')",{"outputs":[{"name":"x","max_bytes":8}]},"failed")
    assert "binary_outputs" not in missing["result"]
    overflow=execute("caught-output-overflow","try: lx_emit('x',b'12345')\nexcept ValueError: pass",{"outputs":[{"name":"x","max_bytes":4}]},"failed")
    assert "binary_outputs" not in overflow["result"]
    noisy=execute("log-limit","print('x'*5000)",{},"failed")
    assert noisy["result"]["stdout_truncated"] is True
    fuel=execute("fuel-limit","while True: pass",{"fuel":400_000_000},"failed")
    assert fuel["result"]["termination"]=="out of fuel"
    mem=execute("memory-limit","x=bytearray(513*1024*1024)",{},"failed")
    assert mem["result"]["exit_code"]!=0 or mem["result"]["termination"] is not None
    before=e.starts
    invalid={"execution_profile":PROFILE,"origin":j.origin,"runtime_build":j.pinned_build,"request_id":"bad-hash","code":"print(1)",
             "inputs":{"datasets":[{**x,"sha256":"0"*64}]}}
    assert j.call("native_submit",invalid)["code"]=="dataset_range_mismatch"
    assert e.starts==before
    original=j.result(big["job_id"]);j.close()
    # Read back from a fresh store without constructing the WASI engine.
    j=Jobs(db)
    assert j.result(big["job_id"])==original
    assert j.receipt(receipts[0]["request_id"])==receipts[0]
    assert e.starts==before
    log({"kind":"summary","workflow_stages":3,"direct_cases":n,"failures":0,
         "guest_starts":e.starts,"full_output_bytes":1048576,"readback_extra_starts":0,
         "invalid_digest_guest_starts":0,"reopened_database":True})
    j.close()

if __name__=="__main__":main()
