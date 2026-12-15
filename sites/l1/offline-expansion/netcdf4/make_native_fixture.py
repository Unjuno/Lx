"""Offline synthetic NetCDF4 fixture and independent native C oracle."""
import ctypes as c
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

LIB=c.CDLL("libnetcdf.so.22")
LIB.nc_strerror.restype=c.c_char_p
LIB.nc_inq_libvers.restype=c.c_char_p
NC_NETCDF4, NC_NOCLOBBER, NC_INT, NC_NOWRITE = 0x1000, 4, 4, 0
EXPECT = tuple(range(12))
SIGNED = (-3,2,5,7,11,-13,17,-19,23,-29,31,-37)


def call(op,*args):
    rc = getattr(LIB, op)(*args)
    if rc != 0:
        raise RuntimeError(f"{op}: {LIB.nc_strerror(rc).decode()}")


def create(p, values, compressed):
    if len(values)!=12:
        raise ValueError("expected twelve synthetic values")
    n,a=c.c_int(),c.c_int()
    dims=(c.c_int*2)()
    call("nc_create",str(p).encode(),NC_NETCDF4|NC_NOCLOBBER,c.byref(n))
    try:
        for i,(label,size) in enumerate(((b"x",3),(b"y",4))):
            dim=c.c_int()
            call("nc_def_dim",n,label,c.c_size_t(size),c.byref(dim))
            dims[i]=dim.value
        call("nc_def_var",n,b"a",NC_INT,len(dims),dims,c.byref(a))
        if compressed:
            call("nc_def_var_deflate",n,a,1,1,4)
        call("nc_enddef",n)
        call("nc_put_var_int",n,a,(c.c_int*12)(*values))
    finally:
        call("nc_close",n)


def readback(p):
    n,v,t,nd,fw=c.c_int(),c.c_int(),c.c_int(),c.c_int(),c.c_int()
    nids=(c.c_int*2)()
    lengths=[]
    shuffle,deflate,level=c.c_int(),c.c_int(),c.c_int()
    call("nc_open",str(p).encode(),NC_NOWRITE,c.byref(n))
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


def main(dest):
    cases=[]
    for name,values,compressed in (
        ("legacy-shape.nc",EXPECT,True),("signed-synthetic.nc",SIGNED,True),("uncompressed-control.nc",EXPECT,False),
    ):
        p=dest/name
        if not p.exists():
            create(p,values,compressed)
        oracle=readback(p)
        if [v for row in oracle["data"] for v in row]!=list(values) or oracle["zlib"]!=compressed or oracle["level"]!=(4 if compressed else 0):
            raise ValueError("native oracle disagreement")
        raw=p.read_bytes()
        if raw[:8]!=b"\x89HDF\r\n\x1a\n":
            raise ValueError("not HDF5 storage")
        cases.append({"fixture":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"superblock":raw[8],**oracle})
    print(json.dumps({"native_netcdf":LIB.nc_inq_libvers().decode(),"cases":cases},sort_keys=True,indent=2))


if __name__=="__main__":
    import sys
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path("."))
