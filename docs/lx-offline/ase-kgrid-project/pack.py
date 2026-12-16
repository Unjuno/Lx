import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='c6dffaa5ac0c74dc2ceabf2009d3ddc9a01d5c567111be0e26e6d366ee7f01a3'
assert sha(files['model.json'])=='ed7ca2824112942d739fdc043a67631041e2a819339b5cff33e32e6ee650551f'
with ZipFile('kgrid.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('kgrid.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-kgrid','model_sha256':m,'request':{'request_id':'ase-slab-monkhorst-pack','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
