"""Independent native netCDF readback and pure Python cell reconciliation."""
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
import sys

LIB=c.CDLL("libnetcdf.so.22")
LIB.nc_strerror.restype=c.c_char_p


def call(operation,*args):
    rc=getattr(LIB,operation)(*args)
    if rc:
        raise ValueError(operation,LIB.nc_strerror(rc))


def table(blob,names):
    fd=c.c_int()
    buf=c.create_string_buffer(blob)
    call("nc_open_mem",b"input",0,c.c_size_t(len(blob)),buf,c.byref(fd))
    try:
        axes=[]
        dids=[]
        var=None
        for i,k in enumerate(names):
            b=k.encode()
            v,kind,rank=c.c_int(),c.c_int(),c.c_int()
            call("nc_inq_varid",fd,b,c.byref(v))
            call("nc_inq_vartype",fd,v,c.byref(kind))
            call("nc_inq_varndims",fd,v,c.byref(rank))
            if kind.value!=4 or rank.value!=(1 if i<2 else 2):
                raise ValueError("independent shape/type")
            di=(c.c_int*rank.value)()
            call("nc_inq_vardimid",fd,v,di)
            if i==2:
                if list(di)!=dids:
                    raise ValueError("independent axis order")
                var=v
                continue
            size=c.c_size_t()
            call("nc_inq_dimlen",fd,di[0],c.byref(size))
            if not 1<=size.value<=(6,8)[i]:
                raise ValueError("independent axis limit")
            val=(c.c_int*size.value)()
            call("nc_get_var_int",fd,v,val)
            if len(set(val))!=len(val):
                raise ValueError("independent duplicate axis")
            axes.append(list(val))
            dids.append(di[0])
        data=(c.c_int*(len(axes[0])*len(axes[1])))()
        call("nc_get_var_int",fd,var,data)
        fill=c.c_int()
        call("nc_get_att_int",fd,var,b"_FillValue",c.byref(fill))
        length=c.c_size_t()
        unit=None
        if LIB.nc_inq_attlen(fd,var,b"units",c.byref(length))==0:
            if length.value>32:
                raise ValueError("independent unit limit")
            text=c.create_string_buffer(length.value)
            call("nc_get_att_text",fd,var,b"units",text)
            unit=text.raw.decode("ascii")
        items={}
        for xy,value in zip(((x,y) for x in axes[0] for y in axes[1]),data):
            items[xy]=None if value==fill.value else value
        return axes,items,unit
    finally:
        call("nc_close",fd)


def expected(left,right,request):
    q=json.loads(request)
    row,col,var=(q[k] for k in ("row","column","variable"))
    la,ldata,lunit=table(left,(row,col,var))
    ra,rdata,runit=table(right,(row,col,var))
    if lunit!=runit:
        raise ValueError("independent unit mismatch")
    rows,cols=[sorted(set(a+b)) for a,b in zip(la,ra)]
    if len(rows)>6 or len(cols)>8:
        raise ValueError("independent union limit")
    n=dict(agree=0,conflict=0,left_only=0,right_only=0,neither=0)
    out=dict(axes={row:rows,col:cols},axis_order=[row,col],unit=lunit,variable=var,
             left=[],right=[],combined=[],left_state=[],right_state=[],conflicts=[],counts=n,
             types={row:"int32",col:"int32","left":"nullable int32","right":"nullable int32",
                    "combined":"nullable int32","counts":"int64"},
             sha256=[sha256(x).hexdigest() for x in (left,right,request)])
    for i in rows:
        ls,rs,cf=[],[],[]
        a,b,z=[],[],[]
        for j in cols:
            key=(i,j)
            lv,rv=ldata.get(key),rdata.get(key)
            ls.append("V" if lv is not None else "M" if key in ldata else "A")
            rs.append("V" if rv is not None else "M" if key in rdata else "A")
            a.append(lv)
            b.append(rv)
            is_conflict=lv is not None and rv is not None and lv!=rv
            cf.append("X" if is_conflict else ".")
            if is_conflict:
                n["conflict"]+=1
                z.append(None)
            elif lv is not None:
                n["agree" if rv is not None else "left_only"]+=1
                z.append(lv)
            elif rv is not None:
                n["right_only"]+=1
                z.append(rv)
            else:
                n["neither"]+=1
                z.append(None)
        for key,vals in (("left",a),("right",b),("combined",z),("left_state","".join(ls)),
                         ("right_state","".join(rs)),("conflicts","".join(cf))):
            out[key].append(vals)
    return out


def audit(got,left,right,request):
    want=expected(left,right,request)
    if json.dumps(got,sort_keys=True)!=json.dumps(want,sort_keys=True):
        raise ValueError("typed independent result mismatch")
    states={side:{k:"".join(want[side+"_state"]).count(k) for k in "AMV"} for side in ("left","right")}
    return dict(cells=sum(want["counts"].values()),counts=want["counts"],states=states)


if __name__=="__main__":
    root=Path(__file__).resolve().parent
    a,b,q=(root/x for x in ("left.nc","right.nc","request.json"))
    print(json.dumps(audit(json.load(sys.stdin),a.read_bytes(),b.read_bytes(),q.read_bytes()),sort_keys=True))
