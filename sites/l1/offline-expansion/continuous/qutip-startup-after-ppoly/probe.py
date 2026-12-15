"""Inspect actual QuTiP import once; never attempt Qobj or patch QuTiP."""
import hashlib
import json
import sys
import warnings

path = "/work/project.zip"
if sys.platform != "wasi":
    raise RuntimeError("requires WASI")
with open(path, "rb") as stream:
    raw = stream.read(52902)
if len(raw) != 52901 or hashlib.sha256(raw).hexdigest() != "ff1729120496ed7ae2c1bed7ea45a71993b9069b7bb4f04bc30691100ad0b624":
    raise RuntimeError("wrong pinned QuTiP source prefix")
import scipy.interpolate as interp
names = ("PPoly", "BSpline", "make_interp_spline")
origins = {name: getattr(interp, name).__module__ for name in names}
if origins != {"PPoly":"scipy.interpolate._interpolate", "BSpline":"scipy.interpolate._bsplines", "make_interp_spline":"scipy.interpolate._bsplines"}:
    raise RuntimeError("wrong SciPy imports")
sys.path.insert(0, path)
with warnings.catch_warnings(record=True) as notes:
    warnings.simplefilter("always")
    try:
        import qutip
    except ImportError as exc:
        frames = []
        tb = exc.__traceback__
        while tb is not None:
            name = tb.tb_frame.f_code.co_filename.replace(chr(92), "/")
            if name.startswith(path + "/"):
                frames.append([name[len(path)+1:], tb.tb_lineno])
            tb = tb.tb_next
        print(json.dumps(dict(status="import_blocked", scipy_origins=origins,
              error=type(exc).__name__, name=exc.name, message=str(exc)[:512],
              frames=frames, qutip_version=getattr(sys.modules.get("qutip.version"), "version", None),
              public_qobj_executed=False, warnings=[str(n.message)[:240] for n in notes[:8]]),
              sort_keys=True))
    else:
        raise RuntimeError("unexpected prefix startup success")
