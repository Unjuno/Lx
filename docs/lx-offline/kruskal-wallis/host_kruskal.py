from pathlib import Path
import scipy,json,sys,types,warnings,random
from scipy._lib import array_api_extra, _array_api
# Host 1.17 predates the marray capability metadata; numeric code unchanged.
_original_xp_capabilities=_array_api.xp_capabilities
def _host_xp_capabilities(*args, marray=False, **kw):
    return _original_xp_capabilities(*args, **kw)
_array_api.xp_capabilities=_host_xp_capabilities
from oracle_kruskal import certify
# Host-only remapping for vendor package location in 1.17.0.
external=types.ModuleType("scipy._external")
external.__path__=[]; external.array_api_extra=array_api_extra
sys.modules["scipy._external"]=external
sys.modules["scipy._external.array_api_extra"]=array_api_extra
scipy.__path__.insert(0,str(Path("khost/scipy").resolve()))
from scipy.stats import kruskal
cases={"three-tied":[[1,1,1],[2,2,2],[2,2]],"unbalanced":[[1,1,3,7],[2,4],[2,2,8,9,9]],
       "all-tied":[[2,2],[2,2],[2]],"two-groups":[[1,2,2,3],[3,3,5]],
       "identical":[[0,1,2],[0,1,2],[0,1,2]]}
with warnings.catch_warnings():
    warnings.filterwarnings("ignore",category=RuntimeWarning)
    results={k:certify(v,kruskal(*v)) for k,v in cases.items()}
    rng=random.Random(707)
    samples=[[[rng.randrange(5) for _ in range(rng.randrange(2,8))] for _ in range(2+i%2)] for i in range(96)]
    stress=[certify(v,kruskal(*v)) for v in samples]
    base=cases["unbalanced"]
    rev=list(reversed([list(reversed(a)) for a in base]))
    pa=certify(rev,kruskal(*rev))
    assert pa["h"]==results["unbalanced"]["h"]
print(json.dumps(dict(host=scipy.__version__,function=kruskal.__module__,guest_instances=0,cases=results,
     stress_count=len(stress),stress_max_error=max(q.get("max_error",0) for q in stress),permutation_invariant=True)))
