"""Host-only independent NetCDF-C verification of the two calibrated outputs."""
import ctypes as c
import hashlib
import json
from pathlib import Path
import runpy
import sys

ORACLE = runpy.run_path(str(Path(__file__).with_name("oracle.py")))
LIB = c.CDLL("libnetcdf.so.22")
LIB.nc_strerror.restype = c.c_char_p
LIB.nc_inq_libvers.restype = c.c_char_p
NC_INT, NC_NOWRITE = 4, 0


def call(op,*args):
    rc = getattr(LIB, op)(*args)
    if rc != 0:
        raise RuntimeError(f"{op}: {LIB.nc_strerror(rc).decode()}")


def readback(raw):
    n,v,t,nd,fw=c.c_int(),c.c_int(),c.c_int(),c.c_int(),c.c_int()
    nids=(c.c_int*2)()
    lengths=[]
    shuffle,deflate,level=c.c_int(),c.c_int(),c.c_int()
    buffer = c.create_string_buffer(raw, len(raw))
    call("nc_open_mem", b"calibrated.nc", NC_NOWRITE, c.c_size_t(len(raw)), buffer, c.byref(n))
    try:
        call("nc_inq_format",n,c.byref(fw))
        call("nc_inq_varid",n,b"a",c.byref(v))
        call("nc_inq_vartype",n,v,c.byref(t))
        call("nc_inq_varndims",n,v,c.byref(nd))
        if (fw.value,t.value,nd.value)!=(3,NC_INT,2):
            raise ValueError("expected native NetCDF4, i4 and two dimensions")
        call("nc_inq_vardimid",n,v,nids)
        labels=[]
        for j in nids:
            label=c.create_string_buffer(257)
            count=c.c_size_t()
            call("nc_inq_dim",n,j,label,c.byref(count))
            labels.append(label.value.decode())
            lengths.append(count.value)
        if lengths!=[3,4] or labels!=["x","y"]:
            raise ValueError("unexpected native dimensions")
        arr=(c.c_int*12)()
        call("nc_get_var_int",n,v,arr)
        call("nc_inq_var_deflate",n,v,c.byref(shuffle),c.byref(deflate),c.byref(level))
        values=list(arr)
        return {"dims":labels,"shape":lengths,"data":[values[i:i+4] for i in range(0,12,4)],
                "sum":sum(values),"zlib":bool(deflate.value),"shuffle":bool(shuffle.value),"level":level.value}
    finally:
        call("nc_close",n)


def verify(data):
    cases = []
    for fixture, raw in zip(ORACLE["EXPECTED"], ORACLE["outputs"](data), strict=True):
        entry = readback(raw)
        if [value for row in entry["data"] for value in row] != [v * 2 + 1 for v in fixture[3]]:
            raise ValueError("native data mismatch")
        if not entry["zlib"] or not entry["shuffle"] or entry["level"] != 4:
            raise ValueError("native filters mismatch")
        cases.append(dict(fixture=fixture[0], sha256=hashlib.sha256(raw).hexdigest(), **entry))
    return {"native_netcdf": LIB.nc_inq_libvers().decode(), "cases": cases}


if __name__ == "__main__":
    print(json.dumps(verify(json.load(sys.stdin)), sort_keys=True, indent=2))
