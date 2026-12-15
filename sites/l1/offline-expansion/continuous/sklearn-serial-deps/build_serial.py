import base64, hashlib, importlib.metadata as md, json, sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

packages = {"joblib":"1.5.3","threadpoolctl":"3.6.0"}
upstream = {
    "joblib/__init__.py":"7dac90813941921a848659b3810b34b364ac3596",
    "joblib/_multiprocessing_helpers.py":"1b4e7d20e9280cf20befbc737ac019a0ec66f4ba",
    "joblib-1.5.3.dist-info/licenses/LICENSE.txt":"910537bd33412dd9b70c4d07cedd41b519be7fb5",
    "threadpoolctl.py":"aea33509dc5512c0e845d387e01577c22f027676",
    "threadpoolctl-3.6.0.dist-info/licenses/LICENSE":"f2927f5f8147f137783bb5072794999e04655cfd",
}
def digest(b):return hashlib.sha256(b).hexdigest()
def selected(n,name):
    return n.endswith('/METADATA') or '/licenses/' in n or (n.endswith('.py') and (
      (name=='joblib' and n.startswith('joblib/') and not {'test','tests'}.intersection(n.split('/'))) or
      (name=='threadpoolctl' and n=='threadpoolctl.py')))
def build(target):
    files={}
    for name,ver in packages.items():
        dist=md.distribution(name)
        assert dist.version==ver
        for p in dist.files:
            n=str(p)
            if not selected(n,name):continue
            raw=Path(p.locate()).read_bytes()
            assert p.hash.mode=='sha256' and p.size==len(raw)
            assert base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip('=')==p.hash.value
            if n in upstream:
                assert hashlib.sha1(b"blob %d\0"%len(raw)+raw).hexdigest()==upstream[n]
            assert n not in files
            files[n]=raw
    assert set(upstream)<=files.keys()
    with ZipFile(target,'x') as z:
        for name,raw in sorted(files.items()):
            i=ZipInfo(name); i.create_system=3; i.external_attr=0o100644<<16;i.compress_type=ZIP_DEFLATED
            z.writestr(i,raw,compresslevel=9)
    print(json.dumps(dict(distributions=packages,upstream_git_blobs=upstream,
       files={n:digest(raw) for n,raw in sorted(files.items())},
       bytes=target.stat().st_size,sha256=digest(target.read_bytes())),indent=2))
    assert target.stat().st_size <= 256*1024
if __name__=='__main__':build(Path(sys.argv[1]))
