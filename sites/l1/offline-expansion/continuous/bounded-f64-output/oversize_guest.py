"""Lossless bounded stdout serialization of a computed f64LE field."""
import base64
import hashlib
import json
import zlib
import numpy as np

import sys

with open("/work/dataset.bin","rb") as source:
    input_bytes=source.read(65537)
assert len(input_bytes)==65536 and hashlib.sha256(input_bytes).hexdigest()=="67456183f8bf1939f3abca01c1ea96fd80d69f4e58f9caaf0579d9ea25ea54d8"
field=np.frombuffer(input_bytes,dtype="<f8").reshape((128,64))
assert field.shape==(128,64) and field.dtype==np.float64 and np.isfinite(field).all()
assert ((field>=1.)&(field<2.)).all()
raw=np.asarray(field,dtype="<f8",order="C").tobytes(order="C")
assert len(raw)==65536
compressed=zlib.compress(raw,level=9)
packet={"protocol":"lx-f64-array-inline-v1","shape":[128,64],"dtype":"<f8","order":"C",
    "raw_bytes":len(raw),"raw_sha256":hashlib.sha256(raw).hexdigest(),
    "encoding":"zlib+base64","compressed_bytes":len(compressed),
    "compressed_sha256":hashlib.sha256(compressed).hexdigest(),
    "data":base64.b64encode(compressed).decode("ascii")}
line=json.dumps(packet,allow_nan=False,sort_keys=True,separators=(",",":"))
if len(line.encode("ascii"))+1>4000:
    print(f"export_refused raw={len(raw)} compressed={len(compressed)} packet={len(line.encode('ascii'))+1} cap=4000",file=sys.stderr,flush=True)
assert len(line.encode("ascii"))+1<=4000,"complete output envelope exceeds pinned offline stdout ceiling"
print(line,flush=True)
