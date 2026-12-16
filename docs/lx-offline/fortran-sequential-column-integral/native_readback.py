"""Unmodified desktop SciPy FortranFile file backend validates adapted output."""
import base64,json,sys,tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.io import FortranFile,FortranEOFError

item=json.load(sys.stdin)
raw=base64.b64decode(item["binary_base64"],validate=True)
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/"native.bin";path.write_bytes(raw)
    rows=[]
    with FortranFile(path,mode="r",header_dtype=np.dtype("<u4")) as f:
        for dtype in ["u1","u1","<i8","<i4","<i8","<i8","u1"]:
            rows.append(f.read_record(dtype))
        try: f.read_record("u1")
        except FortranEOFError: pass
        else: raise AssertionError("Unconsumed data")
    assert rows[0].tobytes()[:4]==b"LXFR" and rows[1].tobytes()==b"integral=1/4000-kg/m2;covered=mm"
    regenerated=Path(folder)/"native-reencoded.bin"
    with FortranFile(regenerated,mode="w",header_dtype=np.dtype("<u4")) as f:
        for row in rows:f.write_record(row)
    assert regenerated.read_bytes()==raw
    print(json.dumps(dict(reader=FortranFile.__module__,digest=sha256(raw).hexdigest(),byte_identical_native_write=True,
                      ids=rows[2].tolist(),integral=rows[5].tolist(),coverage=rows[4].tolist(),observed=rows[6].tolist()),sort_keys=True))
