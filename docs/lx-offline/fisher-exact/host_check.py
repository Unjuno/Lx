import sys
from pathlib import Path
from zipfile import ZipFile
import scipy
from scipy.special import _ufuncs
# Resolve only the generated scipy.stats namespace against the installed host
# SciPy native ufuncs. This is not the WASI guest.
overlay=Path('host/scipy')
overlay.mkdir(parents=True,exist_ok=True)
with ZipFile('fisher.zip') as archive:
    for name in ['scipy/stats/__init__.py','scipy/stats/_stats_py.py','scipy/stats/distributions.py']:
        archive.extract(name,'host')
scipy.__path__.insert(0,str(overlay.resolve()))
# SciPy 1.17 hosts keep this vendored dependency under _lib. This
# compatibility mapping exists only for the offline host check.
import types
from scipy._lib import array_api_extra
external=types.ModuleType('scipy._external'); external.__path__=[]
external.array_api_extra=array_api_extra
sys.modules['scipy._external']=external
sys.modules['scipy._external.array_api_extra']=array_api_extra
from workload import read_workload, solve
from verify_workload import check_results
import json
cases=read_workload(Path('example.json').read_bytes())
pinned=check_results(cases,solve(cases))
from itertools import product
rows=[dict(id='exhaustive',table=[list(v[:2]),list(v[2:])],alternative=alt)
      for v in product(range(5),repeat=4) for alt in ('two-sided','less','greater')]
stress=check_results(rows,solve(rows))
rejected=0
for bad in [b'{"schema":1,"cases":[]}',b'{"schema":1,"schema":1,"cases":[]}',
            b'{"schema":1,"cases":[{"id":"x","alternative":"less","table":[[1,-1],[1,1]]}]}',
            b'{"schema":1,"cases":[{"id":"x","alternative":"less","table":[[1.4,2],[1,1]]}]}']:
    try:read_workload(bad)
    except ValueError:rejected+=1
assert rejected==4
from scipy.stats import fisher_exact
try: fisher_exact([[1,2,3],[4,5,6]])
except NotImplementedError: pass
else: raise AssertionError("r × c must fail")
print(json.dumps(dict(host_fixture=pinned,exhaustive=len(rows),
  max_exhaustive_error=max(x['max_error'] for x in stress['cases']),input_rejects=rejected,rxc_rejected=True)))
