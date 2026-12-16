import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='76fc700a4e53d64513f96eef6c4a598b3849e388ce3b18d9dc7123ab447bf168'
assert sha(files['model.json'])=='9721a912cf4666ddd8530e4131fc20573bb4b29abdd4cd1549973929f4407a31'
with ZipFile('morse.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('morse.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-Morse','model_sha256':m,'request':{'request_id':'ase-morse-bond-curve-standard-energy','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
