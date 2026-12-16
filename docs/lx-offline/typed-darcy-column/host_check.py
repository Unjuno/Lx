"""Host scientific/typed-array validation, without LX execution."""
import base64,json
from pathlib import Path
from workload import read_workload,solve
from verify_workload import check_results
from make_example import arr
p=Path(__file__).with_name("example.json")
raw=p.read_bytes();cases=read_workload(raw)
ok=check_results(cases,solve(cases))
x=json.loads(raw)["cases"][0];b=base64.b64decode(x["hydraulic_npy_base64"])
def ec(k,v):return {**x,k:v}
def eb(a):return ec("hydraulic_npy_base64",base64.b64encode(a).decode())
reject=[]
for label,y in (
 ("big-endian",eb(b.replace(b"<i2",b">i2"))),
 ("fortran-order",eb(b.replace(b"False",b"True "))),
 ("truncated",eb(b[:-1])),("trailing",eb(b+b"\0")),
 ("wrong-npy-version",eb(b[:6]+b"\x02"+b[7:])),
 ("negative-conductance",ec("hydraulic_npy_base64",arr([-1,2,3],[0,0]))),
 ("bool-head",ec("left_mm",True)),
):
    try:read_workload(json.dumps({"schema":1,"cases":[y]}).encode())
    except ValueError:reject.append(label)
    else:raise AssertionError(label)
print(json.dumps(dict(scope="host NumPy/SciPy; no WASI",certificate=ok,refusals=reject),sort_keys=True))
