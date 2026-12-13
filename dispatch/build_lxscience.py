"""Create the small LX-native pure Python science dependency ZIP (no install)."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

def build(output):
    output=Path(output)
    source=(Path(__file__).resolve().parent/"lxscience"/"__init__.py").read_bytes()
    with ZipFile(output,"x") as z:
        z.writestr(ZipInfo("lxscience/__init__.py"),source,compress_type=ZIP_DEFLATED,compresslevel=9)
    raw=output.read_bytes()
    return {"name":"lxscience","version":"0.1.0","dataset_id":hashlib.sha256(raw).hexdigest(),
            "bytes":len(raw),"source_sha256":hashlib.sha256(source).hexdigest(),
            "requires":{"numpy":"2.5.4","mpmath":"1.3.0"},"runtime_install":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path)
    a=p.parse_args();print(json.dumps(build(a.output),indent=2))
