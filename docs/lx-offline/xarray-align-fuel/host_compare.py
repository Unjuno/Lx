"""Compare old and optimized modules independently on native fixture suite."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

import h5netcdf

R=Path(__file__).resolve().parent
B=R.parent/"xarray-align-netcdf-job"


def execute(file):
    module=runpy.run_path(str(file))
    sys.modules["job"]=SimpleNamespace(analyze=module["analyze"],request=module["request"])
    out=io.StringIO()
    b=runpy.run_path(str(B/"host_checks.py"))
    with contextlib.redirect_stdout(out):
        b["main"]()
    report=json.loads(out.getvalue())
    opens=0
    def event(frame,kind,_):
        nonlocal opens
        if kind=="call" and frame.f_code is h5netcdf.File.__init__.__code__:
            opens+=1
    raw=[(B/k).read_bytes() for k in ("left.nc","right.nc","request.json")]
    sys.setprofile(event)
    try:
        assert module["analyze"](*raw)==report["baseline"]
    finally:
        sys.setprofile(None)
    report["file_open_calls"]=opens
    return report


if __name__=="__main__":
    original=execute(B/"job.py")
    opt=execute(R/"optimized/job.py")
    a,b=[q.pop("file_open_calls") for q in (original,opt)]
    assert original==opt
    assert b==2 and a>=4
    print(json.dumps(dict(original_h5netcdf_opens=a,optimized_h5netcdf_opens=b,
                          exact_shared_report=opt),sort_keys=True))
