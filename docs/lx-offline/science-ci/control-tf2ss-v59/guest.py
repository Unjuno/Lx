"""Test-local public export of an immutable upstream tf2ss implementation."""
import importlib
import importlib.util
import json
import sys

MOUNT = "/work/project.zip/scipy/signal"
FILES = ("_arraytools","_filter_design","_lti_conversion","_polyutils")
BASE = b'from . import windows\n__all__ = ("windows",)\n'


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def main():
    require(sys.platform=="wasi","not the v59 WASI guest")
    import numpy
    import scipy
    from scipy import signal
    require((numpy.__version__,scipy.__version__)==("2.5.4","1.18.1"),"wrong v59 scientific versions")
    windows=signal.windows
    require(signal.__all__==("windows",)
            and "__getattr__" not in signal.__dict__
            and not hasattr(signal,"tf2ss"),"v59 baseline exports changed")
    require(signal.__loader__.get_data(signal.__file__)==BASE,"v59 baseline signal initializer changed")
    for name in FILES:
        require(importlib.util.find_spec("scipy.signal."+name) is None,
                "sidecar would shadow an existing signal module: "+name)
    signal.__path__.append(MOUNT)

    # The only test-local public export is the real upstream function object.
    def exported(name):
        if name != "tf2ss":
            raise AttributeError(name)
        return importlib.import_module("scipy.signal._lti_conversion").tf2ss

    signal.__getattr__=exported
    from scipy.signal import tf2ss
    mod=importlib.import_module("scipy.signal._lti_conversion")
    for name in FILES:
        part=sys.modules["scipy.signal."+name]
        require(part.__spec__.origin==MOUNT+"/"+name+".py",
                "implementation did not originate from the verified sidecar: "+name)
    require(tf2ss is mod.tf2ss and signal.windows is windows,"not the scoped authentic export")
    normalize=mod.normalize
    calls=0

    def note(frame,event,arg):
        nonlocal calls
        if event=="call" and frame.f_code is normalize.__code__:
            calls+=1

    def value(numer,denom):
        matrices=tf2ss(numer,denom)
        require(len(matrices)==4 and all(a.shape==(1,1) for a in matrices),"unexpected tf2ss output shape")
        return [float(a[0,0]) for a in matrices]

    old=sys.getprofile()
    sys.setprofile(note)
    try:
        rows={"original":value([1.],[1.,1.]),"changed":value([-2.],[3.,6.])}
    finally:
        sys.setprofile(old)
    print(json.dumps({"schema":"lx.control-tf2ss-sidecar/v1","platform":sys.platform,
        "scipy":scipy.__version__,"numpy":numpy.__version__,"scope":"v59-sidecar-export",
        "signal_windows_preserved":signal.windows is windows,"baseline_tf2ss_missing":True,
        "origin":tf2ss.__module__,"origin_path":mod.__spec__.origin,
        "normalize_calls":calls,"rows":rows},sort_keys=True,separators=(",",":"),allow_nan=False))


if __name__=="__main__":
    main()
