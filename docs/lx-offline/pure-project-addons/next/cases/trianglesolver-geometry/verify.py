"""Independent elementary-geometry oracle, without trianglesolver."""
from hashlib import sha256
import json
import math
import sys

source=b'{"triangles":[{"mode":"sss","sides":[3,4,5]},{"mode":"sas","sides":[5,7],"included_degrees":60},{"mode":"sss","sides":[6,8,10]}]}\n'
raw=sys.stdin.buffer.read(4000)
assert 0<len(raw)<4000 and raw.endswith(b"\n") and raw.count(b"\n")==1
doc=json.loads(raw)
assert set(doc)=={"schema","python_platform","version","input_sha256","triangles","degenerate_rejected"}
assert (doc["schema"],doc["python_platform"],doc["version"],doc["input_sha256"])==(
    "lx.triangle-geometry/v1","wasi","1.2",sha256(source).hexdigest())
assert doc["degenerate_rejected"] is True
a,b=math.degrees(math.atan2(3,4)),math.degrees(math.atan2(4,3))
height=5*math.sqrt(3)/2
u=math.degrees(math.atan2(height,7-2.5))
expected=[("sss",[3,4,5,a,b,90,6]),("sas",[5,7,math.hypot(7-2.5,height),u,120-u,60,7*height/2]),
          ("sss",[6,8,10,a,b,90,24])]
max_err=0.0
assert len(doc["triangles"])==len(expected)
for result,(kind,want) in zip(doc["triangles"],expected):
    assert set(result)=={"mode","sides","angles_deg","area"} and result["mode"]==kind
    assert len(result["sides"])==len(result["angles_deg"])==3
    got=[*result["sides"],*result["angles_deg"],result["area"]]
    assert all(type(v) in (int,float) and math.isfinite(v) for v in got)
    max_err=max(max_err,max(abs(v-w) for v,w in zip(got,want)))
assert max_err<1e-10
print(json.dumps({"cases":3,"verified_numeric_values":21,"max_absolute_error":max_err,"stdout_sha256":sha256(raw).hexdigest()}))
