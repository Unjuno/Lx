"""Original desktop SciPy public Level-4 reader/writer verifies exact output."""
from io import BytesIO
from base64 import b64decode
from hashlib import sha256
import json,sys
import numpy as np
from scipy.io import loadmat,savemat

r=json.load(sys.stdin)
out=b64decode(r["base64"],validate=True)
m=loadmat(BytesIO(out),squeeze_me=False,chars_as_strings=False)
assert list(m)==["tags","gain","signal_cal","energy"]
assert [a.dtype for a in m.values()]==list(map(np.dtype,["<i2","<f4","<c8","<f8"]))
fresh=BytesIO();savemat(fresh,m,format="4")
assert fresh.getvalue()==out and sha256(out).hexdigest()==r["output_sha256"]
print(json.dumps(dict(original_reader=loadmat.__module__,reencoded_exact=True,typed=[[k,str(v.dtype),list(v.shape)] for k,v in m.items()],
                      mat_sha256=r["output_sha256"]),sort_keys=True))
