"""Read the exact saved bytes using independent native Unidata; never execute LX."""
import ctypes as c
import ctypes.util
import hashlib
import json
import sys

FULL_SHA = "f6868cfa8a9a95e0298ea143d79cae4ca510143269597b48759291e1c54cd5e2"
def verify(raw):
    if len(raw)!=8783 or hashlib.sha256(raw).hexdigest()!=FULL_SHA:
        raise ValueError("not the exact complete recorded binary")
    library=ctypes_name = ctypes.util.find_library("netcdf")
    if not library:
        raise RuntimeError("native libnetcdf unavailable")
    lib=c.CDLL(ctypes_name)
    lib.nc_strerror.restype=c.c_char_p
    lib.nc_inq_libvers.restype=c.c_char_p
    def call(fn,*args):
        r=getattr(lib,fn)(*args)
        if r!=0:
            raise ValueError(fn+": "+lib.nc_strerror(r).decode())
    id=c.c_int(); buf=c.create_string_buffer(raw)
    call("nc_open_mem",b"synthetic.nc",0,c.c_size_t(len(raw)),buf,c.byref(id))
    try:
        fmt=c.c_int();call("nc_inq_format",id,c.byref(fmt));assert fmt.value==3
        var=c.c_int();call("nc_inq_varid",id,b"a",c.byref(var))
        kind=c.c_int();rank=c.c_int();call("nc_inq_vartype",id,var,c.byref(kind));call("nc_inq_varndims",id,var,c.byref(rank))
        assert (kind.value,rank.value)==(4,2)
        dims=(c.c_int*2)();call("nc_inq_vardimid",id,var,dims)
        dim_meta=[]
        for d in dims:
            size=c.c_size_t(); name=c.create_string_buffer(257)
            call("nc_inq_dim",id,d,name,c.byref(size))
            dim_meta.append((name.value.decode("ascii"),size.value))
        assert dim_meta==[("x",3),("y",4)]
        shuffle,compressed,level=(c.c_int() for _ in range(3))
        call("nc_inq_var_deflate",id,var,c.byref(shuffle),c.byref(compressed),c.byref(level))
        assert (shuffle.value,compressed.value,level.value)==(1,1,4)
        values=(c.c_int*12)();call("nc_get_var_int",id,var,values)
        assert list(values)==list(range(12))
        return {"shape":[3,4],"values":list(values),"sum":sum(values),"native":"Unidata netCDF-C "+lib.nc_inq_libvers().decode().split(" of ")[0],
                "shuffle":True,"deflate":True,"compression_level":4,"sha256":FULL_SHA}
    finally:
        call("nc_close",id)

if __name__=="__main__":
    print(json.dumps(verify(sys.stdin.buffer.read(8784)),sort_keys=True))
