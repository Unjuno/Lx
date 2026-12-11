"""Build the initial CPython/WASI scikit-learn overlay from pinned OSS sources."""
import gzip,importlib._bootstrap_external as bytecode,importlib.util,io,sys,zipfile
from pathlib import Path
up,base,out=map(Path,sys.argv[1:])
assert sys.version_info[:3]==(3,15,2)
src=up/'build/sklearn-linear-install'
def chosen(name):
    p=Path(name)
    return not any(x in ('tests','_build_utils','__pycache__') for x in p.parts) and p.suffix in ('.py','.css','.js','.svg','.json','.txt','.csv')
pk={}
for path in sorted((src/'sklearn').rglob('*')):
    if path.is_file() and chosen(str(path.relative_to(src))):
        pk[str(path.relative_to(src))]=path.read_bytes()
assert 'sklearn/linear_model/_base.py' in pk
# This build intentionally keeps only the root LinearRegression export of the family.
pk['sklearn/linear_model/__init__.py']=b'''# Scoped L1 distribution: exact upstream estimator; other family exports are not bundled.
from ._base import LinearRegression
__all__ = ["LinearRegression"]
'''
# Tree Cython extensions import the genuine private neighbors._quad_tree capsule.
# Public neighbors estimators are outside this profile and have unavailable native dependencies.
pk['sklearn/neighbors/__init__.py']=b'# Scoped L1 distribution: private tree support only.\n'
name='sklearn/utils/fixes.py'
original=pk[name]
assert original.count(b'\nimport scipy.stats\n')==original.count(b'def _mode(a, axis=0):\n')==1
pk[name]=original.replace(b'\nimport scipy.stats\n',b'\n').replace(b'def _mode(a, axis=0):\n',b'def _mode(a, axis=0):\n    import scipy.stats\n')
# No code in the scoped distribution imports fixes.pd; pd_fillna takes pd as a parameter.
# Keep pandas available to users without eagerly importing it for a NumPy-only estimator.
unused_pd = b"try:\n    import pandas as pd\nexcept ImportError:\n    pd = None\n"
assert pk[name].count(unused_pd) == 1
pk[name] = pk[name].replace(unused_pd,b"")
for org in ('joblib','cloudpickle','threadpoolctl','narwhals'):
    file,=(up/'downloads').glob(org+'-*.whl')
    with zipfile.ZipFile(file) as whl:
        for r in whl.namelist():
            if '.dist-info/' in r or not chosen(r):continue
            pk[r]=whl.read(r)
writer=io.BytesIO()
with zipfile.ZipFile(io.BytesIO(gzip.decompress(base.read_bytes()))) as prior, zipfile.ZipFile(writer,'w') as staged:
    for info in prior.infolist():
        if info.filename in pk or (info.filename.endswith('.pyc') and info.filename[:-1] in pk):
            raise ValueError('collision with pinned base: '+info.filename)
        staged.writestr(info,prior.read(info))
    for name,body in sorted(pk.items()):
        if name.endswith('.py'):
            code=compile(body,'/usr/local/lib/python315.zip/'+name,'exec',dont_inherit=True)
            pyc=bytecode._code_to_hash_pyc(code,importlib.util.source_hash(body),False)
            staged.writestr(name+'c',pyc,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        else:
            staged.writestr(name,body,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
out.write_bytes(gzip.compress(writer.getbuffer(),mtime=0,compresslevel=6))
print('entries',len(pk),'raw zip',len(writer.getbuffer()),'compressed',out.stat().st_size)
