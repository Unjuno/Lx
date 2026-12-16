"""Independent native NetCDF + exact arithmetic verifier. No xarray/NumPy."""
import ctypes as c
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

LIB=c.CDLL("libnetcdf.so.22")
LIB.nc_strerror.restype=c.c_char_p


def call(operation,*args):
    rc=getattr(LIB,operation)(*args)
    if rc:
        raise ValueError(operation,LIB.nc_strerror(rc))


def expected(raw,raw_request):
    q=json.loads(raw_request)
    fd=c.c_int()
    buf=c.create_string_buffer(raw)
    call("nc_open_mem",b"input",0,c.c_size_t(len(raw)),buf,c.byref(fd))
    try:
        axes=[]
        ids=[]
        for key in ("dimension","columns","variable"):
            name=q[key].encode()
            var=c.c_int()
            dtype=c.c_int()
            call("nc_inq_varid",fd,name,c.byref(var))
            call("nc_inq_vartype",fd,var,c.byref(dtype))
            assert dtype.value==4
            ids.append(var)
            if key!="variable":
                dim=c.c_int()
                length=c.c_size_t()
                call("nc_inq_dimid",fd,name,c.byref(dim))
                call("nc_inq_dimlen",fd,dim,c.byref(length))
                assert length.value<=16
                arr=(c.c_int*length.value)()
                call("nc_get_var_int",fd,var,arr)
                axes.append(list(arr))
        sizes=[len(x) for x in axes]
        arr=(c.c_int*math.prod(sizes))()
        call("nc_get_var_int",fd,ids[-1],arr)
        fill=c.c_int()
        call("nc_get_att_int",fd,ids[-1],b"_FillValue",c.byref(fill))
        length=c.c_size_t()
        unit=None
        if LIB.nc_inq_attlen(fd,ids[-1],b"units",c.byref(length))==0:
            assert length.value<=32
            storage=c.create_string_buffer(length.value)
            call("nc_get_att_text",fd,ids[-1],b"units",storage)
            unit=storage.raw.decode()
    finally:
        call("nc_close",fd)
    selected=[]
    for rr in q["rows"]:
        row=[]
        for ll in q["labels"]:
            v=arr[axes[0].index(rr)*sizes[1]+axes[1].index(ll)]
            row.append(None if v==fill.value else v)
        selected.append(row)
    expected=dict(selected=selected,count=[],numerator=[],denominator=[],mean=[],unit=unit,request=q,
                  raw_sha256=sha256(raw).hexdigest(),request_sha256=sha256(raw_request).hexdigest(),
                  source_dtype="int32",result_types={"count":"int64","numerator":"nullable int64",
                  "denominator":"int64","mean":"nullable float64","selected":"nullable int32"})
    for col in zip(*selected):
        valid=[(v,w) for v,w in zip(col,q["weights"]) if v is not None]
        den=sum(w for v,w in valid)
        num=sum(v*w for v,w in valid)
        expected["count"].append(len(valid))
        expected["numerator"].append(num if den else None)
        expected["denominator"].append(den)
        expected["mean"].append(Fraction(num,den) if den else None)
    return expected


def audit(got,raw,raw_request):
    want=expected(raw,raw_request)
    assert set(got)==set(want)
    for key in got.keys()-{"mean"}:
        assert json.dumps(got[key],sort_keys=True)==json.dumps(want[key],sort_keys=True),key
    assert type(got["mean"]) is list and len(got["mean"])==len(want["mean"])
    for x,y in zip(got["mean"],want["mean"]):
        assert (x is None if y is None else
                type(x) is float and math.isfinite(x) and math.isclose(x,float(y),rel_tol=0,abs_tol=math.ulp(float(y))))
    return dict(selected_cells=sum(map(len,want["selected"])),counts=got["count"],
                null_columns=sum(x is None for x in got["mean"]), rational_means=[str(x) for x in want["mean"]])


if __name__=="__main__":
    root=Path(__file__).resolve().parent
    print(json.dumps(audit(json.load(sys.stdin),(root/"fixture.nc").read_bytes(),
                           (root/"request.json").read_bytes()),sort_keys=True))
