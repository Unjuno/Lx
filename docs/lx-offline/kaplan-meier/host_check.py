from pathlib import Path
import os,sys,warnings,json
import scipy
from scipy import interpolate
from build_sources import generate
from oracle import check
host_original=scipy.stats.ecdf
host_censored=scipy.stats.CensoredData
outputs=generate(Path("src"))
dst=Path("overlay/scipy/stats")
dst.mkdir(parents=True)
for name,b in outputs.items():(dst/name).write_bytes(b)
import types
pkg=types.ModuleType("lx_stats_subset")
pkg.__path__=[str(dst)]
sys.modules[pkg.__name__]=pkg
from lx_stats_subset._survival import ecdf,CensoredData
cases={"ties":[[1,2,2,5],[2,4,6]],"all-censored":[[],[1,4]],"simultaneous-final-events":[[1,1],[]],"uncensored":[[3,4,4],[]]}
with warnings.catch_warnings():
    warnings.filterwarnings("ignore",category=RuntimeWarning)
    cert={}
    for key,(ev,ce) in cases.items():
        query=sorted(set([0,.5,1,2,2.5,4,6,20]+ev+ce))
        r=ecdf(CensoredData(uncensored=ev,right=ce))
        a=host_original(host_censored(uncensored=ev,right=ce))
        cert[key]=check(ev,ce,query,r)
        check(ev,ce,query,a)
        if list(a.sf.evaluate(query))!=list(r.sf.evaluate(query)):
            raise AssertionError("previous-step adapter differed from host interp1d")
    print(json.dumps({"host_scipy":scipy.__version__,"generated_sources":True,"independent_cases":cert,
        "host_previous_step_parity":True,"target_guest_instances":0}))
