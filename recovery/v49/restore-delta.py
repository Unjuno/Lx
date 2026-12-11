"""Recover byte-identical v49 native code and package archive from verified v47 inputs."""
import gzip,hashlib,json,subprocess,sys
from pathlib import Path
src,dest=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def check(expr,msg):
    if not expr: raise SystemExit(msg)
native=dest/'fixtures/site-wasi/python315-metered.wasm.gz'
archive=dest/'recovered/v49'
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
check(sha(base_native)=='4b0b86b72d03df16204868700345f97c2c77f04c095cc53ad71a30fcfa2386e2','bad native v47 basis')
basis.write_bytes(base_native)
patch=archive/'patch.zst'
target=archive/'v49.wasm'
patch.write_bytes(unpack('wasm.patch'))
subprocess.run(['zstd','-q','-d','-f','--patch-from='+str(basis),str(patch),'-o',str(target)],check=True)
wasm=target.read_bytes()
check(sha(wasm)=='b8a646b5fba1e48be1a91c1b3b3708f46ed53431e0f0a2fecb2e0a8750742806','native v49 hash mismatch')
native.write_bytes(gzip.compress(wasm,compresslevel=6,mtime=0))
for x in (basis,patch,target):x.unlink()
baseline=b''.join((dest/'recovered/v47'/name).read_bytes() for name in ('zip-head.bin','zip-tail.bin'))
check(sha(baseline)=='d84de36a8237e20cb29b32a92e9c4b120d3790588abb29d1e8a42c361eaaf838','v47 ZIP basis mismatch')
data=baseline[:27870000]+unpack('zip.suffix')
spec=json.loads((src/'source/fixtures/site-wasi/runtime-archive.json').read_text())['python']
check(len(data)==spec['compressed_bytes'] and sha(data)==spec['compressed_sha256'],'compressed v49 hash mismatch')
b=gzip.decompress(data)
check(len(b)==spec['zip_bytes'] and sha(b)==spec['zip_sha256'],'inflated v49 hash mismatch')
offset=0
for tag,p in zip(['zip-head','zip-tail'],spec['parts'],strict=True):
    part=data[offset:offset+p['bytes']];offset+=len(part)
    check(sha(part)==p['sha256'],'segment mismatch '+tag)
    (archive/(tag+'.bin')).write_bytes(part)
check(offset==len(data),'unused split bytes')
print('Verified exact v49 native WASM and both pinned Python archive segments.')
