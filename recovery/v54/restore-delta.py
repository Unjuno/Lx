"""Recover byte-identical spatial distance runtime from verified L1 v52 inputs."""
import gzip,hashlib,json,subprocess,sys
from pathlib import Path
src,dest=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok, msg):
    if not ok: raise SystemExit(msg)
native=dest/'fixtures/site-wasi/python315-metered.wasm.gz'
old=dest/'recovered/v52'
out=dest/'recovered/v54';out.mkdir()
m=json.loads((src/'parts.json').read_text())
def unpack(name):
    group=m[name]
    segments=[]
    for i,p in enumerate(group['parts']):
        key=f'{name}.part-{i:03}'
        b=(src/'parts'/key).read_bytes()
        need(p['name']==key and len(b)==p['bytes'] and sha(b)==p['sha256'],'bad delta part: '+key)
        segments.append(b)
    data=b''.join(segments)
    need(len(data)==group['bytes'] and sha(data)==group['sha256'],'bad delta: '+name)
    return data
base,patch,target=(out/n for n in ('basis.wasm','patch.zst','restored.wasm'))
b=gzip.decompress(native.read_bytes());need(sha(b)==m['wasm_basis_sha256'],'bad v52 WASM')
base.write_bytes(b)
patch.write_bytes(unpack('wasm.patch'))
subprocess.run(['zstd','-q','-d','-f','--patch-from='+str(base),str(patch),'-o',str(target)],check=True)
b=target.read_bytes();need(sha(b)==m['wasm_sha256'],'bad restored WASM')
native.write_bytes(gzip.compress(b,compresslevel=6,mtime=0))
for p in (base,patch,target): p.unlink()
head=(old/'zip-head.bin').read_bytes()
tail=(old/'zip-tail.bin').read_bytes()
need(sha(tail)==m['zip_tail_basis_sha256'],'bad v52 ZIP tail')
tail=tail[:m['zip_tail_prefix']]+unpack('zip.suffix')
p=json.loads((src/'source/fixtures/site-wasi/runtime-archive.json').read_text())['python']
for key,segment,spec in zip(('zip-head','zip-tail'),(head,tail),p['parts'],strict=True):
    need(len(segment)==spec['bytes'] and sha(segment)==spec['sha256'],'bad ZIP segment')
    (out/(key+'.bin')).write_bytes(segment)
gz=head+tail;need(len(gz)==p['compressed_bytes'] and sha(gz)==p['compressed_sha256'],'bad full compressed ZIP')
raw=gzip.decompress(gz);need(len(raw)==p['zip_bytes'] and sha(raw)==p['zip_sha256'],'bad ZIP')
print('Verified exact spatial distance native WASM and both Python archive segments.')
