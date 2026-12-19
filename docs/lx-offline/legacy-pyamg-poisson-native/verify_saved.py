"""Independent 64x64 stencil check of stored output, not an execution."""
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
from math import fsum,isfinite,sqrt
from pathlib import Path
import gzip,json
p=Path(__file__).resolve().parent
e=json.loads((p/"host-evidence.json").read_bytes())
pins=json.loads((p/"wheel-pin.json").read_bytes())
def need(ok,s):
    if not ok:raise ValueError(s)
need(pins["version"]=="5.3.0" and pins["sha256"]=="2a69c7974b26b1d5cd5bc0e371c565239199e9032b2ceb97190d492cd6498367","original package pin")
need(e["guest_starts"]==e["site_calls"]==0 and e["native_stats"]["platform"]=="linux" and e["native_stats"]["pyamg"]=="5.3.0",
    "wrong stored native scope")
encoded=(p/"solution.json.gz.b64").read_bytes().strip()
need(len(encoded)<35000,"large solution encoding")
with gzip.GzipFile(fileobj=BytesIO(b64decode(encoded,validate=True))) as f:b=f.read(100001)
need(len(b)<100001 and len(b)==e["solution_bytes"] and sha256(b).hexdigest()==e["solution_sha256"],"wrong solution digest")
x=json.loads(b); n=64
need(len(x)==n*n and all(type(v) in (int,float) and isfinite(v) for v in x),"invalid solution vector")
sq=[];rhs=[]
for i in range(n):
  for j in range(n):
    k=i*n+j
    val=4*x[k]
    expected=0
    for u,v in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
      if 0<=u<n and 0<=v<n: val-=x[u*n+v]
      else: expected+=1
    rhs.append(expected);sq.append((val-expected)**2)
r=sqrt(fsum(sq)/fsum(v*v for v in rhs)); m=max(abs(v-1) for v in x)
need(e["unknowns"]==len(x)==4096 and e["matrix_entries"]==5*n*n-4*n==20224,"mesh mismatch")
need(sum(rhs)==e["rhs_sum"]==256 and sum(v*v for v in rhs)==e["rhs_norm_squared"]==264,"rhs mismatch")
need(r<1e-9 and m<1e-7 and abs(r-e["independent_stencil_relative_residual"])<1e-14 and
 abs(m-e["max_solution_error"])<1e-14,"residual/point failure")
need(len(e["native_stats"]["pyamg_native_extension_modules"])==8,"unexpected extension closure")
print(json.dumps({"unknowns":len(x),"relative_residual":r,"max_solution_error":m,"guest_starts":0,"site_calls":0,"scope":"native saved output; no LX/WASI claim"},sort_keys=True))
