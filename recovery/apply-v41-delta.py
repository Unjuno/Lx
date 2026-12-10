"""Reassemble the exact private R2 archive and native artifact from this clone."""
import hashlib
import io
import json
from pathlib import Path
import tarfile
root = Path(__file__).resolve().parents[1]
m = json.loads((root/'recovery/v41-delta.json').read_bytes())
def sha(data): return hashlib.sha256(data).hexdigest()
def require(condition, error):
    if not condition: raise SystemExit(error)
require(m['schema']==1,'unsupported delta manifest')
data=io.BytesIO()
for i,item in enumerate(m['parts']):
    name=f'v41.delta.part-{i:03}'
    require(name==item['name'],'delta part order mismatch')
    buf=(root/'recovery/v41-parts'/name).read_bytes()
    require(len(buf)==item['bytes'] and sha(buf)==item['sha256'],'delta part changed: '+name)
    data.write(buf)
require(data.tell()==m['delta_bytes'] and sha(data.getbuffer())==m['delta_sha256'],'delta integrity failure')
data.seek(0)
with tarfile.open(fileobj=data,mode='r:') as t:
    items=t.getmembers()
    require(len(items)==2 and {i.name for i in items}=={'python315-metered.wasm.gz','archive-suffix.bin'} and all(i.isfile() for i in items),'invalid delta archive')
    w=t.extractfile('python315-metered.wasm.gz').read()
    d=t.extractfile('archive-suffix.bin').read()
src=root/'fixtures/site-wasi'
a=(src/'research-integrated.zip.gz.v39').read_bytes()
require(sha(a)==m['base_sha256'],'v39 baseline mismatch')
b=bytes.fromhex(m['header_hex'])+a[m['baseline_start']:m['baseline_end']]+d
require(sha(w)==m['module_gzip_sha256'],'native artifact mismatch')
require(len(b)==m['final_archive_bytes'] and sha(b)==m['final_archive_sha256'],'R2 archive mismatch')
(root/'recovered').mkdir(exist_ok=True)
(root/'recovered/l1-runtime-v41.zip.gz').write_bytes(b)
(src/'python315-metered.wasm.gz').write_bytes(w)
print('Verified exact v41 R2 archive',len(b),sha(b))
