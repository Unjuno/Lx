"""Pack upstream cmaes source identified by official Git blob hashes, not a wheel."""
import argparse
import hashlib
import zipfile
from pathlib import Path

UPSTREAM_COMMIT="d4d96d98d6ab23e2ee86b6922b19eae5b4cb8f6e"
BLOBS={
  "LICENSE": "7ef7a645c711f3abbd8978282d14d66916950e5a",
  "pyproject.toml": "0e442f852c72c443927064866298c44b0e4eaee0",
  "cmaes/__init__.py": "674513acc3e3c7d47244409d2b67693ddb5bd281",
  "cmaes/_cma.py": "128200871192ba73146c5b74c5dd9db93412fcde",
  "cmaes/_sepcma.py": "ab1220e79ede2c7d3ae0a1f14ae1fdeb127aee7a",
  "cmaes/_warm_start.py": "45d41c688ead251cc4969b68233298092893666c",
  "cmaes/_cmawm.py": "e06ebd2a204d9180a1428d86b2fbee3a32ee4cde",
  "cmaes/_xnes.py": "234e377253cb94356e9c6c44bc13d42de0f5d95c",
  "cmaes/_dxnesic.py": "8ba23c06c67feaaac192fdc7b89af5f282219cad",
  "cmaes/_catcma.py": "ff0518da60eaf88bf8663291e2f210e25ad0ebfd",
  "cmaes/_mapcma.py": "f171599a8c572029797197f8ffc54b4959b5600e",
  "cmaes/_catcmawm.py": "ae3275db4b6b91a2b53565b1cef11141513b074f",
  "cmaes/_comocatcmawm.py": "11f19707f32326dbf05c968c282e444cfd624e9e",
  "cmaes/_stats.py": "75359ba41f3250e7ef3a67a4a2af7c34704ca470",
  "cmaes/_uhvi_archiving.py": "46ba0766058092ba664c5ff5debfa062b70df815"
}

def package(directory,target):
    payloads={}
    for name,expected in BLOBS.items():
        content=(directory/name).read_bytes()
        sha=hashlib.sha1(b"blob "+str(len(content)).encode("ascii")+b"\0"+content,usedforsecurity=False)
        if sha.hexdigest()!=expected:
            raise ValueError("upstream Git blob changed: "+name)
        if name!="pyproject.toml":
            payloads["cmaes/LICENSE.txt" if name=="LICENSE" else name]=content
    with zipfile.ZipFile(target,"x") as z:
        for name,data in sorted(payloads.items()):
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    data=target.read_bytes()
    print(len(data),hashlib.sha256(data).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("target",type=Path)
    a=p.parse_args()
    package(a.source,a.target)
