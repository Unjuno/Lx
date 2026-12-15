"""Observe, not bypass, transitive errors while importing real scipy.stats."""
import _imp
import importlib.util
import json
import sys
import traceback
import scipy
assert scipy.__version__ == "1.18.1"
assert all("/work/project.zip" not in path for path in sys.path)
scipy.__path__.append("/work/project.zip/scipy")
the_spec=importlib.util.find_spec("scipy.stats")
assert the_spec is not None and the_spec.origin == "/work/project.zip/scipy/stats/__init__.py"
native={n:bool(_imp.is_builtin(n)) for n in ("scipy.spatial._distance_pybind","scipy.optimize._highspy._core","scipy.stats._stats")}
observation={"mode":MODE,"scipy":scipy.__version__,"stats_source":the_spec.origin,"native_registry":native}
if MODE == "stats-plus-spatial":
    from scipy.spatial.distance import cdist
    assert cdist([[0,0]],[[3,4]]).tolist()==[[5.0]]
    observation["real_cdist_control"]=5.0

try:
    from scipy.stats import sem,t
except ImportError as exc:
    observation.update(status="blocked",kind=type(exc).__name__,module=exc.name,message=str(exc),
        frames=[[x.filename,x.lineno] for x in traceback.extract_tb(exc.__traceback__)[-4:]])
else:
    actual=tuple(map(float,t.interval(.95,3,loc=4.5,scale=sem([2,4,5,7]))))
    assert max(abs(a-b) for a,b in zip(actual,(1.1876048655821463,7.812395134417853),strict=True))<=5e-12
    observation.update(status="pass",interval=actual)
print(json.dumps(observation,sort_keys=True,separators=(",",":"),allow_nan=False))
