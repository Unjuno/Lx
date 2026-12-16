"""Unmodified desktop SciPy compressed reader + genuine native NumPy readback."""
from base64 import b64decode
from hashlib import sha256
import io,json,sys,tempfile
from pathlib import Path
from scipy.io import readsav
import numpy as np
record=json.load(sys.stdin)
p=Path("input.sav")
assert sha256(p.read_bytes()).hexdigest()==record["input_sha256"]
with tempfile.TemporaryDirectory(dir=Path.cwd()) as d:
    doc=readsav(p,python_dict=True,uncompressed_file_name=str(Path(d)/"inflated.sav"))
blob=b64decode(record["base64"],validate=True)
assert sha256(blob).hexdigest()==record["npz_sha256"]
with np.load(io.BytesIO(blob),allow_pickle=False) as z:
    for key,dt in [("i8u","u1"),("f32",">f4"),("c64",">c16"),("array5d",">f4")]:
        a=np.asarray(doc[key],dtype=dt);b=z[key]
        assert b.dtype==a.dtype and b.shape==a.shape and b.tobytes()==a.tobytes()
    v=doc["array5d"].reshape(-1,5)
    assert np.array_equal(z["last_axis_sum_quarters"],np.rint(v*4).astype(np.int64).sum(axis=0))
    assert np.array_equal(z["last_axis_nonzero"],np.count_nonzero(v,axis=0))
print(json.dumps(dict(native_reader=readsav.__module__,archive_sha256=record["npz_sha256"],independent_native_exact=True),sort_keys=True))
