"""Compare exact WASI output with stock SciPy readsav + local NumPy, no replay."""
import base64,json,sys
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import numpy as np
from scipy.io import readsav

r=json.load(sys.stdin)
p=Path("input.sav")
assert sha256(p.read_bytes()).hexdigest()==r["source_sha256"]
native=readsav(p,python_dict=True)["arrays"][0]
output=base64.b64decode(r["base64"],validate=True)
assert sha256(output).hexdigest()==r["npz_sha256"]
summary={}
with np.load(BytesIO(output),allow_pickle=False) as z:
    for k,expected in zip("ABCD",native):
        dst=z[k]
        if k=="D":
            assert dst.dtype==np.dtype("S6") and dst.tolist()==expected.tolist()
        else:
            assert dst.dtype==expected.dtype and dst.shape==expected.shape and dst.tobytes()==expected.tobytes()
        summary[k]=[str(dst.dtype),list(dst.shape)]
    power=np.rint(16*np.abs(native[2].astype(np.complex128))**2).astype(np.int64)
    assert np.array_equal(power,z["power_sixteenths"])
    assert z["schema"].item()==b"IDL/ARRAYS"
print(json.dumps(dict(reader=readsav.__module__,fields=summary,power_sixteenths=power.tolist(),npz_sha256=r["npz_sha256"]),sort_keys=True))
