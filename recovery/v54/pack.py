import gzip,hashlib,io,json,sys,zipfile
from pathlib import Path
assert sys.version_info[:3]==(3,15,2)
baseline,out,source=map(Path,sys.argv[1:])
prior=baseline/'recovered/v52'; out.mkdir(parents=True,exist_ok=True)
pin=baseline/'fixtures/site-wasi/runtime-archive.json'
data=json.loads(pin.read_text())
old=(prior/'zip-head.bin').read_bytes()+(prior/'zip-tail.bin').read_bytes()
def digest(b):return hashlib.sha256(b).hexdigest()
assert digest(old)==data['python']['compressed_sha256']
raw_old=gzip.decompress(old)
assert digest(raw_old)==data['python']['zip_sha256']
archive=io.BytesIO(raw_old)
with zipfile.ZipFile(archive,'a') as z:
    assert 'scipy/spatial/__init__.py' in z.namelist()
    assert not any(k in ('scipy/spatial/distance.py','scipy/spatial/distance.pyc') for k in z.namelist())
    info=zipfile.ZipInfo('scipy/spatial/distance.py')
    body=source.read_bytes()
    assert digest(body)=='e0cd0871d483a355eaf656ee0849e6579af45f579f33ec4ca326df2626b3f196'
    z.writestr(info,body,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
raw=archive.getvalue()
whole=gzip.compress(raw,mtime=0,compresslevel=6)
size=data['python']['parts'][0]['bytes']
assert whole[:size]==old[:size]
tail=whole[size:]
assert 0<len(tail)<=24*2**20 and max(len(raw),len(whole))<=32*2**20
data['python'].update(compressed_bytes=len(whole),compressed_sha256=digest(whole),zip_bytes=len(raw),zip_sha256=digest(raw))
data['python']['parts'][1]={'bytes':len(tail),'sha256':digest(tail)}
(out/'zip-tail.bin').write_bytes(tail)
(out/'runtime-archive.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
print(data['python'])
