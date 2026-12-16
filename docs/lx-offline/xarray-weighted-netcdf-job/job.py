"""Bounded coordinate-select/weighted-reduction ordinary LX job."""
from base64 import b64decode, b64encode
from hashlib import sha256
from io import BytesIO
import json
import os
import re
import zipfile

os.environ["H5NETCDF_READ_BACKEND"]="pyfive"
import h5netcdf
import numpy as np
import xarray as xr


def require(ok, why):
    if not ok:
        raise ValueError(why)


def pairs(items):
    obj=dict(items)
    require(len(obj)==len(items),"duplicate request key")
    return obj


def vector(value, lo, hi, size):
    require(type(value) is list and 1<=len(value)<=size and
            all(type(x) is int and lo<=x<=hi for x in value), "integer vector")
    return value


def request(raw):
    require(type(raw) is bytes and 1<=len(raw)<=2048,"request byte cap")
    a=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)
    require(type(a) is dict and set(a)=={"dimension","columns","variable","rows","labels","weights"},
            "request keys")
    names=[a[k] for k in ("dimension","columns","variable")]
    require(all(type(n) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}",n) for n in names)
            and len(set(names))==3,"variable and dimensions")
    signed=(-2**31,2**31-1)
    rows=vector(a["rows"],*signed,4)
    labels=vector(a["labels"],*signed,6)
    weights=vector(a["weights"],1,10**6,4)
    require(len(rows)==len(weights) and len(set(rows))==len(rows)
            and len(set(labels))==len(labels), "selection uniqueness and weight alignment")
    return a


def analyze(raw, raw_request):
    require(type(raw) is bytes and 8<len(raw)<=65536 and raw[:8]==b"\x89HDF\r\n\x1a\n",
            "bounded HDF5/NetCDF4 bytes")
    q=request(raw_request)
    dim,col,var=(q[k] for k in ("dimension","columns","variable"))
    with h5netcdf.File(BytesIO(raw),"r",backend="pyfive") as native:
        require(native.backend=="pyfive" and not native.groups and
                set(native.dimensions)=={dim,col} and set(native.variables)=={dim,col,var},
                "flat two-dimensional schema")
        require(not any(d.isunlimited() for d in native.dimensions.values()),"unlimited dimensions unsupported")
        a,b,m=(native.variables[k] for k in (dim,col,var))
        require(a.dimensions==(dim,) and b.dimensions==(col,) and m.dimensions==(dim,col)
                and 1<=a.shape[0]<=12 and 1<=b.shape[0]<=16,
                "dimension order or size")
        require(all(v.dtype.kind=="i" and v.dtype.itemsize==4 for v in (a,b,m)),"signed Int32 input")
        require(set(m.attrs)<={"units","_FillValue"} and
                set(a.attrs)<={"units"} and set(b.attrs)<={"units"}, "unsupported coordinate or data encoding")
        fill=m.attrs.get("_FillValue")
        require(isinstance(fill,np.signedinteger) and fill.dtype.itemsize==4,"Int32 _FillValue required")
        chunks=m.chunks
        require(m.compression in (None,"gzip") and
                (chunks is None or (len(chunks)==2 and all(1<=x<=y for x,y in zip(chunks,m.shape)))),"chunk/filter profile")
    with xr.open_dataset(BytesIO(raw),engine="h5netcdf",decode_times=False,mask_and_scale=True,
                         chunks=None,backend_kwargs={"lock":False}) as ds:
        require(ds.indexes[dim].is_unique and ds.indexes[col].is_unique,"duplicate coordinates")
        f=ds[var].sel({dim:q["rows"],col:q["labels"]}).load()
        require(f.coords[dim].values.tolist()==q["rows"] and f.coords[col].values.tolist()==q["labels"],
                "coordinate order")
        w=xr.DataArray(q["weights"],dims=(dim,),coords={dim:q["rows"]}).astype(np.int64)
        good=f.notnull()
        values=f.fillna(0).astype(np.int64)
        count=good.sum(dim).astype(np.int64)
        numerator=(values*w).sum(dim).where(count>0).astype(np.float64)
        denominator=(good*w).sum(dim).astype(np.int64)
        mean=f.weighted(w.astype(np.float64)).mean(dim,skipna=True).astype(np.float64)
        def nullable(seq,cast):
            return [cast(v) if np.isfinite(v) else None for v in seq]
        require(tuple(str(x.dtype) for x in (count,numerator,denominator,mean))==
                ("int64","float64","int64","float64"),"result dtypes")
        unit=f.attrs.get("units")
        require(unit is None or (type(unit) is str and re.fullmatch(r"[A-Za-z0-9 _./%^*+-]{1,32}",unit)),
                "unit text")
        return dict(request=q,raw_sha256=sha256(raw).hexdigest(),request_sha256=sha256(raw_request).hexdigest(),
                    unit=unit,source_dtype="int32",result_types={"count":"int64","numerator":"nullable int64",
                    "denominator":"int64","mean":"nullable float64","selected":"nullable int32"},
                    selected=[nullable(r,int) for r in f.values],count=count.values.tolist(),
                    numerator=nullable(numerator.values,int),denominator=denominator.values.tolist(),
                    mean=nullable(mean.values,float))


def main():
    require(xr.__version__=="2026.9.0" and h5netcdf.__version__=="1.8.3" and
            np.__version__=="2.5.4", "pinned runtime")
    require("python315.zip/" in h5netcdf.__file__ and "python315.zip/" in xr.__file__,
            "genuine package origins")
    with zipfile.ZipFile("/work/project.zip") as z:
        def get(name,limit):
            meta=z.getinfo(name)
            require(0<meta.file_size<=limit,"payload byte cap")
            return z.read(meta)
        payload=json.loads(get("input/data.json",87500),object_pairs_hook=pairs)
        require(type(payload) is dict and set(payload)=={"netcdf_base64"} and
                type(payload["netcdf_base64"]) is str,"NetCDF wrapper")
        s=payload["netcdf_base64"]
        raw=b64decode(s,validate=True)
        require(b64encode(raw).decode("ascii")==s,"canonical Base64")
        out=analyze(raw,get("input/request.json",2048))
    print(json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False))


if __name__=="__main__":
    main()
