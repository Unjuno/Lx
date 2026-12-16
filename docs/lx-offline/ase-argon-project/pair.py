import gzip,hashlib,io,json,sys
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

def sha(x):return hashlib.sha256(x).hexdigest()

wasm,donor,wheel,out=map(Path,sys.argv[1:])
w=wasm.read_bytes(); z0=gzip.decompress(donor.read_bytes()); a=wheel.read_bytes()
assert sha(w)=='9aad004e94bcf47c9b199ccfce0a3d4afb146efcf3ecb2549d4b1b8e5e9c29a7'
assert sha(z0)=='ecb7536bb21eaab4a11e80769e33ee4a91b891d0a6e666db33e51cfadb02f1db'
assert sha(a)=='f9a5295e1154da355af04726d001fa76a311c076616d98e49cd9f34fc3afe188'
mods=['scipy.spatial._ckdtree','scipy.sparse._sparsetools','scipy.sparse._csparsetools']+[
'scipy.sparse.csgraph.'+n for n in ('_shortest_path','_traversal','_min_spanning_tree','_flow','_matching','_reordering','_tools')]
# _tools may be retained as Python source instead of linked, so verify both boundaries.
with ZipFile(io.BytesIO(z0)) as base:
 for n in mods: assert n.encode()+bytes([0]) in w or n.replace('.','/')+'.py' in base.namelist(),n
 assert b'1.18.1' in base.read('scipy/version.py')
 assert not any(p.startswith(('ase/','scipy/spatial/')) for p in base.namelist())
data=io.BytesIO(z0)
def add(target,n,b):
 f=ZipInfo(n,(1980,1,1,0,0,0)); f.create_system=3; f.external_attr=0o100444<<16
 target.writestr(f,b,compress_type=ZIP_DEFLATED,compresslevel=6)
with ZipFile(io.BytesIO(a)) as ase,ZipFile(data,'a') as dest:
 paths=set(dest.namelist())
 add(dest,'scipy/spatial/__init__.py',b'"""L1 SciPy spatial subset: the upstream cKDTree only."""\nfrom ._ckdtree import cKDTree\n__all__ = ["cKDTree"]\n')
 for n in ase.namelist():
  assert n.startswith(('ase/','ase-3.25.0.dist-info/')) and all(k not in ('','.','..') for k in n.split('/')),n
  assert n not in paths,n
  add(dest,n,ase.read(n))
  paths.add(n)
raw=data.getvalue()
assert len(raw)<=32*1024*1024
with ZipFile(io.BytesIO(z0)) as previous,ZipFile(io.BytesIO(raw)) as current:
 for n in previous.namelist():assert current.read(n)==previous.read(n),n
with out.open('xb') as f:f.write(raw)
print(json.dumps({"wasm_sha256":sha(w),"base_zip_sha256":sha(z0),"wheel_sha256":sha(a),"pair_zip_sha256":sha(raw),"bytes":len(raw),"module_count_static_checks":len(mods),"guest_executed":False},sort_keys=True))
