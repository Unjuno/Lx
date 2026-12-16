"""Host-only: exact source-tag xarray versus reference under varied selectors."""
import json
from itertools import permutations
from pathlib import Path
import runpy
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
SRC="2f3339b20e6ea0e856a0b89a2c75b00ad275f080"


def main():
    # The Git checkout (not an installed wheel) may intentionally report xarray's "9999" source fallback.
    checkout=Path(sys.argv[1]).resolve()
    assert subprocess.check_output(["git","-C",str(checkout),"rev-parse","HEAD"],text=True).strip()==SRC
    sys.path.insert(0,str(checkout))
    lx=runpy.run_path(str(ROOT/"probe.py"))
    assert Path(lx["xr"].__file__).resolve().is_relative_to(checkout)
    qa=runpy.run_path(str(ROOT/"oracle.py"))
    extract=runpy.run_path(str(ROOT/"native_verify.py"))["extract"]
    raw=(ROOT/"labeled.nc").read_bytes()
    expected=qa["CELLS"]
    native=extract(raw)
    assert native["sha256"]==qa["SHA"] and native["fill"]==-9999
    assert native["variables"]=={"depth":qa["DEPTHS"],"hour":qa["HOURS"],
                                 "temperature":[-9999 if v is None else v for r in expected for v in r]}
    assert (native["shuffle"],native["deflate"],native["level"])==(1,1,4)
    samples=[]
    for depths in ((20,),(20,70),(70,20,40),(5,20,40,70)):
        for hours in permutations((24,6,18)):
            result=lx["analyze"](raw,depths,hours)
            qa["check_result"](result,depths,hours)
            samples.append(len(depths)*len(hours))
    refused=0
    for d,h in (((150,),(6,)),((70,),(12,26))):
        try:
            lx["analyze"](raw,d,h)
        except KeyError:
            refused+=1
        else:
            raise AssertionError("unmatched coordinate accepted")
    report={"selectors":len(samples),"selected_cells":sum(samples),"invalid_labels_rejected":refused,
            "xarray_commit":SRC,"pandas":lx["pd"].__version__,"numpy":lx["np"].__version__,
            "native":native,"result":lx["analyze"](raw)}
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
