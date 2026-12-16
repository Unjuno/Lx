import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='6aa224f34349f569197572650ce6136b6982baf70ea35c9b9024349ffd06ae50'
assert sha(files['model.json'])=='79f319088ebaa9376799a79af2f12a36b4ac429e5c4d665f485a7d5cdf9297f2'
with ZipFile('copper.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('copper.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-Cu-EMT','model_sha256':m,'request':{'request_id':'ase-periodic-copper-emt','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
