"""Original Linux scientific fixture: synchronous Dask integer sum."""
import json
import os
import sys
if sys.platform=="wasi":
    os.environ["DASK_CONFIG"]="/work/.no-dask-user-config"
import dask
import dask.array as da
import numpy as np
assert dask.__version__=="2025.5.1", "incorrect original Dask version"
a=da.arange(100000,chunks=8192,dtype=np.int64)
v=int(a.sum().compute(scheduler="synchronous"))
assert v==4999950000
print(json.dumps({"case":"dask","dask":dask.__version__,"numpy":np.__version__,"platform":sys.platform,
                  "records":int(a.size),"chunks":a.npartitions,"sum":v},sort_keys=True))
