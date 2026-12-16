"""Generate the exact bounded NetCDF4 fixture with Unidata libnetcdf on the host."""
import ctypes as c
import hashlib
import sys
from pathlib import Path

DEPTH = [5,20,40,70]
HOUR = [0,6,12,18,24]
FILL = -9999
ROWS = (
    [11,12,13,14,15],
    [6,7,8,10,FILL],
    [2,3,4,FILL,FILL],
    [-2,-1,0,4,FILL],
)
LIB = c.CDLL("libnetcdf.so.22")
LIB.nc_strerror.restype = c.c_char_p
LIB.nc_inq_libvers.restype = c.c_char_p


def check(op,*args):
    rc = getattr(LIB,op)(*args)
    if rc:
        raise ValueError(f"{op}: {LIB.nc_strerror(rc).decode()}")


def write(path):
    f = c.c_int()
    variables = {}
    check("nc_create", str(path).encode(), 0x1004, c.byref(f))
    try:
        dimids = (c.c_int*2)()
        for k,(name,values,unit) in enumerate(((b"depth",DEPTH,b"m"),(b"hour",HOUR,b"h"))):
            dim = c.c_int()
            var = c.c_int()
            check("nc_def_dim",f,name,c.c_size_t(len(values)),c.byref(dim))
            check("nc_def_var",f,name,4,1,c.byref(dim),c.byref(var))
            check("nc_put_att_text",f,var,b"units",c.c_size_t(len(unit)),unit)
            dimids[k]=dim.value
            variables[var.value]=values
        measurement=c.c_int()
        check("nc_def_var",f,b"temperature",4,2,dimids,c.byref(measurement))
        check("nc_def_var_deflate",f,measurement,1,1,4)
        check("nc_def_var_fill",f,measurement,0,c.byref(c.c_int(FILL)))
        check("nc_put_att_text",f,measurement,b"units",c.c_size_t(4),b"degC")
        check("nc_enddef",f)
        variables[measurement.value]=[v for row in ROWS for v in row]
        for variable,values in variables.items():
            check("nc_put_var_int",f,variable,(c.c_int*len(values))(*values))
    finally:
        check("nc_close",f)


if __name__=="__main__":
    destination=Path(sys.argv[1])
    write(destination)
    data=destination.read_bytes()
    print(LIB.nc_inq_libvers().decode(),len(data),hashlib.sha256(data).hexdigest())
