#!/usr/bin/env python3
"""Add pinned upstream SciPy FFT package, byte-preserve every prior zip member."""
from copy import copy
import gzip, hashlib, io, json, re, stat, sys, tarfile, zipfile, zlib
from pathlib import Path

P, O, base = map(lambda p: Path(p).resolve(strict=True),sys.argv[1:])
source = P/'upstream-src/downloads/scipy-1.18.1.tar.gz'
def sha(x): return hashlib.sha256(x).hexdigest()
def pin(p,h):
    with p.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==h,p
pin(source,'52c4b7422442aba924d03ad4019852b08a92e64ea187b933135687bfe2747307')
pin(base,'ee75349d6241d257a17824583977886649d0fdf3c214b0244be9536819b23f61')
with gzip.open(base,'rb') as f: original=f.read(32*1024*1024+1)
assert sha(original)=='83bf0c84bc7fcd23f26b7fc6cb35cb08490194ef91975382566252ce406d9634'
paths=(
    '__init__.py','_backend.py','_basic.py','_basic_backend.py','_debug_backends.py',
    '_duccfft/__init__.py','_duccfft/basic.py','_duccfft/helper.py','_duccfft/realtransforms.py',
    '_fftlog.py','_fftlog_backend.py','_helper.py','_realtransforms.py','_realtransforms_backend.py',
    '_duccfft/LICENSE.md',
)
def entry(t, upstream, guest):
    info=t.getmember('scipy-1.18.1/'+upstream)
    assert info.isfile() and 0<info.size<128*1024,info
    data=t.extractfile(info).read()
    assert len(data)==info.size
    if guest.endswith('.py'): compile(data,guest,'exec')
    return data
with tarfile.open(source,'r:gz') as t:
    add={'scipy/fft/'+n:entry(t,'scipy/fft/'+n,'scipy/fft/'+n) for n in paths}
    add['scipy/fft/_duccfft/NOTICE-vendored-duccfft.md']=entry(t,'subprojects/duccfft/LICENSE.md','notice')
dst=O/'python-lib-candidate.zip'
assert len(add)==16 and not dst.exists()
with zipfile.ZipFile(io.BytesIO(original)) as old, zipfile.ZipFile(dst,'x') as out:
    names=set(old.namelist())
    assert len(old.infolist())==len(names)==2670 and not names & add.keys()
    assert names >= {'scipy/_lib/uarray.py','scipy/_lib/_uarray/__init__.py','scipy/_lib/_uarray/_backend.py','scipy/special/__init__.py'}
    hashes={}
    for i in old.infolist():
        x=old.read(i);hashes[i.filename]=sha(x)
        out.writestr(copy(i),x,compress_type=i.compress_type,compresslevel=6)
    for name,x in sorted(add.items()):
        info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
        info.create_system=3; info.external_attr=(stat.S_IFREG|0o644)<<16
        out.writestr(info,x,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        hashes[name]=sha(x)
raw=dst.read_bytes()
assert len(raw)<=32*1024*1024
with zipfile.ZipFile(dst) as done:
    assert len(done.infolist())==len(hashes)==2686 and set(done.namelist())==set(hashes)
    assert all(sha(done.read(n))==h for n,h in hashes.items())
gz=gzip.compress(raw,compresslevel=6,mtime=0)
assert len(gz)<=32*1024*1024
(O/'python-lib-candidate.zip.gz').write_bytes(gz)
m={
    'previous_zip_bytes':len(original),'previous_zip_sha256':sha(original),
    'candidate_zip_bytes':len(raw),'candidate_zip_sha256':sha(raw),
    'candidate_gz_bytes':len(gz),'candidate_gz_sha256':sha(gz),
    'unchanged_existing_entries':2670,'candidate_entries':2686,
    'additions':{k:sha(v) for k,v in sorted(add.items())},
    'versions':{'python_pack':sys.version.split()[0],'zlib_pack':zlib.ZLIB_RUNTIME_VERSION,'scipy':'1.18.1'}
}
(O/'zip-evidence.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
print(json.dumps(m,sort_keys=True),flush=True)
