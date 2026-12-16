import hashlib,json
from pathlib import Path
from zipfile import ZipFile,ZipInfo
sha=lambda b:hashlib.sha256(b).hexdigest()
files={n:Path(n).read_bytes() for n in ('main.py','model.json')}
assert sha(files['main.py'])=='3f64143fd69f79786086080f40a88b081ec134e31434242f07cafa1fc35ff039'
assert sha(files['model.json'])=='7e132c98900a28d6f3f6abd7d915236d562a68fdfe3914294285bd90ce84f183'
with ZipFile('rdf.zip','x') as z:
 for n,b in sorted(files.items()):
  i=ZipInfo(n,(1980,1,1,0,0,0)); i.create_system=3;i.external_attr=0o100444<<16
  z.writestr(i,b)
p=sha(Path('rdf.zip').read_bytes());m=sha(files['model.json'])
print(json.dumps({'mode':'ASE-RDF','model_sha256':m,'request':{'request_id':'ase-periodic-mixed-species-rdf','project_id':p,'entry_module':'main','argv':[m]}},sort_keys=True))
