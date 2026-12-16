"""Labeled temperatures from a bounded NetCDF4 dataset via genuine xarray."""
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import sys
import zipfile

os.environ["H5NETCDF_READ_BACKEND"] = "pyfive"
if sys.platform == "wasi":
    sys.path[:0] = ["/work/project.zip", "/work/dependencies.zip"]

import h5netcdf
import numpy as np
import pandas as pd
import pyfive
import xarray as xr

PIN = "0f8d5ca8f0478f4eb2b78261f95d70b3fadadcb32114905678f072c69b423a85"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def floating(values):
    return [float(value) if np.isfinite(value) else None for value in values]


def analyze(raw, wanted_depth=(70,20,40), wanted_hour=(24,6,18)):
    require(type(raw) is bytes and len(raw)==12856 and sha256(raw).hexdigest()==PIN, "reviewed fixture")
    with h5netcdf.File(BytesIO(raw), "r", backend="pyfive") as native:
        temp = native.variables["temperature"]
        require(native.backend=="pyfive" and temp.compression=="gzip" and temp.shuffle
                and temp.attrs["_FillValue"]==-9999, "Pyfive / source encoding")
    with xr.open_dataset(BytesIO(raw), engine="h5netcdf", decode_times=False, mask_and_scale=True,
                         chunks=None, backend_kwargs={"lock":False}) as f:
        require(set(f.dims)=={"depth","hour"} and set(f.coords)=={"depth","hour"}
                and set(f.data_vars)=={"temperature"}, "schema")
        require(f.temperature.attrs.get("units")=="degC" and f.temperature.dims==("depth","hour"),
                "field units/order")
        require(f.temperature.shape==(4,5) and f.temperature.dtype.kind=="f", "CF mask decoding")
        selected=f.temperature.sel(depth=list(wanted_depth),hour=list(wanted_hour)).load()
        require(tuple(selected.depth.values.tolist())==tuple(wanted_depth)
                and tuple(selected.hour.values.tolist())==tuple(wanted_hour), "selection ordering")
        result = xr.Dataset(
            data_vars=dict(count=selected.count("depth").astype(np.int64),
                           mean=selected.mean("depth",skipna=True).astype(np.float64),
                           total=selected.sum("depth",skipna=True,min_count=1).astype(np.float64)),
            coords=dict(hour=selected.hour),
        )
        # Include the selected typed field so that the archive can be verified without xarray.
        return dict(depths=selected.depth.values.tolist(), hours=result.hour.values.tolist(),
                    selected=[floating(row) for row in selected.values],
                    count=result["count"].values.tolist(), mean=floating(result["mean"].values),
                    total=floating(result["total"].values),
                    dtypes=[str(result[k].dtype) for k in ("count","mean","total")],
                    raw_sha256=sha256(raw).hexdigest(), encoding="NetCDF4 + shuffle + DEFLATE",
                    unit=f.temperature.attrs["units"], backend="h5netcdf/Pyfive")


def main():
    require(xr.__version__=="2026.9.0" and h5netcdf.__version__=="1.8.3"
            and pyfive.__version__=="1.2.0", "package versions")
    if sys.platform=="wasi":
        require(pd.__version__=="3.1.0" and np.__version__=="2.5.4", "WASI versions")
        require(all("python315.zip/" in str(mod.__file__) for mod in (xr,pd,np)), "base origins")
        require("project.zip/" in h5netcdf.__file__ and "project.zip/" in pyfive.__file__,
                "NetCDF origins")
        from pandas.io.common import _maybe_memory_map
        require("mmap" not in sys.modules, "unexpected mmap provider")
        require(_maybe_memory_map(BytesIO(b"readable"),False)[1] is False, "ordinary byte-stream input")
        try:
            _maybe_memory_map(BytesIO(b"readable"),True)
        except NotImplementedError as exc:
            require(str(exc)=="memory_map=True requires mmap","mmap refusal")
        else:
            raise ValueError("mmap request silently accepted")
        require(not ({"h5py","h5pyd","netCDF4","fsspec","dask"} & sys.modules.keys()),
                "unexpected backend")
        with zipfile.ZipFile("/work/dependencies.zip") as dep:
            data=dep.read("fixtures/labeled.nc")
    else:
        data=Path("labeled.nc").read_bytes()
    result=analyze(data)
    print(json.dumps(dict(result=result, xarray=xr.__version__,pandas=pd.__version__,
                          numpy=np.__version__,pyfive=pyfive.__version__,
                          h5netcdf=h5netcdf.__version__),sort_keys=True,separators=(",",":"),allow_nan=False))


if __name__=="__main__":
    main()
