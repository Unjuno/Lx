"""Read-only local upstream reactor acceptance, NOT an LX Site runtime.

Run only fixed public canaries with pinned official artifacts. No host root,
grants, mounts, host function, tools, shared sessions or network.
Wasmtime instruction fuel is not comparable to L1's function/loop meter.
"""
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys
import time

EXPECTED = {
    "python.wasm":"47187089c9074e0184b91c79dcd807a79acfa16a62385c499135dfd81baed5c2",
    "python-snapshot.wasm":"2ae99cea5ef4583cfe17a63aaba5eb0f3d9e2964ed6ce4fdedc82be123700e84",
    "python-stdlib.zip":"fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4",
    "MANIFEST":"61fe074b3295719217753b52809fb4e52e8e0828749dc424aa5b3a6b600bab87",
}
CASES = [
 ("startup","import sys\nassert sys.platform=='wasi'\nprint(sys.version.split()[0])","3.15.2\n"),
 ("scipy-stats","from scipy import stats\nimport numpy as np\nr=stats.ttest_ind([1.,2.,3.],[2.,4.,6.],equal_var=False)\nassert np.isfinite(r.pvalue) and 0<r.pvalue<1\nassert abs(stats.norm.cdf(0)-.5)<1e-14\nprint('stats ok')","stats ok\n"),
 ("scipy-interpolate-fft-ndimage","import numpy as np\nfrom scipy.interpolate import CubicSpline\nfrom scipy.fft import rfft\nfrom scipy.ndimage import gaussian_filter1d\nx=np.arange(5.);s=CubicSpline(x,x*x)\nassert np.allclose(s([.5,2.5]),[.25,6.25])\nassert np.allclose(rfft([1,0,-1,0]),[0,2,0])\nassert np.allclose(gaussian_filter1d(np.ones(5),1),1)\nprint('interp fft ndimage ok')","interp fft ndimage ok\n"),
 ("statsmodels-ols","import numpy as np\nimport statsmodels.api as sm\nx=np.arange(1.,7.);y=1+2*x\nr=sm.OLS(y,sm.add_constant(x)).fit()\nassert np.allclose(r.params,[1,2])\nprint('ols ok')","ols ok\n"),
 ("sklearn-kmeans","import numpy as np\nfrom sklearn.cluster import KMeans\nx=np.array([[0.,0.],[0.,1.],[10.,10.],[10.,11.]])\nm=KMeans(n_clusters=2,init=np.array([[0.,0.],[10.,10.]]),n_init=1,random_state=4).fit(x)\nassert np.allclose(m.cluster_centers_,[[0,.5],[10,10.5]])\nprint('kmeans ok')","kmeans ok\n"),
 ("isolation","from pathlib import Path\nassert not Path('/workspace').exists()\ntry:\n Path('/test-write').write_text('x')\nexcept OSError: pass\nelse: raise AssertionError('root writable')\nprint('isolation ok')","isolation ok\n"),
]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extended",action="store_true",help="only the separate larger local reference budget")
    args=parser.parse_args()
    import wasi_python
    assert wasi_python.__version__=="0.1.7" and version("wasmtime")=="51.0.0"
    paths=wasi_python.artifacts()
    observed={}
    for p in (paths.plain,paths.snapshot,paths.stdlib_zip,paths.manifest):
        with p.open("rb") as stream: digest=hashlib.file_digest(stream,"sha256").hexdigest()
        if digest!=EXPECTED[p.name]:raise ValueError("upstream artifact hash mismatch")
        observed[p.name]={"bytes":p.stat().st_size,"sha256":digest}
    print(json.dumps({"kind":"environment","profile":"upstream-local-reactor-not-l1",
                      "wasi_python":wasi_python.__version__,"wasmtime":version("wasmtime"),
                      "python":sys.version.split()[0],"artifacts":observed}),flush=True)
    # Separate reference budgets; no increase to L1, no direct fuel comparison.
    profiles=[("bounded-96MiB",96*1024*1024,650_000_000),
              ("reference-512MiB",512*1024*1024,6_000_000_000)]
    if args.extended: profiles=[("extended-reference-512MiB",512*1024*1024,30_000_000_000)]
    for profile,mem,fuel in profiles:
        for name,code,expected in CASES:
            start=time.monotonic()
            try:
                r=wasi_python.run(["-c",code],root=False,grants=(),mounts=(),host=None,
                                  tools=None,env={"MPLBACKEND":"Agg","OPENBLAS_NUM_THREADS":"1"},
                                  snapshot=False,deadline_s=30,memory_bytes=mem,fuel=fuel,
                                  output_bytes=4000,cache_dir=False,max_open_files=256,artifacts=paths)
                stdout=r.stdout.decode("utf-8","replace");stderr=r.stderr.decode("utf-8","replace")
                record={"kind":"case","profile":profile,"name":name,"pass":r.exit_code==0 and r.trapped is None and stdout==expected and not r.truncated,
                        "exit_code":r.exit_code,"trapped":r.trapped,"fuel_used":r.fuel_used,
                        "stdout":stdout,"stderr":stderr,"truncated":r.truncated}
            except Exception as e:
                record={"kind":"case","profile":profile,"name":name,"pass":False,"host_error":type(e).__name__,"message":str(e)[:300]}
            record.update(memory_bytes=mem,fuel_limit=fuel,elapsed_s=round(time.monotonic()-start,3))
            print(json.dumps(record),flush=True)
    print(json.dumps({"kind":"summary","profiles":len(profiles),"cases_per_profile":len(CASES)}),flush=True)
if __name__=="__main__":main()
