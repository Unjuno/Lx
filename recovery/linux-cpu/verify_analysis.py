"""Fixed reviewed-local ML analysis acceptance: SHAP, UMAP, HDBSCAN."""
import argparse
import json
from pathlib import Path
import sys
import platform
import os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"dispatch"))
from linux_cpu_analysis import AnalysisLedger
from linux_cpu import Ledger,PROFILE,digest

PRE="""import os
os.environ['NUMBA_CACHE_DIR']='/tmp/numba-cache'
os.environ['NUMBA_NUM_THREADS']='1'
import numpy as np,json
"""
CASES=[
("shap-tree",PRE+"""import shap
from sklearn.ensemble import RandomForestRegressor
rng=np.random.default_rng(7)
X=rng.normal(size=(128,3));y=4*X[:,0]+.2*X[:,1]
m=RandomForestRegressor(n_estimators=24,max_depth=5,random_state=7,n_jobs=1).fit(X,y)
e=shap.TreeExplainer(m);v=e.shap_values(X[:16]);p=m.predict(X[:16])
error=float(np.max(np.abs(v.sum(axis=1)+float(np.asarray(e.expected_value).item())-p)))
importance=np.abs(v).mean(axis=0)
assert v.shape==(16,3) and np.isfinite(v).all() and error<1e-8 and int(importance.argmax())==0
metrics={'shape':list(v.shape),'max_additivity_error':error,'top_feature':int(importance.argmax()),'mean_abs_shap':importance.tolist()}
"""),
("hdbscan",PRE+"""import hdbscan
from sklearn.metrics import adjusted_rand_score
rng=np.random.default_rng(8)
truth=np.repeat(np.arange(3),32)
X=np.repeat(np.array([[-5.,0.],[5.,0.],[0.,7.]]),32,axis=0)+rng.normal(0,.2,(96,2))
m=hdbscan.HDBSCAN(min_cluster_size=10,min_samples=4,core_dist_n_jobs=1).fit(X)
ari=float(adjusted_rand_score(truth,m.labels_));n=len(set(m.labels_)-{-1})
assert n==3 and ari>.95 and np.isfinite(m.probabilities_).all()
metrics={'clusters':n,'ari':ari,'noise':int((m.labels_==-1).sum())}
"""),
("umap-hdbscan",PRE+"""import umap,hdbscan
from sklearn.manifold import trustworthiness
from sklearn.metrics import adjusted_rand_score
rng=np.random.default_rng(11)
truth=np.repeat(np.arange(3),32)
centers=np.array([[-7.,0.,0.,0.,0.,0.],[7.,0.,0.,0.,0.,0.],[0.,9.,0.,0.,0.,0.]])
X=np.repeat(centers,32,axis=0)+rng.normal(0,.18,(96,6))
z=umap.UMAP(n_neighbors=10,n_components=2,n_epochs=80,min_dist=.05,random_state=11,n_jobs=1,init='random').fit_transform(X)
tw=float(trustworthiness(X,z,n_neighbors=5))
m=hdbscan.HDBSCAN(min_cluster_size=10,min_samples=4,core_dist_n_jobs=1).fit(z)
ari=float(adjusted_rand_score(truth,m.labels_));n=len(set(m.labels_)-{-1})
assert z.shape==(96,2) and np.isfinite(z).all() and tw>.90 and n==3 and ari>.95
metrics={'embedding_shape':list(z.shape),'trustworthiness':tw,'clusters':n,'ari':ari}
""")
]
EMIT="\nlx_emit('metrics',json.dumps(metrics,sort_keys=True,separators=(',',':'),allow_nan=False).encode())\nprint('ok')\n"

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--home",type=Path,required=True);p.add_argument("--state-dir",type=Path,required=True);a=p.parse_args()
    root=a.state_dir.resolve();root.mkdir(mode=0o700);db=root/"jobs.db";j=AnalysisLedger(a.home,db,create=True)
    def log(x):print(json.dumps(x,sort_keys=True,ensure_ascii=False),flush=True)
    log({"kind":"environment","runtime_build":j.build,"origin":j.origin,"capabilities":j.details,
         "host_python":platform.python_version(),"logical_cpus":os.cpu_count(),"scope":"reviewed_local_synthetic_analysis"})
    failures=0
    try:
        for name,code in CASES:
            src=root/(name+".py");src.write_text(code+EMIT)
            req={"execution_profile":PROFILE,"origin":j.origin,"runtime_build":j.build,"request_id":name,
                 "source":src.name,"source_sha256":digest(src.read_bytes()),"inputs":[],
                 "outputs":[{"name":"metrics","max_bytes":4096}]}
            r=j.run(req,root);ok=r["state"]=="succeeded" and r["stop_observed"] is True;m=None
            if ok:
                out=root/(name+".json");meta=j.export(r["job_id"],"metrics",out);m=json.loads(out.read_text())
                assert digest(out.read_bytes())==meta["sha256"]
                if name=="shap-tree":assert m["shape"]==[16,3] and m["max_additivity_error"]<1e-8 and m["top_feature"]==0
                elif name=="hdbscan":assert m["clusters"]==3 and m["ari"]>.95
                else:assert m["embedding_shape"]==[96,2] and m["trustworthiness"]>.90 and m["clusters"]==3 and m["ari"]>.95
            assert j.run(req,root)==r
            log({"kind":"case","name":name,"pass":ok,"metrics":m,"result":r})
            failures+=not ok
            if r["state"]=="running":break
        n=j.db.execute("SELECT count(*) FROM jobs").fetchone()[0]
    finally:j.close()
    reader=Ledger(None,db,read_only=True)
    try:assert reader.db.execute("SELECT count(*) FROM jobs").fetchone()[0]==n
    finally:reader.close()
    log({"kind":"summary","cases":len(CASES),"recorded_jobs":n,"failures":failures,"repeat_extra_jobs":0,"hosted_calls":0})
    return 0 if failures==0 and n==len(CASES) else 1
if __name__=="__main__":raise SystemExit(main())
