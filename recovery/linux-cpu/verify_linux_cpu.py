"""Fixed synthetic scientific behavior checks for the new Linux CPU profile."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"dispatch"))
from linux_cpu import Ledger,PROFILE,digest

CASES=[
("numpy-scipy-pandas","import numpy as np, scipy.linalg as l, pandas as pd\nassert np.allclose(l.solve([[3.,1.],[1.,2.]],[9.,8.]),[2,3])\nassert pd.DataFrame({'k':['a','a','b'],'v':[1,2,4]}).groupby('k').v.sum().to_dict()=={'a':3,'b':4}"),
("cvxpy-osqp","import cvxpy as c,numpy as np\nx=c.Variable(2);p=c.Problem(c.Minimize(c.sum_squares(x-np.array([1.,2.]))),[x>=0]);p.solve(solver=c.OSQP,eps_abs=1e-8,eps_rel=1e-8)\nassert p.status=='optimal' and np.allclose(x.value,[1,2],atol=1e-6)"),
("highs","from scipy.optimize import linprog\nimport highspy\nh=highspy.Highs();h.setOptionValue('output_flag',False);h.addVar(0,10);h.changeColCost(0,1);h.addRow(2,highspy.kHighsInf,1,[0],[1.]);h.run()\nassert abs(h.getSolution().col_value[0]-2)<1e-9\nr=linprog([1,2],A_ub=[[-1,-1]],b_ub=[-3],bounds=(0,None),method='highs');assert r.success and abs(r.fun-3)<1e-9"),
("wavelets","import numpy as np,pywt\nx=np.arange(16,dtype=float);c=pywt.wavedec(x,'db2',mode='periodization');assert np.allclose(pywt.waverec(c,'db2',mode='periodization'),x,atol=1e-10)"),
("hdf5","import numpy as np,h5py,os\np='/tmp/sample.h5'\nwith h5py.File(p,'w') as f: f.create_dataset('x',data=np.arange(12).reshape(3,4),compression='gzip')\nwith h5py.File(p,'r') as f: assert f['x'].shape==(3,4) and int(f['x'][:].sum())==66\nos.unlink(p)"),
("jax","import jax,jax.numpy as jnp\nassert jax.default_backend()=='cpu'\nf=jax.jit(jax.grad(lambda x:jnp.sum(x*x)));assert bool(jnp.allclose(f(jnp.array([1.,2.])),jnp.array([2.,4.])))"),
("torch","import torch\ntorch.set_num_threads(1);torch.manual_seed(7);assert torch.version.cuda is None\nx=torch.tensor([[1.,2.],[3.,4.]],requires_grad=True);(x.square().sum()).backward();assert torch.allclose(x.grad,2*x.detach())"),
("arrow-polars-duckdb","import pyarrow as pa,pyarrow.parquet as pq,polars as pl,duckdb\nx=pa.table({'k':['a','a','b'],'v':[1,2,4]});b=pa.BufferOutputStream();pq.write_table(x,b);t=pq.read_table(pa.BufferReader(b.getvalue()));assert t.equals(x)\np=pl.from_arrow(t).group_by('k').agg(pl.col('v').sum()).sort('k');assert p['v'].to_list()==[3,4]\nc=duckdb.connect();c.execute('SET threads=1');c.register('t',t);assert c.execute('select k,sum(v) from t group by k order by k').fetchall()==[('a',3),('b',4)];c.close()"),
("scikit-image","import numpy as np\nfrom skimage.measure import label,regionprops\nx=np.zeros((8,8),dtype=np.uint8);x[1:3,1:3]=1;x[5:7,5:7]=1\nassert sorted(p.area for p in regionprops(label(x)))==[4,4]"),
("sklearn","import numpy as np\nfrom sklearn.cluster import KMeans\nx=np.array([[0.,0.],[0.,1.],[10.,10.],[10.,11.]])\nr=KMeans(n_clusters=2,init=np.array([[0.,0.],[10.,10.]]),n_init=1,random_state=3).fit(x);assert np.allclose(r.cluster_centers_,[[0,.5],[10,10.5]])"),
("sympy","import sympy as s\nx=s.Symbol('x');assert s.integrate(x*x,(x,0,1))==s.Rational(1,3)"),
("optuna","import optuna\noptuna.logging.set_verbosity(optuna.logging.ERROR)\ns=optuna.create_study(sampler=optuna.samplers.GridSampler({'x':[0,1,2,3]},seed=4));s.optimize(lambda t:(t.suggest_int('x',0,3)-2)**2,n_trials=4);assert s.best_value==0 and s.best_params=={'x':2}"),
("xgboost","import numpy as np,xgboost as x\nX=np.array([[0.],[1.],[2.],[3.]]);y=np.array([0.,0.,1.,1.]);d=x.DMatrix(X,label=y);m=x.train({'max_depth':2,'eta':1,'nthread':1,'objective':'reg:squarederror','min_child_weight':0},d,5);p=m.predict(d);assert np.isfinite(p).all() and p[0]<p[-1]"),
("lightgbm","import numpy as np,lightgbm as l\nX=np.array([[0.],[1.],[2.],[3.]]);y=np.array([0.,0.,1.,1.]);d=l.Dataset(X,label=y);m=l.train({'objective':'regression','verbosity':-1,'num_threads':1,'min_data_in_leaf':1,'min_data_in_bin':1},d,num_boost_round=5);p=m.predict(X,num_threads=1);assert np.isfinite(p).all() and p[0]<p[-1]"),
("namespace-readonly-input","from pathlib import Path\nimport os\nassert not Path('/home/user').exists() and not Path('/workspace').exists()\nassert Path('/work/input-data.bin').read_bytes()==b'42'\ntry: Path('/work/input-data.bin').write_bytes(b'bad')\nexcept OSError: pass\nelse: raise AssertionError('input writable')\np=Path('/tmp/local.txt');p.write_text('42');assert p.read_text()=='42'\nassert os.getenv('CUDA_VISIBLE_DEVICES')==''\ninterfaces=[line.split(':')[0].strip() for line in Path('/proc/net/dev').read_text().splitlines()[2:]]\nassert set(interfaces)<= {'lo'}\nprint('network_namespace',os.readlink('/proc/self/ns/net'))"),
("scratch-isolated","from pathlib import Path\nassert not Path('/tmp/local.txt').exists() and not Path('/work/input-data.bin').exists()"),
("expected-failure","raise ValueError('fixed expected failure')"),
]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--home",type=Path,required=True);p.add_argument("--state-dir",type=Path,required=True);a=p.parse_args()
    root=a.state_dir.resolve();root.mkdir(mode=0o700);db=root/"jobs.db";j=Ledger(a.home,db,create=True)
    def log(x):print(json.dumps(x,sort_keys=True,ensure_ascii=False),flush=True)
    log({"kind":"environment","runtime_build":j.build,"origin":j.origin,"capabilities":j.details,
         "host_net_namespace":__import__('os').readlink('/proc/self/ns/net'),"logical_cpus":__import__('os').cpu_count()})
    failures=0
    try:
        for name,code in CASES:
            source=root/(name+".py")
            expected="failed" if name=="expected-failure" else "succeeded"
            source.write_text(code+"\n"+("lx_emit('answer',b'passed')\nprint('ok')\n" if expected=="succeeded" else ""))
            data=[]
            if name=="namespace-readonly-input":
                f=root/"data.bin";f.write_bytes(b"42")
                data=[{"name":"data","path":f.name,"sha256":digest(b"42")}]
            req={"execution_profile":PROFILE,"origin":j.origin,"runtime_build":j.build,"request_id":name,
                 "source":source.name,"source_sha256":digest(source.read_bytes()),"inputs":data,
                 "outputs":[{"name":"answer","max_bytes":16}]}
            result=j.run(req,root)
            passed=result["state"]==expected and result["stop_observed"] is True
            if passed and expected=="succeeded":
                dest=root/(name+".answer");out=j.export(result["job_id"],"answer",dest)
                passed=dest.read_bytes()==b"passed" and out["sha256"]==digest(b"passed")
                if name=="namespace-readonly-input":
                    passed=passed and __import__('os').readlink('/proc/self/ns/net') not in result["result"]["stdout"]
            assert j.run(req,root)==result
            log({"kind":"case","name":name,"expected_state":expected,"pass":passed,"result":result})
            failures+=not passed
            if result["state"]=="running":break
        count=j.db.execute("SELECT count(*) FROM jobs").fetchone()[0]
    finally:j.close()
    with_read=Ledger(None,db,read_only=True)
    try:
        assert with_read.db.execute("SELECT count(*) FROM jobs").fetchone()[0]==count
        first=with_read.db.execute("SELECT job_id FROM jobs WHERE request_id='numpy-scipy-pandas'").fetchone()
        if first is not None and with_read.result(first[0])["state"]=="succeeded":
            with_read.export(first[0],"answer",root/"independent-read.answer")
            assert (root/"independent-read.answer").read_bytes()==b"passed"
    finally:with_read.close()
    log({"kind":"summary","cases":len(CASES),"recorded_jobs":count,"failures":failures,"all_cases_recorded":count==len(CASES),"repeat_extra_jobs":0,"hosted_calls":0})
    return 0 if failures==0 and count==len(CASES) else 1
if __name__=="__main__":raise SystemExit(main())
