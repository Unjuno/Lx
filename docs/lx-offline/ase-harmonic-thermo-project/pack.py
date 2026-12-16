import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='498e0b5ae22b92b644df017c48916258e90190ae21ca8044d8c1859311c4e09a'
assert sha(files['model.json'])=='daf2846ebe5b955ae669b8d679075feed03bf9d62d72381c874f403210e6eca7'
with ZipFile('thermo.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('thermo.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-harmonic-thermo','model_sha256':m,'request':{'request_id':'ase-harmonic-thermochemistry','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
