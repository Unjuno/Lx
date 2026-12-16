"""Verify an ordinary LX job's saved result against data files with Unidata libnetcdf."""
import argparse
import json
from pathlib import Path
from oracle import audit

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("left","right","request","result"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    for f,cap in ((a.left,49152),(a.right,49152),(a.request,1024),(a.result,4000)):
        if not f.is_file() or not 0<f.stat().st_size<=cap:
            p.error("input is missing or outside bounds")
    print(json.dumps(audit(json.loads(a.result.read_bytes()),a.left.read_bytes(),
                           a.right.read_bytes(),a.request.read_bytes()),sort_keys=True))
