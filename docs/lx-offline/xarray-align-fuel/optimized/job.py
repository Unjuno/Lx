"""Bounded two-file coordinate reconciliation ordinary LX job."""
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


def request(raw):
    require(type(raw) is bytes and 1<=len(raw)<=1024,"request byte cap")
    a=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)
    require(type(a) is dict and set(a)=={"row","column","variable"},"request keys")
    names=[a[k] for k in ("row","column","variable")]
    require(all(type(n) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}",n) for n in names)
            and len(set(names))==3,"unique variable and dimension names")
    return names


def source(raw,dim,col,var):
    require(type(raw) is bytes and 8<len(raw)<=49152 and raw[:8]==b"\x89HDF\r\n\x1a\n",
            "bounded HDF5/NetCDF4 source")
    with h5netcdf.File(BytesIO(raw),"r",backend="pyfive") as native:
        require(native.backend=="pyfive" and not native.groups and
                set(native.dimensions)=={dim,col} and set(native.variables)=={dim,col,var},
                "flat two-dimensional schema")
        require(not any(d.isunlimited() for d in native.dimensions.values()),"unlimited dimensions unsupported")
        a,b,m=(native.variables[k] for k in (dim,col,var))
        require(a.dimensions==(dim,) and b.dimensions==(col,) and m.dimensions==(dim,col)
                and 1<=a.shape[0]<=6 and 1<=b.shape[0]<=8,
                "dimension order or size")
        require(all(v.dtype.kind=="i" and v.dtype.itemsize==4 for v in (a,b,m)),"signed Int32 input")
        require(set(m.attrs)<={"units","_FillValue"} and
                set(a.attrs)<={"units"} and set(b.attrs)<={"units"}, "unsupported coordinate or data encoding")
        fill=m.attrs.get("_FillValue")
        require(isinstance(fill,np.signedinteger) and fill.dtype.itemsize==4,"Int32 _FillValue required")
        chunks=m.chunks
        require(m.compression in (None,"gzip") and
                (chunks is None or (len(chunks)==2 and all(1<=x<=y for x,y in zip(chunks,m.shape)))),"chunk/filter profile")
        # The upstream store accepts the already validated handle. Its close and the
        # outer File close are idempotent; no array escapes until load() completes.
        from xarray.backends.h5netcdf_ import H5NetCDFStore
        store=H5NetCDFStore(native,mode="r",lock=False)
        with xr.open_dataset(store,engine="store",decode_times=False,mask_and_scale=True,
                             chunks=None) as ds:
            require(ds.indexes[dim].is_unique and ds.indexes[col].is_unique,"duplicate source coordinates")
            data=ds[var].load()
            unit=data.attrs.get("units")
            require(unit is None or (type(unit) is str and re.fullmatch(r"[A-Za-z0-9 _./%^*+-]{1,32}",unit)),
                    "unit text")
            return data,unit


def analyze(left_raw,right_raw,req):
    dim,col,var=request(req)
    l,lu=source(left_raw,dim,col,var)
    r,ru=source(right_raw,dim,col,var)
    require(lu==ru,"source units differ")
    rows=sorted(set(l[dim].values.tolist()+r[dim].values.tolist()))
    cols=sorted(set(l[col].values.tolist()+r[col].values.tolist()))
    require(len(rows)<=6 and len(cols)<=8,"union coordinate bound")
    a,b=xr.align(l,r,join="outer",copy=False)
    require(a[dim].values.tolist()==rows and a[col].values.tolist()==cols and
            b[dim].values.tolist()==rows and b[col].values.tolist()==cols,"shared coordinate ordering")
    def present(source):
        # Presence is the Cartesian product of the original axis membership.
        return (np.isin(rows,source[dim].values)[:,None] &
                np.isin(cols,source[col].values)[None,:])
    pl,pr=present(l),present(r)
    va=a.notnull()
    vb=b.notnull()
    conflict=va & vb & (a!=b)
    combined=a.fillna(b).where(~conflict)
    def numeric_plane(x):
        return [[int(v) if np.isfinite(v) else None for v in line] for line in x.values]
    def state(p,v):
        return ["".join("V" if ok else "M" if present else "A" for present,ok in zip(pp,vv))
                for pp,vv in zip(p,v.values)]
    counts=dict(agree=int((va & vb & ~conflict).sum().item()), conflict=int(conflict.sum().item()),
                left_only=int((va & ~vb).sum().item()),right_only=int((~va & vb).sum().item()),
                neither=int((~va & ~vb).sum().item()))
    require(sum(counts.values())==len(rows)*len(cols),"classification partition")
    return dict(axes={dim:rows,col:cols},axis_order=[dim,col],unit=lu,variable=var,
                left=numeric_plane(a),right=numeric_plane(b),combined=numeric_plane(combined),
                left_state=state(pl,va),right_state=state(pr,vb),
                conflicts=["".join("X" if v else "." for v in line) for line in conflict.values],
                types={dim:"int32",col:"int32","left":"nullable int32","right":"nullable int32",
                "combined":"nullable int32","counts":"int64"},
                counts=counts,sha256=[sha256(x).hexdigest() for x in (left_raw,right_raw,req)])


def main():
    require(xr.__version__=="2026.9.0" and h5netcdf.__version__=="1.8.3" and np.__version__=="2.5.4",
            "pinned runtime")
    require("python315.zip/" in h5netcdf.__file__ and "python315.zip/" in xr.__file__,
            "genuine package origins")
    with zipfile.ZipFile("/work/project.zip") as z:
        def get(name,limit):
            meta=z.getinfo(name)
            require(0<meta.file_size<=limit,"payload byte cap")
            return z.read(meta)
        def netcdf(side):
            p=json.loads(get("input/"+side+".json",65562),object_pairs_hook=pairs)
            require(type(p) is dict and set(p)=={"netcdf_base64"} and
                    type(p["netcdf_base64"]) is str,"NetCDF wrapper")
            s=p["netcdf_base64"]
            raw=b64decode(s,validate=True)
            require(b64encode(raw).decode("ascii")==s,"canonical Base64")
            return raw
        out=analyze(netcdf("left"),netcdf("right"),get("input/request.json",1024))
    encoded=json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False)
    require(len(encoded.encode("utf-8"))<4000,"serialized output bound")
    print(encoded)


if __name__=="__main__":
    main()
