import json,hashlib,sys,zipfile
from pathlib import Path
from email.parser import BytesParser
base,donor,out=map(Path,sys.argv[1:])
h=lambda b:hashlib.sha256(b).hexdigest()
assert h(base.read_bytes())=="1f9ebd363d980a52e0fa81c32ba31d5d13b6fc12cfe551f8d31b0024487b3362"
assert h(donor.read_bytes())=="fe65b62b1742c8368a1b669bc8d11fd9ad85515efaa8d4456bb88aeaa6416be4"
packages=[("rich","rich-15.0.0",101),("pygments","pygments-2.21.0",343),("markdown_it","markdown_it_py-4.3.0",68),("mdurl","mdurl-0.1.2",7)]
files={}
with zipfile.ZipFile(donor) as z:
 for name,dist,count in packages:
  subset=[n for n in z.namelist() if n.startswith(name+"/") and not n.endswith("/")]
  assert len(subset)==count
  meta=dist+".dist-info/METADATA"
  assert BytesParser().parsebytes(z.read(meta))["Version"]==dist.split("-")[-1]
  for n in subset+[meta]:
   b=z.read(n)
   if n.endswith(".pyc"):assert b[:4].hex()=="520e0d0a"
   files[n]=b
with zipfile.ZipFile(base) as z:old=set(z.namelist())
assert not old.intersection(files)
with out.open("xb") as f:f.write(base.read_bytes())
with zipfile.ZipFile(out,"a") as z:
 for n,b in sorted(files.items()):
  z.writestr(zipfile.ZipInfo(n),b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
with zipfile.ZipFile(base) as orig, zipfile.ZipFile(out) as rem:
 assert rem.testzip() is None and len(rem.namelist())==len(old)+len(files)
 assert all(orig.read(n)==rem.read(n) for n in old)
r={"base":h(base.read_bytes()),"donor":h(donor.read_bytes()),"projected":h(out.read_bytes()),"members_added":len(files),"pinventory":{n:h(b) for n,b in sorted(files.items())}}
print(json.dumps(r,sort_keys=True))
with zipfile.ZipFile(out.with_name("host-libraries.zip"),"x") as z:
 for n,b in sorted(files.items()):z.writestr(zipfile.ZipInfo(n),b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
