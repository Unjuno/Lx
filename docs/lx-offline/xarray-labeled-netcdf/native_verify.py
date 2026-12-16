"""Independent native readback of the labeled fixture; not a guest dependency."""
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
import sys

LIB=c.CDLL("libnetcdf.so.22")
LIB.nc_strerror.restype=c.c_char_p
LIB.nc_inq_libvers.restype=c.c_char_p


def call(op,*args):
    rc=getattr(LIB,op)(*args)
    if rc:
        raise ValueError(op,LIB.nc_strerror(rc))


def extract(raw):
    n=c.c_int()
    b=c.create_string_buffer(raw)
    call("nc_open_mem",b"reviewed.nc",0,c.c_size_t(len(raw)),b,c.byref(n))
    try:
        variables={}
        for name,size in ((b"depth",4),(b"hour",5),(b"temperature",20)):
            v,dtype=c.c_int(),c.c_int()
            call("nc_inq_varid",n,name,c.byref(v))
            call("nc_inq_vartype",n,v,c.byref(dtype))
            if dtype.value!=4:
                raise ValueError("expected native signed Int32")
            values=(c.c_int*size)()
            call("nc_get_var_int",n,v,values)
            variables[name.decode()]=list(values)
        v=c.c_int()
        call("nc_inq_varid",n,b"temperature",c.byref(v))
        fill=c.c_int()
        shuffle,deflate,level=c.c_int(),c.c_int(),c.c_int()
        call("nc_get_att_int",n,v,b"_FillValue",c.byref(fill))
        call("nc_inq_var_deflate",n,v,c.byref(shuffle),c.byref(deflate),c.byref(level))
        return dict(netcdf=LIB.nc_inq_libvers().decode(), sha256=sha256(raw).hexdigest(),
                    variables=variables,fill=fill.value,shuffle=shuffle.value,deflate=deflate.value,
                    level=level.value)
    finally:
        call("nc_close",n)


if __name__=="__main__":
    print(json.dumps(extract(Path(sys.argv[1]).read_bytes()),sort_keys=True,indent=2))
