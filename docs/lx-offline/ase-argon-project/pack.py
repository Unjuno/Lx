import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='23e35387fb1220eda50c9604e588b56c8e92e89bd202e4d8e757cd18927b4035'
assert sha(files['model.json'])=='92d028a11e056b02f91e316795a03a3035a46ef64784aae2e9880bc34977b341'
with ZipFile('argon.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('argon.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-Ar2','model_sha256':m,'request':{'request_id':'ase-argon-dimers-readonly-directory','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
