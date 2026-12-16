import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='6a5a6f4e39e7d05621bde1fbaf431e795161b76d22135e57c0dba1fce4c94a26'
assert sha(files['model.json'])=='3c6840fdeb5cac47716d7c4a731c7868ceb2bfc92e223c7cfb1c7a5cffd19746'
with ZipFile('dos.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('dos.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-DOS','model_sha256':m,'request':{'request_id':'ase-spin-gaussian-dos-readonly-home','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
