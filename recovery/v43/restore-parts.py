"""Apply versioned, hash-verified delta files to the exact v41 basis."""
import gzip,hashlib,json,subprocess,sys
from pathlib import Path
src,dest=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def check(expr,msg):
    if not expr: raise SystemExit(msg)
archive=dest/'recovered'/'v43'
archive.mkdir(parents=True,exist_ok=False)
m=json.loads((src/'parts.json').read_text())
for key in ('python-gzip','wasm','fonts'):
    v=m[key]
    blocks=[]
    for i,p in enumerate(v['parts']):
        name=f'{key}.part-{i:03}'
        check(name==p['name'],'part name/order mismatch')
        b=(src/'parts'/name).read_bytes()
        check(len(b)==p['bytes'] and sha(b)==p['sha256'],'corrupt part '+name)
        blocks.append(b)
    data=b''.join(blocks)
    check(len(data)==v['bytes'] and sha(data)==v['sha256'],'bad group '+key)
    (archive/(key+'.patch' if key!='fonts' else 'fonts.bin')).write_bytes(data)
wasm=dest/'fixtures/site-wasi/python315-metered.wasm.gz'
basis={'python-gzip':dest/'recovered/l1-runtime-v41.zip.gz','wasm':wasm}
for key,old in basis.items():
    base=archive/'basis'
    base.write_bytes(gzip.decompress(old.read_bytes()))
    target=archive/(key+'.recovered')
    subprocess.run(['zstd','-q','-d','-f','--patch-from='+str(base),str(archive/(key+'.patch')),'-o',str(target)],check=True)
    base.unlink()
spec=json.loads((src/'source/fixtures/site-wasi/runtime-archive.json').read_text())
native=(archive/'wasm.recovered').read_bytes()
check(sha(native)=='47d26a89066060ced0a4cc17a46d3f50a77c62772f012784fe9ebaee9888efee','WASM mismatch')
wasm.write_bytes(gzip.compress(native,compresslevel=6,mtime=0))
for name,s in [('python-gzip.recovered',spec['python']),('fonts.bin',spec['fonts'])]:
    data=(archive/name).read_bytes()
    check(len(data)==s['compressed_bytes'] and sha(data)==s['compressed_sha256'],'compressed hash mismatch '+name)
    b=gzip.decompress(data)
    check(len(b)==s['zip_bytes'] and sha(b)==s['zip_sha256'],'inflated hash mismatch '+name)
    if name.startswith('python'):
        offset=0
        for tag,p in zip(['zip-head','zip-tail'],s['parts'],strict=True):
            part=data[offset:offset+p['bytes']];offset+=len(part)
            check(sha(part)==p['sha256'],'segment mismatch '+tag)
            (archive/(tag+'.bin')).write_bytes(part)
        check(offset==len(data),'unused split bytes')
print('Verified exact v43 native WASM and all three runtime objects.')
