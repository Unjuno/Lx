"""Verify a trusted local input/request/result against the independent native oracle."""
import argparse
import json
from pathlib import Path
from oracle import audit

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("data","request","result"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    for f,n in ((a.data,65536),(a.request,2048),(a.result,4000)):
        if not f.is_file() or not 0<f.stat().st_size<=n:
            p.error("file is missing or exceeds profile bounds")
    print(json.dumps(audit(json.loads(a.result.read_bytes()),a.data.read_bytes(),a.request.read_bytes()),
                     sort_keys=True))
