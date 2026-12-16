import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='05b74e71590ad7dff0c0ad8829198ac51022d990e30558452ecac612a42bcb7c'
assert sha(files['model.json'])=='42762c83db885f6fc80020b3153c1e64bbcd0a31352224d73e6f68064f2a1930'
with ZipFile('displaced.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('displaced.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-Cu-EMT-displaced','model_sha256':m,'request':{'request_id':'ase-displaced-fcc-copper-emt','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
