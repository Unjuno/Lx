import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='78cb03e98e6c2f211b110714aa9e7e65a4aae47b88fe18747f75e6e73467b046'
assert sha(files['model.json'])=='43d3996773158b2ae1d1d2b2925e290b1af532e91ad6d39cb4231bbf552ba421'
with ZipFile('mic.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('mic.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-MIC','model_sha256':m,'request':{'request_id':'ase-skew-minimum-image','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
