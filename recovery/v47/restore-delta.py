"""Recover byte-identical v47 native code and package archive from verified v43 inputs."""
import gzip,hashlib,json,subprocess,sys
from pathlib import Path
src,dest=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def check(expr,msg):
    if not expr: raise SystemExit(msg)
native=dest/'fixtures/site-wasi/python315-metered.wasm.gz'
archive=dest/'recovered/v47'
archive.mkdir()
m=json.loads((src/'parts.json').read_text())
def unpack(name):
    group=m[name]
    parts=[]
    for i,p in enumerate(group['parts']):
        key=f'{name}.part-{i:03}'
        b=(src/'parts'/key).read_bytes()
        check(p['name']==key and len(b)==p['bytes'] and sha(b)==p['sha256'],'bad delta part '+key)
        parts.append(b)
    b=b''.join(parts)
    check(len(b)==group['bytes'] and sha(b)==group['sha256'],'bad complete delta '+name)
    return b
basis=archive/'basis.wasm'
base_native=gzip.decompress(native.read_bytes())
check(sha(base_native)=='47d26a89066060ced0a4cc17a46d3f50a77c62772f012784fe9ebaee9888efee','bad native v43 basis')
basis.write_bytes(base_native)
patch=archive/'patch.zst'
target=archive/'v47.wasm'
patch.write_bytes(unpack('wasm.patch'))
subprocess.run(['zstd','-q','-d','-f','--patch-from='+str(basis),str(patch),'-o',str(target)],check=True)
wasm=target.read_bytes()
check(sha(wasm)=='4b0b86b72d03df16204868700345f97c2c77f04c095cc53ad71a30fcfa2386e2','native v47 hash mismatch')
native.write_bytes(gzip.compress(wasm,compresslevel=6,mtime=0))
for x in (basis,patch,target):x.unlink()
baseline=(dest/'recovered/v43/python-gzip.recovered').read_bytes()
check(sha(baseline)=='25644f83552d4f0125e00f82df282e7319a8e5bf98c41feaf53a8d316828d30a','v43 ZIP basis mismatch')
data=baseline[:27850000]+unpack('zip.suffix')
spec=json.loads((src/'source/fixtures/site-wasi/runtime-archive.json').read_text())['python']
check(len(data)==spec['compressed_bytes'] and sha(data)==spec['compressed_sha256'],'compressed v47 hash mismatch')
b=gzip.decompress(data)
check(len(b)==spec['zip_bytes'] and sha(b)==spec['zip_sha256'],'inflated v47 hash mismatch')
offset=0
for tag,p in zip(['zip-head','zip-tail'],spec['parts'],strict=True):
    part=data[offset:offset+p['bytes']];offset+=len(part)
    check(sha(part)==p['sha256'],'segment mismatch '+tag)
    (archive/(tag+'.bin')).write_bytes(part)
check(offset==len(data),'unused split bytes')
print('Verified exact v47 native WASM and both pinned Python archive segments.')
