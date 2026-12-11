import base64,hashlib,io,json,sys
from pathlib import Path
from PIL import Image
meta,output=sys.argv[1:]
m=json.loads(meta)
b=base64.b64decode(sys.stdin.buffer.read().strip(),validate=True)
d=hashlib.sha256(b).hexdigest()
assert 0<len(b)<=65536 and len(b)==m["bytes"] and d==m["sha256"]
a=Image.open(io.BytesIO(b));assert a.format=="PNG" and a.size==(200,150);a.verify()
a=Image.open(io.BytesIO(b));a.load();assert a.size==(m["width"],m["height"])
if output!='-': Path(output).write_bytes(b)
print(json.dumps({"bytes":len(b),"sha256":d,"size":list(a.size)}))
