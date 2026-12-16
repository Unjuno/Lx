"""Create a new compressed NetCDF4 sensor matrix using independent native libnetcdf."""
import ctypes as c
from pathlib import Path
import sys

LIB=c.CDLL("libnetcdf.so.22")
LIB.nc_strerror.restype=c.c_char_p
FILL=-23456
ROWS=[110,8,42,-3,900]
COLS=[360,60,-1,180,0,20,40]
VALUES=[
    [2,16,7,FILL,5,3,10],
    [3,6,4,4,12,6,3],
    [FILL,20,7,FILL,15,1,3],
    [9,4,FILL,5,1,9,7],
    [FILL,-2,3,FILL,0,7,9],
]


def call(operation,*args):
    rc=getattr(LIB,operation)(*args)
    if rc:
        raise ValueError(operation,LIB.nc_strerror(rc))


def create(path, rows=ROWS, cols=COLS, values=VALUES, *, compress=True, units=b"W", flip=False, scale=False, fill=FILL):
    fd=c.c_int()
    call("nc_create",str(path).encode(),0x1004,c.byref(fd))
    dims=[]
    coords={}
    try:
        for name, entries in ((b"station",rows),(b"minute",cols)):
            dim,var=c.c_int(),c.c_int()
            call("nc_def_dim",fd,name,c.c_size_t(len(entries)),c.byref(dim))
            call("nc_def_var",fd,name,4,1,c.byref(dim),c.byref(var))
            dims.append(dim.value)
            coords[var.value]=entries
        v=c.c_int()
        call("nc_def_var",fd,b"flux",4,2,(c.c_int*2)(*(dims[::-1] if flip else dims)),c.byref(v))
        if compress:
            call("nc_def_var_deflate",fd,v,1,1,4)
        if fill is not None:
            call("nc_def_var_fill",fd,v,0,c.byref(c.c_int(fill)))
        if scale:
            call("nc_put_att_int",fd,v,b"scale_factor",4,c.c_size_t(1),c.byref(c.c_int(2)))
        if units is not None:
            call("nc_put_att_text",fd,v,b"units",c.c_size_t(len(units)),units)
        call("nc_enddef",fd)
        coords[v.value]=[x for row in values for x in row]
        for var, entries in coords.items():
            call("nc_put_var_int",fd,var,(c.c_int*len(entries))(*entries))
    finally:
        call("nc_close",fd)


if __name__=="__main__":
    create(Path(sys.argv[1]))
