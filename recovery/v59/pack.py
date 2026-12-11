import base64,gzip,hashlib,io,json,sys,zipfile
from pathlib import Path
source,out=map(Path,sys.argv[1:]); p=source/'recovered/v56'; out.mkdir(exist_ok=True,parents=True)
h=lambda x:hashlib.sha256(x).hexdigest()
meta=json.loads((source/'fixtures/site-wasi/runtime-archive.json').read_text())
spec=meta['python']; prev=spec['suffix_overlay']
parts=[(p/n).read_bytes() for n in ['zip-head.bin','zip-tail.bin']]
for part,expected in zip(parts,prev['parts'],strict=True):
 assert len(part)==expected['bytes'] and h(part)==expected['sha256']
base=b''.join(parts)
confirmed=base[:prev['keep_bytes']]+base64.b64decode(prev['suffix_base64'],validate=True)
assert h(confirmed)==spec['compressed_sha256'] and len(confirmed)==spec['compressed_bytes']
raw=gzip.decompress(confirmed); assert h(raw)==spec['zip_sha256']
z=io.BytesIO(raw)
with zipfile.ZipFile(z,'a') as a:
 def replace(paths,name,data):
  for path in paths:
   assert a.namelist().count(path)==1,path
   a.filelist.remove(a.NameToInfo.pop(path))
  a.writestr(zipfile.ZipInfo(name),data.encode(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
 for name in ['sklearn/metrics/_classification.pyc','sklearn/preprocessing/_label.pyc']:
  payload=a.read(name); assert payload[:4]==b'\x52\x0e\x0d\x0a'; print(name,h(payload))
 replace(['sklearn/preprocessing/__init__.py'],'sklearn/preprocessing/__init__.py',
         '"""L1 exposure: selected upstream sklearn preprocessing APIs."""\nfrom ._encoders import OneHotEncoder\nfrom ._label import LabelBinarizer, LabelEncoder\n__all__ = ["OneHotEncoder", "LabelBinarizer", "LabelEncoder"]\n')
 replace(['sklearn/metrics/__init__.pyc'],'sklearn/metrics/__init__.py',
         '"""L1 exposure: selected upstream classification metrics."""\nfrom ._classification import accuracy_score, confusion_matrix, f1_score\n__all__ = ["accuracy_score", "confusion_matrix", "f1_score"]\n')
data=z.getvalue(); new=gzip.compress(data,mtime=0,compresslevel=6)
i=next(j for j,(x,y) in enumerate(zip(base,new)) if x!=y)
suffix=new[i:]
assert 0<len(suffix)<=256*1024, len(suffix)
assert max(len(new),len(data))<=32*2**20
split=len(parts[0]); assert i>=split
spec.update(compressed_bytes=len(new),compressed_sha256=h(new),zip_bytes=len(data),zip_sha256=h(data))
spec['parts']=[dict(bytes=len(b),sha256=h(b)) for b in [new[:split],new[split:]]]
spec['suffix_overlay']={**prev,'keep_bytes':i,'suffix_base64':base64.b64encode(suffix).decode('ascii')}
(out/'runtime-archive.json').write_text(json.dumps(meta,separators=(',',':'))+'\n')
print('candidate',spec['compressed_bytes'],spec['zip_bytes'],len(suffix),spec['compressed_sha256'])
