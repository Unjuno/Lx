"""Independent libnetcdf-C fixture construction and inspection (host only)."""
import ctypes as C
from pathlib import Path
import sys

LIB=C.CDLL("libnetcdf.so.22")
LIB.nc_strerror.restype=C.c_char_p
LIB.nc_inq_libvers.restype=C.c_char_p
UNITS=b"seconds since 2020-01-01 00:00:00"
CAL=b"proleptic_gregorian"
FILL_RAW=-32768
FILL_MEAN=-9999.0
INPUT={
 "time":[45,10,28,68,103],
 "station":[41,77,12],
 "time_bounds":[35,55,0,20,20,35,55,80,95,115],
 "temperature":[1300,FILL_RAW,800,0,FILL_RAW,300,400,FILL_RAW,500,FILL_RAW,600,0,700,100,200],
}
MARKERS={
 "window":[1155,1166],"station":[1987,1919,1783],"window_bounds":[1111,1122,1133,1144],
 "coverage_seconds":[2001,2002,2003,2004,2005,2006],
 "temperature_mean":[1.125,-202.5,3.375,4.5,-5.625,79.75],
}


def call(name,*args):
    rc=getattr(LIB,name)(*args)
    if rc: raise ValueError(name,LIB.nc_strerror(rc))


def dim(fd,name,n):
    d=C.c_int()
    call("nc_def_dim",fd,name.encode(),C.c_size_t(n),C.byref(d))
    return d.value


def var(fd,name,kind,dims):
    v=C.c_int()
    call("nc_def_var",fd,name.encode(),kind,len(dims),(C.c_int*len(dims))(*dims),C.byref(v))
    return v


def attr(fd,v,name,value):
    call("nc_put_att_text",fd,v,name.encode(),C.c_size_t(len(value)),value)


def packed(fd,v,sizes):
    call("nc_def_var_chunking",fd,v,0,(C.c_size_t*len(sizes))(*sizes))
    call("nc_def_var_deflate",fd,v,1,1,4)


def make(path,kind,columns=None):
    fd=C.c_int()
    call("nc_create",str(path).encode(),0x1004,C.byref(fd))
    try:
        d2=dim(fd,"bnds",2)
        if kind=="source":
            values=INPUT if columns is None else columns
            nt,ns=len(values["time"]),len(values["station"])
            d0,d1=dim(fd,"time",nt),dim(fd,"station",ns)
            f={"time":var(fd,"time",4,[d0]),"station":var(fd,"station",4,[d1]),
               "time_bounds":var(fd,"time_bounds",4,[d0,d2]),
               "temperature":var(fd,"temperature",3,[d0,d1])}
            attr(fd,C.c_int(-1),"Conventions",b"CF-1.10")
            attr(fd,f["time"],"units",UNITS); attr(fd,f["time"],"calendar",CAL)
            attr(fd,f["time"],"bounds",b"time_bounds")
            attr(fd,f["temperature"],"units",b"degree_Celsius")
            packed(fd,f["temperature"],[nt,ns])
            call("nc_def_var_fill",fd,f["temperature"],0,C.byref(C.c_short(FILL_RAW)))
            for k,num in (("scale_factor",0.25),("add_offset",-40.0)):
                call("nc_put_att_double",fd,f["temperature"],k.encode(),6,C.c_size_t(1),C.byref(C.c_double(num)))
            types={"temperature":("nc_put_var_short",C.c_short)}
        else:
            values=MARKERS
            d0,d1=dim(fd,"window",2),dim(fd,"station",3)
            f={"window":var(fd,"window",4,[d0]),"station":var(fd,"station",4,[d1]),
               "window_bounds":var(fd,"window_bounds",4,[d0,d2]),
               "coverage_seconds":var(fd,"coverage_seconds",4,[d0,d1]),
               "temperature_mean":var(fd,"temperature_mean",6,[d0,d1])}
            attr(fd,C.c_int(-1),"Conventions",b"CF-1.10")
            attr(fd,f["window"],"units",UNITS); attr(fd,f["window"],"calendar",CAL)
            attr(fd,f["window"],"bounds",b"window_bounds")
            attr(fd,f["coverage_seconds"],"units",b"s")
            attr(fd,f["temperature_mean"],"units",b"degree_Celsius")
            attr(fd,f["temperature_mean"],"cell_methods",b"window: mean")
            attr(fd,f["temperature_mean"],"ancillary_variables",b"coverage_seconds")
            call("nc_def_var_fill",fd,f["temperature_mean"],0,C.byref(C.c_double(FILL_MEAN)))
            packed(fd,f["temperature_mean"],[2,3])
            types={"temperature_mean":("nc_put_var_double",C.c_double)}
        call("nc_enddef",fd)
        for k,arr in values.items():
            method,T=types.get(k,("nc_put_var_int",C.c_int))
            call(method,fd,f[k],(T*len(arr))(*arr))
    finally:
        call("nc_close",fd)


