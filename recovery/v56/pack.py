import gzip,hashlib,io,json,sys,zipfile
from pathlib import Path
assert sys.version_info[:3]==(3,15,2)
baseline,out,source=map(Path,sys.argv[1:])
prior=baseline/'recovered/v54'; out.mkdir(parents=True,exist_ok=True)
pin=baseline/'fixtures/site-wasi/runtime-archive.json'
data=json.loads(pin.read_text())
old=(prior/'zip-head.bin').read_bytes()+(prior/'zip-tail.bin').read_bytes()
def digest(b):return hashlib.sha256(b).hexdigest()
assert digest(old)==data['python']['compressed_sha256']
raw_old=gzip.decompress(old)
assert digest(raw_old)==data['python']['zip_sha256']
archive=io.BytesIO(raw_old)
with zipfile.ZipFile(archive,'a') as z:
    assert 'scipy/spatial/distance.py' in z.namelist()
    assert not any(k.startswith('scipy/cluster/') for k in z.namelist())
    body=b'"""L1 cluster profile: vector quantization only."""\nfrom . import vq\n__all__ = ["vq"]\n'
    entries={'scipy/cluster/__init__.py':body}
    paths={'__init__.py':'04f2a1245f1548dda082b4892423821f095c9fbc322619421ae1e9e599adfeb0',
           '_vq_impl.py':'e08fed5fba73b8da54797fa67b5291640a11da80d2a13b425df375b225771e44'}
    for name,expected in paths.items():
        payload=(source/name).read_bytes()
        assert digest(payload)==expected, name
        entries['scipy/cluster/vq/'+name]=payload
    for name,payload in entries.items():
        z.writestr(zipfile.ZipInfo(name),payload,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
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
