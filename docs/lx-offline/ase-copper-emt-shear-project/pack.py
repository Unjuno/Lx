import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='4326d2d246e700fd11ca52e07c742ad030bb1763e23f797754539c7c18fd4ea6'
assert sha(files['model.json'])=='0010a940cdfeb56ab5b1a0df23a97ea27c3cc42af54f23d259e0a896f2624ed1'
with ZipFile('shear.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('shear.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-Cu-EMT-shear','model_sha256':m,'request':{'request_id':'ase-periodic-copper-emt-shear','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
