import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','POSCAR.txt')}
assert sha(files['main.py'])=='a6201ba0743585005e03fff5896fe8b9ddcbe928618b6f84f6c5e705cbb3a511'
assert sha(files['POSCAR.txt'])=='aee3b6c4b9f979d34a264f57096071963a60e5b62d58ab1caae7744995c87df4'
with ZipFile('poscar.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('poscar.zip').read_bytes());m=sha(files['POSCAR.txt'])
print(json.dumps({'mode':'ASE-POSCAR','model_sha256':m,'request':{'request_id':'ase-poscar-direct-cartesian-text-member','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