def inspect(raw,result=False):
    fd=C.c_int()
    blob=C.create_string_buffer(raw)
    call("nc_open_mem",b"reviewed.nc",0,C.c_size_t(len(raw)),blob,C.byref(fd))
    try:
        varnames=(("window","station","window_bounds","coverage_seconds","temperature_mean") if result
                  else ("time","station","time_bounds","temperature"))
        dims={}
        for key in (("window","station","bnds") if result else ("time","station","bnds")):
            d=C.c_int(); n=C.c_size_t()
            call("nc_inq_dimid",fd,key.encode(),C.byref(d))
            call("nc_inq_dimlen",fd,d,C.byref(n))
            if not 0<n.value<=32: raise ValueError("independent dimension cap")
            dims[d.value]=(key,n.value)
        got={}
        for key in varnames:
            ident,typ,rank=C.c_int(),C.c_int(),C.c_int()
            call("nc_inq_varid",fd,key.encode(),C.byref(ident))
            call("nc_inq_vartype",fd,ident,C.byref(typ))
            call("nc_inq_varndims",fd,ident,C.byref(rank))
            if rank.value not in (1,2): raise ValueError("variable rank")
            ax=(C.c_int*rank.value)()
            call("nc_inq_vardimid",fd,ident,ax)
            labels=[dims[i][0] for i in ax]
            shape=[dims[i][1] for i in ax]
            m=shape[0] if rank.value==1 else shape[0]*shape[1]
            T,op={3:(C.c_short,"nc_get_var_short"),4:(C.c_int,"nc_get_var_int"),
                  6:(C.c_double,"nc_get_var_double")}[typ.value]
            out=(T*m)(); call(op,fd,ident,out)
            attrs={}
            attrs_keys=("units","calendar","bounds","cell_methods","ancillary_variables")
            for k in attrs_keys:
                n=C.c_size_t()
                if LIB.nc_inq_attlen(fd,ident,k.encode(),C.byref(n))==0:
                    if n.value>96:raise ValueError("attribute bound")
                    a=C.create_string_buffer(n.value)
                    call("nc_get_att_text",fd,ident,k.encode(),a); attrs[k]=a.raw.decode("ascii")
            for k in ("_FillValue","scale_factor","add_offset"):
                n=C.c_size_t()
                if LIB.nc_inq_attlen(fd,ident,k.encode(),C.byref(n))==0:
                    if n.value!=1:raise ValueError("numeric attribute scalar")
                    value=C.c_double()
                    call("nc_get_att_double",fd,ident,k.encode(),C.byref(value));attrs[k]=value.value
            sh,de,level=[C.c_int() for _ in range(3)]
            call("nc_inq_var_deflate",fd,ident,C.byref(sh),C.byref(de),C.byref(level))
            got[key]=dict(type=typ.value,axes=labels,shape=shape,values=list(out),attrs=attrs,
                          filters=[sh.value,de.value,level.value])
        return got
    finally:
        call("nc_close",fd)


if __name__=="__main__":
    make(Path(sys.argv[1]),sys.argv[2])
