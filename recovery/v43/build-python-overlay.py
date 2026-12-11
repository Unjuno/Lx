"""Produce an L1 headless Matplotlib archive; runtime input stays in v41 ZIP format."""
import gzip
import importlib._bootstrap_external as bytecode
import importlib.util
import io
import json
import pathlib
import sys
import zipfile

up, base, out = map(pathlib.Path, sys.argv[1:])
assert sys.version_info[:3] == (3, 15, 2)
install = up / 'build' / 'plot-install'
packages = {}
data = {}
for source in sorted(install.rglob('*')):
    if not source.is_file() or source.is_symlink():
        continue
    rel = pathlib.PurePosixPath(*source.relative_to(install).parts[1:])
    if 'mpl-data' in rel.parts:
        loc = rel.parts.index('mpl-data')
        data['/'.join(rel.parts[loc + 1:])] = source.read_bytes()
    elif not any(p in ('tests', 'testing', '__pycache__') for p in rel.parts) and source.suffix in ('.py', '.json', '.txt', '.mpltstyle', '.mplstyle', '.csv'):
        packages[str(rel)] = source.read_bytes()
for stem in ('cycler', 'pyparsing', 'packaging', 'fonttools'):
    wheel, = (up/'downloads').glob(stem+'-*.whl')
    with zipfile.ZipFile(wheel) as z:
        for n in z.namelist():
            if n.endswith('.py') and 'tests' not in pathlib.PurePosixPath(n).parts:
                packages[n] = z.read(n)
assert len(data) > 50 and 'matplotlibrc' in data and 'fonts/ttf/DejaVuSans.ttf' in data
def patch(name, old, new):
    body = packages[name]
    assert body.count(old) == 1, (name, old)
    packages[name] = body.replace(old,new)
patch('matplotlib/__init__.py', b'    configdir = os.environ.get(\'MPLCONFIGDIR\')', b'    if sys.platform == "wasi":\n        return "/mpl-config"  # No writable cache shared between L1 jobs.\n    configdir = os.environ.get(\'MPLCONFIGDIR\')')
patch('matplotlib/__init__.py', b'    return str(Path(__file__).with_name("mpl-data"))', b'    if sys.platform == "wasi":\n        return "/mpl-data"\n    return str(Path(__file__).with_name("mpl-data"))')
patch('matplotlib/font_manager.py', b'def _load_fontmanager(*, try_read_cache=True):\n    fm_path', b'def _load_fontmanager(*, try_read_cache=True):\n    if sys.platform == "wasi":\n        return FontManager()  # No host font or shared cache writes.\n    fm_path')
rawzip = io.BytesIO()
with zipfile.ZipFile(io.BytesIO(gzip.decompress(base.read_bytes()))) as prev, zipfile.ZipFile(rawzip,'w') as new:
    for info in prev.infolist():
        assert info.filename not in packages
        new.writestr(info,prev.read(info))
    for name, source in sorted(packages.items()):
        assert not name.startswith('/') and '..' not in pathlib.PurePosixPath(name).parts
        if name.endswith('.py'):
            code=compile(source,'/usr/local/lib/python315.zip/'+name,'exec',dont_inherit=True)
            val=bytecode._code_to_hash_pyc(code,importlib.util.source_hash(source),False)
            new.writestr(name+'c',val,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
        else:
            new.writestr(name,source,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
manifest = {}
p=0
for name, payload in sorted(data.items()):
    manifest[name]=[p,len(payload)]
    p+=len(payload)
out.mkdir(parents=True,exist_ok=True)
(out/'python.zip.gz').write_bytes(gzip.compress(rawzip.getbuffer(),compresslevel=6,mtime=0))
(out/'mpl-data.bin').write_bytes(b''.join(data[name] for name in sorted(data)))
(out/'mpl-data.json').write_text(json.dumps(manifest,separators=(',',':'))+'\n')
print('runtime_zip',len(rawzip.getbuffer()),'font_and_style_data',p,'data_entries',len(data),'package_entries',len(packages))
